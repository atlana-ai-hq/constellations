#!/usr/bin/env python3
"""Checks the catalogue's own rules (CONTRIBUTING.md). It reads files and never runs an entry's code.

Usage: python3 scripts/check_entries.py [catalogue folder]
"""
import json
import re
import sys
from pathlib import Path

FIELDS = ("license", "owner", "origin", "tried", "example")
LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "CC0-1.0", "CC-BY-4.0"}
PINNED = re.compile(r"^github:[\w.-]+/[\w.-]+(//[^@]+)?@[0-9a-f]{40}$")
CODE = {".py", ".sh", ".js", ".cjs", ".mjs", ".ts", ".rb"}
PRIVATE = {
    "an email address": re.compile(r"\b[\w.+-]+@(?!example\.|users\.noreply\.)[\w-]+\.(?:com|net|org|io|dev|br|co|me)\b", re.I),
    "a path from someone's computer": re.compile(r"(?:/Users/|/home/|[A-Z]:\\Users\\)(?!you\b|user\b|name\b|<)[A-Za-z][\w.-]*"),
    "a private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "a key or token": re.compile(
        r"\b(?:sk-[\w-]{20,}|gh[pousr]_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abprs]-[\w-]{10,}|npm_\w{36})"),
}


def field(text, name):
    m = re.search(r"^%s:\s*[\"']?([^\"'\n#]+)" % name, text, re.M)
    return m.group(1).strip() if m else ""


def check_files(name, folder):
    """An entry kept in this repo: no private content, no links out of it, tests for its code."""
    out, code = [], False
    for f in sorted(folder.rglob("*")):
        rel = f.relative_to(folder)
        if "__pycache__" in rel.parts:
            continue
        if f.is_symlink():
            out.append("%s: %s is a link; copy the file instead" % (name, rel))
            continue
        if not f.is_file():
            continue
        if f.name == ".env" or (f.name.startswith(".env.") and f.name != ".env.example"):
            out.append("%s: %s is an environment file" % (name, rel))
        code = code or (f.suffix in CODE and rel.parts[0] != "tests")
        text = f.read_bytes().decode("utf-8", "replace")
        for what, rx in PRIVATE.items():
            m = rx.search(text)
            if m:  # never print the match: this output is public
                out.append("%s: %s:%d has %s" % (name, rel, text.count("\n", 0, m.start()) + 1, what))
    if code and not list(folder.glob("tests/test_*.py")):
        out.append("%s: it has code, so it needs tests in tests/test_*.py" % name)
    return out


def check(root):
    root = Path(root)
    entries = json.loads((root / "constellations.json").read_text())["entries"]
    records = json.loads((root / "provenance.json").read_text())
    out, folders = [], set()
    for e in entries:
        name, source = e["name"], e["source"]
        rec = records.get(name)
        if rec is None:
            out.append("%s: no record in provenance.json" % name)
            rec = {}
        else:
            out += ["%s: provenance.json has no %s" % (name, k) for k in FIELDS if not rec.get(k)]
            if rec.get("license") and rec["license"] not in LICENSES:
                out.append("%s: licence %s isn't on the accepted list" % (name, rec["license"]))
        if not source.startswith("./"):
            if not PINNED.match(source):
                out.append("%s: pin the source to a full commit (@ and 40 characters)" % name)
            continue
        folder = root / source
        if source != "./%ss/%s" % (e["kind"], name):
            out.append("%s: keep it in ./%ss/%s" % (name, e["kind"], name))
            continue
        folders.add(folder.resolve())
        if not folder.is_dir():
            out.append("%s: no folder %s" % (name, source))
            continue
        out += check_files(name, folder)
        manifest = folder / "atlana.yaml"
        if e["kind"] == "pack" and manifest.is_file():
            text = manifest.read_text()
            if field(text, "visibility") != "public":
                out.append("%s: atlana.yaml must say visibility: public" % name)
            if field(text, "license") != rec.get("license"):
                out.append("%s: atlana.yaml and provenance.json name different licences" % name)
    out += ["%s: in provenance.json, but not in the catalogue" % n for n in records if n not in {e["name"] for e in entries}]
    for kind in ("moons", "packs"):
        for d in sorted((root / kind).glob("*/")):
            if d.is_dir() and d.resolve() not in folders:
                out.append("%s/%s: this folder isn't in the catalogue" % (kind, d.name))
    return out


def main():
    problems = check(sys.argv[1] if len(sys.argv) > 1 else ".")
    for p in problems:
        print("error: " + p)
    if problems:
        sys.exit(1)
    print("ok: every entry follows the catalogue's rules")


if __name__ == "__main__":
    main()
