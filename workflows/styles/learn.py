#!/usr/bin/env python3
"""learn.py — "Learn a style": a video link in, a new Style Menu preset out, only after the user approves it (user, 2026-12-20).

  python3 workflows/styles/learn.py watch <name> <url> [<url> …]   download, /watch it, measure it, draft the preset
  python3 workflows/styles/learn.py preview <name>                 render the draft on a real past job, show it on the menu
  python3 workflows/styles/learn.py approve <name>                 promote the draft → presets/styles/<name> + its menu card
  python3 workflows/styles/learn.py discard <name>                 drop the draft (the reference stays in references/<name>/)
  python3 workflows/styles/learn.py list                           drafts and their state

watch:
  1. the link goes in references/<name>/links.txt; references/fetch.sh downloads it (current yt-dlp, one at a time, stops
     on a refusal). The video stays on this machine (references/*/*.mp4 is gitignored).
  2. /watch (the claude-video plugin, ~/.claude/plugins/cache/claude-video/watch/) reads it: scene-aware frames (balanced,
     cap 100) + the transcript, with the editing-style question → references/<name>/watch/report.md. With a GEMINI_API_KEY
     set up in /watch, Gemini watches the whole video WITH its audio and answers the question instead.
  3. references/analyze.py measures it: cut pace (scene cuts → shot lengths, cuts/min), punch-ins at cuts + push-ins
     (face size), caption position/size/case/colour (OCR), hard cut vs dissolve, music bed + SFX hits/min, grade.
  4. presets/styles/_drafts/<name>/: params.json seeded from the measurements (captions, zoom, music, SFX; never the
     reference's grade), measured.json, and breakdown.md with every measured number. CLAUDE then writes the by-eye parts
     from the /watch frames (caption font look, graphics, transitions, what makes it this style) into breakdown.md +
     STYLE.md + card.json (name, one line, tabs, pass1/pass2) and tunes params.json.
preview: presets/styles/apply.py renders the draft on the same real job clip every style demo uses
  (projects/hey-cleaners-most-website/styles/base.mp4, a real past job) → _drafts/<name>/preview.mp4; the draft then shows
  at the top of the Style Menu (Drafts) with its breakdown and an Approve button. Nothing is a preset until approved.
approve (the menu's button, or here): _drafts/<name> → presets/styles/<name>/ (STYLE.md, params.json, breakdown.md),
  presets/menu/<name>.json with the preview, and the preview loop on the menu. Its card shows up on the Style Menu."""
import glob, json, os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
DRAFTS = os.path.join(REPO, "presets", "styles", "_drafts"); REFS = os.path.join(REPO, "references")
BASE = {"clip": "projects/hey-cleaners-most-website/styles/base.mp4", "words": "projects/hey-cleaners-most-website/styles/words.json",
        "job": "hey-cleaners-most-website"}
QUESTION = ("Break down this video's EDITING STYLE so another editor could copy it: cut pace (cuts per minute, shot lengths), "
            "transitions (hard cuts, whips, zooms, dissolves), the caption look (font feel, size, case, colour, box/stroke, "
            "position, words per caption, animation), graphics and b-roll (what kind, how often, how they move), zooms and "
            "punch-ins, music (bed or not, style, level) and sound effects (which, how often, on what). Give timestamps.")
sys.path.insert(0, HERE); import menu

def watch_script():
    c = sorted(glob.glob(os.path.expanduser("~/.claude/plugins/cache/claude-video/watch/*/skills/watch/scripts/watch.py")))
    if not c: sys.exit("learn: ✗ the /watch plugin isn't installed (claude plugin install watch@claude-video)")
    return c[-1]

def seed_params(v):
    """params.json for apply.py from ONE measured video (analysis/style.json videos[0])"""
    cap, aud = v.get("captions") or {}, v.get("audio") or {}
    feats = set(v.get("features") or [])
    boxless = any("without a box" in f for f in feats)
    upper = (cap.get("uppercase_share") or 0) > 0.6
    th = cap.get("text_height_frac_median") or 0.035
    shot = (v.get("shot_s") or {}); punch = [x for x in (v.get("punch_ratio_at_cuts") or []) if isinstance(x, (int, float))]
    big = sorted(punch)[len(punch) // 2] if punch else 1.0
    c = {"font": "assets/fonts/Inter[opsz,wght].ttf" if os.path.exists(os.path.join(REPO, "assets/fonts/Inter[opsz,wght].ttf"))
         else "assets/fonts/Montserrat[wght].ttf", "wght": 800, "size": int(round(th * 1920)),
         "case": "upper" if upper else "as-is", "words_per_caption": max(1, int(round(cap.get("words_per_line_median") or 3))),
         "y": round(cap.get("y_center_median") or 0.62, 3), "fill": [int(x) for x in (cap.get("text_rgb_median") or [255, 255, 255])],
         "max_width": 0.8, "pop": 0.06}
    if boxless: c.update(shadow=True, shadow_dy=4, shadow_blur=6, shadow_alpha=0.7)
    else: c["box"] = [int(x) for x in (cap.get("backing_rgb_median") or [20, 20, 20])]
    hits = aud.get("transient_hits_per_min") or 0
    return {"_built_from": f"learn.py: measured from 1 reference ({v.get('video')}); by-eye parts to be set by Claude from the /watch frames",
            "_check_by_eye": ["captions.font", "captions.size", "captions.box (OCR reads dark clothing behind shadowed text as a box)", "zoom.punch"],
            "captions": c,
            "zoom": {"punch": [1.0, round(max(big, 1.08), 2)] if big >= 1.03 else [1.0, 1.0],
                     "timer_s": round(max(1.5, (shot.get("p75") or 2.0) * 1.5), 2), "anchor_y": 0.36},
            "grade": {}, "sfx": ({"on": "cut", "kind": "whoosh", "db": -22} if hits >= 20 else {}),
            "music": {"bed": bool(aud.get("music_bed_likely")), "track": None}}

def breakdown(name, url, v, watch_md):
    a = v.get("audio") or {}; cap = v.get("captions") or {}; s = v.get("shot_s") or {}
    punch = [x for x in (v.get("punch_ratio_at_cuts") or []) if isinstance(x, (int, float))]
    return f"""# {name}: style breakdown (DRAFT, not a preset until approved)

Reference: {url} · {v.get('duration_s')} s · {v.get('size', ['?', '?'])[0]}×{v.get('size', ['?', '?'])[1]} · {v.get('fps')} fps
Watched with /watch ({'Gemini, with audio' if 'Answer (from Gemini)' in watch_md else 'local engine: frames + transcript, Claude reads the frames; no audio understanding'}): `references/{name}/watch/report.md`
Measured with references/analyze.py: `references/{name}/analysis/style.json`

## Measured
| | |
|---|---|
| Cut pace | **{v.get('cuts_per_min')} cuts/min** ({v.get('cuts')} cuts); shots median {s.get('median')} s (p25 {s.get('p25')}, p75 {s.get('p75')}) |
| Transitions | {', '.join(f'{k}: {n}' for k, n in (v.get('transitions') or {}).items()) or '—'} |
| Zooms | punch at cuts (face-size ratio) median {sorted(punch)[len(punch) // 2] if punch else '—'} over {len(punch)} cuts; push-in inside shots {v.get('push_per_s_in_shots')} /s |
| Framing | face on screen {round((v.get('face_on_screen_share') or 0) * 100)} % · face height {round((v.get('face_height_share') or 0) * 100)} % of frame |
| Captions | centre y {cap.get('y_center_median')} · text height {cap.get('text_height_frac_median')} of frame · {cap.get('words_per_line_median')} words/line · {round((cap.get('uppercase_share') or 0) * 100)} % caps · text rgb {cap.get('text_rgb_median')} · backing rgb {cap.get('backing_rgb_median')} |
| Music | bed under pauses: {'likely' if a.get('music_bed_likely') else 'not detected'} (pause level {a.get('gap_to_speech_db')} dB under speech) |
| SFX | {a.get('transient_hits_per_min')} transient hits/min (sound effects or hard consonants: confirm by ear / Gemini) |
| Loudness | {a.get('lufs')} LUFS |
| Detected | {'; '.join(v.get('features') or [])} |

## By eye (Claude, from the /watch frames) — TO WRITE
- Caption look (font feel, animation):
- Graphics and b-roll:
- Transitions beyond hard cuts:
- What makes it this style (the 3 things to copy):
- Music and SFX character:
"""

def cmd_watch(name, urls):
    if not name.replace("-", "").isalnum() or name != name.lower(): sys.exit("learn: ✗ name: lowercase kebab-case (e.g. punchy-coach)")
    if os.path.isdir(os.path.join(REPO, "presets", "styles", name)): sys.exit(f"learn: ✗ presets/styles/{name} already exists")
    R = os.path.join(REFS, name); D = os.path.join(DRAFTS, name); os.makedirs(R, exist_ok=True); os.makedirs(D, exist_ok=True)
    lp = os.path.join(R, "links.txt"); have = open(lp).read().split() if os.path.exists(lp) else []
    with open(lp, "a") as f:
        for u in urls:
            if u not in have: f.write(u + "\n")
    print("learn: 1/3 downloading (references/fetch.sh) …", flush=True)
    if subprocess.run(["bash", os.path.join(REFS, "fetch.sh"), name], cwd=REPO).returncode: sys.exit("learn: ✗ download failed (see above)")
    vids = sorted(f for f in glob.glob(os.path.join(R, "*")) if f.lower().endswith((".mp4", ".mov", ".m4v", ".webm")))
    if not vids: sys.exit("learn: ✗ nothing downloaded")
    print("learn: 2/3 watching with /watch …", flush=True)
    W = os.path.join(R, "watch"); os.makedirs(W, exist_ok=True); reports = []
    for v in vids:
        r = subprocess.run([sys.executable, watch_script(), v, "--question", QUESTION, "--detail", "balanced", "--resolution", "768"],
                           capture_output=True, text=True, cwd=W)
        out = r.stdout + ("\n" + r.stderr if r.returncode else "")
        m = re.search(r"Frames live at: `([^`]+)`", out)                  # /watch writes frames to the system temp dir:
        if m and os.path.isdir(m.group(1)):                               # keep them with the reference (temp gets wiped)
            keep = os.path.join(W, "frames-" + os.path.splitext(os.path.basename(v))[0])
            shutil.rmtree(keep, ignore_errors=True); shutil.copytree(m.group(1), keep); out = out.replace(m.group(1), keep)
        open(os.path.join(W, os.path.splitext(os.path.basename(v))[0] + ".md"), "w").write(out); reports.append(out)
    open(os.path.join(W, "report.md"), "w").write("\n\n---\n\n".join(reports))
    print("learn: 3/3 measuring (references/analyze.py) …", flush=True)
    if subprocess.run(["uv", "run", "-q", os.path.join(REFS, "analyze.py"), R], cwd=REPO).returncode: sys.exit("learn: ✗ analysis failed")
    st = json.load(open(os.path.join(R, "analysis", "style.json"))); v = st["videos"][0]
    json.dump(v, open(os.path.join(D, "measured.json"), "w"), indent=1)
    json.dump(seed_params(v), open(os.path.join(D, "params.json"), "w"), indent=1)
    open(os.path.join(D, "breakdown.md"), "w").write(breakdown(name, urls[0], v, reports[0]))
    tall = (v.get("size") or [9, 16])[1] > (v.get("size") or [9, 16])[0]
    json.dump({"id": name, "name": name.replace("-", " ").title(), "tabs": ["short"] if tall else ["long"], "line": "TO WRITE: what it looks like + when to use it.",
               "preset": f"presets/styles/{name}", "learned_from": urls,
               "pass1": {"pacing": {"cuts": f"{v.get('cuts_per_min')} cuts/min, shots ~{(v.get('shot_s') or {}).get('median')} s", "pause_cut_s": 0.3 if (v.get('cuts_per_min') or 0) > 20 else 0.5},
                         "transitions": [f"{k}" for k in (v.get("transitions") or {"cut": 1})]},
               "pass2": {"animations": "captions + zoom pattern from params.json (presets/styles/apply.py); graphics: see STYLE.md", "engine": f"presets/styles/apply.py {name}"}},
              open(os.path.join(D, "card.json"), "w"), indent=1)
    json.dump({"state": "watched", "urls": urls, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}, open(os.path.join(D, "draft.json"), "w"))
    frames = sorted(glob.glob(os.path.join(R, "watch", "**", "*.jpg"), recursive=True))
    print(f"learn: ✓ drafted presets/styles/_drafts/{name}/ (params seeded from the measurements)\n"
          f"  NEXT (Claude): read references/{name}/watch/report.md and its frames ({len(frames)} found) + references/{name}/analysis/*-sheet.jpg,\n"
          f"  fill the by-eye half of breakdown.md, write STYLE.md + card.json, tune params.json, then: learn.py preview {name}")

def cmd_preview(name):
    D = os.path.join(DRAFTS, name)
    if not os.path.isdir(D): sys.exit(f"learn: ✗ no draft {name}")
    for f in ("STYLE.md", "card.json", "params.json"):
        if not os.path.exists(os.path.join(D, f)): sys.exit(f"learn: ✗ write _drafts/{name}/{f} first")
    if "TO WRITE" in open(os.path.join(D, "card.json")).read(): sys.exit("learn: ✗ card.json still says TO WRITE")
    out = os.path.join(D, "preview.mp4")
    r = subprocess.run(["uv", "run", "-q", os.path.join(REPO, "presets", "styles", "apply.py"), f"_drafts/{name}",
                        os.path.join(REPO, BASE["clip"]), os.path.join(REPO, BASE["words"]), out], cwd=REPO)
    if r.returncode or not os.path.exists(out): sys.exit("learn: ✗ preview render failed (above)")
    d = json.load(open(os.path.join(D, "draft.json"))); d.update(state="preview", preview_from=BASE["job"], previewed_at=time.strftime("%Y-%m-%dT%H:%M:%S"))
    json.dump(d, open(os.path.join(D, "draft.json"), "w"))
    print(f"learn: ✓ preview on {BASE['job']} → {out}\n  shown on the Style Menu (Drafts): http://127.0.0.1:8840/styles  — approve there or: learn.py approve {name}")
    if os.environ.get("VE_STATUS_OPEN") != "0": subprocess.run(["open", "http://127.0.0.1:8840/styles#drafts"], capture_output=True)

def cmd_approve(name, by=None):
    import getpass; by = by or getpass.getuser()
    D = os.path.join(DRAFTS, name); P = os.path.join(REPO, "presets", "styles", name)
    if not os.path.exists(os.path.join(D, "preview.mp4")): raise ValueError(f"draft {name} has no preview yet (learn.py preview {name})")
    if os.path.exists(P): raise ValueError(f"presets/styles/{name} already exists")
    os.makedirs(P)
    for f in ("STYLE.md", "params.json", "breakdown.md", "measured.json"):
        if os.path.exists(os.path.join(D, f)): shutil.copy2(os.path.join(D, f), os.path.join(P, f))
    card = json.load(open(os.path.join(D, "card.json")))
    card["preview"] = {"src": f"presets/styles/{name}/preview.mp4", "t": 0.0, "dur": 7, "job": BASE["job"]}
    shutil.copy2(os.path.join(D, "preview.mp4"), os.path.join(P, "preview.mp4"))
    card["approved"] = {"by": by, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    json.dump(card, open(os.path.join(REPO, "presets", "menu", f"{name}.json"), "w"), indent=1, ensure_ascii=False)
    menu.render_preview(name, os.path.join(P, "preview.mp4"), 0.0, 7)
    shutil.rmtree(D)
    return card

def drafts():
    out = []
    if not os.path.isdir(DRAFTS): return out
    for n in sorted(os.listdir(DRAFTS)):
        D = os.path.join(DRAFTS, n)
        if not os.path.isdir(D): continue
        try: d = json.load(open(os.path.join(D, "draft.json")))
        except Exception: d = {}
        try: card = json.load(open(os.path.join(D, "card.json")))
        except Exception: card = {}
        bd = open(os.path.join(D, "breakdown.md"), encoding="utf-8").read() if os.path.exists(os.path.join(D, "breakdown.md")) else ""
        out.append({"id": n, "state": d.get("state"), "urls": d.get("urls", []), "name": card.get("name", n), "line": card.get("line", ""),
                    "tabs": card.get("tabs", []), "breakdown": bd, "has_preview": os.path.exists(os.path.join(D, "preview.mp4")),
                    "preview_from": d.get("preview_from")})
    return out

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["watch"] and len(a) >= 3: cmd_watch(a[1], a[2:])
    elif a[:1] == ["preview"] and len(a) == 2: cmd_preview(a[1])
    elif a[:1] == ["approve"] and len(a) == 2:
        try: c = cmd_approve(a[1]); print(f"learn: ✓ {a[1]} is a preset: presets/styles/{a[1]}/ + its card on the Style Menu ({'/'.join(c['tabs'])})")
        except ValueError as e: sys.exit(f"learn: ✗ {e}")
    elif a[:1] == ["discard"] and len(a) == 2: shutil.rmtree(os.path.join(DRAFTS, a[1]), ignore_errors=True); print(f"learn: draft {a[1]} discarded")
    elif a[:1] == ["list"]:
        for d in drafts(): print(f"  {d['id']:20} {d['state'] or '?':9} {'preview' if d['has_preview'] else '':8} {', '.join(d['urls'])}")
    else: sys.exit(__doc__)
