"""Tests for plan-preview (stdlib only). Run: python3 -m unittest discover -s packs/plan-pipeline/tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "plan-preview"
SCRIPT = SKILL / "scripts" / "plan_preview.py"
EXAMPLES = SKILL / "references" / "examples"
STEPS = ["prd", "story-map", "tech-spec", "plan", "write"]


class PlanPreview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_cli(self, *args):
        env = dict(os.environ, PLAN_PREVIEW_DIR=str(self.root / "out"), PLAN_PREVIEW_NO_OPEN="1")
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=env, text=True, capture_output=True)

    def render(self, step, data, project="Lift Log"):
        f = self.root / (step + ".json")
        f.write_text(json.dumps(data))
        return self.run_cli("render", step, str(f), "--project", project)

    def example(self, step):
        return json.loads((EXAMPLES / (step + ".json")).read_text())

    def test_every_example_renders(self):
        for step in STEPS:
            with self.subTest(step):
                r = self.render(step, self.example(step))
                self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list((self.root / "out" / "lift-log").glob("0*.html"))), 5)

    def test_a_missing_field_is_refused(self):
        prd = self.example("prd")
        del prd["problem"]
        r = self.render("prd", prd)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("problem", r.stdout + r.stderr)

    def test_a_change_makes_later_approvals_stale(self):
        self.render("prd", self.example("prd"))
        self.render("story-map", self.example("story-map"))
        self.assertEqual(self.run_cli("approve", "story-map", "--project", "Lift Log").returncode, 0)
        self.render("prd", self.example("prd"))
        self.assertIn("stale", self.run_cli("status", "--project", "Lift Log").stdout)

    def test_text_cannot_become_html(self):
        bad = "</title><script>alert(1)</script>"
        prd = self.example("prd")
        prd["project"] = prd["problem"] = bad
        r = self.render("prd", prd, project=bad)
        self.assertEqual(r.returncode, 0, r.stderr)
        pages = list((self.root / "out").rglob("*.html"))
        self.assertGreater(len(pages), 1)
        for page in pages:
            self.assertNotIn("<script>alert(1)", page.read_text(), page.name)

    def test_the_only_outside_script_is_fixed(self):
        html = (SKILL / "assets" / "viewer.html").read_text()
        self.assertEqual(html.count("https://cdn."), 1)
        self.assertIn('mermaidLoading.integrity = "sha384-', html)

    def test_skills_call_the_script_next_to_them(self):
        # A project-only install has no copy in the home folder.
        calls = 0
        for skill in SKILL.parent.glob("*/SKILL.md"):
            for line in skill.read_text().splitlines():
                if "plan_preview.py" in line and "python3" in line:
                    calls += 1
                    self.assertIn("<skills>/plan-preview/scripts/plan_preview.py", line, skill)
        self.assertEqual(calls, 6)


if __name__ == "__main__":
    unittest.main()
