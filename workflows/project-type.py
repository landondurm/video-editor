#!/usr/bin/env python3
"""project-type.py — a job's PROJECT TYPE, the switch for type-scoped rules (RULES.md: jump cuts, cut on action).

  python3 workflows/project-type.py <job>                    print the type (or "unset")
  python3 workflows/project-type.py <job> --set vlog         record it in projects/<job>/job.json
  python3 workflows/project-type.py <job> --require vlog     exit 0 only if the job IS that type and nothing excludes it

Types: vlog · documentary · talking-head · explainer · tiktok-raw · long-form · faceless-remotion · event · screen-plus-cam ·
script-takes · clipper. Unset means "not a vlog": vlog-only rules never run on a job whose type wasn't recorded.
Set "vlog" only when the user calls the job a vlog or the footage plainly reads as one (casual on-camera talk across
shots and places, day-in-the-life, behind-the-scenes), and say so in the report so the user can override it.

--require vlog also refuses a FirstGen job (job.json "brand": "firstgen", or NOTES.md names brand/firstgen) and a
faceless Remotion job, whatever its type says: those never get the vlog rules (user, 2026-12-17)."""
import json, os, re, sys

TYPES = {"vlog", "documentary", "talking-head", "explainer", "tiktok-raw", "long-form", "faceless-remotion", "event", "screen-plus-cam",
         "script-takes", "clipper"}
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def job_dir(j):
    return os.path.abspath(j if os.path.isdir(j) else os.path.join(REPO, "projects", j))

def read(j):
    p = os.path.join(job_dir(j), "job.json")
    return json.load(open(p)) if os.path.exists(p) else {}

def excluded(j):
    """why a job can never get the vlog rules, or None"""
    d, J = read(j), job_dir(j)
    if str(d.get("brand", "")).lower() == "firstgen": return "FirstGen job (job.json brand)"
    notes = os.path.join(J, "NOTES.md")
    if os.path.exists(notes) and re.search(r"brand/firstgen", open(notes, errors="ignore").read(), re.I): return "FirstGen job (NOTES.md names brand/firstgen)"
    if d.get("type") in ("faceless-remotion", "talking-head"): return f"{d['type']} job"
    return None

def require(j, t):
    """(ok, reason) — the check every type-scoped rule runs first"""
    have = read(j).get("type", "unset")
    if have != t: return False, f"project type is {have!r}, not {t!r} (set it with: python3 workflows/project-type.py {os.path.basename(job_dir(j))} --set {t})"
    why = excluded(j) if t == "vlog" else None
    return (False, why) if why else (True, f"project type {t}")

def require_any(j, types):
    """(ok, reason) for rules scoped to several types (e.g. the vlog/documentary transitions)"""
    for t in types:
        ok, why = require(j, t)
        if ok: return ok, why
    return False, f"project type is {read(j).get('type', 'unset')!r}, needs one of {', '.join(types)}"

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    j = a[0]
    if "--set" in a:
        t = a[a.index("--set") + 1]
        if t not in TYPES: sys.exit(f"✗ unknown type {t!r}; types: {', '.join(sorted(TYPES))}")
        d = read(j); d["type"] = t
        json.dump(d, open(os.path.join(job_dir(j), "job.json"), "w"), indent=1); print(f"✓ {os.path.basename(job_dir(j))}: type = {t}")
    elif "--require" in a:
        ok, why = require(j, a[a.index("--require") + 1]); print(("✓ " if ok else "✗ ") + why); sys.exit(0 if ok else 1)
    else:
        print(read(j).get("type", "unset"))
