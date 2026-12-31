"""Tests for the catalogue's rules. Run: python3 -m unittest discover -s scripts"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_entries import check  # noqa: E402

SHA = "0123456789abcdef0123456789abcdef01234567"


class Rules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pack = self.root / "packs" / "demo"
        self.pack.mkdir(parents=True)
        (self.root / "moons").mkdir()
        self.manifest = "name: demo\nlicense: MIT\nvisibility: public\n"
        self.entries = [{"name": "demo", "kind": "pack", "source": "./packs/demo"},
                        {"name": "far", "kind": "pack", "source": "github:o/r//p@" + SHA}]
        rec = dict(license="MIT", owner="o", origin="written here", tried="Claude Code", example="ask it")
        self.records = {"demo": dict(rec), "far": dict(rec)}

    def problems(self):
        (self.pack / "atlana.yaml").write_text(self.manifest)
        (self.root / "constellations.json").write_text(json.dumps({"v": 1, "entries": self.entries}))
        (self.root / "provenance.json").write_text(json.dumps(self.records))
        return check(self.root)

    def refused(self, words):
        found = self.problems()
        self.assertEqual(len(found), 1, found)
        self.assertIn(words, found[0])

    def test_good(self):
        self.assertEqual(self.problems(), [])

    def test_missing_record(self):
        del self.records["far"]
        self.refused("no record")

    def test_missing_field(self):
        self.records["demo"]["origin"] = ""
        self.refused("no origin")

    def test_record_without_entry(self):
        self.records["old"] = self.records["far"]
        self.refused("not in the catalogue")

    def test_unknown_license(self):
        self.records["far"]["license"] = "Proprietary"
        self.refused("accepted list")

    def test_different_license(self):
        self.manifest = self.manifest.replace("MIT", "ISC")
        self.refused("different licences")

    def test_private_pack(self):
        self.manifest = self.manifest.replace("public", "private")
        self.refused("visibility")

    def test_unpinned_sources(self):
        for ref in ("", "@main", "@v1.0.0", "@" + SHA[:7]):
            with self.subTest(ref):
                self.entries[1]["source"] = "github:o/r//p" + ref
                self.refused("full commit")

    def test_unlisted_folder(self):
        (self.root / "moons" / "stray").mkdir()
        self.refused("isn't in the catalogue")

    def test_wrong_folder(self):
        self.entries.append(dict(self.entries[0], name="other"))
        self.records["other"] = self.records["demo"]
        self.refused("keep it in ./packs/other")

    def test_code_needs_tests(self):
        (self.pack / "run.sh").write_text("true\n")
        self.refused("needs tests")
        (self.pack / "tests").mkdir()
        (self.pack / "tests" / "test_run.py").write_text("")
        self.assertEqual(self.problems(), [])

    def test_private_content(self):
        # Built from parts, so this file holds nothing that looks real.
        for text in ("mail someone" + "@gmail.com", "/Use" + "rs/jane/code", "gh" + "p_" + "a" * 36,
                     "sk" + "-ant-" + "a" * 30, "-----BEGIN " + "PRIVATE KEY-----"):
            with self.subTest(text[:8]):
                (self.pack / "notes.md").write_text("one\n" + text + "\n")
                self.refused("notes.md:2 has a")
                self.assertNotIn(text, self.problems()[0])

    def test_environment_file(self):
        (self.pack / ".env").write_text("A=b\n")
        self.refused("environment file")

    def test_link(self):
        (self.pack / "link").symlink_to("/etc/hosts")
        self.refused("is a link")


if __name__ == "__main__":
    unittest.main()
