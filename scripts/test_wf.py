"""工作流工具回归测试；仅使用临时目录，不修改业务仓库。"""
import importlib.util
import json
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
                for state in ("可执行", "进行中"):
                    self.assertEqual(self.check_record(approved.replace("status: 待确认", f"status: {state}")), [])
                blocked = approved.replace("status: 待确认", "status: 阻塞")
                blocked = blocked.replace("阻塞原因与影响动作：待确认", "阻塞原因与影响动作：CI 检查失败，阻塞验收")
                blocked = blocked.replace("恢复条件与下一步：待确认", "恢复条件与下一步：修复 CI 后重跑必需检查")
                self.assertEqual(self.check_record(blocked), [])
                self.assertTrue(any("阻塞原因与影响动作" in e for e in self.check_record(approved.replace("status: 待确认", "status: 阻塞"))))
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
        for target in (
            "origin/main",
            "目标 remote/branch：`origin/feature/ui`",
            "推送 `main` 至 `origin`；不强推、不改写历史",
            "`git push origin feature/ui`",
        ):
            self.assertEqual(self.check_record(text + f"| 推送 push | 是 | {target} |"), [])
        for target in ("推送 main", "推送 main 至", "推送至 origin"):
            with self.subTest(target=target):
                errors = self.check_record(text + f"| 推送 push | 是 | {target} |")
                self.assertTrue(any("推送" in e for e in errors), errors)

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
        errors = self.check_record(review)
        self.assertTrue(any("验收/验证条目" in e for e in errors), errors)
        for result in ("", "待填写", "`未运行`", "未运行"):
            with self.subTest(result=result):
                self.assertTrue(self.check_record(review + f"| 显示空列表 | `npm test` | {result} |"))
        for result in (
            "失败，退出码 1",
            "npm test: 1 failed",
            "1 failed, 1 passed",
            "not passed because of an error",
            "not pass",
            "did not pass",
            "not success",
            "FAIL",
            "fail",
            "没通过，未能验收",
            "不能通过，检查未成功",
            "无法通过，验收不成功",
            "检查没有通过",
            "未成功",
            "超时，未完成",
            "未通过，验收条件未满足",
            "验收不通过，需修复",
            "单元测试失败，修复后构建通过",
            "首次不通过，修复后验收通过",
            "npm test 首次失败，重跑后通过",
            "npm test 首次失败，重跑构建通过",
            "npm test 失败；重跑 npm test 示例通过",
            "单元测试失败；构建 0 failures",
            "检查未能成功执行",
            "本次集成检查失败；另有原有失败，与本次改动和验收均无关，非项目强制项",
        ):
            with self.subTest(result=result):
                errors = self.check_record(review + f"| 显示空列表 | `npm test` | {result} |")
                self.assertTrue(any("失败标记" in error for error in errors), errors)
        for result in (
            "通过，0 failures",
            "npm test 首次超时后重跑 npm test 通过，退出码 0",
            "npm test 首次失败，重跑 npm test 后 0 failures",
            "npm test 首次未通过，修复后重跑同一命令 npm test 通过",
            "首次失败，重跑同一检查后通过",
            "npm test 首次失败，重跑 npm test 后通过，退出码 0",
            "无失败项，核心路径成功",
            "原有失败（与本次改动和验收均无关，非项目强制项；基线记录见 issue #7）",
            "npm test 无法运行；替代验证：手工主路径通过",
        ):
            with self.subTest(result=result):
                self.assertEqual(self.check_record(review + f"| 显示空列表 | `npm test` | {result} |"), [])
        for result in (
            "无法运行，未能执行",
            "检查未运行，原因待排查",
            "未执行",
            "跳过，环境不可用",
            "not run",
            "cannot run",
            "npm test 未运行，重跑构建通过",
            "npm test 首次失败，重跑同一检查后通过；实际没有再运行",
        ):
            with self.subTest(result=result):
                errors = self.check_record(review + f"| 显示空列表 | `npm test` | {result} |")
                self.assertTrue(any("未完成检查" in error for error in errors), errors)
        for result in (
            "npm test 首次失败，重跑 npm test 后通过；实际没有执行",
            "npm test 首次失败，重跑 npm test 后通过；实际没执行",
            "npm test 首次失败，重跑 npm test 后通过；the check was never executed",
        ):
            with self.subTest(result=result):
                errors = self.check_record(review + f"| 显示空列表 | `npm test` | {result} |")
                self.assertTrue(errors, result)
        self.assertEqual(
            self.check_record(review + "| 显示空列表 | `npm test` | npm test 未运行，重跑 npm test 通过 |"),
            [],
        )

    def test_explicit_result_keeps_error_scenarios_and_evidence_out_of_status(self):
        text = (
            "---\nchg: CHG-001\nstatus: 待验收\n---\n"
            "## 批准与授权包\n- 确认依据：本人确认 #8\n"
            "## 任务与验证\n| 可观察的验收结果 | 检查命令或步骤 | 实际结果与证据 |\n|---|---|---|\n"
        )
        for result in (
            "通过，连接失败时显示错误提示，退出码 0",
            "通过，证据 logs/error.log，退出码 0",
            "通过；首次失败后重跑 npm test 通过，证据 CI #9",
            "不适用：纯文案改动，无数据库迁移",
        ):
            with self.subTest(result=result):
                self.assertEqual(self.check_record(text + f"| 错误状态有提示 | `npm test` | {result} |\n"), [])
        for result in (
            "CI 排队中，尚无结果",
            "等待 CI 返回",
            "结果待定",
            "失败，重跑其他检查通过",
            "未运行，等待远程 CI",
            "不适用",
        ):
            with self.subTest(result=result):
                self.assertTrue(self.check_record(text + f"| 错误状态有提示 | `npm test` | {result} |\n"))

    def test_verification_tables_preserve_escaped_pipes_and_reject_wrong_column_counts(self):
        text = (
            "---\nchg: CHG-001\nstatus: 待验收\n---\n"
            "## 批准与授权包\n- 确认依据：本人确认 #8\n"
            "## 任务与验证\n| 可观察的验收结果 | 检查命令或步骤 | 实际结果与证据 |\n|---|---|---|\n"
        )
        command = r"npm test \| Tee-Object test.log"
        passed = text + f"| 保留输出 | `{command}` | 通过，退出码 0 |\n"
        self.assertEqual(self.check_record(passed), [])
        failed = passed.replace("通过，退出码 0", "失败，退出码 1")
        self.assertTrue(any("失败标记" in error for error in self.check_record(failed)))
        for row in (
            r"| 保留输出 | `npm test | Tee-Object test.log` | 失败，退出码 1 |",
            r"| 保留输出 | `npm test \\| Tee-Object test.log` | 失败，退出码 1 |",
            "| 保留输出 | `npm test` |",
            "| 保留输出 | `npm test` | 通过 | 多余列 |",
        ):
            with self.subTest(row=row):
                self.assertTrue(any("列数" in error for error in self.check_record(text + row + "\n")))

    def test_legacy_evidence_column_is_not_parsed_as_a_failure(self):
        text = (
            "---\nchg: CHG-001\nstatus: 待验收\n---\n"
            "## 批准与授权包\n- 确认依据：本人确认 #8\n"
            "## 证据\n| 检查 | 实际结果 | 证据 |\n|---|---|---|\n"
            "| npm test | 通过 | logs/error.log |\n"
        )
        self.assertEqual(self.check_record(text), [])
        self.assertTrue(self.check_record(text.replace("logs/error.log", "")))

    def test_malformed_or_unknown_change_status_is_reported(self):
        cases = (
            ("正文没有 front matter", "有效 CHG YAML front matter"),
            ("---\nstatus: 草稿\n---\n正文", "缺少 chg 标识"),
            ("---\nchg: CHG-001\n---\n正文", "缺少 status"),
            ("---\nchg: CHG-001\nstatus: 已完成\n---\n正文", "未知 status"),
        )
        for text, expected in cases:
            with self.subTest(expected=expected):
                self.assertTrue(any(expected in error for error in self.check_record(text)))

    def test_blocked_fields_reject_pending_text_after_the_marker(self):
        text = (
            "---\nchg: CHG-001\nstatus: 阻塞\n---\n"
            "## 阻塞与恢复\n- 阻塞原因与影响动作：待确认后续信息\n"
            "- 恢复条件与下一步：恢复条件已核实\n"
        )
        self.assertTrue(any("阻塞原因与影响动作" in error for error in self.check_record(text)))

    def test_accepted_record_cannot_drop_the_entire_validation_section(self):
        text = (
            "---\nchg: CHG-001\nstatus: 已验收\n---\n"
            "## 批准与授权包\n- 确认依据：本人确认 #8\n"
            "## 实施与交付\n- 本人验收依据：本人确认 #9\n"
        )
        errors = self.check_record(text)
        self.assertTrue(any("验收/验证条目" in e for e in errors), errors)

    def test_accepted_legacy_evidence_requires_personal_acceptance_basis(self):
        text = (
            "---\nchg: CHG-123\nstatus: 已验收\n---\n"
            "## 批准与授权包\n- 确认依据：本人确认 #8\n"
            "## 实施与证据\n| 验证 | 实际结果 | 证据 |\n|---|---|---|\n"
            "| 核心路径 | 通过 | CI #14 |\n"
        )
        errors = self.check_record(text)
        self.assertTrue(any("本人验收依据" in error for error in errors), errors)

    def test_legacy_evidence_section_tables_are_checked(self):
        text = (
            "---\nchg: CHG-123\nstatus: 待验收\n---\n"
            "## 批准与授权包\n- 确认依据：本人确认 #8\n"
            "## 证据\n| 检查 | 实际结果 | 证据 |\n|---|---|---|\n"
        )
        errors = self.check_record(text)
        self.assertTrue(any("验收/验证条目" in e for e in errors), errors)
        passed = text + "| 核心路径 | 通过 | CI #14 |\n"
        self.assertEqual(self.check_record(passed), [])
        failed = text + "| 核心路径 | 未运行 | CI #14 |\n"
        self.assertTrue(any("未运行" in e for e in self.check_record(failed)))

    def test_check_cli_recursively_checks_the_selected_root(self):
        with wf.temporary_workspace() as tmp:
            root = Path(tmp)
            record = root / "docs" / "changes" / "mobile" / "CHG-001.md"
            record.parent.mkdir(parents=True)
            record.write_text(
                "---\nchg: CHG-001\nstatus: 已验收\n---\n"
                "## 批准与授权包\n- 确认依据：本人确认 #8\n"
                "## 实施与交付\n- 本人验收依据：本人确认 #9\n",
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, "-X", "utf8", str(SCRIPT), "check", "--root", str(root)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("docs/changes/mobile/CHG-001.md", result.stdout)
            self.assertIn("缺少验收/验证条目", result.stdout)

    def test_old_templates_and_unrelated_examples(self):
        legacy = "---\nchg: CHG-123\nstatus: 可执行\n---\n## 目标与范围\n## 证据\n## 授权包\n"
        self.assertEqual(self.check_record(legacy + "| 推送 push | 否 | 目标 remote/branch：待填写 |"), [])
        legacy_full = "---\nchg: CHG-123\nstatus: 进行中\n---\n## 批准与授权包\n- 确认依据：本人已确认\n"
        self.assertEqual(self.check_record(legacy_full + "## 实施与证据\n| 待填写 | 未运行 |"), [])
        review = legacy_full.replace("进行中", "待验收") + "## 实施与证据\n| 验证 | 未运行 |"
        self.assertTrue(any("未运行" in e for e in self.check_record(review)))
        self.assertEqual(self.check_record("示例\nstatus: 进行中\n待填写\n", "README.md"), [])
        self.assertEqual(self.check_record(legacy_full + "```md\n| 推送 push | 是 | 待填写 |\n```"), [])

    def test_change_fields_accept_markdown_list_spacing(self):
        text = (
            "---\nchg: CHG-001\nstatus: 可执行\n---\n"
            "## 批准与授权包\n-    确认依据：本人确认 #8\n"
        )
        self.assertEqual(self.check_record(text), [])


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

    def test_numbering_uses_one_sequence_across_docs_record_folders(self):
        with wf.temporary_workspace() as tmp:
            docs = Path(tmp) / "docs"
            output = docs / "changes"
            (output / "mobile").mkdir(parents=True)
            (docs / "records").mkdir()
            (output / "mobile" / "CHG-009.md").touch()
            (docs / "records" / "CHG-012.md").touch()
            args = SimpleNamespace(title="新增任务", type="功能", risk="L2", slug="task", output_dir=output)
            self.assertEqual(wf.cmd_new_change(args), 0)
            self.assertTrue((output / "CHG-013.md").is_file())

    def test_concurrent_creators_share_the_sequence_across_docs_folders(self):
        with wf.temporary_workspace() as tmp:
            docs = Path(tmp) / "docs"
            outputs = (docs / "changes" / "mobile", docs / "records")
            for output in outputs:
                output.mkdir(parents=True)
            command = [
                sys.executable, "-X", "utf8", str(SCRIPT), "new-change",
                "--title", "并发任务", "--output-dir",
            ]
            processes = [
                subprocess.Popen(
                    [*command, str(output)],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    text=True, encoding="utf-8",
                )
                for output in outputs
            ]
            results = [process.communicate(timeout=15) for process in processes]
            self.assertEqual([process.returncode for process in processes], [0, 0], results)
            created = sorted(path.name for output in outputs for path in output.glob("CHG-*.md"))
            self.assertEqual(created, ["CHG-001.md", "CHG-002.md"])

    def test_title_is_safe_in_yaml_and_rejects_line_breaks(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp) / "changes"
            title = 'fix: 修复列表 #123 的 \"标题\"'
            args = SimpleNamespace(title=title, type="缺陷", risk="L2", slug="task", output_dir=dest)
            self.assertEqual(wf.cmd_new_change(args), 0)
            generated = (dest / "CHG-001.md").read_text(encoding="utf-8")
            yaml_title = next(line.removeprefix("title: ") for line in generated.splitlines() if line.startswith("title: "))
            self.assertEqual(json.loads(yaml_title), title)
            for invalid in ("", "\n---\nstatus: 已发布", "换行\r标题"):
                with self.subTest(invalid=invalid):
                    args.title = invalid
                    self.assertNotEqual(wf.cmd_new_change(args), 0)

    def test_concurrent_creator_keeps_first_record_and_retries_next_id(self):
        with wf.temporary_workspace() as tmp:
            dest = Path(tmp)
            args = SimpleNamespace(title="第二项", type="功能", risk="L2", slug="task", output_dir=dest)
            first = (dest / "CHG-001.md").resolve()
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
