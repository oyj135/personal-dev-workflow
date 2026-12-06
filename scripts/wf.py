#!/usr/bin/env python3
"""工作流包自检、打包与变更脚手架。

用法（仓库根目录执行，本机无 make，故统一用子命令）：
    python scripts/wf.py check
    python scripts/wf.py pack
    python scripts/wf.py new-change --title "增加文章目录" --type 功能 --risk L2 --output-dir <目标项目变更目录>

设计原则：
- 只读检查不修改文件；pack 只写 dist/；new-change 只新建指定目录的 CHG-*.md。
- 不访问网络，不调用 git 写入，不推送、不部署。
- 任何失败以非零退出码结束，便于将来接 CI。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD_NAME = "personal-dev-workflow"
# 不随包分发：版本库元数据、自身变更记录、构建产物、仓库级配置
EXCLUDE_DIRS = {".git", "dist", "__pycache__", "changes"}
EXCLUDE_FILES = {".gitignore", ".gitattributes"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:")


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def payload_files() -> list[Path]:
    files = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        parts = set(p.relative_to(ROOT).parts)
        if parts & EXCLUDE_DIRS or p.name in EXCLUDE_FILES or p.suffix == ".pyc":
            continue
        files.append(p)
    return files


def iter_md() -> list[Path]:
    return [p for p in sorted(ROOT.rglob("*.md")) if ".git" not in p.relative_to(ROOT).parts]


def scan_links(root: Path) -> tuple[int, list[str]]:
    total, broken = 0, []
    for md in sorted(root.rglob("*.md")):
        if ".git" in md.relative_to(root).parts:
            continue
        text = md.read_text(encoding="utf-8")
        for m in LINK_RE.finditer(text):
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




def check_placeholders() -> tuple[list[str], list[str]]:
    """非草稿的变更记录不得残留 待填写；模板给出提示但不判失败。"""
    errors, notes = [], []
    for f in iter_md():
        text = f.read_text(encoding="utf-8")
        if f.parent.name == "changes":
            status = re.search(r"^status[：:]\s*(\S+)", text, re.M)
            state = status.group(1) if status else ""
            if state and state not in ("草稿",):
                for i, line in enumerate(text.splitlines(), 1):
                    if "待填写" in line:
                        errors.append(f"{rel(f)}:{i} status={state} 但残留占位符：{line.strip()[:60]}")
        elif f.parent.name == "templates":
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


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_pack(args: argparse.Namespace) -> int:
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    # 不维护版本号，产物按构建日期命名
    name = f"{PAYLOAD_NAME}-{datetime.now().strftime('%Y%m%d')}"
    zip_path = dist / f"{name}.zip"
    files = payload_files()

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in files:
            zf.write(p, f"{PAYLOAD_NAME}/{rel(p)}")

    digest = sha256(zip_path)
    (dist / f"{name}.zip.sha256").write_text(f"{digest}  {name}.zip\n", encoding="utf-8")

    # 回读校验：包内每个条目与工作树哈希一致
    readback_errors = []
    with zipfile.ZipFile(zip_path) as zf:
        names = [n for n in zf.namelist() if not n.endswith("/")]
        for n in names:
            inner = n.split("/", 1)[1]
            data = zf.read(n)
            if hashlib.sha256(data).hexdigest() != sha256(ROOT / inner):
                readback_errors.append(inner)
        leaked = [n for n in names if "/changes/" in n]

    # 复制测试：解压到临时目录后重新跑链接检查（模拟接入项目）
    with temporary_workspace() as tmp:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp)
        copy_root = Path(tmp) / PAYLOAD_NAME
        copy_links, copy_broken = scan_links(copy_root)

    result = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "git_head": subprocess_head(),
        "files": len(files),
        "documents": len([p for p in files if p.suffix == ".md"]),
        "local_links": copy_links,
        "copy_test": "passed" if not copy_broken else "failed",
        "copy_broken": copy_broken,
        "archive_readback": "passed" if not readback_errors else "failed",
        "readback_mismatch": readback_errors,
        "changes_leaked": leaked,
        "sha256": digest,
        "archive": f"dist/{name}.zip",
        "not_tested": ["business project", "hosted CI/branch protection", "production deployment"],
    }
    (dist / f"{name}.validation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"[pack] {result['archive']}  {len(files)} 文件  sha256={digest[:16]}…")
    print(f"[pack] 复制测试：{result['copy_test']}（{copy_links} 链接）；回读：{result['archive_readback']}")
    for label, items in (("断链", copy_broken), ("回读不一致", readback_errors), ("changes 泄漏", leaked)):
        for it in items:
            print(f"  ERROR {label}：{it}")
    return 0 if result["copy_test"] == "passed" and not readback_errors and not leaked else 1


def subprocess_head() -> str:
    head = ROOT / ".git" / "HEAD"
    if not head.exists():
        return "n/a"
    ref = head.read_text(encoding="utf-8").strip()
    if ref.startswith("ref: "):
        p = ROOT / ".git" / ref[5:]
        return p.read_text(encoding="utf-8").strip()[:12] if p.exists() else "n/a"
    return ref[:12]


BRANCH_PREFIX = {"功能": "feature", "缺陷": "bugfix", "重构": "chore", "文档": "docs", "热修": "hotfix"}
LEGACY_RISK = {"R0": "L0", "R1": "L2", "R2": "L3", "R3": "L4"}
RISK_AUTOMATION = {"L0": "read_only", "L1": "draft_only", "L2": "ai_can_patch_with_review", "L3": "ai_can_patch_with_review", "L4": "manual_only"}


def cmd_new_change(args: argparse.Namespace) -> int:
    changes = Path(args.output_dir).resolve() if getattr(args, "output_dir", None) else ROOT / "changes"
    changes.mkdir(parents=True, exist_ok=True)
    nums = [int(m.group(1)) for f in changes.glob("CHG-*.md") if (m := re.search(r"CHG-(\d+)", f.name))]
    n = (max(nums) + 1) if nums else 1
    cid = f"CHG-{n:03d}"
    out = changes / f"{cid}.md"
    if out.exists():
        print(f"[new-change] 已存在 {rel(out)}", file=sys.stderr)
        return 1

    tpl = (ROOT / "templates" / "change.md").read_text(encoding="utf-8")
    today = datetime.now().strftime("%Y-%m-%d")
    body = tpl
    risk = LEGACY_RISK.get(str(args.risk), str(args.risk))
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
    out.write_text(body, encoding="utf-8")

    prefix = BRANCH_PREFIX.get(args.type, "feature")
    slug = args.slug or "task"
    print(f"[new-change] 已创建 {out.as_posix()}")
    print(f"[new-change] 建议分支：{prefix}/chg-{n:03d}-{slug}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="个人开发工作流包工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="链接、占位符与模板/Skill front matter 检查").set_defaults(func=cmd_check)
    sub.add_parser("pack", help="打包到 dist/ 并生成 sha256 与校验记录").set_defaults(func=cmd_pack)
    nc = sub.add_parser("new-change", help="按模板生成下一份变更记录")
    nc.add_argument("--title", required=True)
    nc.add_argument("--type", default="功能", choices=list(BRANCH_PREFIX))
    nc.add_argument("--risk", default="L2", choices=["L0", "L1", "L2", "L3", "L4", *LEGACY_RISK], help="L0–L4；旧 R0–R3 自动映射")
    nc.add_argument("--slug", default="", help="英文短描述，用于建议分支名")
    nc.add_argument("--output-dir", help="显式指定目标项目的变更目录；默认仍为模板包 changes/")
    nc.set_defaults(func=cmd_new_change)
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
