#!/usr/bin/env python3
"""cleanup.py — once a job's FINAL is approved, delete that job's copied footage (user, 2026-12-18). Lists first; deletes only
with --apply, after the user has confirmed the list. Never deletes anything on a card (or any mounted volume).

  python3 workflows/cards/cleanup.py <job>            dry run: every file it would delete, why, and the space it frees
  python3 workflows/cards/cleanup.py <job> --apply    delete exactly that list

"Copied footage" = the regular files in projects/<job>/raw/ and source/ (copies, or hardlinks to a card copy) plus their twin
in projects/_cards/ when no other job still uses it. Kept, and listed as kept: symlinks to a card (nothing to free; the card
itself is never touched), anything another job still links, conformed/ masters (derived, not copied footage), everything else
in the job (cut, transcript, graphics source, outputs, review).
Refuses unless the job's latest review version is a pass-2 version approved in the review player, and while any of the job's
shorts (clips/*) still lacks an approved final: shorts are cut from the parent's footage."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); P = os.path.join(REPO, "projects")
sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status

def approved_final(jd):
    try: R = json.load(open(os.path.join(jd, "review", "review.json")))
    except Exception: return None
    v = max(R.get("versions", []), key=lambda v: v["version"], default=None)
    return v if v and v.get("approved") and v.get("pass", 1) >= 2 else None

def gb(n): return f"{n / 1e9:6.2f} GB"

def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"): sys.exit(__doc__)
    job = status.job_of(a[0]); jd = os.path.join(P, *job.split("/"))
    if "/clips/" in job: sys.exit(f"cleanup: {job} is a short: its footage belongs to {job.split('/clips/')[0]}; clean that job once everything from it is approved")
    v = approved_final(jd)
    if not v: sys.exit(f"cleanup: ✗ {job}'s final isn't approved yet (latest review version must be pass 2, approved in the review player). Nothing deleted.")
    pending = [c for c in sorted(os.listdir(os.path.join(jd, "clips"))) if os.path.isdir(os.path.join(jd, "clips", c)) and not approved_final(os.path.join(jd, "clips", c))] \
        if os.path.isdir(os.path.join(jd, "clips")) else []
    if pending: sys.exit(f"cleanup: ✗ {len(pending)} short(s) from {job} have no approved final yet ({', '.join(pending)}): they're cut from this footage. Nothing deleted.")

    # every footage path in the project, by inode, so a file another job still uses is never freed under it
    by_inode = {}
    for root in [os.path.join(P, "_cards")] + [os.path.join(P, j, s) for j in os.listdir(P) for s in ("raw", "source")]:
        if not os.path.isdir(root): continue
        for d, _, fs in os.walk(root):
            for f in fs:
                p = os.path.join(d, f)
                if not os.path.islink(p) and os.path.isfile(p): by_inode.setdefault(os.stat(p).st_ino, []).append(p)
    dele, keep, freed = [], [], 0
    for sub in ("raw", "source"):
        d = os.path.join(jd, sub)
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if os.path.islink(p): keep.append((p, "link to the card: nothing to free, the card is never touched")); continue
            if not os.path.isfile(p): continue
            if os.path.realpath(p).startswith("/Volumes/"): keep.append((p, "on a mounted volume: never deleted")); continue
            st = os.stat(p); twins = by_inode.get(st.st_ino, [p])
            mine = [t for t in twins if t.startswith(jd + os.sep) or t.startswith(os.path.join(P, "_cards") + os.sep)]
            others = [t for t in twins if t not in mine]
            if others:
                dele.append((p, "this job's link only; another job still uses the footage", 0))
                keep += [(t, f"still used by {os.path.relpath(t, P).split(os.sep)[0]}") for t in others]
            else:
                for t in mine: dele.append((t, "copied footage" if t == p else "the card copy of it", st.st_size if t == p else 0))
                freed += st.st_size
            if st.st_nlink > len(twins): keep.append((p, f"has {st.st_nlink - len(twins)} more hardlink(s) outside projects/: space won't be freed"))
    conf = os.path.join(jd, "conformed")
    if os.path.isdir(conf):
        keep.append((conf, f"conformed masters ({sum(os.path.getsize(os.path.join(conf, f)) for f in os.listdir(conf)) / 1e9:.1f} GB): derived, not copied footage; not deleted"))

    print(f"cleanup {job}: final v{v['version']} approved by {v['approved']['by']} at {v['approved']['at']}")
    if not dele: print("  nothing to delete (no copied footage in raw/ or source/)")
    for p, why, n in dele: print(f"  DELETE {gb(n) if n else ' ' * 9}  {os.path.relpath(p, REPO)}   ({why})")
    for p, why in keep: print(f"  keep              {os.path.relpath(p, REPO)}   ({why})")
    print(f"  frees {freed / 1e9:.1f} GB")
    if "--apply" not in a:
        print("dry run: nothing deleted. After the user confirms this list: cleanup.py " + job + " --apply"); return
    for p, _, _ in dele:
        if os.path.realpath(p).startswith("/Volumes/"): sys.exit(f"cleanup: ✗ refusing {p}: on a mounted volume")
    for p, _, _ in dele:
        os.remove(p)
        if p.startswith(os.path.join(P, "_cards") + os.sep):
            slug, rel = os.path.relpath(p, os.path.join(P, "_cards")).split(os.sep, 1)
            mp = os.path.join(P, "_cards", slug, "manifest.json")
            try:
                M = json.load(open(mp)); M["clips"].get(rel, {})["deleted"] = True; json.dump(M, open(mp, "w"), indent=1)
            except Exception: pass
    status.stage(jd, "shipped", note=f"Final approved · copied footage deleted ({freed / 1e9:.1f} GB freed)")
    print(f"cleanup {job}: ✓ deleted {len(dele)} file(s), {freed / 1e9:.1f} GB freed")

if __name__ == "__main__":
    main()
