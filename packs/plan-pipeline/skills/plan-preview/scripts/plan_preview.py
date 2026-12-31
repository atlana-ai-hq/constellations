#!/usr/bin/env python3
"""plan-preview — render each plan-pipeline step as an HTML page and gate the pipeline on approval.

Usage:
  plan_preview.py render  <step> <data.json> [--project NAME] [--no-open]
  plan_preview.py approve <step> --project NAME
  plan_preview.py reopen  <step> --project NAME     # mark an approved step as draft again
  plan_preview.py status  --project NAME            # print step states (exit 3 if a step is not approved)
  plan_preview.py open    [<step>] --project NAME
  plan_preview.py list

Steps: prd, story-map, tech-spec, plan, write
Pages live in ~/.claude/plan-previews/<project-slug>/ (override with PLAN_PREVIEW_DIR).
"""
import contextlib
import datetime as dt
import html as htmllib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "viewer.html"
ROOT = Path(os.environ.get("PLAN_PREVIEW_DIR", Path.home() / ".claude" / "plan-previews"))

STEPS = [
    ("prd", "PRD", "generate-prd"),
    ("story-map", "Story map", "story-map"),
    ("tech-spec", "Tech spec", "tech-spec"),
    ("plan", "Execution plan", "idea-planner"),
    ("write", "Write to disk", "write-development-plan"),
]
STEP_KEYS = [s[0] for s in STEPS]
ALIASES = {"generate-prd": "prd", "storymap": "story-map", "techspec": "tech-spec",
           "idea-planner": "plan", "write-development-plan": "write"}
TECH_SECTIONS = ["boundaries", "system-design", "data-model", "api-contracts",
                 "errors-edge-cases", "security", "ci-cd"]


def die(msg, code=1):
    print("plan-preview: " + msg, file=sys.stderr)
    sys.exit(code)


def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s or "project"


def now():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def step_key(s):
    s = ALIASES.get(s, s)
    if s not in STEP_KEYS:
        die("unknown step '%s' (use one of: %s)" % (s, ", ".join(STEP_KEYS)))
    return s


def page_name(step):
    return "%02d-%s.html" % (STEP_KEYS.index(step) + 1, step)


def read_json(p, default=None):
    try:
        return json.loads(Path(p).read_text())
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        die("%s is not valid JSON: %s" % (p, e))


def write_json(p, data):
    Path(p).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def open_path(p):
    if os.environ.get("PLAN_PREVIEW_NO_OPEN"):
        return
    opener = "open" if sys.platform == "darwin" else "xdg-open"
    with contextlib.suppress(Exception):
        subprocess.Popen([opener, str(p)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --------------------------------------------------------------------------- checks
# errors block rendering; warnings are shown on the page under "Checks".

def need(d, keys, where, errors):
    for k in keys:
        v = d.get(k) if isinstance(d, dict) else None
        if v is None or v == "" or v == []:
            errors.append("%s: missing '%s'" % (where, k))


def check_prd(d):
    e, w = [], []
    need(d, ["problem", "personas", "features", "non_goals"], "prd", e)
    for i, p in enumerate(d.get("personas") or []):
        need(p, ["name", "who", "pain", "goal"], "personas[%d]" % i, e)
    if d.get("personas") and not any(p.get("primary") for p in d["personas"]):
        w.append("No persona is marked primary.")
    ids = set()
    for i, f in enumerate(d.get("features") or []):
        need(f, ["id", "title"], "features[%d]" % i, e)
        ids.add(f.get("id"))
    if len(d.get("features") or []) > 5:
        w.append("MVP has %d features (> 5). Which one would you cut if we shipped tomorrow?" % len(d["features"]))
    if len(d.get("non_goals") or []) < 2:
        w.append("PRD needs at least two non-goals.")
    if not d.get("success_signal"):
        w.append("No success signal.")
    return e, w


def check_story_map(d):
    e, w = [], []
    need(d, ["activities", "stories"], "story-map", e)
    acts = {a.get("id") for a in d.get("activities") or []}
    mvp_by_act = {a: 0 for a in acts}
    for i, s in enumerate(d.get("stories") or []):
        need(s, ["id", "title", "activity", "release"], "stories[%d]" % i, e)
        if s.get("activity") and s["activity"] not in acts:
            e.append("%s: unknown activity '%s'" % (s.get("id"), s["activity"]))
        rel = (s.get("release") or "").lower()
        if rel not in ("mvp", "next", "later"):
            e.append("%s: release must be MVP, Next or Later" % s.get("id"))
        if rel == "mvp":
            mvp_by_act[s.get("activity")] = mvp_by_act.get(s.get("activity"), 0) + 1
            if not s.get("acceptance"):
                w.append("%s (MVP) has no acceptance criteria." % s.get("id"))
    for a, n in mvp_by_act.items():
        if n == 0:
            w.append("Activity %s has no MVP story — the backbone is not walkable end to end." % a)
    prd = d.get("_prd_features")
    if prd:
        covered = {s.get("feature") for s in d.get("stories") or [] if (s.get("release") or "").lower() == "mvp"}
        for f in prd:
            if f not in covered:
                w.append("PRD feature %s has no MVP story." % f)
    return e, w


def section_done(status):
    st = (status or "").lower()
    return st == "agreed" or st.startswith("n/a")


def tech_spec_remaining(d):
    """Ordered list of TECH_SECTIONS that are missing or not yet agreed/N/A."""
    by_key = {}
    for s in d.get("sections") or []:
        if s.get("key"):
            by_key[s["key"]] = s
    remaining = []
    for k in TECH_SECTIONS:
        s = by_key.get(k)
        if s is None or not section_done(s.get("status")):
            remaining.append(k)
    return remaining


def check_tech_spec(d):
    e, w = [], []
    need(d, ["sections"], "tech-spec", e)
    keys = [s.get("key") for s in d.get("sections") or []]
    for k in TECH_SECTIONS:
        if k not in keys:
            w.append("Section '%s' is missing (write it as N/A with a reason if it does not apply)." % k)
    for i, s in enumerate(d.get("sections") or []):
        need(s, ["key", "title", "status"], "sections[%d]" % i, e)
        st = (s.get("status") or "").lower()
        if st.startswith("n/a") and len(st) < 6:
            w.append("Section '%s' is N/A without a reason." % s.get("key"))
        if not st.startswith("n/a") and not s.get("serves"):
            w.append("Section '%s' does not say which stories it serves." % s.get("key"))
        if s.get("key") in TECH_SECTIONS and not section_done(s.get("status")):
            w.append("Section '%s' is still draft — Approve stays inside tech-spec until it is agreed or N/A." % s.get("key"))
    return e, w


def check_plan(d):
    e, w = [], []
    need(d, ["goal", "stories"], "plan", e)
    test_re = re.compile(r"^(write|add) tests? for", re.I)
    for s in d.get("stories") or []:
        need(s, ["id", "title", "streams"], "story %s" % s.get("id"), e)
        if not s.get("merge_gate"):
            w.append("%s has no merge gate (story acceptance criteria)." % s.get("id"))
        n_ms = 0
        for t in s.get("streams") or []:
            need(t, ["id", "name", "milestones"], "%s stream %s" % (s.get("id"), t.get("id")), e)
            for m in t.get("milestones") or []:
                n_ms += 1
                for iss in m.get("issues") or []:
                    tag = "%s · %s" % (s.get("id"), iss.get("id"))
                    tasks = iss.get("tasks") or []
                    if not tasks:
                        e.append("%s: issue has no tasks" % tag)
                    tests = str(iss.get("tests", "required")).lower()
                    if tests.startswith("required") and not any(test_re.match(x.get("title", "")) for x in tasks):
                        w.append("%s requires tests but has no 'Write tests for …' task." % tag)
                    for x in tasks:
                        if not x.get("acceptance"):
                            w.append("%s · task %s has no acceptance criteria." % (s.get("id"), x.get("id")))
                    if not iss.get("spec") and tests.startswith("required"):
                        w.append("%s has no tech-spec link." % tag)
        if n_ms > 4:
            w.append("%s has %d milestones (> 4) — consider splitting the story." % (s.get("id"), n_ms))
    return e, w


def check_write(d):
    e, w = [], []
    need(d, ["location", "root", "files"], "write", e)
    for i, f in enumerate(d.get("files") or []):
        need(f, ["path"], "files[%d]" % i, e)
    return e, w


CHECKS = {"prd": check_prd, "story-map": check_story_map, "tech-spec": check_tech_spec,
          "plan": check_plan, "write": check_write}


# --------------------------------------------------------------------------- project state

def project_dir(name):
    return ROOT / slug(name)


def load_meta(pdir, name=None):
    meta = read_json(pdir / "meta.json", None) or {"project": name or pdir.name, "steps": {}}
    if name:
        meta["project"] = name
    return meta


def pipeline(meta):
    out = []
    for key, label, skill in STEPS:
        st = meta["steps"].get(key, {})
        out.append({"key": key, "label": label, "skill": skill, "page": page_name(key),
                    "state": st.get("state", "missing"), "version": st.get("version", 0),
                    "updated": st.get("updated")})
    return out


def build_page(pdir, meta, step):
    data = read_json(pdir / ("%s.json" % step))
    if data is None:
        return None
    st = meta["steps"][step]
    payload = {"project": meta["project"], "step": step, "data": data,
               "state": st.get("state"), "version": st.get("version"), "updated": st.get("updated"),
               "errors": st.get("errors", []), "warnings": st.get("warnings", []),
               "pipeline": pipeline(meta)}
    blob = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c").replace(" ", "\\u2028")
    html = TEMPLATE.read_text().replace("/*__PAYLOAD__*/null", blob)
    html = html.replace("<title>Plan preview</title>",
                        "<title>%s · %s</title>" % (dict((k, l) for k, l, _ in STEPS)[step], htmllib.escape(meta["project"])))
    out = pdir / page_name(step)
    out.write_text(html)
    return out


def rebuild_all(pdir, meta):
    """Every page carries the pipeline stepper, so re-render siblings after any state change."""
    for key in STEP_KEYS:
        if key in meta["steps"]:
            build_page(pdir, meta, key)
    write_index()


def write_index():
    ROOT.mkdir(parents=True, exist_ok=True)
    rows = []
    for d in sorted(ROOT.iterdir()):
        m = read_json(d / "meta.json") if d.is_dir() else None
        if not m:
            continue
        cells = []
        for p in pipeline(m):
            if p["state"] == "missing":
                cells.append('<td class="missing">—</td>')
            else:
                cells.append('<td class="%s"><a href="%s/%s">%s v%d</a></td>' % (
                    p["state"], d.name, p["page"], p["state"], p["version"]))
        rows.append("<tr><th>%s</th>%s</tr>" % (htmllib.escape(m["project"]), "".join(cells)))
    head = "".join("<th>%s</th>" % l for _, l, _ in STEPS)
    ROOT.joinpath("index.html").write_text("""<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plan previews</title>
<style>:root{color-scheme:light dark;--bg:#f7f7f5;--fg:#1d1d1b;--mut:#6b6b66;--line:#e2e1dc;--ok:#1f7a4d;--dr:#a35d00}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--fg:#ecebe6;--mut:#9a9992;--line:#2c2c29;--ok:#5cc38f;--dr:#e3a54a}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding:32px 16px}
main{max-width:1000px;margin:auto}table{border-collapse:collapse;width:100%%}th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left}
.approved a{color:var(--ok)}.draft a{color:var(--dr)}.missing{color:var(--mut)}a{font-weight:600;text-decoration:none}</style>
<main><h1>Plan previews</h1><table><tr><th>Project</th>%s</tr>%s</table></main>""" % (head, "".join(rows)))


# --------------------------------------------------------------------------- commands

def cmd_render(args):
    if len(args.pos) < 2:
        die("usage: render <step> <data.json> [--project NAME]")
    step = step_key(args.pos[0])
    data = read_json(args.pos[1])
    if data is None:
        die("file not found: %s" % args.pos[1])
    name = args.project or data.get("project")
    if not name:
        die("pass --project NAME or put \"project\" in the JSON")
    pdir = project_dir(name)

    if step == "story-map" and "_prd_features" not in data:
        prd = read_json(pdir / "prd.json")
        if prd:
            data["_prd_features"] = [f.get("id") for f in prd.get("features") or []]
    errors, warnings = CHECKS[step](data)
    if errors:
        print("plan-preview: %d error(s) — fix the JSON and render again:" % len(errors), file=sys.stderr)
        for x in errors:
            print("  - " + x, file=sys.stderr)
        sys.exit(2)
    pdir.mkdir(parents=True, exist_ok=True)
    meta = load_meta(pdir, name)

    prev = meta["steps"].get(step, {})
    meta["steps"][step] = {"state": "draft", "version": prev.get("version", 0) + 1,
                           "updated": now(), "warnings": warnings}
    write_json(pdir / ("%s.json" % step), data)
    # downstream steps built on the old version are no longer approved
    for later in STEP_KEYS[STEP_KEYS.index(step) + 1:]:
        if meta["steps"].get(later, {}).get("state") == "approved":
            meta["steps"][later]["state"] = "stale"
    write_json(pdir / "meta.json", meta)
    rebuild_all(pdir, meta)
    out = pdir / page_name(step)
    print("rendered %s v%d → file://%s" % (step, meta["steps"][step]["version"], out))
    for x in warnings:
        print("  warning: " + x)
    gaps = [k for k in STEP_KEYS[:STEP_KEYS.index(step)] if meta["steps"].get(k, {}).get("state") != "approved"]
    if gaps:
        print("  note: earlier steps not approved: " + ", ".join(gaps))
    if not args.no_open:
        open_path(out)


def _set_state(args, state):
    if not args.pos or not args.project:
        die("usage: %s <step> --project NAME" % args.cmd)
    step = step_key(args.pos[0])
    pdir = project_dir(args.project)
    meta = load_meta(pdir)
    if step not in meta["steps"]:
        die("step '%s' was never rendered for '%s'" % (step, args.project))
    if state == "approved" and step == "tech-spec":
        data = read_json(pdir / "tech-spec.json")
        if data is None:
            die("tech-spec.json missing for '%s'" % args.project, 2)
        remaining = tech_spec_remaining(data)
        if remaining:
            print("plan-preview: cannot approve tech-spec — %d section(s) still unfinished:"
                  % len(remaining), file=sys.stderr)
            for k in remaining:
                print("  - " + k, file=sys.stderr)
            print("Mark each as 'agreed' or 'N/A — <reason>', re-render, then approve."
                  " Until then the page copies CONTINUE (stay in tech-spec), not idea-planner.",
                  file=sys.stderr)
            sys.exit(2)
    meta["steps"][step]["state"] = state
    meta["steps"][step]["%s_at" % state] = now()
    write_json(pdir / "meta.json", meta)
    rebuild_all(pdir, meta)
    print("%s v%d is now %s" % (step, meta["steps"][step]["version"], state))


def cmd_status(args):
    if not args.project:
        die("usage: status --project NAME")
    meta = load_meta(project_dir(args.project))
    blocked = False
    for p in pipeline(meta):
        print("%-10s %-9s v%-3d %s" % (p["key"], p["state"], p["version"], p["updated"] or ""))
        blocked |= p["state"] in ("draft", "stale")
    sys.exit(3 if blocked else 0)


def cmd_open(args):
    if not args.project:
        open_path(ROOT / "index.html")
        print("file://%s" % (ROOT / "index.html"))
        return
    pdir = project_dir(args.project)
    meta = load_meta(pdir)
    step = step_key(args.pos[0]) if args.pos else next(
        (k for k in reversed(STEP_KEYS) if k in meta["steps"]), None)
    if not step:
        die("nothing rendered yet for '%s'" % args.project)
    out = pdir / page_name(step)
    print("file://%s" % out)
    open_path(out)


def cmd_list(args):
    write_index()
    if not ROOT.exists():
        return print("no previews yet")
    for d in sorted(ROOT.iterdir()):
        m = read_json(d / "meta.json") if d.is_dir() else None
        if m:
            print("%-28s %s" % (m["project"], "  ".join("%s:%s" % (p["key"], p["state"]) for p in pipeline(m))))
    print("index: file://%s" % (ROOT / "index.html"))


class Args:
    pass


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return
    a = Args()
    a.cmd, a.pos, a.project, a.no_open = argv[0], [], None, False
    it = iter(argv[1:])
    for x in it:
        if x == "--project":
            a.project = next(it, None)
        elif x == "--no-open":
            a.no_open = True
        else:
            a.pos.append(x)
    cmds = {"render": cmd_render, "approve": lambda a: _set_state(a, "approved"),
            "reopen": lambda a: _set_state(a, "draft"), "status": cmd_status,
            "open": cmd_open, "list": cmd_list}
    if a.cmd not in cmds:
        die("unknown command '%s'" % a.cmd)
    cmds[a.cmd](a)


if __name__ == "__main__":
    main(sys.argv[1:])
