#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""change-review: uma página HTML de revisão (por quê / o quê / onde) para cada turno de mudanças.

Comandos (uso pelo Claude ou manual):
  prepare [--repo P] [--session S] [--base REF]   snapshot + diff + esqueleto review.json
  render  [--repo P] [--session S] [--dir D] [--no-open] [--force]
  list    [--repo P | --all]
  open    [--repo P | --index]
  clean   [--repo P | --all] [--force] [--dry-run]
  skip    [--repo P] [--session S]                marca o estado atual como revisado (sem página)
  write   --branch B | --uncommitted | --review R   revisão independente (claude -p em sessão limpa)
  second-opinion [--review R]                     segunda opinião independente de uma revisão da própria sessão
  hook    user-prompt | pre-edit | post-bash | stop   (hooks do Claude Code; JSON via stdin)

Como funciona:
  * Um "snapshot" é um tree do git com TODO o working tree (inclusive arquivos não rastreados,
    respeitando .gitignore), criado com um índice temporário — o índice real e o working tree
    nunca são tocados.
  * hook user-prompt  -> snapshot T0 do repo do cwd no início do turno (+ limpeza pós-push).
  * hook pre-edit     -> snapshot T0 de outros repos antes do primeiro Edit/Write neles.
  * hook stop         -> se T0 != agora e ainda não há revisão para o estado atual, bloqueia o
                         fim do turno pedindo ao Claude que gere a revisão (só uma vez por turno).
  * hook post-bash    -> após `git push`, apaga revisões cujo conteúdo já está no upstream.
  * As revisões ficam fora dos repositórios: ~/.claude/change-reviews/repos/<repo>/<id>/.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import uuid
from pathlib import Path
from typing import Dict, List, Optional

HOME = Path(os.environ.get("CHANGE_REVIEW_HOME") or (Path.home() / ".claude" / "change-reviews"))
STATE_DIR = HOME / "state"
REPOS_DIR = HOME / "repos"
SCRIPT = Path(__file__).resolve()
SKILL_DIR = SCRIPT.parent.parent
TEMPLATE = SKILL_DIR / "assets" / "review.html"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
DEFAULT_IGNORE = ["erl_crash.dump", "*.log", ".DS_Store", "*.swp", "*~", "*.orig", "*.rej"]
# Lockfiles and machine-generated files: never worth a full review on their own.
DEFAULT_GENERATED = ["package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock",
                     "bun.lockb", "mix.lock", "Gemfile.lock", "Pipfile.lock", "poetry.lock", "uv.lock",
                     "Cargo.lock", "go.sum", "composer.lock", "*.min.js", "*.min.css", "*.map", "*.pb.go",
                     "*_pb2.py", "*.generated.*"]
DEFAULT_MIN_CHANGED_LINES = 5   # a turn with fewer changed lines (generated files excluded) gets no automatic review
DEFAULT_OPEN = "risk"           # never | always | risk (open the page only when the risk is >= open_min_risk)
STATE_TTL_DAYS = 14
MAX_PATCH_BYTES = 400_000
INLINE_DIFF_LINES = 250

QUESTIONS = ["why", "importance", "what", "impacts", "where_touches", "where_breaks", "where_look"]
FILE_REQUIRED = ["why", "what", "impacts", "where_breaks", "where_look"]
RISKS = ("low", "medium", "high")
OPEN_MODES = ("never", "always", "risk")
AUTHOR_MODES = ("self", "independent")
LANGS = ("pt-BR", "en")
IN_PROGRESS = ".in-progress"   # marker: `reviewer write` is filling this review; cleanup skips it


class GitError(Exception):
    pass


# --------------------------------------------------------------------------- git helpers

def _git(top, args, env=None, check=True):
    cmd = ["git", "-c", "core.quotePath=false", "-C", str(top)] + [str(a) for a in args]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    out = r.stdout.decode("utf-8", "replace")
    if check and r.returncode != 0:
        raise GitError("git %s: %s" % (" ".join(map(str, args)), r.stderr.decode("utf-8", "replace").strip()))
    return r.returncode, out


def git(top, *args, env=None) -> str:
    return _git(top, args, env=env)[1]


def git_ok(top, *args) -> Optional[str]:
    rc, out = _git(top, args, check=False)
    return out.strip() if rc == 0 else None


def repo_root(path) -> Optional[str]:
    if not path:
        return None
    p = Path(os.path.expanduser(str(path)))
    if not p.is_absolute():
        p = Path.cwd() / p
    while not p.exists() and p != p.parent:
        p = p.parent
    d = p if p.is_dir() else p.parent
    top = git_ok(d, "rev-parse", "--show-toplevel")
    return os.path.realpath(top) if top else None


def snapshot(top) -> str:
    """Tree sha of the whole working tree (tracked + untracked, honouring .gitignore)."""
    idx = git(top, "rev-parse", "--git-path", "index").strip()
    idx_path = Path(idx) if os.path.isabs(idx) else Path(top) / idx
    fd, tmp = tempfile.mkstemp(prefix="change-review-index-")
    os.close(fd)
    try:
        if idx_path.exists():
            shutil.copyfile(str(idx_path), tmp)
        else:
            os.unlink(tmp)
        env = dict(os.environ, GIT_INDEX_FILE=tmp, GIT_OPTIONAL_LOCKS="0")
        git(top, "add", "-A", "--", ".", env=env)
        return git(top, "write-tree", env=env).strip()
    finally:
        for f in (tmp, tmp + ".lock"):
            with contextlib.suppress(OSError):
                os.unlink(f)


def head(top) -> Optional[str]:
    return git_ok(top, "rev-parse", "--verify", "-q", "HEAD")


def branch(top) -> str:
    return git_ok(top, "symbolic-ref", "--short", "-q", "HEAD") or "HEAD"


def resolve_tree(top, ref) -> str:
    t = git_ok(top, "rev-parse", "--verify", "-q", "%s^{tree}" % ref)
    if not t:
        raise GitError("não consegui resolver '%s' para um tree" % ref)
    return t


def upstream(top, br) -> Optional[str]:
    if not br or br == "HEAD":
        return None
    return (git_ok(top, "rev-parse", "--verify", "-q", "%s@{upstream}" % br)
            or git_ok(top, "rev-parse", "--verify", "-q", "refs/remotes/origin/%s" % br))


def object_exists(top, sha) -> bool:
    return bool(sha) and git_ok(top, "cat-file", "-e", sha) is not None


def parse_open_mode(v) -> str:
    """`open` setting -> never | always | risk. Booleans keep their old meaning (false = never, true = always)."""
    if v is True:
        return "always"
    if v is False:
        return "never"
    v = str(v).strip().lower()
    return v if v in OPEN_MODES else DEFAULT_OPEN


def parse_risk(v, default) -> str:
    v = str(v).strip().lower()
    return v if v in RISKS else default


def load_config() -> dict:
    cfg = {"ignore": list(DEFAULT_IGNORE), "open": DEFAULT_OPEN, "open_min_risk": "medium",
           "min_changed_lines": DEFAULT_MIN_CHANGED_LINES, "skip_generated": True,
           "generated": list(DEFAULT_GENERATED), "second_opinion_min_risk": "medium"}
    p = HOME / "config.json"
    if p.exists():
        with contextlib.suppress(Exception):
            user = json.loads(p.read_text("utf-8"))
            cfg["ignore"] += list(user.get("ignore", []))
            cfg["generated"] += list(user.get("generated", []))
            if "open" in user:
                cfg["open"] = parse_open_mode(user["open"])
            if "open_min_risk" in user:
                cfg["open_min_risk"] = parse_risk(user["open_min_risk"], "medium")
            if "second_opinion_min_risk" in user:
                cfg["second_opinion_min_risk"] = parse_risk(user["second_opinion_min_risk"], "medium")
            if "skip_generated" in user:
                cfg["skip_generated"] = bool(user["skip_generated"])
            if isinstance(user.get("min_changed_lines"), int) and not isinstance(user["min_changed_lines"], bool):
                cfg["min_changed_lines"] = max(0, user["min_changed_lines"])
    env = os.environ.get("CHANGE_REVIEW_MIN_LINES", "").strip()
    if env.isdigit():   # one-off override: CHANGE_REVIEW_MIN_LINES=0 reviews every turn
        cfg["min_changed_lines"] = int(env)
    return cfg


def ignored(path, globs) -> bool:
    base = path.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(base, g) for g in globs)


def changed_paths(top, a, b, globs=None) -> List[str]:
    if a == b:
        return []
    globs = load_config()["ignore"] if globs is None else globs
    out = git(top, "diff", "--name-only", "-z", "--no-renames", a, b)
    return [p for p in out.split("\0") if p and not ignored(p, globs)]


def changed_files(top, a, b) -> List[dict]:
    """[{path, old_path, status, additions, deletions, binary}] between two trees."""
    globs = load_config()["ignore"]
    ns = git(top, "diff", "--name-status", "-z", "-M", a, b).split("\0")
    files, i = [], 0
    while i < len(ns) and ns[i]:
        st = ns[i]
        if st[0] in "RC":
            old, new, i = ns[i + 1], ns[i + 2], i + 3
        else:
            old, new, i = None, ns[i + 1], i + 2
        files.append({"path": new, "old_path": old, "status": st[0],
                      "additions": 0, "deletions": 0, "binary": False})
    by_path = {f["path"]: f for f in files}
    tok, i = git(top, "diff", "--numstat", "-z", "-M", a, b).split("\0"), 0
    while i < len(tok) and tok[i]:
        parts = tok[i].split("\t")
        if len(parts) == 3 and parts[2] == "":
            path, i = tok[i + 2], i + 3
        else:
            path, i = parts[2], i + 1
        f = by_path.get(path)
        if f:
            if parts[0] == "-":
                f["binary"] = True
            else:
                f["additions"], f["deletions"] = int(parts[0]), int(parts[1])
    return [f for f in files if not ignored(f["path"], globs)]


def is_generated(path, cfg=None) -> bool:
    return ignored(path, (cfg or load_config())["generated"])


def trivial_reason(files, cfg=None) -> Optional[str]:
    """Why a turn's changes are too small for an automatic review (None = review them).

    Generated files and lockfiles do not count towards the size; binary files always count."""
    cfg = cfg or load_config()
    if cfg["min_changed_lines"] <= 0:   # 0 turns every skip off
        return None
    real = [f for f in files if not (cfg["skip_generated"] and is_generated(f["path"], cfg))]
    if not real:
        return "só arquivos gerados/lockfiles" if files else None
    if any(f["binary"] for f in real):
        return None
    lines = sum(f["additions"] + f["deletions"] for f in real)
    if lines < cfg["min_changed_lines"]:
        return "%d linha(s) alterada(s), abaixo do mínimo de %d" % (lines, cfg["min_changed_lines"])
    return None


def file_patch(top, a, b, f) -> dict:
    paths = [f["old_path"], f["path"]] if f.get("old_path") else [f["path"]]
    patch = git(top, "diff", "--no-color", "--no-ext-diff", "-M", "-U5", a, b, "--", *paths)
    truncated = len(patch.encode("utf-8")) > MAX_PATCH_BYTES
    if truncated:
        patch = patch.encode("utf-8")[:MAX_PATCH_BYTES].decode("utf-8", "ignore").rsplit("\n", 1)[0] + "\n"
    return {"patch": patch, "truncated": truncated}


# --------------------------------------------------------------------------- state

def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def safe(s) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(s))[:120] or "unknown"


def state_path(sid) -> Path:
    return STATE_DIR / ("%s.json" % safe(sid))


@contextlib.contextmanager
def state_lock(sid):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    lock = STATE_DIR / (".%s.lock" % safe(sid))
    with open(str(lock), "w") as fh:
        try:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX)
        except Exception:
            pass
        yield


def load_state(sid) -> Optional[dict]:
    if not sid:
        return None
    p = state_path(sid)
    if not p.exists():
        return None
    with contextlib.suppress(Exception):
        return json.loads(p.read_text("utf-8"))
    return None


def save_state(sid, st):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    st["updated"] = now_iso()
    write_json(state_path(sid), st)


def new_turn(sid, prev=None) -> dict:
    return {"session": sid, "turn": uuid.uuid4().hex[:12], "turn_started": now_iso(),
            "repos": {}, "reviewed": (prev or {}).get("reviewed", {})}


def find_session_for_repo(top) -> Optional[str]:
    if not STATE_DIR.exists():
        return None
    for p in sorted(STATE_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        with contextlib.suppress(Exception):
            st = json.loads(p.read_text("utf-8"))
            if top in st.get("repos", {}):
                return st.get("session") or p.stem
    return None


def mark_reviewed(sid, top, tree):
    if not sid:
        return
    with state_lock(sid):
        st = load_state(sid)
        if st is None:
            return
        st.setdefault("reviewed", {})[top] = tree
        save_state(sid, st)


def prune_states():
    if not STATE_DIR.exists():
        return
    limit = time.time() - STATE_TTL_DAYS * 86400
    for p in STATE_DIR.glob("*"):
        with contextlib.suppress(OSError):
            if p.stat().st_mtime < limit:
                p.unlink()


# --------------------------------------------------------------------------- files

def write_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    os.replace(str(tmp), str(path))


def read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text("utf-8"))
    except FileNotFoundError:
        return default


def repo_slug(top) -> str:
    return "%s-%s" % (safe(os.path.basename(top)), hashlib.sha1(top.encode()).hexdigest()[:6])


def repo_dir(top) -> Path:
    return REPOS_DIR / repo_slug(top)


def stamp(iso=None) -> str:
    t = dt.datetime.fromisoformat(iso) if iso else dt.datetime.now()
    return t.strftime("%Y%m%d-%H%M%S")


def all_review_dirs(top=None) -> List[Path]:
    roots = [repo_dir(top)] if top else (sorted(REPOS_DIR.glob("*")) if REPOS_DIR.exists() else [])
    out = []
    for r in roots:
        if r.is_dir():
            out += [d for d in r.iterdir() if d.is_dir() and (d / "meta.json").exists()]
    return sorted(out, key=lambda d: d.name, reverse=True)


def max_risk(review) -> str:
    """Highest per-file risk written in a review.json (low when there is none)."""
    found = [e.get("risk") for e in ((review or {}).get("files") or {}).values() if isinstance(e, dict)]
    return max((r for r in found if r in RISKS), key=RISKS.index, default="low")


def risk_at_least(risk, minimum) -> bool:
    return RISKS.index(risk) >= RISKS.index(minimum)


def should_open(risk=None, explicit=False, cfg=None) -> bool:
    """Open the browser? `CHANGE_REVIEW_NO_OPEN` and `open: never` always win; in `risk` mode an
    automatic open (after render) needs the review's highest risk >= open_min_risk. Commands the
    user typed to see a page (`open`, `demo`) pass explicit=True and skip the risk test."""
    cfg = cfg or load_config()
    if os.environ.get("CHANGE_REVIEW_NO_OPEN") or cfg["open"] == "never":
        return False
    if cfg["open"] == "always" or explicit:
        return True
    return risk_at_least(risk or "low", cfg["open_min_risk"])


def open_path(p: Path, risk=None, explicit=False) -> bool:
    if not should_open(risk, explicit):
        return False
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    with contextlib.suppress(Exception):
        subprocess.Popen([opener, str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def need_repo(path) -> str:
    top = repo_root(path or os.getcwd())
    if not top:
        sys.exit("change-review: '%s' não está dentro de um repositório git." % (path or os.getcwd()))
    return top


# --------------------------------------------------------------------------- prepare

def skeleton_file() -> dict:
    d = {q: "" for q in QUESTIONS}
    d.update({"risk": "low", "comments": []})
    return d


def init_review(d: Path, files) -> None:
    """Create (or top up, keeping answers already written) the review.json skeleton of review dir d."""
    review = read_json(d / "review.json", {}) or {}
    review.setdefault("lang", "pt-BR")
    review.setdefault("title", "")
    summary = review.setdefault("summary", {})
    for q in QUESTIONS:
        summary.setdefault(q, "")
    rfiles = review.get("files", {}) if isinstance(review.get("files"), dict) else {}
    merged = {}
    for f in files:
        entry = rfiles.get(f["path"]) or (rfiles.get(f["old_path"]) if f["old_path"] else None) or {}
        sk = skeleton_file()
        sk.update(entry)
        merged[f["path"]] = sk
    review["files"] = merged
    write_json(d / "review.json", review)


def cmd_prepare(a) -> int:
    top = need_repo(a.repo)
    sid = a.session or find_session_for_repo(top)
    st = load_state(sid)
    info = (st or {}).get("repos", {}).get(top)
    committed_only = getattr(a, "committed_only", False)
    tree = resolve_tree(top, "HEAD") if committed_only else snapshot(top)
    a.prepared_dir = None

    if getattr(a, "branch_base", None):
        base, base_label, mode = a.branch_base, a.branch_label, getattr(a, "mode_name", "branch")
    elif a.base:
        base, base_label, mode = resolve_tree(top, a.base), a.base, "manual"
    elif info:
        base, base_label, mode = info["t0"], "turn", "turn"
    else:
        base = resolve_tree(top, "HEAD") if head(top) else EMPTY_TREE
        base_label, mode = "HEAD", "worktree"

    files = changed_files(top, base, tree)
    if not files:
        print("change-review: nenhuma alteração entre a base (%s) e o working tree de %s." % (base_label, top))
        if mode in ("turn", "worktree"):
            mark_reviewed(sid, top, tree)
        return 0

    if mode == "turn":
        with state_lock(sid):
            st = load_state(sid) or st
            info = st["repos"][top]
            rid = info.get("review_id") or "%s-%s" % (stamp(st.get("turn_started")), st["turn"][:6])
            info["review_id"] = rid
            save_state(sid, st)
    elif mode in ("branch", "uncommitted"):
        rid = "%s-%s" % (stamp(), mode)
        if getattr(a, "compare_ref", None):
            rid += "-" + safe(a.compare_ref)
    else:
        rid = "%s-%s" % (stamp(), getattr(a, "review_tag", None) or mode)

    d = repo_dir(top) / rid
    d.mkdir(parents=True, exist_ok=True)
    combined = []
    for f in files:
        f.update(file_patch(top, base, tree, f))
        combined.append(f["patch"])

    prev_meta = read_json(d / "meta.json", {}) or {}
    author_mode = getattr(a, "author_mode", None) or prev_meta.get("author_mode") or "self"
    meta = {
        "id": rid, "repo": top, "repo_name": os.path.basename(top), "branch": branch(top),
        "head": head(top), "base": base, "base_label": base_label, "mode": mode, "tree": tree,
        "session": sid, "turn": (st or {}).get("turn") if mode == "turn" else None,
        "created_at": prev_meta.get("created_at") or now_iso(), "author_mode": author_mode,
        "second_opinion_of": prev_meta.get("second_opinion_of"),
        "prepared_at": now_iso(), "files": files,
        "upstream_at_prepare": upstream(top, branch(top)),
        "target": "HEAD" if committed_only else "worktree",
        "compare_ref": getattr(a, "compare_ref", None), "merge_base": getattr(a, "merge_base", None),
    }
    write_json(d / "meta.json", meta)
    (d / "diff.patch").write_text("".join(combined), "utf-8")

    init_review(d, files)
    (repo_dir(top) / ".latest").write_text(rid, "utf-8")

    adds = sum(f["additions"] for f in files)
    dels = sum(f["deletions"] for f in files)
    diff_text = "".join(combined)
    n_lines = diff_text.count("\n")
    a.prepared_dir, a.prepared_stats = d, (len(files), adds, dels, n_lines)
    if getattr(a, "quiet", False):
        return 0
    print("Revisão preparada: %s" % d)
    print("  repo: %s  branch: %s  base: %s (%s)" % (top, meta["branch"], base_label, mode))
    print("  %d arquivo(s), +%d −%d" % (len(files), adds, dels))
    for f in files:
        name = ("%s → %s" % (f["old_path"], f["path"])) if f["old_path"] else f["path"]
        stats = "binário" if f["binary"] else "+%d −%d" % (f["additions"], f["deletions"])
        print("    %s  %s  (%s)" % (f["status"], name, stats))
    print("  diff completo: %s (%d linhas)" % (d / "diff.patch", n_lines))
    print("")
    print("Próximo passo: preencha %s" % (d / "review.json"))
    print("  - title, summary.{%s}" % ", ".join(QUESTIONS))
    print("  - files[<path>]: {%s}, risk (low|medium|high), comments [{line, side:new|old, body}]" % ", ".join(QUESTIONS))
    print("  - lang: pt-BR (padrão) ou en (se o pedido do usuário foi em inglês)")
    print("Depois rode: python3 %s render --dir \"%s\"" % (SCRIPT, d))
    if n_lines <= INLINE_DIFF_LINES:
        print("\n----- diff -----")
        print(diff_text)
    return 0


# --------------------------------------------------------------------------- render

def locate_review(a) -> Path:
    if getattr(a, "dir", None):
        return Path(a.dir).expanduser()
    top = need_repo(a.repo)
    sid = getattr(a, "session", None)
    st = load_state(sid) if sid else None
    rid = ((st or {}).get("repos", {}).get(top) or {}).get("review_id")
    if not rid:
        latest = repo_dir(top) / ".latest"
        rid = latest.read_text("utf-8").strip() if latest.exists() else None
    if not rid or not (repo_dir(top) / rid / "meta.json").exists():
        sys.exit("change-review: nenhuma revisão preparada para %s — rode `prepare` antes." % top)
    return repo_dir(top) / rid


def _blank(v) -> bool:
    return not isinstance(v, str) or not v.strip()


def validate(meta, review) -> List[str]:
    errs = []
    if review.get("lang") not in LANGS:
        errs.append("lang deve ser um de %s" % (LANGS,))
    if _blank(review.get("title")):
        errs.append("title vazio")
    summary = review.get("summary") or {}
    for q in QUESTIONS:
        if _blank(summary.get(q)):
            errs.append("summary.%s vazio" % q)
    rfiles = review.get("files") or {}
    for f in meta["files"]:
        e = rfiles.get(f["path"])
        if not isinstance(e, dict):
            errs.append("files[%s] ausente" % f["path"])
            continue
        for q in FILE_REQUIRED:
            if _blank(e.get(q)):
                errs.append("files[%s].%s vazio" % (f["path"], q))
        if e.get("risk") not in RISKS:
            errs.append("files[%s].risk deve ser low|medium|high" % f["path"])
        for i, c in enumerate(e.get("comments") or []):
            if not isinstance(c, dict) or not isinstance(c.get("line"), int) or c["line"] < 1 \
                    or c.get("side", "new") not in ("new", "old") or _blank(c.get("body")):
                errs.append("files[%s].comments[%d] precisa de {line:int>=1, side:new|old, body}" % (f["path"], i))
    return errs


def js_json(data) -> str:
    s = json.dumps(data, ensure_ascii=False)
    return s.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def second_opinion_command(meta) -> str:
    """Ready-to-copy shell command that asks for an independent review of this review's changes."""
    cmd = "python3 %s second-opinion --repo %s" % (shlex.quote(str(SCRIPT)), shlex.quote(str(meta.get("repo") or ".")))
    if meta.get("mode") != "demo":
        cmd += " --review %s" % shlex.quote(str(meta.get("id")))
    return cmd


def wants_second_opinion(meta, review, cfg=None) -> bool:
    """A review written by the same session that made the change, on a risky change, deserves a clean second look."""
    cfg = cfg or load_config()
    return (meta.get("author_mode", "self") == "self"
            and risk_at_least(max_risk(review), cfg["second_opinion_min_risk"]))


def build_data(meta, review) -> dict:
    rfiles = review.get("files") or {}
    files = []
    for f in meta["files"]:
        e = rfiles.get(f["path"]) or {}
        files.append(dict(f, review={q: e.get(q, "") for q in QUESTIONS},
                          risk=e.get("risk", "low"), comments=e.get("comments") or []))
    return {
        "id": meta["id"], "repo": meta["repo"], "repo_name": meta["repo_name"], "branch": meta["branch"],
        "head": meta.get("head"), "base_label": meta["base_label"], "mode": meta["mode"],
        "created_at": meta["created_at"], "rendered_at": now_iso(),
        "lang": review.get("lang", "pt-BR"), "title": review.get("title", ""),
        "author_mode": meta.get("author_mode") if meta.get("author_mode") in AUTHOR_MODES else "self",
        "second_opinion_of": meta.get("second_opinion_of"), "max_risk": max_risk(review),
        "second_opinion_cmd": second_opinion_command(meta) if wants_second_opinion(meta, review) else None,
        "summary": {q: (review.get("summary") or {}).get(q, "") for q in QUESTIONS},
        "files": files,
        "totals": {"files": len(files), "additions": sum(f["additions"] for f in files),
                   "deletions": sum(f["deletions"] for f in files)},
    }


def cmd_render(a) -> int:
    d = locate_review(a)
    meta = read_json(d / "meta.json")
    review = read_json(d / "review.json", {}) or {}
    errs = validate(meta, review)
    if errs and not a.force:
        print("change-review: review.json incompleto (%d problema(s)):" % len(errs))
        for e in errs:
            print("  - " + e)
        print("Corrija %s e rode render de novo (ou --force)." % (d / "review.json"))
        return 1
    top = meta["repo"]
    current = meta["tree"]
    if Path(top).exists():
        current = resolve_tree(top, "HEAD") if meta.get("target") == "HEAD" else snapshot(top)
        drift = changed_paths(top, meta["tree"], current)
        if drift and not a.force and not getattr(a, "allow_drift", False):
            print("change-review: arquivos mudaram depois do prepare: %s" % ", ".join(drift[:10]))
            print("Rode `prepare` de novo (as respostas já escritas são mantidas) e depois `render`.")
            return 1
    html = TEMPLATE.read_text("utf-8").replace("__REVIEW_DATA__", js_json(build_data(meta, review)), 1)
    out = d / "index.html"
    out.write_text(html, "utf-8")
    sid = getattr(a, "session", None) or meta.get("session") or find_session_for_repo(top)
    if meta.get("target") != "HEAD" and not meta.get("second_opinion_of"):
        mark_reviewed(sid, top, current)
    if meta.get("mode") in ("branch", "uncommitted"):   # a new one replaces older ones of the same comparison
        for other in all_review_dirs(top):
            om = read_json(other / "meta.json") or {}
            if other != d and om.get("mode") == meta.get("mode") and om.get("branch") == meta.get("branch") \
                    and om.get("compare_ref") == meta.get("compare_ref"):
                shutil.rmtree(str(other), ignore_errors=True)
    if meta.get("second_opinion_of"):   # a new second opinion replaces the older one of the same review
        for other in all_review_dirs(top):
            om = read_json(other / "meta.json") or {}
            if other != d and om.get("second_opinion_of") == meta.get("second_opinion_of"):
                shutil.rmtree(str(other), ignore_errors=True)
    write_global_index()
    risk = max_risk(review)
    opened = (not a.no_open) and open_path(out, risk=risk)
    print("Página de revisão: file://%s" % out)
    print("Todas as revisões: file://%s" % (HOME / "index.html"))
    if not a.no_open and not opened and not os.environ.get("CHANGE_REVIEW_NO_OPEN"):
        cfg = load_config()
        if cfg["open"] == "risk":
            print("(navegador não aberto: risco máximo %s, abaixo de %s — `reviewer open` abre a página)"
                  % (risk, cfg["open_min_risk"]))
    if meta.get("author_mode", "self") == "independent":
        print("Revisão independente (sessão limpa, somente leitura)%s." % (
            " — segunda opinião de %s" % meta["second_opinion_of"] if meta.get("second_opinion_of") else ""))
    elif wants_second_opinion(meta, review):
        print("")
        print("⚠ Revisão escrita pela própria sessão que fez a mudança (risco máximo: %s)." % risk)
        print("  Para uma segunda opinião independente (Claude em sessão limpa, somente leitura):")
        print("  %s" % second_opinion_command(meta))
    return 0


# --------------------------------------------------------------------------- cleanup

def is_pushed(meta, now_cache: dict) -> bool:
    top = meta["repo"]
    up = upstream(top, meta.get("branch"))
    if not up:
        return False
    if "upstream_at_prepare" in meta and up == meta["upstream_at_prepare"]:
        return False   # no push since the review was created: content may have been pushed *before* it
    tree_ok = object_exists(top, meta.get("tree"))
    same_branch = branch(top) == meta.get("branch")
    for f in meta["files"]:
        for p in filter(None, [f["path"], f.get("old_path")]):
            if tree_ok and git_ok(top, "diff", "--quiet", meta["tree"], up, "--", p) is not None:
                continue
            if not same_branch:
                return False
            if "tree" not in now_cache:
                now_cache["tree"] = snapshot(top)
            if git_ok(top, "diff", "--quiet", now_cache["tree"], up, "--", p) is not None:
                continue
            return False
    return True


def cleanup_repo(top, now_tree=None, force=False, dry_run=False) -> List[Path]:
    removed = []
    cache = {"tree": now_tree} if now_tree else {}
    for d in all_review_dirs(top):
        meta = read_json(d / "meta.json")
        if not meta or ((d / IN_PROGRESS).exists() and not force):
            continue
        gone = not Path(meta["repo"]).exists()
        if force or gone or is_pushed(meta, cache):
            removed.append(d)
            if not dry_run:
                shutil.rmtree(str(d), ignore_errors=True)
    if not dry_run:
        tidy_repo_dir(repo_dir(top))
    if removed and not dry_run:
        write_global_index()
    return removed


def cmd_clean(a) -> int:
    if a.all:
        tops = sorted({(read_json(d / "meta.json") or {}).get("repo") for d in all_review_dirs()} - {None})
    else:
        tops = [need_repo(a.repo)]
    total = []
    for top in tops:
        total += cleanup_repo(top, force=a.force, dry_run=a.dry_run)
    verb = "seriam removidas" if a.dry_run else "removidas"
    print("change-review: %d revisão(ões) %s." % (len(total), verb))
    for d in total:
        print("  - %s" % d)
    if not total and not a.force:
        print("(só são removidas revisões cujo conteúdo já está no upstream da branch; use --force para apagar todas)")
    return 0


# --------------------------------------------------------------------------- list / open / skip / index

def cmd_list(a) -> int:
    dirs = all_review_dirs() if a.all else all_review_dirs(need_repo(a.repo))
    if not dirs:
        print("change-review: nenhuma revisão encontrada.")
        return 0
    for d in dirs:
        meta = read_json(d / "meta.json") or {}
        rv = read_json(d / "review.json", {}) or {}
        page = d / "index.html"
        print("%s  %s@%s  %d arquivo(s)  %s%s" % (d.name, meta.get("repo_name"), meta.get("branch"),
                                                len(meta.get("files", [])), rv.get("title") or "(sem título)",
                                                "  [independente]" if meta.get("author_mode") == "independent" else ""))
        print("    %s" % (("file://%s" % page) if page.exists() else "pendente: %s" % (d / "review.json")))
    return 0


def cmd_open(a) -> int:
    if a.index:
        write_global_index()
        target = HOME / "index.html"
    else:
        dirs = [d for d in all_review_dirs(need_repo(a.repo)) if (d / "index.html").exists()]
        if not dirs:
            sys.exit("change-review: nenhuma página renderizada para este repositório.")
        target = dirs[0] / "index.html"
    open_path(target, explicit=True)
    print("file://%s" % target)
    return 0


def cmd_skip(a) -> int:
    top = need_repo(a.repo)
    sid = a.session or find_session_for_repo(top)
    if not sid:
        print("change-review: nenhuma sessão rastreando %s — nada a fazer." % top)
        return 0
    mark_reviewed(sid, top, snapshot(top))
    print("change-review: estado atual de %s marcado como revisado (sem página)." % top)
    return 0


def tidy_repo_dir(rd: Path):
    if not rd.exists():
        return
    latest = rd / ".latest"
    if latest.exists() and not (rd / latest.read_text("utf-8").strip()).exists():
        latest.unlink()
    if not any(p for p in rd.iterdir() if p.is_dir()):
        shutil.rmtree(str(rd), ignore_errors=True)


def cmd_prune(a) -> int:
    dirs = all_review_dirs() if a.all else all_review_dirs(need_repo(a.repo))
    scope = "todos os projetos" if a.all else os.path.basename(need_repo(a.repo))
    if not dirs:
        print("change-review: nenhuma revisão para apagar (%s)." % scope)
        return 0
    per_repo: Dict[str, int] = {}
    for d in dirs:
        per_repo[d.parent.name] = per_repo.get(d.parent.name, 0) + 1
    print("%d revisão(ões) em %s:" % (len(dirs), scope))
    for name, n in sorted(per_repo.items()):
        print("  - %s: %d" % (name.rsplit("-", 1)[0], n))
    if a.dry_run:
        print("(--dry-run: nada foi apagado)")
        return 0
    if not a.yes:
        if not sys.stdin.isatty():
            print("Confirme com --yes (sem terminal interativo para perguntar).")
            return 1
        ans = input("Apagar tudo isso? Não dá para desfazer. [s/N] ").strip().lower()
        if ans not in ("s", "sim", "y", "yes"):
            print("Cancelado.")
            return 0
    for d in dirs:
        shutil.rmtree(str(d), ignore_errors=True)
    for rd in {d.parent for d in dirs}:
        tidy_repo_dir(rd)
    write_global_index()
    print("change-review: %d revisão(ões) apagada(s)." % len(dirs))
    return 0


def resolve_compare_ref(top, name, fetch=False) -> str:
    """`qa` -> `origin/qa` when that remote-tracking branch exists (fresher than a local copy)."""
    if fetch and "/" not in name:
        print("git fetch origin %s ..." % name)
        _git(top, ["fetch", "origin", name], check=False)
    if "/" not in name and git_ok(top, "rev-parse", "--verify", "-q", "refs/remotes/origin/%s" % name):
        return "origin/%s" % name
    if git_ok(top, "rev-parse", "--verify", "-q", "%s^{commit}" % name):
        return name
    sys.exit("change-review: branch '%s' não encontrada em %s (tente --fetch ou git fetch)." % (name, top))


def _tool_line(c) -> str:
    inp = c.get("input") or {}
    name = c.get("name", "?")
    target = inp.get("file_path") or inp.get("path") or inp.get("pattern") or inp.get("command") or ""
    if inp.get("file_path"):
        target = os.path.basename(target)
    return "  · %s %s" % (name, str(target).replace("\n", " ")[:90])


def run_claude_headless(claude, prompt, top, extra_dirs, allowed, model=None) -> dict:
    cmd = [claude, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--permission-mode", "dontAsk", "--no-session-persistence", "--allowedTools", *allowed]
    for x in extra_dirs:
        cmd += ["--add-dir", str(x)]
    if model:
        cmd += ["--model", model]
    env = dict(os.environ, CHANGE_REVIEW_DISABLE="1", CHANGE_REVIEW_NO_OPEN="1")
    result = {}
    proc = subprocess.Popen(cmd, cwd=top, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, text=True, bufsize=1)
    for line in proc.stdout:
        try:
            ev = json.loads(line)
        except ValueError:
            if line.strip():
                print("  " + line.rstrip()[:200])
            continue
        if ev.get("type") == "assistant":
            for c in (ev.get("message") or {}).get("content", []):
                if c.get("type") == "tool_use":
                    print(_tool_line(c), flush=True)
        elif ev.get("type") == "result":
            result = ev
    proc.wait()
    result["returncode"] = proc.returncode
    return result


def locate_source_review(a) -> Path:
    """The review a second opinion is about: --review DIR|ID, or the latest review of the repo."""
    ref = getattr(a, "review", None)
    if ref:
        p = Path(os.path.expanduser(str(ref)))
        if (p / "meta.json").exists():
            return p
        top = repo_root(getattr(a, "repo", None) or os.getcwd())
        for d in (all_review_dirs(top) if top else []) + all_review_dirs():
            if d.name == ref:
                return d
        sys.exit("change-review: revisão '%s' não encontrada (veja `reviewer list`)." % ref)
    top = need_repo(getattr(a, "repo", None))
    latest = repo_dir(top) / ".latest"
    rid = latest.read_text("utf-8").strip() if latest.exists() else None
    if not rid or not (repo_dir(top) / rid / "meta.json").exists():
        sys.exit("change-review: nenhuma revisão encontrada para %s — passe --review." % top)
    return repo_dir(top) / rid


def _prepare_branch(a, top):
    ref = resolve_compare_ref(top, a.branch, fetch=getattr(a, "fetch", False))
    mb = git_ok(top, "merge-base", "HEAD", ref)
    if not mb:
        sys.exit("change-review: %s e %s não têm ancestral comum." % (branch(top), ref))
    cur = branch(top)
    committed_only = getattr(a, "committed_only", False)
    commits = git_ok(top, "rev-list", "--count", "%s..HEAD" % mb) or "0"
    print("Comparando %s com %s (merge-base %s, %s commit(s) na branch%s)." % (
        cur, ref, mb[:7], commits, "" if committed_only else " + mudanças não commitadas"))
    ns = argparse.Namespace(repo=top, session=None, base=None, branch_base=resolve_tree(top, mb),
                            branch_label="%s (merge-base %s)" % (ref, mb[:7]), compare_ref=ref,
                            merge_base=mb, committed_only=committed_only, quiet=True,
                            author_mode="independent")
    cmd_prepare(ns)
    scope = {"what": "das mudanças da branch `%s` em relação a `%s` (merge-base %s)" % (cur, ref, mb[:7]),
             "log": "git log --oneline %s..HEAD" % mb}
    return ns, scope


def _prepare_uncommitted(a, top):
    h = head(top)
    print("Comparando o working tree de %s com HEAD (%s): todas as mudanças não commitadas e arquivos novos." % (
        branch(top), h[:7] if h else "sem commits"))
    ns = argparse.Namespace(repo=top, session=None, base=None,
                            branch_base=resolve_tree(top, "HEAD") if h else EMPTY_TREE,
                            branch_label="HEAD (mudanças não commitadas)", compare_ref=None, merge_base=None,
                            mode_name="uncommitted", committed_only=False, quiet=True, author_mode="independent")
    cmd_prepare(ns)
    scope = {"what": "de todas as mudanças ainda não commitadas na branch `%s` (working tree contra o HEAD)" % branch(top),
             "log": "git log --oneline -10"}
    return ns, scope


def _prepare_second_opinion(a):
    src = locate_source_review(a)
    sm = read_json(src / "meta.json") or {}
    top = sm.get("repo") or ""
    if not top or not Path(top).exists():
        sys.exit("change-review: o repositório da revisão %s não existe mais." % src.name)
    if sm.get("author_mode") == "independent":
        sys.exit("change-review: a revisão %s já é independente (sessão limpa) — nada a fazer." % src.name)
    rid = "%s-2nd" % sm["id"]
    d = repo_dir(top) / rid
    d.mkdir(parents=True, exist_ok=True)
    prev = read_json(d / "meta.json", {}) or {}
    meta = dict(sm, id=rid, mode="second-opinion", author_mode="independent", second_opinion_of=sm["id"],
                session=None, turn=None, created_at=prev.get("created_at") or now_iso(), prepared_at=now_iso())
    write_json(d / "meta.json", meta)
    shutil.copyfile(str(src / "diff.patch"), str(d / "diff.patch"))
    init_review(d, meta["files"])   # empty skeleton: the author's own answers are NOT copied (no anchoring)
    adds = sum(f["additions"] for f in meta["files"])
    dels = sum(f["deletions"] for f in meta["files"])
    n_lines = (d / "diff.patch").read_text("utf-8", "replace").count("\n")
    print("Segunda opinião independente da revisão %s (%s)." % (sm["id"], sm.get("base_label")))
    ns = argparse.Namespace(prepared_dir=d, prepared_stats=(len(meta["files"]), adds, dels, n_lines))
    scope = {"what": "de mudanças que a própria sessão autora já explicou (revisão `%s`, base `%s`); o diff exato dessa "
                     "revisão está em diff.patch" % (sm["id"], sm.get("base_label")),
             "log": "git log --oneline -10"}
    return top, ns, scope


def cmd_write(a) -> int:
    """Independent review: `claude -p` in a clean, read-only session writes the review of a branch,
    of the uncommitted work, or (second opinion) of the changes of a review the author wrote."""
    if getattr(a, "review", None):
        top, ns, scope = _prepare_second_opinion(a)
    else:
        top = need_repo(a.repo)
        ns, scope = _prepare_uncommitted(a, top) if getattr(a, "uncommitted", False) else _prepare_branch(a, top)
    d = ns.prepared_dir
    if not d:
        return 0
    n, adds, dels, n_lines = ns.prepared_stats
    print("%d arquivo(s), +%d −%d (%d linhas de diff) → %s" % (n, adds, dels, n_lines, d))

    if a.prepare_only:
        print("\nPreparado. Para escrever as explicações, peça ao Claude (dentro do repo):")
        print("  /change-review preencha e renderize a revisão em %s" % d)
        return 0

    claude = shutil.which("claude") or str(Path.home() / ".local" / "bin" / "claude")
    if not os.path.exists(claude):
        print("\n`claude` não encontrado no PATH. Peça ao Claude: /change-review preencha a revisão em %s" % d)
        return 1

    # Claude works on copies in a temp folder: Claude Code protects ~/.claude, so writes there are
    # denied in non-interactive runs. The marker keeps the cleanup hooks away from this review meanwhile.
    work = Path(os.path.realpath(tempfile.mkdtemp(prefix="reviewer-write-")))
    for name in ("meta.json", "diff.patch", "review.json"):
        shutil.copyfile(str(d / name), str(work / name))
    (d / IN_PROGRESS).write_text(str(os.getpid()), "utf-8")
    try:
        errs = _write_with_claude(a, claude, top, scope, work)
    finally:
        if (work / "review.json").exists() and d.exists():
            shutil.copyfile(str(work / "review.json"), str(d / "review.json"))
        with contextlib.suppress(OSError):
            (d / IN_PROGRESS).unlink()
        shutil.rmtree(str(work), ignore_errors=True)
    if not d.exists():
        print("\nA pasta da revisão sumiu durante a escrita (%s). Rode o comando de novo." % d)
        return 1
    if errs:
        print("\nA revisão não foi concluída — ainda faltam: %s" % "; ".join(errs[:8]))
        print("O que foi escrito está em %s/review.json. Complete e rode `reviewer render --dir \"%s\"`, "
              "rode o comando de novo, ou use --interactive." % (d, d))
        return 1
    return cmd_render(argparse.Namespace(dir=str(d), no_open=False, force=False, allow_drift=True,
                                         session=None, repo=None))


def cmd_second_opinion(a) -> int:
    """`second-opinion [--review R]` = `write --review R`."""
    a.review = a.review or str(locate_source_review(a))
    return cmd_write(a)


def _validate_file(work: Path) -> List[str]:
    try:
        rv = read_json(work / "review.json", {}) or {}
        if not isinstance(rv, dict):
            return ["review.json deve ser um objeto JSON"]
        return validate(read_json(work / "meta.json"), rv)
    except ValueError as e:
        return ["review.json não é um JSON válido: %s" % e]


def _write_with_claude(a, claude, top, scope, work: Path) -> List[str]:
    lang = "en" if getattr(a, "lang", None) == "en" else "pt-BR"
    prompt = (
        "Você vai escrever a página de revisão (skill change-review) {what} no repositório {top}. "
        "Os arquivos da revisão estão em {w}.\n"
        "Você é um revisor INDEPENDENTE numa sessão limpa: não viu a conversa que produziu essas mudanças nem as "
        "explicações do autor. Deduza o porquê a partir do diff, do código e do histórico (marque como suposição o "
        "que não der para confirmar), questione as premissas e procure o que o autor pode ter deixado passar.\n"
        "1. Leia {skill}/SKILL.md (seções sobre preencher o review.json e sobre boas respostas).\n"
        "2. Leia {w}/meta.json (lista de arquivos) e {w}/diff.patch — em partes (offset/limit) se for grande. "
        "Para contexto use `{log}`, `git show`, `git diff`, `git blame` (um comando por vez, "
        "sem `&&`, `|` ou `cd` — só esses são permitidos) e leia arquivos com Read/Grep/Glob.\n"
        "3. Escreva {w}/review.json completo com a ferramenta Write: lang \"{lang}\", title, summary com as 7 "
        "respostas e uma entrada para CADA arquivo (why, importance, what, impacts, where_touches, where_breaks, "
        "where_look, risk e comments por linha onde ajudarem). Respostas concretas para um revisor que não "
        "acompanhou o trabalho. Idioma: {lang_name}. Grave o arquivo assim que tiver o conteúdo — não deixe a "
        "escrita para o fim de uma análise longa.\n"
        "4. NÃO rode o render: o comando `reviewer` valida e gera a página depois; se faltar algo, você "
        "receberá a lista exata para corrigir.\n"
        "Não modifique nenhum arquivo do repositório, não faça commit nem push. Termine com uma linha de resumo."
    ).format(what=scope["what"], log=scope["log"], top=top, w=work, skill=SKILL_DIR, lang=lang,
             lang_name="inglês" if lang == "en" else "português do Brasil")

    if getattr(a, "interactive", False):
        subprocess.call([claude, "--add-dir", str(work), prompt], cwd=top,
                        env=dict(os.environ, CHANGE_REVIEW_DISABLE="1"))
        return _validate_file(work)

    print("Claude está escrevendo a revisão (sem interação; só pode editar a pasta temporária da revisão)...")
    glob_ = "/%s/**" % str(work)
    allowed = ["Read", "Grep", "Glob", "Edit(%s)" % glob_, "Write(%s)" % glob_,
               "Bash(git log:*)", "Bash(git show:*)", "Bash(git diff:*)", "Bash(git blame:*)"]
    total_cost, total_secs, errs = 0.0, 0.0, []
    for attempt in range(3):   # first write + up to 2 fix rounds
        if attempt:
            print("\nFaltam %d item(ns) no review.json — pedindo correção ao Claude (rodada %d)..." % (len(errs), attempt))
            prompt = ("O arquivo {w}/review.json (revisão change-review do repositório {top}) não passou na validação:\n"
                      "{errs}\nCorrija SOMENTE esse review.json (leia {w}/meta.json e {w}/diff.patch se precisar). "
                      "Não rode o render, não modifique o repositório. Termine com uma linha de resumo."
                      ).format(w=work, top=top, errs="\n".join("- " + e for e in errs[:60]))
        before = (work / "review.json").stat().st_mtime
        res = run_claude_headless(claude, prompt, top, [work, SKILL_DIR], allowed, model=getattr(a, "model", None))
        total_cost += res.get("total_cost_usd") or 0
        total_secs += (res.get("duration_ms") or 0) / 1000
        if res.get("result"):
            print("\n" + str(res["result"]).strip())
        errs = _validate_file(work)
        if not errs or res.get("returncode"):
            break
        if (work / "review.json").stat().st_mtime == before:
            print("\nClaude não conseguiu gravar o review.json nesta rodada — parando para não gastar à toa.")
            break
    print("(custo ~US$ %.2f · %.0fs)" % (total_cost, total_secs))
    return errs


def cmd_demo(a) -> int:
    """Preview page built from a real commit range, with placeholder answers. Touches no state."""
    top = need_repo(a.repo)
    base_ref = a.base or ("HEAD~1" if git_ok(top, "rev-parse", "--verify", "-q", "HEAD~1") else None)
    base = resolve_tree(top, base_ref) if base_ref else EMPTY_TREE
    tree = resolve_tree(top, "HEAD")
    files = changed_files(top, base, tree)
    if not files:
        sys.exit("change-review: nada para mostrar entre %s e HEAD." % (base_ref or "vazio"))
    for f in files:
        f.update(file_patch(top, base, tree, f))
    sample = {
        "why": "Exemplo: o problema ou pedido que motivou a mudança.",
        "importance": "Exemplo: o que dá errado se isso não for feito.",
        "what": "Exemplo — antes → depois:\n- item um\n- item dois",
        "impacts": "Exemplo: quem/o quê passa a se comportar diferente.",
        "where_touches": "Exemplo: módulos, rotas e serviços afetados.",
        "where_breaks": "Exemplo: casos de borda e o que não foi testado.",
        "where_look": "1. Exemplo de `%s` para revisar primeiro\n2. Teste manual sugerido" % files[0]["path"],
    }
    review = {"lang": "pt-BR", "title": "DEMO — %s..HEAD (respostas de exemplo)" % (base_ref or "início"),
              "summary": sample, "files": {}}
    for i, f in enumerate(files):
        e = dict(sample, risk=RISKS[i % 3], comments=[])
        m = re.search(r"^@@ -\d+(?:,\d+)? \+(\d+)", f["patch"], re.M)
        if m:
            e["comments"] = [{"line": max(1, int(m.group(1))), "side": "new",
                              "body": "Exemplo de comentário na linha: aqui entra o que merece atenção."}]
        review["files"][f["path"]] = e
    meta = {"id": "demo", "repo": top, "repo_name": os.path.basename(top), "branch": branch(top),
            "head": head(top), "base_label": base_ref or "início", "mode": "demo", "created_at": now_iso(),
            "files": files}
    out = Path(tempfile.gettempdir()) / "change-review-demo.html"
    out.write_text(TEMPLATE.read_text("utf-8").replace("__REVIEW_DATA__", js_json(build_data(meta, review)), 1), "utf-8")
    open_path(out, explicit=True)
    print("Demo: file://%s" % out)
    return 0


def _esc(s) -> str:
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def write_global_index():
    HOME.mkdir(parents=True, exist_ok=True)
    groups: Dict[str, list] = {}
    for d in all_review_dirs():
        meta = read_json(d / "meta.json") or {}
        rv = read_json(d / "review.json", {}) or {}
        groups.setdefault(meta.get("repo", "?"), []).append((d, meta, rv))
    sections = []
    for repo in sorted(groups):
        items = []
        for d, meta, rv in groups[repo]:
            page = d / "index.html"
            rel = os.path.relpath(str(page), str(HOME))
            adds = sum(f.get("additions", 0) for f in meta.get("files", []))
            dels = sum(f.get("deletions", 0) for f in meta.get("files", []))
            title = _esc(rv.get("title") or "(sem título)")
            link = '<a href="%s">%s</a>' % (_esc(rel), title) if page.exists() else '%s <span class="pill">pendente</span>' % title
            tag = ' <span class="pill">independente</span>' if meta.get("author_mode") == "independent" else ""
            items.append('<li><div class="t">%s%s</div><div class="m"><code>%s</code> · %d arquivo(s) · '
                         '<span class="add">+%d</span> <span class="del">−%d</span> · %s</div></li>'
                         % (link, tag, _esc(meta.get("branch")), len(meta.get("files", [])), adds, dels,
                            _esc((meta.get("created_at") or "")[:16].replace("T", " "))))
        sections.append('<section><h2>%s <span class="path">%s</span></h2><ul>%s</ul></section>'
                        % (_esc(os.path.basename(repo)), _esc(repo), "".join(items)))
    body = "".join(sections) or '<p class="empty">Nenhuma revisão pendente. Tudo já foi enviado (push) ou removido.</p>'
    html = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Revisões de mudanças</title>
<style>
:root{--bg:#fff;--subtle:#f6f8fa;--border:#d0d7de;--fg:#1f2328;--muted:#59636e;--accent:#0969da;--add:#1a7f37;--del:#d1242f}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0d1117;--subtle:#151b23;--border:#3d444d;--fg:#f0f6fc;--muted:#9198a1;--accent:#4493f8;--add:#3fb950;--del:#f85149}}
:root[data-theme="dark"]{--bg:#0d1117;--subtle:#151b23;--border:#3d444d;--fg:#f0f6fc;--muted:#9198a1;--accent:#4493f8;--add:#3fb950;--del:#f85149}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 16px}h1{font-size:24px;font-weight:600;margin:0 0 4px}.sub{color:var(--muted);margin:0 0 24px}
section{border:1px solid var(--border);border-radius:6px;margin-bottom:16px;overflow:hidden}
h2{margin:0;padding:10px 16px;background:var(--subtle);border-bottom:1px solid var(--border);font-size:14px}
.path{color:var(--muted);font-weight:400;font-size:12px;margin-left:6px;word-break:break-all}
ul{list-style:none;margin:0;padding:0}li{padding:10px 16px;border-top:1px solid var(--border)}li:first-child{border-top:0}
a{color:var(--accent);text-decoration:none;font-weight:600}a:hover{text-decoration:underline}.m{color:var(--muted);font-size:12px}
code{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--subtle);padding:1px 5px;border-radius:4px}
.add{color:var(--add)}.del{color:var(--del)}.pill{font-size:11px;border:1px solid var(--border);border-radius:999px;padding:0 6px;color:var(--muted);font-weight:400}
.empty{color:var(--muted)}
</style></head><body><main><h1>Revisões de mudanças</h1>
<p class="sub">Geradas pelo Claude ao fim de cada turno com alterações. São apagadas automaticamente depois do push.</p>
%s</main></body></html>""" % body
    (HOME / "index.html").write_text(html, "utf-8")


# --------------------------------------------------------------------------- hooks

def disabled() -> bool:
    return bool(os.environ.get("CHANGE_REVIEW_DISABLE")) or (HOME / "disabled").exists()


def hook_user_prompt(p):
    sid = p.get("session_id") or "unknown"
    top = repo_root(p.get("cwd") or os.getcwd())
    tree = snapshot(top) if top else None
    with state_lock(sid):
        st = new_turn(sid, load_state(sid))
        if top:
            st["repos"][top] = {"t0": tree, "head0": head(top), "branch": branch(top), "captured": "prompt"}
        save_state(sid, st)
    if top:
        cleanup_repo(top, now_tree=tree)
    prune_states()


def hook_pre_edit(p):
    ti = p.get("tool_input") or {}
    fp = ti.get("file_path") or ti.get("notebook_path")
    if not fp:
        return
    if not os.path.isabs(fp):
        fp = os.path.join(p.get("cwd") or os.getcwd(), fp)
    top = repo_root(fp)
    if not top:
        return
    sid = p.get("session_id") or "unknown"
    with state_lock(sid):
        st = load_state(sid) or new_turn(sid)
        if top in st["repos"]:
            return
        st["repos"][top] = {"t0": snapshot(top), "head0": head(top), "branch": branch(top), "captured": "pre-edit"}
        save_state(sid, st)


PUSH_RE = re.compile(r"\bgit\b[^\n;&|]*\bpush\b")


def hook_post_bash(p):
    cmd = (p.get("tool_input") or {}).get("command") or ""
    if not PUSH_RE.search(cmd):
        return
    cwd = p.get("cwd") or os.getcwd()
    cands = [cwd]
    for m in re.finditer(r"(?:\bgit\s+-C|\bcd)\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)", cmd):
        path = os.path.expanduser(m.group(1).strip("\"'"))
        cands.append(path if os.path.isabs(path) else os.path.join(cwd, path))
    removed = []
    for top in {t for t in (repo_root(c) for c in cands) if t}:
        removed += cleanup_repo(top)
    if removed:
        msg = "[change-review] push detectado: %d página(s) de revisão já enviadas foram apagadas (%s)." % (
            len(removed), ", ".join(d.name for d in removed))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))


def hook_stop(p):
    if p.get("stop_hook_active"):
        return
    sid = p.get("session_id") or "unknown"
    st = load_state(sid)
    if not st:
        return
    pending, small = [], []
    cfg = load_config()
    for top, info in st.get("repos", {}).items():
        if not Path(top).exists():
            continue
        try:
            now = snapshot(top)
            if not changed_paths(top, info["t0"], now):
                continue
            rv = st.get("reviewed", {}).get(top)
            if rv and (rv == now or not changed_paths(top, rv, now)):
                continue
            why = trivial_reason(changed_files(top, info["t0"], now), cfg)
            if why:   # review fatigue: tiny or machine-generated turns get no automatic page
                small.append("%s (%s)" % (os.path.basename(top), why))
                continue
        except GitError:
            continue
        pending.append(top)
    if not pending:
        if small:
            print(json.dumps({"systemMessage": "[change-review] revisão automática dispensada: %s. Para revisar mesmo assim: "
                              "`reviewer prepare --base HEAD` (ou CHANGE_REVIEW_MIN_LINES=0)." % "; ".join(small)},
                             ensure_ascii=False))
        return
    cmds = []
    for top in pending:
        cmds.append('   python3 "%s" prepare --session %s --repo "%s"' % (SCRIPT, sid, top))
    reason = (
        "[change-review] Você alterou arquivos neste turno e ainda não gerou a página de revisão "
        "(repo(s): %s). Antes de encerrar, siga a skill `change-review`:\n"
        "1) Rode o prepare de cada repo:\n%s\n"
        "2) Leia o diff que o comando mostrar e preencha o review.json indicado: title, summary (why, importance, "
        "what, impacts, where_touches, where_breaks, where_look) e o mesmo para cada arquivo, com risk e "
        "comentários por linha onde ajudarem. Escreva em pt-BR; use inglês (lang \"en\") só se o pedido do "
        "usuário neste turno foi em inglês.\n"
        "3) Rode: python3 \"%s\" render --session %s --repo \"<repo>\" (corrija o que o validador apontar).\n"
        "Termine a resposta com o link file:// da página; se o render imprimir um aviso \"⚠ ... segunda opinião "
        "independente\", copie esse comando para a resposta (é a revisão independente, em sessão limpa). Se o usuário pediu explicitamente para não gerar "
        "revisão, rode `python3 \"%s\" skip --session %s --repo \"<repo>\"` e encerre."
        % (", ".join(pending), "\n".join(cmds), SCRIPT, sid, SCRIPT, sid)
    )
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


HOOKS = {"user-prompt": hook_user_prompt, "pre-edit": hook_pre_edit,
         "post-bash": hook_post_bash, "stop": hook_stop}


def cmd_hook(a) -> int:
    if disabled():
        return 0
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}
    try:
        HOOKS[a.event](payload)
    except Exception:
        with contextlib.suppress(Exception):
            HOME.mkdir(parents=True, exist_ok=True)
            with open(str(HOME / "hook-errors.log"), "a") as fh:
                fh.write("%s %s\n%s\n" % (now_iso(), a.event, traceback.format_exc()))
    return 0


# --------------------------------------------------------------------------- main

OVERVIEW = """\
reviewer — explains every change Claude makes, as a GitHub-PR-style HTML page.

Each page answers why / what / where for the whole change and for each file
(why it was done, why it matters, what changed, impacts, where it touches,
where it can break, where to look), with the diff and line comments.
Pages are created automatically at the end of each Claude turn that changes
files in a git repo, and deleted automatically after you push.

Usage: reviewer <command> [options]

Everyday
  open                      open the latest review of this repo   (reviewer-open)
  open --index              open the list of all pending reviews  (reviewer-index)
  list [--all]              list reviews of this repo / every repo (reviewer-list)
  write --branch=qa         Claude writes a review of this branch vs qa
                            (compares with origin/qa when it exists)
  write --uncommitted       clean-session Claude reviews all uncommitted work
  second-opinion            clean-session Claude re-reviews the latest review the
                            author session wrote  [--review ID|DIR]  (alias: write --review)
  demo [--base REF]         preview a page built from REF..HEAD (default HEAD~1)
  clean [--all] [--dry-run] delete reviews already pushed
  prune [--all] [--yes]     delete ALL reviews of this repo / every project

Used by Claude (you can run them too)
  prepare [--base REF]      capture changes, write review.json to fill in
  render                    check review.json, build the page and open it
  skip                      mark the current state as reviewed, no page

Settings
  touch ~/.claude/change-reviews/disabled   pause everywhere (rm it to resume)
  CHANGE_REVIEW_NO_OPEN=1                   don't open the browser automatically
  CHANGE_REVIEW_MIN_LINES=0                 review every turn, however small
  ~/.claude/change-reviews/config.json      {"open": "risk", "open_min_risk": "medium",
                                             "min_changed_lines": 5, "ignore": ["cover/*"]}

More: reviewer <command> --help · ~/.claude/skills/change-review/TUTORIAL.md
"""


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(OVERVIEW, end="")
        return 0

    ap = argparse.ArgumentParser(prog="reviewer", add_help=False)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="<command>")

    def cmd(name, fn, desc):
        s = sub.add_parser(name, help=desc, description=desc)
        s.set_defaults(fn=fn)
        return s

    repo_help = "git repo to use (default: the current directory)"

    s = cmd("open", cmd_open, "Open the latest review page of this repo in the browser.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--index", action="store_true", help="open the list of all pending reviews instead")

    s = cmd("list", cmd_list, "List reviews (id, branch, files, title, link).")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--all", action="store_true", help="list reviews of every repo")

    s = cmd("demo", cmd_demo, "Preview a review page built from REF..HEAD with sample answers. Saves nothing.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--base", metavar="REF", help="start of the range (default: HEAD~1), e.g. origin/qa")

    s = cmd("clean", cmd_clean, "Delete reviews whose changes are already pushed to the branch upstream.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--all", action="store_true", help="check every repo")
    s.add_argument("--force", action="store_true", help="delete regardless of push state")
    s.add_argument("--dry-run", action="store_true", help="only show what would be deleted")

    s = cmd("prune", cmd_prune, "Delete ALL reviews of this repo (or of every project with --all), pushed or not.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--all", action="store_true", help="delete reviews of every project")
    s.add_argument("--yes", "-y", action="store_true", help="don't ask for confirmation")
    s.add_argument("--dry-run", action="store_true", help="only show what would be deleted")

    s = cmd("write", cmd_write,
            "Have Claude, in a clean read-only session, write an INDEPENDENT review: of everything this branch "
            "changed compared with another branch (from their merge-base, like a GitHub PR), of all uncommitted "
            "work, or of the changes of an existing review (second opinion). Runs Claude non-interactively; it "
            "can only write inside the review folder.")
    what = s.add_mutually_exclusive_group(required=True)
    what.add_argument("--branch", "-b", metavar="BRANCH",
                      help="branch to compare with, e.g. qa (uses origin/qa when it exists)")
    what.add_argument("--uncommitted", action="store_true",
                      help="review all uncommitted work (working tree vs HEAD, new files included)")
    what.add_argument("--review", metavar="ID|DIR",
                      help="second opinion on the changes of an existing review (same as `second-opinion`)")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--fetch", action="store_true", help="git fetch origin BRANCH first (with --branch)")
    s.add_argument("--committed-only", action="store_true", help="ignore uncommitted changes (with --branch)")
    s.add_argument("--lang", choices=["pt-BR", "en"], default="pt-BR", help="language of the review (default pt-BR)")
    s.add_argument("--model", metavar="MODEL", help="Claude model to use (default: your Claude Code default)")
    s.add_argument("--interactive", action="store_true", help="open a normal Claude session to write it instead")
    s.add_argument("--prepare-only", action="store_true", help="only prepare the diff; don't call Claude")

    s = cmd("second-opinion", cmd_second_opinion,
            "Independent second opinion: a clean read-only Claude session re-reviews the changes of a review the "
            "author session wrote (default: the latest review of this repo). It never sees the author's answers.")
    s.add_argument("--review", metavar="ID|DIR", help="review to second-guess (default: latest of this repo)")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--lang", choices=["pt-BR", "en"], default="pt-BR", help="language of the review (default pt-BR)")
    s.add_argument("--model", metavar="MODEL", help="Claude model to use (default: your Claude Code default)")
    s.add_argument("--interactive", action="store_true", help="open a normal Claude session to write it instead")
    s.add_argument("--prepare-only", action="store_true", help="only prepare the diff; don't call Claude")

    s = cmd("prepare", cmd_prepare, "Capture the changes and write the diff + an empty review.json to fill in.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--session", metavar="ID", help="Claude session id (given by the Stop hook)")
    s.add_argument("--base", metavar="REF",
                   help="compare against REF instead of the turn start (HEAD = all uncommitted work)")

    s = cmd("render", cmd_render, "Check review.json, build the HTML page and open it.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--session", metavar="ID", help="Claude session id (given by the Stop hook)")
    s.add_argument("--dir", metavar="DIR", help="review folder printed by prepare")
    s.add_argument("--no-open", action="store_true", help="don't open the browser")
    s.add_argument("--force", action="store_true", help="build even with missing answers or newer changes")

    s = cmd("skip", cmd_skip, "Mark the current state as reviewed without making a page.")
    s.add_argument("--repo", metavar="PATH", help=repo_help)
    s.add_argument("--session", metavar="ID", help="Claude session id")

    s = sub.add_parser("hook", description="Internal: Claude Code hook entry point (JSON on stdin).")
    s.add_argument("event", choices=sorted(HOOKS))
    s.set_defaults(fn=cmd_hook)

    try:
        a = ap.parse_args(argv)
    except SystemExit as e:
        if e.code not in (0, None):
            print("\nRun `reviewer --help` to see all commands.", file=sys.stderr)
        raise
    try:
        return a.fn(a) or 0
    except GitError as e:
        print("change-review: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
