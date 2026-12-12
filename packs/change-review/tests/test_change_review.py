# -*- coding: utf-8 -*-
"""Tests for the change-review skill (stdlib only).  Run:  python3 -m unittest discover -s packs/change-review/tests -v"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

SKILL = Path(__file__).resolve().parents[1] / "skills" / "change-review"
SCRIPT = SKILL / "scripts" / "change_review.py"
TEMPLATE = SKILL / "assets" / "review.html"


def load_module():
    spec = importlib.util.spec_from_file_location("change_review_under_test", str(SCRIPT))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd)] + list(args), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="cr-test-")))
        self.addCleanup(shutil.rmtree, str(self.tmp), True)
        self.env = mock.patch.dict(os.environ, {"CHANGE_REVIEW_HOME": str(self.tmp / "home")})
        self.env.start()
        self.addCleanup(self.env.stop)
        for k in ("CHANGE_REVIEW_MIN_LINES", "CHANGE_REVIEW_DISABLE"):
            os.environ.pop(k, None)
        os.environ["CHANGE_REVIEW_NO_OPEN"] = "1"   # tests must never launch a real browser
        self.cr = load_module()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.email", "t@example.com")
        git(self.repo, "config", "user.name", "t")
        (self.repo / "app.py").write_text("a = 1\n")
        git(self.repo, "add", ".")
        git(self.repo, "commit", "-qm", "init")
        self.top = os.path.realpath(str(self.repo))

    # helpers
    def config(self, **cfg):
        home = self.tmp / "home"
        home.mkdir(parents=True, exist_ok=True)
        (home / "config.json").write_text(json.dumps(cfg))

    def edit(self, n, name="app.py"):
        with open(str(self.repo / name), "a") as fh:
            fh.write("".join("line %d\n" % i for i in range(n)))

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                rc = self.cr.main(list(argv))
            except SystemExit as e:
                rc = e.code
        return rc, out.getvalue()

    def fill(self, d, risk="low", independent_text="ok"):
        """Write a complete review.json for review dir d."""
        meta = json.loads((Path(d) / "meta.json").read_text())
        ans = {q: independent_text for q in self.cr.QUESTIONS}
        review = {"lang": "pt-BR", "title": "T", "summary": dict(ans),
                  "files": {f["path"]: dict(ans, risk=risk, comments=[]) for f in meta["files"]}}
        (Path(d) / "review.json").write_text(json.dumps(review))

    def prepared(self, risk="low"):
        self.edit(8)
        rc, _ = self.run_cli("prepare", "--repo", self.top, "--base", "HEAD")
        self.assertEqual(rc, 0)
        d = self.cr.repo_dir(self.top) / (self.cr.repo_dir(self.top) / ".latest").read_text().strip()
        self.fill(d, risk)
        return d

    def page_data(self, d):
        html = (Path(d) / "index.html").read_text()
        m = re.search(r'<script id="review-data" type="application/json">(.*?)</script>', html, re.S)
        return json.loads(m.group(1).replace("\\u003c", "<"))

    def popen_calls(self):
        """Mock only the browser launcher (Popen) the script sees; git (subprocess.run) keeps working."""
        popen = mock.Mock()
        fake = types.SimpleNamespace(**dict(vars(subprocess), Popen=popen))
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(self.cr, "subprocess", fake))

        @contextlib.contextmanager
        def ctx():
            with stack:
                yield popen
        return ctx()


class OpenModes(Base):
    def setUp(self):
        super().setUp()
        os.environ.pop("CHANGE_REVIEW_NO_OPEN", None)   # these tests mock the launcher

    def test_default_is_risk_medium(self):
        cfg = self.cr.load_config()
        self.assertEqual((cfg["open"], cfg["open_min_risk"]), ("risk", "medium"))

    def test_parse_open_backward_compatible(self):
        p = self.cr.parse_open_mode
        self.assertEqual([p(False), p("never"), p(True), p("always"), p("risk"), p("RISK"), p("???")],
                         ["never", "never", "always", "always", "risk", "risk", "risk"])

    def test_config_values(self):
        self.config(open=False)
        self.assertEqual(self.cr.load_config()["open"], "never")
        self.config(open=True)
        self.assertEqual(self.cr.load_config()["open"], "always")
        self.config(open="risk", open_min_risk="high")
        c = self.cr.load_config()
        self.assertEqual((c["open"], c["open_min_risk"]), ("risk", "high"))
        self.config(open_min_risk="bogus")
        self.assertEqual(self.cr.load_config()["open_min_risk"], "medium")

    def test_risk_mode_matrix(self):
        so = self.cr.should_open
        self.assertFalse(so("low"))
        self.assertTrue(so("medium"))
        self.assertTrue(so("high"))
        self.assertTrue(so("low", explicit=True))      # `reviewer open` always opens
        self.config(open_min_risk="high")
        self.assertFalse(so("medium"))
        self.assertTrue(so("high"))

    def test_never_and_always_and_env(self):
        self.config(open="never")
        self.assertFalse(self.cr.should_open("high"))
        self.assertFalse(self.cr.should_open("high", explicit=True))
        self.config(open="always")
        self.assertTrue(self.cr.should_open("low"))
        with mock.patch.dict(os.environ, {"CHANGE_REVIEW_NO_OPEN": "1"}):
            self.assertFalse(self.cr.should_open("high"))

    def test_render_opens_only_when_risky(self):
        low = self.prepared("low")
        with self.popen_calls() as popen:
            _, out = self.run_cli("render", "--dir", str(low))
            popen.assert_not_called()
        self.assertIn("navegador não aberto", out)
        self.fill(low, "high")
        with self.popen_calls() as popen:
            self.run_cli("render", "--dir", str(low))
            popen.assert_called_once()

    def test_render_no_open_flag_and_open_false(self):
        d = self.prepared("high")
        with self.popen_calls() as popen:
            self.run_cli("render", "--dir", str(d), "--no-open")
            popen.assert_not_called()
        self.config(open=False)
        with self.popen_calls() as popen:
            self.run_cli("render", "--dir", str(d))
            popen.assert_not_called()

    def test_open_command_is_explicit(self):
        d = self.prepared("low")
        self.run_cli("render", "--dir", str(d), "--no-open")
        with self.popen_calls() as popen:
            self.run_cli("open", "--repo", self.top)
            popen.assert_called_once()


class SmallTurns(Base):
    def files(self, *rows):
        return [{"path": p, "additions": a, "deletions": d, "binary": b} for p, a, d, b in rows]

    def test_threshold(self):
        t = self.cr.trivial_reason
        self.assertIn("abaixo do mínimo", t(self.files(("a.py", 2, 1, False))))
        self.assertIsNone(t(self.files(("a.py", 3, 2, False))))

    def test_generated_only_is_trivial_and_not_counted(self):
        t = self.cr.trivial_reason
        self.assertIn("gerados", t(self.files(("package-lock.json", 900, 3, False), ("mix.lock", 50, 0, False))))
        self.assertIn("abaixo", t(self.files(("a.py", 1, 0, False), ("sub/yarn.lock", 500, 0, False))))
        self.assertIsNone(t(self.files(("a.py", 9, 0, False), ("yarn.lock", 1, 0, False))))

    def test_binary_is_never_trivial(self):
        self.assertIsNone(self.cr.trivial_reason(self.files(("logo.png", 0, 0, True))))

    def test_config_and_env_overrides(self):
        small = self.files(("a.py", 1, 0, False))
        self.config(min_changed_lines=0)
        self.assertIsNone(self.cr.trivial_reason(small))
        self.assertIsNone(self.cr.trivial_reason(self.files(("yarn.lock", 4, 0, False))))
        self.config(min_changed_lines=2)
        self.assertIsNotNone(self.cr.trivial_reason(small))
        self.assertIsNone(self.cr.trivial_reason(self.files(("a.py", 2, 0, False))))
        self.config(skip_generated=False, min_changed_lines=1)
        self.assertIsNone(self.cr.trivial_reason(self.files(("yarn.lock", 4, 0, False))))
        self.config()
        with mock.patch.dict(os.environ, {"CHANGE_REVIEW_MIN_LINES": "0"}):
            self.assertIsNone(self.cr.trivial_reason(small))

    def test_extra_generated_globs(self):
        self.config(generated=["gen/*"])
        self.assertIn("gerados", self.cr.trivial_reason(self.files(("gen/schema.rb", 80, 0, False))))

    def stop(self, edit):
        sid = "s1"
        self.cr.hook_user_prompt({"session_id": sid, "cwd": self.top})
        edit()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.cr.hook_stop({"session_id": sid})
        return out.getvalue()

    def test_stop_hook_skips_small_turn(self):
        out = self.stop(lambda: self.edit(2))
        self.assertNotIn('"decision"', out)
        self.assertIn("dispensada", out)

    def test_stop_hook_skips_lockfile_only_turn(self):
        out = self.stop(lambda: self.edit(300, "package-lock.json"))
        self.assertNotIn('"decision"', out)

    def test_stop_hook_blocks_real_turn(self):
        out = self.stop(lambda: self.edit(12))
        self.assertEqual(json.loads(out)["decision"], "block")

    def test_stop_hook_min_lines_env_override(self):
        with mock.patch.dict(os.environ, {"CHANGE_REVIEW_MIN_LINES": "0"}):
            self.assertEqual(json.loads(self.stop(lambda: self.edit(1)))["decision"], "block")

    def test_manual_prepare_and_render_ignore_threshold(self):
        self.edit(1)
        rc, out = self.run_cli("prepare", "--repo", self.top, "--base", "HEAD")
        self.assertEqual(rc, 0)
        self.assertIn("Revisão preparada", out)


class AuthorMode(Base):
    def test_prepare_marks_self(self):
        d = self.prepared()
        self.assertEqual(json.loads((d / "meta.json").read_text())["author_mode"], "self")

    def test_self_review_high_risk_shows_second_opinion(self):
        d = self.prepared("high")
        rc, out = self.run_cli("render", "--dir", str(d), "--no-open")
        self.assertIn("segunda opinião independente", out)
        self.assertIn("second-opinion --repo", out)
        self.assertIn("--review %s" % d.name, out)
        data = self.page_data(d)
        self.assertEqual(data["author_mode"], "self")
        self.assertEqual(data["max_risk"], "high")
        self.assertIn("second-opinion", data["second_opinion_cmd"])

    def test_self_review_low_risk_has_no_notice(self):
        d = self.prepared("low")
        _, out = self.run_cli("render", "--dir", str(d), "--no-open")
        self.assertNotIn("segunda opinião", out)
        self.assertIsNone(self.page_data(d)["second_opinion_cmd"])

    def test_second_opinion_threshold_is_configurable(self):
        self.config(second_opinion_min_risk="high")
        d = self.prepared("medium")
        self.run_cli("render", "--dir", str(d), "--no-open")
        self.assertIsNone(self.page_data(d)["second_opinion_cmd"])

    def test_template_has_badge_and_notice(self):
        html = TEMPLATE.read_text()
        for needle in ("author_independent", "author_self", "second_opinion_cmd", "so-notice", "data-copy"):
            self.assertIn(needle, html)


class IndependentReview(Base):
    def fake_claude(self, risk="medium"):
        """Replace the `claude -p` runner: writes a valid review.json into the temp work folder."""
        calls = []

        def run(claude, prompt, top, extra_dirs, allowed, model=None):
            work = Path(extra_dirs[0])
            calls.append({"prompt": prompt, "allowed": allowed, "work": work, "model": model})
            meta = json.loads((work / "meta.json").read_text())
            ans = {q: "independente" for q in self.cr.QUESTIONS}
            (work / "review.json").write_text(json.dumps({
                "lang": "pt-BR", "title": "Independente", "summary": ans,
                "files": {f["path"]: dict(ans, risk=risk, comments=[]) for f in meta["files"]}}))
            return {"result": "ok", "returncode": 0}

        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(self.cr, "run_claude_headless", run))
        stack.enter_context(mock.patch.object(self.cr.shutil, "which", lambda n: __file__))
        self.addCleanup(stack.close)
        return calls

    def test_write_uncommitted(self):
        calls = self.fake_claude("high")
        self.edit(8)
        (self.repo / "new.txt").write_text("novo\n")
        rc, out = self.run_cli("write", "--uncommitted", "--repo", self.top)
        self.assertEqual(rc, 0, out)
        d = [p for p in self.cr.all_review_dirs(self.top)][0]
        meta = json.loads((d / "meta.json").read_text())
        self.assertEqual((meta["mode"], meta["author_mode"]), ("uncommitted", "independent"))
        self.assertEqual({f["path"] for f in meta["files"]}, {"app.py", "new.txt"})
        data = self.page_data(d)
        self.assertEqual(data["author_mode"], "independent")
        self.assertIsNone(data["second_opinion_cmd"])
        self.assertIn("não commitadas", calls[0]["prompt"])
        self.assertIn("INDEPENDENTE", calls[0]["prompt"])
        self.assertIn("Revisão independente", out)

    def test_runner_is_read_only(self):
        calls = self.fake_claude()
        self.edit(8)
        self.run_cli("write", "--uncommitted", "--repo", self.top)
        allowed = calls[0]["allowed"]
        self.assertNotIn("Edit", allowed)
        self.assertNotIn("Write", allowed)
        self.assertTrue(all(a.startswith(("Bash(git ", "Edit(/", "Write(/")) or a in ("Read", "Grep", "Glob")
                            for a in allowed), allowed)
        self.assertTrue(any(a.startswith("Write(%s" % calls[0]["work"].parent) or a.startswith("Write(/") for a in allowed))

    def test_second_opinion_of_self_review(self):
        calls = self.fake_claude("medium")
        src = self.prepared("high")
        self.fill(src, "high", independent_text="RESPOSTA-DO-AUTOR")
        self.run_cli("render", "--dir", str(src), "--no-open")
        rc, out = self.run_cli("second-opinion", "--repo", self.top, "--review", src.name)
        self.assertEqual(rc, 0, out)
        d = src.parent / (src.name + "-2nd")
        meta = json.loads((d / "meta.json").read_text())
        self.assertEqual((meta["author_mode"], meta["second_opinion_of"], meta["mode"]),
                         ("independent", src.name, "second-opinion"))
        self.assertEqual(meta["tree"], json.loads((src / "meta.json").read_text())["tree"])
        # the independent reviewer never sees the author's answers
        self.assertNotIn("RESPOSTA-DO-AUTOR", calls[0]["prompt"])
        data = self.page_data(d)
        self.assertEqual((data["author_mode"], data["second_opinion_of"]), ("independent", src.name))
        # the author's review is untouched
        self.assertIn("RESPOSTA-DO-AUTOR", (src / "review.json").read_text())
        self.assertEqual(self.page_data(src)["author_mode"], "self")

    def test_second_opinion_skeleton_is_empty(self):
        src = self.prepared("high")
        self.fill(src, "high", independent_text="RESPOSTA-DO-AUTOR")
        rc, _ = self.run_cli("second-opinion", "--repo", self.top, "--review", src.name, "--prepare-only")
        self.assertEqual(rc, 0)
        text = (src.parent / (src.name + "-2nd") / "review.json").read_text()
        self.assertNotIn("RESPOSTA-DO-AUTOR", text)
        self.assertEqual(json.loads(text)["title"], "")

    def test_second_opinion_defaults_to_latest_and_replaces_older(self):
        self.fake_claude()
        src = self.prepared("high")
        self.run_cli("render", "--dir", str(src), "--no-open")
        self.assertEqual(self.run_cli("second-opinion", "--repo", self.top)[0], 0)
        self.assertEqual(self.run_cli("write", "--review", src.name, "--repo", self.top)[0], 0)
        seconds = [d for d in self.cr.all_review_dirs(self.top) if d.name.endswith("-2nd")]
        self.assertEqual(len(seconds), 1)

    def test_second_opinion_does_not_mark_turn_reviewed(self):
        self.fake_claude()
        src = self.prepared("high")
        with mock.patch.object(self.cr, "mark_reviewed") as marked:
            self.run_cli("second-opinion", "--repo", self.top, "--review", str(src))
            marked.assert_not_called()

    def test_second_opinion_of_independent_is_refused(self):
        self.fake_claude()
        self.edit(8)
        self.run_cli("write", "--uncommitted", "--repo", self.top)
        d = self.cr.all_review_dirs(self.top)[0]
        rc, _ = self.run_cli("second-opinion", "--repo", self.top, "--review", d.name)
        self.assertNotEqual(rc, 0)

    def test_prepare_only_does_not_call_claude(self):
        calls = self.fake_claude()
        self.edit(8)
        rc, out = self.run_cli("write", "--uncommitted", "--repo", self.top, "--prepare-only")
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [])
        self.assertIn("Preparado", out)

    def test_write_needs_exactly_one_target(self):
        self.assertNotEqual(self.run_cli("write", "--repo", self.top)[0], 0)
        self.assertNotEqual(self.run_cli("write", "--uncommitted", "--branch", "x")[0], 0)

    def test_write_branch_still_works(self):
        calls = self.fake_claude()
        git(self.repo, "branch", "-M", "main")
        git(self.repo, "checkout", "-qb", "feat")
        self.edit(8)
        git(self.repo, "commit", "-qam", "feat")
        rc, out = self.run_cli("write", "--branch", "main", "--repo", self.top)
        self.assertEqual(rc, 0, out)
        d = self.cr.all_review_dirs(self.top)[0]
        meta = json.loads((d / "meta.json").read_text())
        self.assertEqual((meta["mode"], meta["author_mode"]), ("branch", "independent"))
        self.assertIn("em relação a `main`", calls[0]["prompt"])

    def test_list_marks_independent(self):
        self.fake_claude()
        self.edit(8)
        self.run_cli("write", "--uncommitted", "--repo", self.top)
        self.assertIn("[independente]", self.run_cli("list", "--repo", self.top)[1])


class ExistingFlows(Base):
    def test_validate_catches_missing_fields(self):
        self.edit(8)
        self.run_cli("prepare", "--repo", self.top, "--base", "HEAD")
        rc, out = self.run_cli("render", "--repo", self.top, "--no-open")
        self.assertEqual(rc, 1)
        self.assertIn("incompleto", out)

    def test_render_and_clean_roundtrip(self):
        d = self.prepared("low")
        rc, out = self.run_cli("render", "--dir", str(d), "--no-open")
        self.assertEqual(rc, 0)
        self.assertTrue((d / "index.html").exists())
        self.assertIn("Página de revisão", out)
        self.assertEqual(self.run_cli("prune", "--repo", self.top, "--yes")[0], 0)
        self.assertFalse(d.exists())

    def test_ignored_paths_still_ignored(self):
        self.edit(20, "debug.log")
        self.assertEqual(self.cr.changed_paths(self.top, "HEAD", self.cr.snapshot(self.top)), [])

    def test_html_script_parses(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        html = TEMPLATE.read_text()
        js = re.findall(r"<script>\n(.*?)</script>", html, re.S)[-1]
        f = self.tmp / "page.js"
        f.write_text(js)
        r = subprocess.run([node, "--check", str(f)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, 0, r.stderr.decode())


if __name__ == "__main__":
    unittest.main()
