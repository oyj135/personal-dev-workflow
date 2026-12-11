"""工作流工具回归测试；仅使用临时目录，不修改业务仓库。"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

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


class ChangeScaffoldTests(unittest.TestCase):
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
