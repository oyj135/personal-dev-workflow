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
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_OPEN_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:")


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def iter_md() -> list[Path]:
    return [p for p in sorted(ROOT.rglob("*.md")) if ".git" not in p.relative_to(ROOT).parts]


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


def scan_links(root: Path) -> tuple[int, list[str]]:
    total, broken = 0, []
    for md in sorted(root.rglob("*.md")):
        if ".git" in md.relative_to(root).parts:
            continue
        text = md.read_text(encoding="utf-8")
        for m in LINK_RE.finditer(_mask_code_examples(text)):
            url = m.group(1).strip()
            if url.startswith(SKIP_PREFIX) or not url:
                continue
            target = url.split("#", 1)[0]
            if not target:
                continue
            total += 1
            if not (md.parent / target).resolve().exists():
                broken.append(f"{md.relative_to(root).as_posix()} -> {url}")
    return total, broken


ACCEPTED_STATES = {"已验收", "已发布"}
RESULT_STATES = {"待验收", *ACCEPTED_STATES}
EXECUTION_STATES = {"可执行", "进行中", *RESULT_STATES}


def _check_action(row: str) -> str:
    """只检查已勾选动作的明显缺项，实际授权由执行者核实。"""
    cells = [cell.strip() for cell in row.strip("|").split("|", 2)]
    if len(cells) < 2 or cells[1] != "是":
        return ""
    action = cells[0]
    details = cells[2] if len(cells) == 3 else ""
    if "待填写" in details or "待确认" in details:
        return f"{action} 的授权条件尚未填写"
    if action in ("推送 push", "推送", "push"):
        target = re.sub(r"^(?:目标\s*)?(?:remote/branch)?\s*[:：]\s*", "", details)
        target = re.split(r"[\s，,；;]", target, maxsplit=1)[0].strip("`")
        if target == "remote/branch" or not re.fullmatch(r"[^/：:<>]+(?:/[^/：:<>]+)+", target):
            return "推送已授权，需填写目标 remote/branch"
    if action == "本地打包交付":
        if not details or details.endswith(("：", ":")) or details == "写明产物路径及获准覆盖、清理的范围":
            return "本地打包已授权，需填写产物路径与覆盖、清理范围"
    return ""


def _check_verification_row(row: str, state: str) -> str:
    """任务表末列记录结果，旧版分别在任务表和证据表记录状态和结果。"""
    plan, _, result = row.removesuffix("|").rpartition("|")
    if "待填写" in plan:
        return f"残留占位符：{plan[:60]}"
    result = result.strip(" `")
    if state in RESULT_STATES and (result in ("", "未运行", "待执行") or "待填写" in result):
        return f"缺少实际检查结果与证据（{result or '空白'}）"
    return ""


def _check_change(path: Path, text: str) -> list[str]:
    header = re.match(r"\ufeff?---[ \t]*\n(.*?)^---[ \t]*$", text, re.M | re.S)
    if not header:
        return []
    fields = dict(re.findall(r"^(chg|status)[ \t]*[:：][ \t]*(.*)$", header.group(1), re.M))
    if "chg" not in fields and not path.name.startswith("CHG-"):
        return []
    state = fields.get("status", "").split("#", 1)[0].strip().strip("\"'")
    if not state or state == "草稿":
        return []

    # 围栏示例不参与判断。读取字段值时保留行内代码中的分支名、命令与证据。
    visible = _mask_code_examples(text)
    # 新模板合并了任务与证据。旧轻量记录没有确认依据栏，旧完整记录另有验收结论。
    combined = re.search(r"\|[ \t]*实际结果与证据[ \t]*\|", visible)
    missing = set()
    if state in EXECUTION_STATES and (combined or "## 批准与授权包" in visible):
        missing.add("确认依据")
    if state in ACCEPTED_STATES and (combined or "## 实施与交付" in visible):
        missing.add("本人验收依据")

    errors = []
    section = ""
    for number, (raw, line) in enumerate(zip(text.splitlines(), visible.splitlines()), 1):
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip()
        if not line or section in ("Git 交付", "交接"):
            continue
        if state not in RESULT_STATES and section in ("实施与交付", "实施与证据", "证据"):
            continue

        issue = ""
        field = re.match(r"^-\s*(确认依据|本人批准的范围、风险、执行环境|本人验收依据|剩余风险与验收结论（谁确认）)\s*[:：]", line)
        if field:
            label = field.group(1)
            missing.discard(label)
            required = ACCEPTED_STATES if "验收" in label else EXECUTION_STATES
            value = raw.strip()[field.end():].strip(" `")
            if state in required and (not value or value.startswith(("待确认", "待填写", "待验收"))):
                issue = f"缺少{label}"
        elif line.startswith("|") and section in ("批准与授权包", "授权包"):
            issue = _check_action(raw.strip())
        elif line.startswith("|") and section in ("任务与验证", "实施与证据"):
            issue = _check_verification_row(raw.strip(), state)
        elif "待填写" in line or "CHG-待编号" in line:
            issue = f"残留占位符：{line[:60]}"
        if issue:
            errors.append(f"{rel(path)}:{number} status={state} {issue}")

    for label in sorted(missing):
        errors.append(f"{rel(path)} status={state} 缺少{label}")
    return errors


def check_placeholders() -> tuple[list[str], list[str]]:
    """按变更阶段和授权动作检查记录，模板中的占位仅作提示。"""
    errors, notes = [], []
    for f in iter_md():
        if f.parent.name not in ("changes", "templates"):
            continue
        text = f.read_text(encoding="utf-8")
        if f.parent.name == "changes":
            errors.extend(_check_change(f, text))
        else:
            n = text.count("待填写")
            if n:
                notes.append(f"{rel(f)} 含 {n} 处 待填写（模板正常）")
    return errors, notes


IDENTITY_KEYS = ("doc:", "chg:", "adr:", "release:")


def check_templates() -> list[str]:
    errors = []
    for f in sorted((ROOT / "templates").glob("*.md")):
        if f.name == "README.md":
            continue
        text = f.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            errors.append(f"{rel(f)} 缺少 YAML front matter")
            continue
        head = text.split("---", 2)[1]
        if not any(k in head for k in IDENTITY_KEYS):
            errors.append(f"{rel(f)} front matter 缺少标识键（doc/chg/adr/release）")
    return errors


def check_skills() -> list[str]:
    """检查素材的必需元数据，不代表已在客户端发现或执行。"""
    errors = []
    for f in sorted((ROOT / "adapters" / "skills").glob("*/SKILL.md")):
        text = f.read_text(encoding="utf-8")
        if not text.startswith("---\n") or len(text.split("---", 2)) < 3:
            errors.append(f"{rel(f)} 缺少 Skill front matter name/description")
            continue
        head = text.split("---", 2)[1]
        fields = dict(re.findall(r"^(name|description):[ \t]*(.*)$", head, re.M))
        if fields.get("name", "").strip("\"'") != f.parent.name:
            errors.append(f"{rel(f)} name 缺失或与目录不一致")
        description = fields.get("description", "").strip()
        if not description.strip("\"' \t") or description.lower() in ("null", "~"):
            errors.append(f"{rel(f)} description 缺失或为空")
    return errors


def temporary_workspace():
    """Hermes 环境优先使用其 scratch；其他环境沿用系统临时目录。"""
    home = os.environ.get("HERMES_HOME")
    scratch = Path(home) / "cache" / "scratch" if home else None
    if scratch:
        scratch.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=scratch)


def cmd_check(args: argparse.Namespace) -> int:
    total, broken = scan_links(ROOT)
    errors, notes = check_placeholders()
    errors += check_templates()
    errors += check_skills()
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


def _next_change_number(changes: Path) -> int:
    largest = 0
    for path in changes.glob("CHG-*.md"):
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
        (r"^title: 待填写标题$", f"title: {args.title}"),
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

    changes = Path(args.output_dir).resolve() if getattr(args, "output_dir", None) else ROOT / "changes"
    template = ROOT / "templates" / ("change-lite.md" if lite else "change.md")
    try:
        source = template.read_text(encoding="utf-8")
        changes.mkdir(parents=True, exist_ok=True)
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
    sub.add_parser("check", help="链接、CHG 阶段与授权字段、模板/Skill 元数据检查").set_defaults(func=cmd_check)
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
