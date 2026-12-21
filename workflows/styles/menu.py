#!/usr/bin/env python3
"""menu.py — the Style Menu (http://127.0.0.1:8840/styles): one card per preset, picked once per job right after intake
(user, 2026-12-20: intake → pick style → pass 1 → review → pass 2 → checks → ship).

  python3 workflows/styles/menu.py list                        every card and whether its preview exists
  python3 workflows/styles/menu.py previews [--force]          render missing/stale preview loops (from real past jobs)
  python3 workflows/styles/menu.py autopreview <job> <render>  a card with no preview gets one from this job's render
  python3 workflows/styles/menu.py need <job>                  set up the job's picks (intake calls this) → "Pick a style"
  python3 workflows/styles/menu.py pick <job> <slot> <card>    pick by hand (the menu page does the same)
  python3 workflows/styles/menu.py show <job>                  what pass 1 and pass 2 must use for this job

Cards: presets/menu/<id>.json {id, name, tabs [short|long|ads], line, preset, preview {src, t, dur, job}, pass1 {pacing,
transitions}, pass2 {animations, engine}}. A preset folder in presets/styles/ with a STYLE.md but no card gets an automatic
card (name, first line of its sheet, tab guessed), so a newly saved preset shows up on the menu by itself; its preview
appears once a job in that style ships (autopreview runs on every pass-2 ship).
Picks: projects/<job>/style.json {"slots": {"long": pick|null, "shorts": pick|null}} (a vertical job has only "shorts").
A pick snapshots the card's pass1/pass2 so the job keeps them even if the card changes later. Shorts cut from a long-form
(projects/<job>/clips/<name>) use the parent's "shorts" pick. Until every slot is picked, nothing cuts: status.begin
refuses every cutting/render step (transcription may run while you choose)."""
import json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
CARDS = os.path.join(REPO, "presets", "menu"); PREV = os.path.join(HERE, "previews"); FAV = os.path.join(HERE, "favorites.json")
sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status
TAB_FOR_SLOT = {"long": "long", "shorts": "short"}

def _auto_card(name, d):
    txt = open(os.path.join(d, "STYLE.md"), encoding="utf-8", errors="replace").read()
    lines = [l.strip() for l in txt.splitlines() if l.strip() and not l.startswith("#")]
    line = re.sub(r"[`*_]", "", lines[0])[:180] if lines else "New preset."
    low = txt.lower()
    tabs = ["ads"] if "paid" in name or "paid ad" in low else ["long"] if ("16:9" in low[:1500] or "long-form" in low[:1500]) else ["short"]
    return {"id": name, "name": name.replace("-", " ").title(), "tabs": tabs, "line": line, "preset": f"presets/styles/{name}",
            "preview": None, "auto": True, "pass1": {"pacing": {"cuts": f"see presets/styles/{name}/STYLE.md"}, "transitions": []},
            "pass2": {"animations": f"see presets/styles/{name}/STYLE.md", "engine": "presets/styles/apply.py " + name}}

def catalog():
    out = {}
    for f in sorted(os.listdir(CARDS)):
        if f.endswith(".json"):
            try: c = json.load(open(os.path.join(CARDS, f))); out[c["id"]] = c
            except Exception: pass
    covered = {c.get("preset", "").rstrip("/") for c in out.values()}
    sd = os.path.join(REPO, "presets", "styles")
    for name in sorted(os.listdir(sd)):
        d = os.path.join(sd, name)
        if os.path.isfile(os.path.join(d, "STYLE.md")) and f"presets/styles/{name}" not in covered and name not in out:
            out[name] = _auto_card(name, d)
    fav = favorites()
    for c in out.values():
        p = os.path.join(PREV, f"{c['id']}.mp4")
        c["has_preview"] = os.path.exists(p); c["favorite"] = c["id"] in fav
        c["preview_url"] = f"/styles/preview/{c['id']}.mp4?v={int(os.path.getmtime(p))}" if c["has_preview"] else None
    return list(out.values())

def favorites():
    try: return set(json.load(open(FAV)))
    except Exception: return set()

def set_favorite(cid, on):
    f = favorites(); (f.add if on else f.discard)(cid)
    json.dump(sorted(f), open(FAV, "w"))

# ---------------------------------------------------------------------------------------------------------- previews
def render_preview(cid, src, t, dur):
    """a muted, small, loopable clip: long side 640, H.264, faststart"""
    os.makedirs(PREV, exist_ok=True); out = os.path.join(PREV, f"{cid}.mp4"); tmp = out + ".tmp.mp4"
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{t:.2f}", "-t", f"{dur:.2f}", "-i", src,
                        "-vf", "scale='if(gt(iw,ih),640,-2)':'if(gt(iw,ih),-2,640)',fps=30,format=yuv420p", "-an",
                        "-c:v", "libx264", "-crf", "26", "-preset", "medium", "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode: print(f"  ✗ {cid}: {r.stderr.strip()[-200:]}"); return False
    os.replace(tmp, out)
    json.dump({"src": os.path.relpath(src, REPO), "t": t, "dur": dur, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}, open(out[:-4] + ".json", "w"))
    return True

def cmd_previews(force=False):
    for c in catalog():
        p = c.get("preview")
        if not p: print(f"  –  {c['id']:22} no past job in this style yet (a preview appears when one ships)"); continue
        src = os.path.join(REPO, p["src"]); meta = os.path.join(PREV, f"{c['id']}.json")
        same = os.path.exists(meta) and json.load(open(meta)).get("src") == p["src"] and json.load(open(meta)).get("t") == p["t"]
        if c["has_preview"] and same and not force: print(f"  ✓  {c['id']:22} (kept)"); continue
        if not os.path.exists(src): print(f"  ✗  {c['id']:22} source missing: {p['src']}"); continue
        if render_preview(c["id"], src, p["t"], p.get("dur", 6)): print(f"  ✓  {c['id']:22} ← {p['job']} @ {p['t']} s")

def cmd_autopreview(job, render):
    """after a pass-2 ship: each style this job picked that has no preview yet gets one from this render (its middle)"""
    S = load_picks(job)
    if not S: return
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", render],
                               capture_output=True, text=True).stdout or 0)
    cards = {c["id"]: c for c in catalog()}
    for slot, p in (S.get("slots") or {}).items():
        if not p or p["id"] not in cards or dur < 4: continue
        if cards[p["id"]]["has_preview"] and not (cards[p["id"]].get("preview") or {}).get("sample"): continue   # a sample gives way to a real job
        if render_preview(p["id"], render, max(0.0, dur * 0.35), min(7.0, dur - 1)):
            path = os.path.join(CARDS, f"{p['id']}.json")
            c = json.load(open(path)) if os.path.exists(path) else {k: v for k, v in cards[p["id"]].items() if k not in ("has_preview", "favorite", "preview_url")}
            c["preview"] = {"src": os.path.relpath(render, REPO), "t": round(max(0.0, dur * 0.35), 2), "dur": round(min(7.0, dur - 1), 2), "job": status.job_of(job)}
            c.pop("auto", None); json.dump(c, open(path, "w"), indent=1, ensure_ascii=False)
            print(f"menu: {p['id']} preview ← {status.job_of(job)}")

# ------------------------------------------------------------------------------------------------------------- picks
def jdir(job): return os.path.join(REPO, "projects", *status.job_of(job).split("/"))

def load_picks(job):
    try: return json.load(open(os.path.join(jdir(job), "style.json")))
    except Exception: return None

def cmd_need(job, slots):
    jd = jdir(job); S = load_picks(job) or {"slots": {}}
    for s in slots: S["slots"].setdefault(s, None)
    json.dump(S, open(os.path.join(jd, "style.json"), "w"), indent=1)
    status.stage(jd, "style", note="Pick a style: " + " and ".join({"long": "a long-form style", "shorts": "a shorts style"}[s] for s in slots))
    if os.environ.get("VE_STATUS_OPEN") != "0": subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", f"http://127.0.0.1:{status.PORT}/styles?job={status.job_of(job)}"],
                   capture_output=True)

def cmd_pick(job, slot, cid, by=None):
    import getpass; by = by or getpass.getuser()
    S = load_picks(job)
    if not S or slot not in S["slots"]: raise ValueError(f"{status.job_of(job)} has no '{slot}' style to pick (slots: {', '.join((S or {}).get('slots', {}))})")
    c = next((x for x in catalog() if x["id"] == cid), None)
    if not c: raise ValueError(f"no style card {cid!r}")
    S["slots"][slot] = {"id": c["id"], "name": c["name"], "preset": c.get("preset"), "pass1": c.get("pass1"), "pass2": c.get("pass2"),
                        "picked_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "by": by}
    json.dump(S, open(os.path.join(jdir(job), "style.json"), "w"), indent=1)
    left = [s for s, v in S["slots"].items() if not v]
    names = " / ".join(f"{s}: {v['name']}" for s, v in S["slots"].items() if v)
    if left: status.stage(jdir(job), "style", note=f"Picked {names}. Still to pick: {', '.join(left)}")
    else: status.stage(jdir(job), "cutting", note=f"Style picked ({names}). Next: pass 1")
    return S

def cmd_show(job):
    S = load_picks(job)
    if not S: print(f"{status.job_of(job)}: no style.json (job predates the Style Menu)"); return
    for slot, p in S["slots"].items():
        if not p: print(f"  {slot:6} NOT PICKED: nothing cuts until it is"); continue
        print(f"  {slot:6} {p['name']}  ({p.get('preset')})")
        print(f"         pass 1 pacing: {json.dumps(p['pass1'].get('pacing'))}")
        print(f"         pass 1 transitions: {', '.join(p['pass1'].get('transitions') or []) or '—'}")
        print(f"         pass 2 animations: {p['pass2'].get('animations')}  [{p['pass2'].get('engine')}]")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["list"]:
        for c in catalog(): print(f"  {'★' if c['favorite'] else ' '} {c['id']:22} {'/'.join(c['tabs']):10} {'preview' if c['has_preview'] else 'no preview':10} {c['line'][:70]}")
    elif a[:1] == ["previews"]: cmd_previews("--force" in a)
    elif a[:1] == ["autopreview"] and len(a) == 3: cmd_autopreview(a[1], a[2])
    elif a[:1] == ["need"] and len(a) >= 2: cmd_need(a[1], a[2:] or ["long", "shorts"])
    elif a[:1] == ["pick"] and len(a) == 4:
        try: cmd_pick(a[1], a[2], a[3]); cmd_show(a[1])
        except ValueError as e: sys.exit(f"menu: ✗ {e}")
    elif a[:1] == ["show"] and len(a) == 2: cmd_show(a[1])
    else: sys.exit(__doc__)
