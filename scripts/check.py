#!/usr/bin/env python3
"""Check constellations.json: the format, then every entry's source.

Packs must pass `atlana validate`. Moons must have a moon.yaml with
apiVersion moons/v1 and the entry's name (full moon validation arrives when
atlana learns the moon format). Standard library only.

    python3 scripts/check.py [constellations.json] [--offline]
"""
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
TAG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PART = re.compile(r"^[A-Za-z0-9_.-]+$")
REF = re.compile(r"^[A-Za-z0-9_./-]+$")
FIELDS = {"name", "kind", "source", "description", "tags", "author"}
MAX_BYTES = 50 << 20


def parse_source(s):
    """github:owner/repo[//path][@ref] -> (owner, repo, path, ref)."""
    if not s.startswith("github:"):
        raise ValueError("source must start with github:")
    rest, ref = s[len("github:"):], ""
    if "@" in rest:
        rest, ref = rest.rsplit("@", 1)
        if not ref or not REF.match(ref) or ".." in ref:
            raise ValueError("bad ref")
    repo, _, path = rest.partition("//")
    parts = repo.split("/", 2)
    if len(parts) < 2 or not PART.match(parts[0]) or not PART.match(parts[1]):
        raise ValueError("source looks like github:owner/repo//path@ref")
    if len(parts) == 3:
        if path:
            raise ValueError("bad path")
        path = parts[2]
    path = path.strip("/")
    if path and (".." in path.split("/") or path.startswith("/")):
        raise ValueError("bad path")
    return parts[0], parts[1], path, ref


def check_format(doc):
    problems = []
    if not isinstance(doc, dict) or set(doc) != {"v", "entries"} or doc.get("v") != 1 or not isinstance(doc.get("entries"), list):
        return ['the file must be {"v": 1, "entries": [...]}']
    seen = set()
    for i, e in enumerate(doc["entries"]):
        where = f"entries[{i}]"
        if not isinstance(e, dict):
            problems.append(f"{where}: not an object")
            continue
        extra = set(e) - FIELDS
        if extra:
            problems.append(f"{where}: unknown fields {sorted(extra)}")
        for f in ("name", "kind", "source", "description"):
            if not isinstance(e.get(f), str) or not e.get(f):
                problems.append(f"{where}: {f} is required")
        name = e.get("name", "")
        if isinstance(name, str) and name and not NAME.match(name):
            problems.append(f"{where}: bad name {name!r}")
        if name in seen:
            problems.append(f"{name} is listed twice")
        seen.add(name)
        if e.get("kind") not in ("moon", "pack"):
            problems.append(f"{where}: kind must be moon or pack")
        if isinstance(e.get("description"), str) and len(e["description"]) > 300:
            problems.append(f"{where}: description over 300 characters")
        tags = e.get("tags", [])
        if not isinstance(tags, list) or len(tags) > 10 or not all(isinstance(t, str) and TAG.match(t) for t in tags):
            problems.append(f"{where}: tags must be up to 10 lowercase words")
        if isinstance(e.get("author"), str) and len(e["author"]) > 80:
            problems.append(f"{where}: author over 80 characters")
        try:
            parse_source(e.get("source", ""))
        except ValueError as err:
            problems.append(f"{where}: {err}")
    return problems


def fetch(owner, repo, ref, dest):
    url = f"https://codeload.github.com/{owner}/{repo}/tar.gz/{ref or 'HEAD'}"
    req = urllib.request.Request(url, headers={"User-Agent": "constellations-check"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("the download is over 50 MiB")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        tf.extractall(dest, filter="data")  # refuses links out, absolute paths, devices
    tops = os.listdir(dest)
    if len(tops) != 1:
        raise ValueError("unexpected tarball layout")
    return os.path.join(dest, tops[0])


def check_entry(e, atlana):
    owner, repo, path, ref = parse_source(e["source"])
    with tempfile.TemporaryDirectory() as tmp:
        root = fetch(owner, repo, ref, tmp)
        d = os.path.join(root, path) if path else root
        if not os.path.isdir(d):
            return [f"{e['name']}: {owner}/{repo} has no folder {path}"]
        if e["kind"] == "pack":
            if not os.path.isfile(os.path.join(d, "atlana.yaml")):
                return [f"{e['name']}: no atlana.yaml in {path or 'the repo root'}"]
            r = subprocess.run([atlana, "validate", d], capture_output=True, text=True)
            if r.returncode != 0:
                return [f"{e['name']}: atlana validate failed:\n{(r.stdout + r.stderr).strip()}"]
            return []
        y = os.path.join(d, "moon.yaml")
        if not os.path.isfile(y):
            return [f"{e['name']}: no moon.yaml in {path or 'the repo root'}"]
        text = open(y, encoding="utf-8").read()
        problems = []
        if not re.search(r"(?m)^apiVersion:\s*moons/v1\s*$", text):
            problems.append(f"{e['name']}: moon.yaml must say apiVersion: moons/v1")
        m = re.search(r"(?m)^name:\s*['\"]?([^'\"\s#]+)", text)
        if not m or m.group(1) != e["name"]:
            problems.append(f"{e['name']}: moon.yaml's name must be {e['name']}")
        return problems


def main(argv):
    offline = "--offline" in argv
    files = [a for a in argv if not a.startswith("--")]
    path = files[0] if files else "constellations.json"
    try:
        doc = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError) as err:
        print(f"{path}: {err}")
        return 1
    problems = check_format(doc)
    if not problems and not offline:
        atlana = os.environ.get("ATLANA", "atlana")
        for e in doc["entries"]:
            try:
                problems += check_entry(e, atlana)
            except Exception as err:  # network, tarball, missing atlana
                problems.append(f"{e['name']}: {err}")
    for p in problems:
        print(p)
    if problems:
        return 1
    print(f"{path} is valid: {len(doc['entries'])} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
