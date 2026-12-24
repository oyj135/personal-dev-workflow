#!/usr/bin/env python3
"""工作流文档自检与变更脚手架。

用法（仓库根目录执行，本机无 make，故统一用子命令）：
    python scripts/wf.py check
    python scripts/wf.py new-change --title "增加文章目录" --type 功能 --risk L2 --output-dir <目标项目变更目录>
    python scripts/wf.py new-change --lite --title "跟踪局部样式调整" --risk L2 --output-dir <目标项目变更目录>

设计原则：
- 只读检查不修改文件；new-change 只新建指定目录的 CHG-*.md。
- 不访问网络，不调用 git 写入，不推送、不部署。
- 任何失败以非零退出码结束，便于将来接 CI。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:")


def rel(p: Path, root: Path | None = None) -> str:
    root = root or ROOT
    return p.relative_to(root).as_posix()


def iter_md(root: Path | None = None) -> list[Path]:
    root = root or ROOT
    return [p for p in sorted(root.rglob("*.md")) if ".git" not in p.relative_to(root).parts]


def read_markdown(root: Path | None = None) -> dict[Path, str]:
    root = root or ROOT
    return {path: path.read_text(encoding="utf-8") for path in iter_md(root)}


def _blank_code(text: str) -> str:
    """屏蔽代码内容但保留换行，避免其中的 Markdown 链接进入扫描。"""
    return "".join(char if char in "\r\n" else " " for char in text)


def _mask_code_examples(text: str) -> str:
    """屏蔽 Markdown 围栏代码块与成对反引号行内代码。"""
    parts = []
    outside_start = 0
    offset = 0
    fence: tuple[str, int] | None = None
    fenced_content_start = 0

    for line in text.splitlines(keepends=True):
        line_end = offset + len(line)
        content = line.rstrip("\r\n")
        if fence is None:
            opening = FENCE_OPEN_RE.match(content)
            if opening and not (opening.group(1).startswith("`") and "`" in opening.group(2)):
                if outside_start < offset:
                    segment = text[outside_start:offset]
                    parts.append(INLINE_CODE_RE.sub(lambda match: _blank_code(match.group(0)), segment))
                parts.append(_blank_code(line))
                marker = opening.group(1)
                fence = (marker[0], len(marker))
                fenced_content_start = line_end
                outside_start = line_end
        else:
            marker, minimum_length = fence
            closing = re.fullmatch(rf" {{0,3}}{re.escape(marker)}{{{minimum_length},}}[ \t]*", content)
            if closing:
                parts.append(_blank_code(text[fenced_content_start:line_end]))
                fence = None
                outside_start = line_end
        offset = line_end

    if fence is None:
        segment = text[outside_start:]
        parts.append(INLINE_CODE_RE.sub(lambda match: _blank_code(match.group(0)), segment))
    else:
        parts.append(_blank_code(text[fenced_content_start:]))
    return "".join(parts)


def scan_links(root: Path, documents: dict[Path, str] | None = None) -> tuple[int, list[str]]:
    root = root.resolve()
    total, broken = 0, []
    texts = documents if documents is not None else read_markdown(root)
    for md, text in sorted(texts.items()):
        md = md.resolve()
        for m in LINK_RE.finditer(_mask_code_examples(text)):
            url = m.group(1).strip()
            if url.startswith(SKIP_PREFIX) or not url:
                continue
            target = url.split("#", 1)[0]
            if not target:
                continue
            total += 1
            if not (md.parent / target).resolve().exists():
                broken.append(f"{rel(md, root)} -> {url}")
    return total, broken


ACCEPTED_STATES = {"已验收", "已发布"}
RESULT_STATES = {"待验收", *ACCEPTED_STATES}
BLOCKED_STATES = {"阻塞"}
BLOCKED_FIELDS = {"阻塞原因与影响动作", "恢复条件与下一步"}
EXECUTION_STATES = {"可执行", "进行中", *BLOCKED_STATES, *RESULT_STATES}
CHANGE_STATES = {"草稿", "待确认", *EXECUTION_STATES}
EXPLICIT_RESULT_RE = re.compile(r"^(通过|失败|未运行|不适用)(?=$|[\s，,；;：:。（(])")
FAILURE_RESULT_RE = re.compile(
    r"(?:尚未|并未|没有|未能|不能|无法|未|不|没)(?:通过|成功)|失败|超时|"
    r"(?<![a-z])(?:not[ \t]+(?:pass(?:ed)?|successful|success)|unsuccessful|"
    r"(?:did|does|do)[ \t]+not[ \t]+(?:pass|succeed)|"
    r"(?:could|can)[ \t]+not[ \t]+(?:pass|succeed)|cannot[ \t]+(?:pass|succeed)|"
    r"(?:couldn't|can't)[ \t]+(?:pass|succeed)|unable[ \t]+to[ \t]+(?:pass|succeed)|"
    r"fail(?:ed|ures?)?|error|timeout|timed out)(?![a-z])",
    re.I,
)
SUCCESS_RESULT_RE = re.compile(r"(?<![未不没能法有])(?:通过|成功)|(?<![a-z])(?:passed|pass|success|successful)(?![a-z])", re.I)
RECOVERY_RESULT_RE = re.compile(r"重跑|重新运行|重新执行|再次运行|再次执行|复验|复测|rerun|retry|retest|after retry|after rerun", re.I)
SAME_CHECK_RE = re.compile(r"(?<!不是)(?<!并非)(?<!非)(?:同一(?:项|检查|命令)|同项|该检查|原检查|same (?:check|command))", re.I)
RECOVERY_OUTCOME_GAP_RE = re.compile(
    r"[\s`'\"“”‘’]*(?:(?:后|(?:执行)?结果(?:为|是)?|运行结果(?:为|是)?|"
    r"as|result(?:[ \t]+(?:was|is))?)[\s`'\"“”‘’，,。:：；;]*)*",
    re.I,
)
INCOMPLETE_RESULT_RE = re.compile(
    r"尚未运行|尚未执行|尚未完成|未运行|没有运行|没运行|没有执行|没执行|没有再运行|没再运行|实际未运行|实际没有再运行|实际没有重新运行|"
    r"未实际重跑|未重跑|没有重跑|没重跑|未复验|未复测|未完成|未执行|未测试|"
    r"未能(?:成功)?(?:执行|运行|测试|完成)|无法运行|无法执行|无法测试|不能运行|不能执行|跳过|"
    r"环境(?:不可用|缺失)|依赖(?:不可用|缺失)|"
    r"(?<![a-z])(?:skipped|not run|not run again|not rerun|not retested|did not run again|didn't run again|did not rerun|didn't rerun|never executed|not executed|not tested|could not run|unable to run|unable to execute|"
    r"cannot run|could not execute|not available|unavailable)(?![a-z])",
    re.I,
)


def _table_cells(row: str) -> list[str]:
    cells = []
    content = []
    escaped = False
    for character in row.strip():
        if character == "|" and not escaped:
            cells.append("".join(content).strip())
            content = []
        else:
            content.append(character)
        escaped = not escaped if character == "\\" else False
    cells.append("".join(content).strip())
    if len(cells) > 1 and not cells[0]:
        cells.pop(0)
    if len(cells) > 1 and not cells[-1]:
        cells.pop()
    return cells


def _check_action(row: str) -> str:
    """只检查已勾选动作的明显缺项，实际授权由执行者核实。"""
    cells = _table_cells(row)
    if len(cells) < 2 or cells[1] != "是":
        return ""
    if len(cells) != 3:
        return "授权表列数与表头不一致，内容中的管道符需转义"
    action = cells[0]
    details = cells[2] if len(cells) == 3 else ""
    if "待填写" in details or "待确认" in details:
        return f"{action} 的授权条件尚未填写"
    if action in ("推送 push", "推送", "push"):
        target = re.sub(r"^(?:目标\s*)?(?:remote/branch)?\s*[:：]\s*", "", details).strip()
        target = re.split(r"[，,；;]\s*", target, maxsplit=1)[0].strip()
        remote = r"`?[^`\s/：:<>]+`?"
        branch = r"`?[^`\s：:<>]+(?:/[^`\s：:<>]+)*`?"
        valid_target = any((
            re.fullmatch(rf"{remote}/{branch}", target),
            re.fullmatch(rf"`?git\s+push\s+{remote}\s+{branch}`?", target, re.I),
            re.fullmatch(rf"(?:将\s+)?推送\s+{branch}\s+(?:至|到|to)\s+{remote}", target, re.I),
        ))
        if not valid_target or target.strip("`") == "remote/branch":
            return "推送已授权，需填写明确目标，如 origin/main 或“推送 main 至 origin”"
    if action == "本地打包交付":
        if not details or details.endswith(("：", ":")) or details == "写明产物路径及获准覆盖、清理的范围":
            return "本地打包已授权，需填写产物路径与覆盖、清理范围"
    return ""


def _verification_columns(headers: list[str]) -> tuple[int | None, int | None, list[int]]:
    expected_labels = {
        "验收", "验收标准", "验收条件", "验收结果",
        "可观察结果", "可观察行为", "可观察的验收结果",
        "预期", "预期结果", "预期行为",
    }
    check_labels = {
        "检查", "检查方式", "检查命令", "检查步骤", "检查命令或步骤",
        "验证", "验证方式", "验证命令", "验证步骤", "验证命令或步骤",
    }
    expected = next(
        (i for i, cell in enumerate(headers) if cell in expected_labels),
        None,
    )
    check = next(
        (i for i, cell in enumerate(headers) if cell in check_labels),
        None,
    )
    results = [
        i for i, cell in enumerate(headers)
        if cell.startswith(("实际结果", "结果与证据")) or cell in ("结果", "证据", "状态")
    ]
    return expected, check, results


def _is_verification_header(cells: list[str]) -> bool:
    expected, check, results = _verification_columns(cells)
    return bool(results) and (expected is not None or check is not None)


def _recovery_repeats_check(
    result: str, recovery: re.Match[str], success: re.Match[str], check: str,
) -> bool:
    retry_text = result[recovery.end():success.start()]
    for marker in SAME_CHECK_RE.finditer(retry_text):
        if RECOVERY_OUTCOME_GAP_RE.fullmatch(retry_text[marker.end():]):
            return True
    check_parts = [part for part in re.split(r"\s+", check.strip(" `\"“”‘’")) if part]
    if not check_parts:
        return False
    check_pattern = r"[\s`'\"“”‘’]*".join(re.escape(part) for part in check_parts)
    match = re.search(check_pattern, retry_text, re.I)
    return bool(match and RECOVERY_OUTCOME_GAP_RE.fullmatch(retry_text[match.end():]))


def _has_unresolved_failure(result: str, check: str = "") -> bool:
    """报告未说明为无关既有问题的显式失败结果。"""
    normalized = result.strip(" `")
    normalized = re.sub(
        r"\b(?:0|no|zero)\s+(?:tests?\s+)?(?:failed|failures?|errors?|timeouts?)\b",
        "通过",
        normalized,
        flags=re.I,
    )
    normalized = re.sub(r"(?:无|未发现)(?:测试)?(?:失败|超时)(?:项)?", "通过", normalized)
    normalized = re.sub(r"失败(?:数量|数)[：:]?\s*0(?:项)?", "通过", normalized)
    failures = list(FAILURE_RESULT_RE.finditer(normalized))
    if not failures:
        return False
    existing_failures = len(re.findall(r"(?:原有|既有)失败", normalized))
    unrelated = any(marker in normalized for marker in (
        "与本次改动和验收均无关",
        "与本次改动无关",
        "与本次验收无关",
    ))
    non_required = any(marker in normalized for marker in ("非必需", "非项目强制"))
    if existing_failures == 1 and len(failures) == 1 and unrelated and non_required:
        return False
    successes = list(SUCCESS_RESULT_RE.finditer(normalized))
    if not successes:
        return True
    latest_failure = failures[-1].start()
    latest_success = successes[-1].start()
    if latest_failure > latest_success:
        return True
    for recovery in RECOVERY_RESULT_RE.finditer(normalized):
        if recovery.start() <= latest_failure or recovery.end() >= latest_success:
            continue
        if any(
            success.start() == latest_success
            and _recovery_repeats_check(normalized, recovery, success, check)
            for success in successes
        ):
            return False
    return True


def _check_verification_row(row: str, state: str, headers: list[str] | None = None) -> str:
    """按表头检查验收条件、检查方式和实际结果，兼容旧版证据表。"""
    cells = _table_cells(row)
    if not cells or all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
        return ""
    if headers and len(cells) != len(headers):
        return "验收表列数与表头不一致，内容中的管道符需转义"
    expected_index, check_index, result_indices = _verification_columns(headers or [])
    check = cells[check_index] if check_index is not None and check_index < len(cells) else ""
    if not result_indices:
        result_indices = [len(cells) - 1]
    if expected_index is None and check_index is None and state in RESULT_STATES and len(cells) >= 3:
        expected_index, check_index = 0, 1

    planned_indices = [index for index in (expected_index, check_index) if index is not None]
    for index in planned_indices:
        value = cells[index] if index < len(cells) else ""
        if "待填写" in value:
            return "缺少可判断的验收结果或检查方式"

    if state in RESULT_STATES:
        for index in planned_indices:
            value = cells[index].strip(" `") if index < len(cells) else ""
            if not value:
                return "缺少可判断的验收结果或检查方式"
        for index in result_indices:
            result = cells[index].strip(" `") if index < len(cells) else ""
            if result in ("", "未运行", "待执行") or "待填写" in result:
                return f"缺少实际检查结果与证据（{result or '空白'}）"
            if headers and headers[index] == "证据":
                continue
            explicit = EXPLICIT_RESULT_RE.match(result)
            if explicit:
                outcome = explicit.group(1)
                if outcome == "失败":
                    return f"实际检查结果仍含失败标记（{result[:40]}）"
                if outcome == "未运行":
                    return f"存在未完成检查（{result[:40]}）"
                if outcome == "不适用" and not result[explicit.end():].strip(" `，,；;：:。()（）"):
                    return "不适用检查需说明原因"
                continue
            if _has_unresolved_failure(result, check):
                return f"实际检查结果仍含失败标记（{result[:40]}）"
            incomplete = INCOMPLETE_RESULT_RE.search(result)
            if incomplete:
                alternative = re.search(r"替代(?:验证|检查)|alternative (?:verification|check)", result, re.I)
                alternative_success = alternative and any(
                    success.start() > alternative.start()
                    for success in SUCCESS_RESULT_RE.finditer(result)
                )
                recovery = next((
                    marker for marker in RECOVERY_RESULT_RE.finditer(result)
                    if marker.start() > incomplete.start()
                ), None)
                recovery_success = recovery and any(
                    success.start() > recovery.start()
                    and _recovery_repeats_check(result, recovery, success, check)
                    for success in SUCCESS_RESULT_RE.finditer(result)
                )
                if not (alternative_success or recovery_success):
                    return f"存在未完成检查（{result[:40]}）"
            if not (SUCCESS_RESULT_RE.search(result) or FAILURE_RESULT_RE.search(result)):
                return "缺少明确检查结果，请以通过、失败、未运行或不适用开头"
    return ""


def _check_change(path: Path, text: str, root: Path | None = None) -> list[str]:
    root = root or ROOT
    header = re.match(r"\ufeff?---[ \t]*\n(.*?)^---[ \t]*$", text, re.M | re.S)
    if not header:
        return [f"{rel(path, root)} 缺少有效 CHG YAML front matter"]
    fields = dict(re.findall(r"^(chg|status)[ \t]*[:：][ \t]*(.*)$", header.group(1), re.M))
    if "chg" not in fields:
        return [f"{rel(path, root)} front matter 缺少 chg 标识"]
    state = fields.get("status", "").split("#", 1)[0].strip().strip("\"'")
    if not state:
        return [f"{rel(path, root)} front matter 缺少 status"]
    if state not in CHANGE_STATES:
        return [f"{rel(path, root)} 未知 status：{state}"]
    if state == "草稿":
        return []

    # 围栏示例不参与判断。读取字段值时保留行内代码中的分支名、命令与证据。
    visible = _mask_code_examples(text)
    # 新模板合并了任务与证据。旧轻量记录没有确认依据栏，旧完整记录另有验收结论。
    combined = re.search(r"\|[ \t]*实际结果与证据[ \t]*\|", visible)
    missing = set()
    if state in EXECUTION_STATES and (combined or "## 批准与授权包" in visible):
        missing.add("确认依据")
    if state in ACCEPTED_STATES and (
        combined
        or any(section in visible for section in (
            "## 实施与交付", "## 实施与证据", "## 证据",
        ))
    ):
        missing.add("本人验收依据")
    if state in BLOCKED_STATES:
        missing.update(BLOCKED_FIELDS)

    errors = []
    section = ""
    verification_section_seen = False
    verification_rows = 0
    table_headers: list[str] | None = None
    for number, (raw, line) in enumerate(zip(text.splitlines(), visible.splitlines()), 1):
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip()
            table_headers = None
            if section in ("任务与验证", "实施与证据", "证据"):
                verification_section_seen = True
        if not line or section in ("Git 交付", "交接"):
            continue
        if state not in RESULT_STATES and section in ("实施与交付", "实施与证据", "证据"):
            continue

        issue = ""
        field = re.match(r"^-\s*(确认依据|本人批准的范围、风险、执行环境|本人验收依据|剩余风险与验收结论（谁确认）|阻塞原因与影响动作|恢复条件与下一步)\s*[:：]", line)
        if field:
            label = field.group(1)
            missing.discard(label)
            value = raw.strip()[field.end():].strip(" `")
            if label in BLOCKED_FIELDS:
                if state in BLOCKED_STATES and (not value or value == "不适用" or value.startswith(("待确认", "待填写", "待验收"))):
                    issue = f"缺少{label}"
            else:
                required = ACCEPTED_STATES if "验收" in label else EXECUTION_STATES
                if state in required and (not value or value.startswith(("待确认", "待填写", "待验收"))):
                    issue = f"缺少{label}"
        elif line.startswith("|") and section in ("批准与授权包", "授权包"):
            issue = _check_action(raw.strip())
        elif line.startswith("|") and section in ("任务与验证", "实施与证据", "证据"):
            cells = _table_cells(raw)
            separators = all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)
            header = _is_verification_header(cells)
            if not separators and not header:
                verification_rows += 1
            if header:
                table_headers = cells
            elif separators:
                pass
            else:
                issue = _check_verification_row(raw.strip(), state, table_headers)
        elif "待填写" in line or "CHG-待编号" in line:
            issue = f"残留占位符：{line[:60]}"
        if issue:
            errors.append(f"{rel(path, root)}:{number} status={state} {issue}")

    verification_expected = verification_section_seen or combined or "## 实施与交付" in visible
    if state in RESULT_STATES and verification_expected and verification_rows == 0:
        errors.append(f"{rel(path, root)} status={state} 缺少验收/验证条目")

    for label in sorted(missing):
        errors.append(f"{rel(path, root)} status={state} 缺少{label}")
    return errors


def check_placeholders(root: Path | None = None, documents: dict[Path, str] | None = None) -> tuple[list[str], list[str]]:
    """按变更阶段和授权动作检查记录，模板中的占位仅作提示。"""
    root = root or ROOT
    errors, notes = [], []
    texts = documents if documents is not None else read_markdown(root)
    for f, text in sorted(texts.items()):
        if f.name.startswith("CHG-") and f.suffix.lower() == ".md":
            errors.extend(_check_change(f, text, root))
        elif f.parent == root / "templates":
            n = text.count("待填写")
            if n:
                notes.append(f"{rel(f, root)} 含 {n} 处 待填写（模板正常）")
    return errors, notes


IDENTITY_KEYS = ("doc:", "chg:", "adr:", "release:")


def check_templates(root: Path | None = None, documents: dict[Path, str] | None = None) -> list[str]:
    root = root or ROOT
    errors = []
    texts = documents if documents is not None else read_markdown(root)
    for f in sorted((root / "templates").glob("*.md")):
        if f.name == "README.md":
            continue
        text = texts[f] if f in texts else f.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append(f"{rel(f, root)} 缺少 YAML front matter")
            continue
        head = text.split("---", 2)[1]
        if not any(k in head for k in IDENTITY_KEYS):
            errors.append(f"{rel(f, root)} front matter 缺少标识键（doc/chg/adr/release）")
    return errors


def check_skills(root: Path | None = None, documents: dict[Path, str] | None = None) -> list[str]:
    """检查素材的必需元数据，不代表已在客户端发现或执行。"""
    root = root or ROOT
    errors = []
    texts = documents if documents is not None else read_markdown(root)
    for f in sorted((root / "adapters" / "skills").glob("*/SKILL.md")):
        text = texts[f] if f in texts else f.read_text(encoding="utf-8")
        if not text.startswith("---\n") or len(text.split("---", 2)) < 3:
            errors.append(f"{rel(f, root)} 缺少 Skill front matter name/description")
            continue
        head = text.split("---", 2)[1]
        fields = dict(re.findall(r"^(name|description):[ \t]*(.*)$", head, re.M))
        if fields.get("name", "").strip("\"'") != f.parent.name:
            errors.append(f"{rel(f, root)} name 缺失或与目录不一致")
        description = fields.get("description", "").strip()
        if not description.strip("\"' \t") or description.lower() in ("null", "~"):
            errors.append(f"{rel(f, root)} description 缺失或为空")
    return errors


def temporary_workspace():
    """Hermes 环境优先使用其 scratch；其他环境沿用系统临时目录。"""
    home = os.environ.get("HERMES_HOME")
    scratch = Path(home) / "cache" / "scratch" if home else None
    if scratch:
        scratch.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=scratch)


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve() if getattr(args, "root", None) else ROOT
    if not root.is_dir():
        print(f"[check] 检查根目录不存在或不是目录：{root}")
        return 1
    documents = read_markdown(root)
    total, broken = scan_links(root, documents)
    errors, notes = check_placeholders(root, documents)
    errors += check_templates(root, documents)
    errors += check_skills(root, documents)
    print(f"[links] 本地链接 {total} 条，断链 {len(broken)} 条")
    for b in broken:
        print(f"  BROKEN {b}")
    for n in notes:
        print(f"  note: {n}")
    for e in errors:
        print(f"  ERROR {e}")
    ok = not broken and not errors
    print("[check]", "通过" if ok else "失败")
    return 0 if ok else 1


BRANCH_PREFIX = {"功能": "feature", "缺陷": "bugfix", "重构": "chore", "文档": "docs", "热修": "hotfix"}
LEGACY_RISK = {"R0": "L0", "R1": "L2", "R2": "L3", "R3": "L4"}
RISK_AUTOMATION = {"L0": "read_only", "L1": "draft_only", "L2": "ai_can_patch_with_review", "L3": "ai_can_patch_with_review", "L4": "manual_only"}


def _change_number_scope(changes: Path) -> Path:
    changes = changes.resolve()
    for parent in (changes, *changes.parents):
        if parent.name.casefold() == "docs":
            return parent
    return changes


@contextmanager
def _change_sequence_lock(scope: Path):
    """跨进程保护同一编号范围，锁文件放在系统临时目录。"""
    lock_root = Path(tempfile.gettempdir()) / "personal-dev-workflow-locks"
    lock_root.mkdir(parents=True, exist_ok=True)
    scope_key = os.path.normcase(str(scope.resolve()))
    lock_name = hashlib.sha256(scope_key.encode("utf-8")).hexdigest() + ".lock"
    lock_path = lock_root / lock_name
    with lock_path.open("a+b") as lock_file:
        lock_file.seek(0, os.SEEK_END)
        if lock_file.tell() == 0:
            lock_file.write(b"\0")
            lock_file.flush()
        lock_file.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _next_change_number(changes: Path) -> int:
    largest = 0
    for path in _change_number_scope(changes).rglob("CHG-*.md"):
        match = re.fullmatch(r"CHG-([0-9]+)\.md", path.name)
        if not match or not path.is_file():
            continue
        digits = match.group(1)
        # 兼容旧短号和超过三位的流水号，排除日期及带时间的日期编号。
        if len(digits) >= 8:
            try:
                datetime.strptime(digits[:8], "%Y%m%d")
            except ValueError:
                pass
            else:
                continue
        largest = max(largest, int(digits))
    return largest + 1


def _render_change(body: str, changes: Path, args: argparse.Namespace, risk: str, cid: str) -> str:
    today = datetime.now().strftime("%Y-%m-%d")
    subs = [
        (r"^# CHG-待编号：待填写标题$", f"# {cid}：{args.title}"),
        (r"^chg: CHG-待编号$", f"chg: {cid}"),
        (r"^title: 待填写标题$", f"title: {json.dumps(args.title, ensure_ascii=False)}"),
        (r"^created: 待填写$", f"created: {today}"),
        (r"^updated: 待填写$", f"updated: {today}"),
        (r"^type: .*$", f"type: {args.type}"),
        (r"^risk: [RL]\d$", f"risk: {risk}"),
        (r"^automation: .*$", f"automation: {RISK_AUTOMATION[risk]}"),
        (r"^类型：功能 / 缺陷 / 重构 / 文档$", f"类型：{args.type}"),
        (r"^风险：R0 / R1 / R2 / R3（按实际行为评估）$", f"风险：{args.risk}（按实际行为评估）"),
    ]
    for pat, rep in subs:
        body = re.sub(pat, lambda match: rep, body, flags=re.M)
    # 模板相对链接按输出位置重定向，避免嵌套接入后记录指向不存在的 docs/。
    for match in reversed(list(LINK_RE.finditer(body))):
        url = match.group(1)
        if url.startswith(SKIP_PREFIX):
            continue
        path, sep, anchor = url.partition("#")
        target = (ROOT / "templates" / path).resolve()
        try:
            link = Path(os.path.relpath(target, changes)).as_posix()
        except ValueError:  # Windows 跨盘：保留可定位的绝对路径，不编造相对链接。
            link = target.as_posix()
        body = body[:match.start(1)] + link + (sep + anchor if sep else "") + body[match.end(1):]
    return body


def cmd_new_change(args: argparse.Namespace) -> int:
    risk = LEGACY_RISK.get(str(args.risk), str(args.risk))
    lite = getattr(args, "lite", False)
    if lite and risk != "L2":
        print("[new-change] --lite 仅适用于 L2（旧 R1），其他风险请使用完整模板。", file=sys.stderr)
        return 1
    args.title = str(args.title).strip()
    if not args.title or "\n" in args.title or "\r" in args.title:
        print("[new-change] 标题不能为空或包含换行。", file=sys.stderr)
        return 1

    changes = Path(args.output_dir).resolve() if getattr(args, "output_dir", None) else ROOT / "changes"
    template = ROOT / "templates" / ("change-lite.md" if lite else "change.md")
    try:
        source = template.read_text(encoding="utf-8")
        changes.mkdir(parents=True, exist_ok=True)
        with _change_sequence_lock(_change_number_scope(changes)):
            n = _next_change_number(changes)
            while True:
                cid = f"CHG-{n:03d}"
                out = changes / f"{cid}.md"
                body = _render_change(source, changes, args, risk, cid)
                try:
                    stream = out.open("x", encoding="utf-8")
                    break
                except FileExistsError:
                    n += 1
            try:
                with stream:
                    stream.write(body)
            except BaseException:
                # 只清理本次独占创建的文件，先关闭句柄以兼容 Windows。
                out.unlink(missing_ok=True)
                raise
    except OSError as error:
        print(f"[new-change] 创建变更记录失败：{error}", file=sys.stderr)
        return 1

    prefix = BRANCH_PREFIX.get(args.type, "feature")
    slug = args.slug or "task"
    print(f"[new-change] 已创建 {out.as_posix()}")
    print(f"[new-change] 建议分支：{prefix}/chg-{n:03d}-{slug}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="个人开发工作流包工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="递归检查链接、CHG 阶段与授权字段、模板/Skill 元数据")
    check.add_argument("--root", help="要检查的文档根目录，默认脚本所在工作流包根目录")
    check.set_defaults(func=cmd_check)
    nc = sub.add_parser("new-change", help="按模板生成下一份变更记录")
    nc.add_argument("--title", required=True)
    nc.add_argument("--lite", action="store_true", help="使用轻量模板，仅适用于 L2（旧 R1）")
    nc.add_argument("--type", default="功能", choices=list(BRANCH_PREFIX))
    nc.add_argument("--risk", default="L2", choices=["L0", "L1", "L2", "L3", "L4", *LEGACY_RISK], help="L0–L4；旧 R0–R3 自动映射")
    nc.add_argument("--slug", default="", help="英文短描述，用于建议分支名")
    nc.add_argument("--output-dir", help="显式指定目标项目的变更目录；默认仍为模板包 changes/")
    nc.set_defaults(func=cmd_new_change)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
