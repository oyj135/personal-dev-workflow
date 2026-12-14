"""工作流工具回归测试；仅使用临时目录，不修改业务仓库。"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("wf.py")
SPEC = importlib.util.spec_from_file_location("wf", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
wf: Any = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wf)


class SkillValidationTests(unittest.TestCase):
    def test_skill_metadata_must_match_directory_and_have_description(self):
        with wf.temporary_workspace() as tmp:
            root = Path(tmp)
            skill = root / "adapters" / "skills" / "wf-demo" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: wrong-name\n---\n# demo\n", encoding="utf-8")
            original = wf.ROOT
            wf.ROOT = root
            try:
                errors = wf.check_skills()
                self.assertTrue(any("name" in e for e in errors), errors)
                self.assertTrue(any("description" in e for e in errors), errors)
                skill.write_text('---\nname: wf-demo\ndescription: "只读演练"\n---\n# demo\n', encoding="utf-8")
                self.assertEqual(wf.check_skills(), [])
            finally:
                wf.ROOT = original

    def test_empty_or_null_description_is_rejected_without_reading_next_field(self):
        with wf.temporary_workspace() as tmp:
            root = Path(tmp)
            skill = root / "adapters" / "skills" / "wf-demo" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            original = wf.ROOT
            wf.ROOT = root
            try:
                for value in ("", "null", "Null", "NULL", "~", '""', "''"):
                    with self.subTest(value=value):
                        skill.write_text("---\nname: wf-demo\ndescription: " + value + "\ncompatibility: local\n---\n# demo\n", encoding="utf-8")
                        self.assertTrue(any("description" in e for e in wf.check_skills()))
            finally:
                wf.ROOT = original


class LinkScanningTests(unittest.TestCase):
    def test_ignores_code_examples_but_reports_broken_links_in_prose(self):
        with wf.temporary_workspace() as tmp:
            root = Path(tmp)
            (root / "guide.md").write_text(
                "`[inline](missing-inline.md)`\n"
                "``code with `[long-span](missing-long-span.md)` still code``\n"
                "```markdown\n[block](missing-block.md)\n```\n"
                "````python\n[long-fence](missing-long-fence.md)\n```\n````\n"
                "~~~text\n[tilde](missing-tilde.md)\n~~~\n"
                "[real](missing-real.md)\n"
                "`unclosed [also-real](missing-unclosed.md)\n",
                encoding="utf-8",
            )

            total, broken = wf.scan_links(root)

            self.assertEqual(total, 2)
            self.assertEqual(
                broken,
                [
                    "guide.md -> missing-real.md",
                    "guide.md -> missing-unclosed.md",
                ],
            )


class ChangeCheckTests(unittest.TestCase):
    def check_record(self, text, filename="CHG-001.md"):
        with wf.temporary_workspace() as tmp:
            root = Path(tmp)
            record = root / "changes" / filename
            record.parent.mkdir()
            record.write_text(text, encoding="utf-8")
            with patch.object(wf, "ROOT", root):
                return wf.check_placeholders()[0]

    def test_both_templates_check_only_fields_due_at_current_stage(self):
        for name in ("change.md", "change-lite.md"):
            with self.subTest(template=name):
                draft = (wf.ROOT / "templates" / name).read_text(encoding="utf-8")
                self.assertEqual(self.check_record(draft), [])
                plan = draft.replace("status: 草稿", "status: 待确认")
                self.assertTrue(any("待填写" in e for e in self.check_record(plan)))
                plan, closing = plan.split("## 实施与交付")
                plan = plan.replace("CHG-待编号", "CHG-001").replace("待填写", "已填写")
                plan += "## 实施与交付" + closing
                self.assertEqual(self.check_record(plan), [])
                approved = plan.replace("确认依据：待确认", "确认依据：本人确认 `issue #8` 的范围")
                for state in ("可执行", "进行中", "阻塞"):
                    self.assertEqual(self.check_record(approved.replace("status: 待确认", f"status: {state}")), [])
                review = approved.replace("status: 待确认", "status: 待验收")
                errors = self.check_record(review)
                self.assertTrue(any("未运行" in e for e in errors), errors)
                self.assertTrue(any("diff" in e for e in errors), errors)
                review = review.replace("未运行", "通过，退出码 0").replace("待填写", "已核对范围")
                self.assertEqual(self.check_record(review), [])
                for state in ("已验收", "已发布"):
                    accepted = review.replace("status: 待验收", f"status: {state}")
                    self.assertTrue(any("验收依据" in e for e in self.check_record(accepted)))
                    accepted = accepted.replace("待验收", "本人验收记录 #9")
                    self.assertEqual(self.check_record(accepted), [])
                    before, rest = accepted.split("## 批准与授权包")
                    approval, closing = rest.split("## 实施与交付")
                    no_approval = before + "## 实施与交付" + closing
                    no_acceptance = before + "## 批准与授权包" + approval
                    self.assertTrue(any("确认依据" in e for e in self.check_record(no_approval)))
                    self.assertTrue(any("验收依据" in e for e in self.check_record(no_acceptance)))

    def test_execution_requires_confirmation_even_without_fill_in_marker(self):
        for state in ("可执行", "进行中", "待验收", "已验收", "已发布"):
            for field in ("", "- 确认依据：", "- 确认依据：待确认（记录真实对话）", "- 确认依据: 待填写"):
                with self.subTest(state=state, field=field):
                    text = f'---\nchg: CHG-001\nstatus: "{state}"\n---\n## 批准与授权包\n{field}\n'
                    text += "```md\n- 确认依据：示例\n```\n"
                    self.assertTrue(any("确认依据" in e for e in self.check_record(text)))

    def test_push_target_required_only_when_authorized(self):
        text = "---\nchg: CHG-001\nstatus: 可执行\n---\n## 批准与授权包\n- 确认依据：本人确认 #8\n"
        text += "| 动作 | 是否授权 | 附加条件 |\n|---|---|---|\n"
        self.assertEqual(self.check_record(text + "| 推送 push | 否 | 目标 remote/branch：待填写 |"), [])
        for target in ("", "待填写", "待确认", "origin", "/main", "origin/", "remote/branch"):
            with self.subTest(target=target):
                errors = self.check_record(text + f"| 推送 push | 是 | 目标 remote/branch：{target} |")
                self.assertTrue(any("推送" in e for e in errors), errors)
        for target in ("origin/main", "目标 remote/branch：`origin/feature/ui`"):
            self.assertEqual(self.check_record(text + f"| 推送 push | 是 | {target} |"), [])

    def test_packaging_requires_target_only_when_selected(self):
        text = "---\nchg: CHG-001\nstatus: 可执行\n---\n## 批准与授权包\n- 确认依据：本人确认 #8\n"
        for details in ("", "产物路径与覆盖、清理范围：", "写明产物路径及获准覆盖、清理的范围"):
            with self.subTest(details=details):
                self.assertEqual(self.check_record(text + f"| 本地打包交付 | 否 | {details} |"), [])
                errors = self.check_record(text + f"| 本地打包交付 | 是 | {details} |")
                self.assertTrue(any("打包" in e for e in errors), errors)
        self.assertEqual(self.check_record(text + "| 本地打包交付 | 是 | 新建 `out/a.zip` |"), [])

    def test_planned_check_and_result_are_due_at_different_stages(self):
        text = "---\nchg: CHG-001\nstatus: 进行中\n---\n## 批准与授权包\n- 确认依据：本人确认 #8\n"
        text += "## 任务与验证\n| 可观察的验收结果 | 检查命令或步骤 | 实际结果与证据 |\n|---|---|---|\n"
        self.assertEqual(self.check_record(text + "| 显示空列表 | `npm test` | 待填写 |"), [])
        self.assertTrue(self.check_record(text + "| 显示空列表 | 待填写 | 未运行 |"))
        review = text.replace("进行中", "待验收")
        for result in ("", "待填写", "`未运行`", "未运行"):
            with self.subTest(result=result):
                self.assertTrue(self.check_record(review + f"| 显示空列表 | `npm test` | {result} |"))

    def test_old_templates_and_unrelated_examples(self):
        legacy = "---\nchg: CHG-123\nstatus: 可执行\n---\n## 目标与范围\n## 证据\n## 授权包\n"
        self.assertEqual(self.check_record(legacy + "| 推送 push | 否 | 目标 remote/branch：待填写 |"), [])
        legacy_full = "---\nchg: CHG-123\nstatus: 进行中\n---\n## 批准与授权包\n- 确认依据：本人已确认\n"
        self.assertEqual(self.check_record(legacy_full + "## 实施与证据\n| 待填写 | 未运行 |"), [])
        review = legacy_full.replace("进行中", "待验收") + "## 实施与证据\n| 验证 | 未运行 |"
        self.assertTrue(any("未运行" in e for e in self.check_record(review)))
        self.assertEqual(self.check_record("示例\nstatus: 进行中\n待填写\n", "README.md"), [])
        self.assertEqual(self.check_record(legacy_full + "```md\n| 推送 push | 是 | 待填写 |\n```"), [])


class ChangeScaffoldTests(unittest.TestCase):
    def test_lite_cli_uses_lightweight_template_and_maps_legacy_risk(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp) / "docs" / "changes"
            for index, risk in enumerate(("L2", "R1"), start=1):
                with self.subTest(risk=risk):
                    result = subprocess.run(
                        [sys.executable, "-X", "utf8", str(SCRIPT), "new-change", "--lite",
                         "--title", "调整标题", "--risk", risk, "--output-dir", str(dest)],
                        capture_output=True, encoding="utf-8",
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    cid = f"CHG-{index:03d}"
                    body = (dest / f"{cid}.md").read_text(encoding="utf-8")
                    self.assertIn(f"chg: {cid}\n", body)
                    self.assertIn(f"# {cid}：调整标题\n", body)
                    self.assertIn("risk: L2\n", body)
                    self.assertIn("automation: ai_can_patch_with_review\n", body)
                    self.assertIn("## 目标与范围", body)
                    self.assertNotIn("## 上下文与方案", body)
                    self.assertEqual(wf.scan_links(dest)[1], [])

    def test_lite_rejects_other_risks_before_creating_output(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp) / "changes"
            for risk in ("L0", "L1", "L3", "L4", "R0", "R2", "R3"):
                with self.subTest(risk=risk):
                    args = SimpleNamespace(lite=True, risk=risk, output_dir=dest)
                    with patch.object(sys, "stderr") as stderr:
                        self.assertNotEqual(wf.cmd_new_change(args), 0)
                        self.assertIn("--lite 仅适用于 L2", str(stderr.write.call_args_list))
                    self.assertFalse(dest.exists())

    def test_numbering_excludes_date_and_custom_ids(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp)
            for name in ("CHG-20261214.md", "CHG-202612141230.md", "CHG-20261214-ui.md",
                         "CHG-5000-custom.md", "CHG-issue-9000.md", "CHG-7.md"):
                (dest / name).touch()
            args = SimpleNamespace(title="跟踪", type="文档", risk="L2", slug="task", output_dir=dest)
            self.assertEqual(wf.cmd_new_change(args), 0)
            self.assertTrue((dest / "CHG-008.md").is_file())
            (dest / "CHG-999.md").touch()
            self.assertEqual(wf.cmd_new_change(args), 0)
            self.assertTrue((dest / "CHG-1000.md").is_file())
            self.assertEqual(wf.cmd_new_change(args), 0)
            self.assertTrue((dest / "CHG-1001.md").is_file())

    def test_concurrent_creator_keeps_first_record_and_retries_next_id(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp)
            args = SimpleNamespace(title="第二项", type="功能", risk="L2", slug="task", output_dir=dest)
            first = dest / "CHG-001.md"
            original_open = Path.open

            def competing_open(path, mode="r", *args, **kwargs):
                # 在扫描结束、创建开始时模拟另一个进程先占用相同编号。
                if path == first:
                    with original_open(first, "x", encoding="utf-8") as winner:
                        winner.write("第一项")
                return original_open(path, mode, *args, **kwargs)

            with patch.object(Path, "open", competing_open):
                self.assertEqual(wf.cmd_new_change(args), 0)
            self.assertEqual(first.read_text(encoding="utf-8"), "第一项")
            second = (dest / "CHG-002.md").read_text(encoding="utf-8")
            self.assertIn("chg: CHG-002\n", second)
            self.assertIn("# CHG-002：第二项\n", second)

    def test_write_failure_removes_only_own_partial_file(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp)
            first = dest / "CHG-001.md"
            first.write_text("原记录", encoding="utf-8")
            args = SimpleNamespace(title="写入中断", type="文档", risk="L2", slug="task", output_dir=dest)
            original_open = Path.open

            def failing_open(path, mode="r", *args, **kwargs):
                stream = original_open(path, mode, *args, **kwargs)
                if mode == "x":
                    stream.write("部分内容")
                    stream.write = fail_write
                return stream

            def fail_write(body):
                raise OSError("写入中断")

            with patch.object(Path, "open", failing_open), patch.object(sys, "stderr"):
                self.assertNotEqual(wf.cmd_new_change(args), 0)
            self.assertEqual(first.read_text(encoding="utf-8"), "原记录")
            self.assertFalse((dest / "CHG-002.md").exists())

    def test_l_risk_and_legacy_risk_generate_canonical_front_matter(self):
        with wf.temporary_workspace() as tmp:
            root = Path(tmp)
            (root / "templates").mkdir()
            (root / "templates" / "change.md").write_text(
                (SCRIPT.parent.parent / "templates" / "change.md").read_text(encoding="utf-8"),
                encoding="utf-8",
            )
            original = wf.ROOT
            wf.ROOT = root
            try:
                for risk, expected in [("L0", "L0"), ("L1", "L1"), ("L2", "L2"), ("L3", "L3"), ("L4", "L4"), ("R0", "L0"), ("R1", "L2"), ("R2", "L3"), ("R3", "L4")]:
                    with self.subTest(risk=risk):
                        args = type("Args", (), dict(title="测试任务", type="文档", risk=risk, slug="task"))()
                        self.assertEqual(wf.cmd_new_change(args), 0)
                        newest = sorted((root / "changes").glob("CHG-*.md"))[-1]
                        text = newest.read_text(encoding="utf-8")
                        self.assertIn("risk: " + expected + "\n", text)
                        mode = {"L0": "read_only", "L1": "draft_only", "L2": "ai_can_patch_with_review", "L3": "ai_can_patch_with_review", "L4": "manual_only"}[expected]
                        self.assertIn("automation: " + mode + "\n", text)
            finally:
                wf.ROOT = original

    def test_explicit_output_dir_generates_relocatable_links_and_sequential_ids(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp) / "项目" / "docs" / "changes"
            for expected in ("CHG-001", "CHG-002"):
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "new-change", "--title", "文章目录", "--risk", "L3", "--output-dir", str(dest)],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                target = dest / (expected + ".md")
                text = target.read_text(encoding="utf-8")
                self.assertIn("risk: L3\n", text)
                self.assertIn("## 上下文与方案", text)
                self.assertEqual(wf.scan_links(dest)[1], [])
            self.assertEqual(len(list(dest.glob("CHG-*.md"))), 2)


class CommandSurfaceTests(unittest.TestCase):
    def test_cli_exposes_only_check_and_new_change(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        options = result.stdout.split("{", 1)[1].split("}", 1)[0]
        self.assertEqual(set(options.split(",")), {"check", "new-change"})


if __name__ == "__main__":
    unittest.main()
