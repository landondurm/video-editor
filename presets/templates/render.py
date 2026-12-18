#!/usr/bin/env python3
"""Motion-graphics template library — every template is styled ONLY by the editor default style
(presets/default-style.css + .json, written by workflows/style-picker/), so a new pick restyles all of them.

  render.py list [--json] [--category c]             the catalog (what the editor picks from)
  render.py comp <id> --out <hf-dir> [--slots s.json | --example] [--dur 5] [--canvas 16:9|9:16]
                 [--anchor a] [--name g3] [--fps 60000/1001] [--scale 1|2]
                                                     → <hf-dir>/compositions/<name>.html + fonts copied in
  render.py still <id> [--canvas] [--t s] [--out x.jpg]  a hold-frame still over real footage (headless Chrome)
  render.py check <id ...|all> [--lint]              static rules + both canvases build + (lint) hyperframes lint
  render.py render <hf-dir> [ids] [--fps]            render the part comps to alpha ProRes, all at once
  render.py gallery                                  stills for every template → gallery/index.html + CATALOG.md

A template is one file: presets/templates/<category>/<id>.py with META (see TEMPLATE_SPEC.md) and
build(s, u) -> (html, css, anim). The renderer owns placement, the entrance/exit of the root, the hard-kill and the
paused GSAP timeline; the template owns its own layout and its inner stamps."""
import argparse, glob, html as H, importlib.util, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
STYLE_CSS = os.path.join(REPO, "presets", "default-style.css"); STYLE_JSON = os.path.join(REPO, "presets", "default-style.json")
FONT_SRC = os.path.join(REPO, "assets", "fonts", "default-style")
FRAMES = {"16:9": [os.path.join(REPO, "workflows", "style-picker", "frames", f"f{i}.jpg") for i in (1, 2, 3)],
          "9:16": [os.path.join(HERE, "gallery", "frames", "v1.jpg")]}
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CATEGORIES = ["stats", "compare", "lists", "process", "text"]
SIZES = {"S": "small (≤ 520×320)", "M": "medium (≤ 700×480)", "L": "large (≤ 1000×640)",
         "strip": "wide strip / lower-third band", "column": "tall narrow column"}

# ---- canvases + anchors: where a template's box may sit. Everything stays title-safe / inside the short-form safe box
# and off the face: 16:9 callouts sit beside the speaker, 9:16 graphics live in the top half (y 200 → 880).
CANVAS = {"16:9": (1920, 1080), "9:16": (1080, 1920)}
def anchor_xy(anchor, canvas, w, h):
    W, Hh = CANVAS[canvas]
    if canvas == "16:9":
        return {"callout-r": (1800 - w, 150), "callout-l": (120, 150),
                "lower-third": (120, 950 - h), "lower-third-r": (1800 - w, 950 - h),
                "top-center": ((W - w) // 2, 110), "top-band": ((W - w) // 2, 110),
                "column-r": (1800 - w, 130), "column-l": (120, 130)}[anchor]
    zone = (200, 880)                                             # the 9:16 graphic band (top half, above the face)
    return {"top": ((W - w) // 2, zone[0] + max(0, (zone[1] - zone[0] - h) // 2)),
            "top-left": (90, zone[0] + 20)}[anchor]
def fit_scale(canvas, anchor, w, h):
    """9:16 boxes are scaled to fit the 900-wide × 680-tall top band (never into the 200/300 px bands), up to 1.35×."""
    if canvas == "9:16": return min(1.35, 900 / w, 680 / h)   # small pieces grow a little: a phone frame is narrow
    return 1.0

# ---- the style ----------------------------------------------------------------------------------------------------
def style():
    if not os.path.exists(STYLE_CSS): sys.exit("no presets/default-style.css — save a style in workflows/style-picker/ first")
    css = open(STYLE_CSS).read(); meta = json.load(open(STYLE_JSON))
    f, c = meta["font"], meta["card"]; bare = c["id"] == "bare"
    shadow = "0 2px 0 rgba(0,0,0,.55),0 3px 16px rgba(0,0,0,.7),0 0 40px rgba(0,0,0,.45)"
    util = f"""
/* ---- template utilities (render.py): use these, never raw colors or font names ---- */
.tpl{{position:absolute;box-sizing:border-box;font-family:var(--body-font),sans-serif;color:var(--txt);}}
.tpl *{{box-sizing:border-box;}}
.hf{{font-family:var(--head-font),sans-serif;font-weight:{f['headWeight']};letter-spacing:{f['track']}em;{'text-transform:uppercase;' if f['caps'] else ''}}}
.bf{{font-family:var(--body-font),sans-serif;font-weight:400;}}
.bb{{font-family:var(--body-font),sans-serif;font-weight:{f['bodyWeights'][1]};}}
.ts{{{'text-shadow:' + shadow + ';' if bare else ''}}}
.gs{{{'filter:drop-shadow(0 3px 10px rgba(0,0,0,.6)) drop-shadow(0 0 28px rgba(0,0,0,.35));' if bare else ''}}}
.surface{{padding:34px 40px 38px;{c['panel']}}}
.acc{{color:var(--accent);}} .acc2{{color:var(--accent2);}} .mut{{color:var(--muted);}} .pos{{color:var(--pos);}} .neg{{color:var(--neg);}}
"""
    if bare: util += ".mut{color:color-mix(in srgb,var(--txt) 82%,var(--muted));}\n"   # muted text over footage needs lift
    return css + util, meta

# ---- template loading ---------------------------------------------------------------------------------------------
def all_ids():
    out = {}
    for cat in CATEGORIES:
        for p in sorted(glob.glob(os.path.join(HERE, cat, "*.py"))):
            if not os.path.basename(p).startswith("_"): out[os.path.splitext(os.path.basename(p))[0]] = p
    return out
def load(tid):
    ids = all_ids(); path = tid if tid.endswith(".py") and os.path.exists(tid) else ids.get(tid)   # a path works too (drafts)
    if not path: sys.exit(f"unknown template '{tid}' (render.py list)")
    spec = importlib.util.spec_from_file_location("tpl_" + re.sub(r"\W", "_", os.path.basename(path)[:-3]), path); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m

class Ctx:
    """What build(s, u) gets. Selectors: prefix every id/class with u.id (e.g. f'#{u.id}-num') so comps never collide."""
    def __init__(self, uid, dur, fps, canvas):
        self.id, self.dur, self.canvas = uid, dur, canvas
        n, d = (fps.split("/") + ["1"])[:2]; self.fps = float(n) / float(d); self.F = 1 / self.fps
        self.grid = max(1, round(self.fps / 10))                  # posterized motion: ~10 fps steps at any base fps
        self.end = round(dur * self.fps)                          # last frame index of the comp
    def ease(self, frames): return f'steps({max(1, round(frames / self.grid))})'
    def f(self, n): return f"{n}*F"
    def stamp(self, sel, at, frm="{opacity:0, y:10}", to="{opacity:1, y:0}", frames=8):
        to = to[:-1].rstrip() + f", duration:{frames}*F, ease:\"{self.ease(frames)}\"}}"
        return f'tl.fromTo("{sel}", {frm}, {to}, {at}*F);\n'
    def set(self, sel, props, at): return f'tl.set("{sel}", {props}, {at}*F);\n'
    def tween(self, sel, props, at, frames):
        props = props[:-1].rstrip() + f", duration:{frames}*F, ease:\"{self.ease(frames)}\"}}"
        return f'tl.to("{sel}", {props}, {at}*F);\n'
    def count(self, sel, start, end, at, frames, fmt="{v}", decimals=0, group=True):
        """Count-up as discrete tl.set innerText on the step grid (onUpdate never fires on seek — see default-overlay-style)."""
        out, steps = [], max(1, frames // self.grid)
        for k in range(steps + 1):
            v = start + (end - start) * k / steps
            txt = fmt.replace("{v}", f"{v:,.{decimals}f}" if group else f"{v:.{decimals}f}")
            out.append(self.set(sel, "{innerText:" + json.dumps(txt) + "}", at + k * self.grid))
        return "".join(out)
    def esc(self, s): return H.escape(str(s))

# ---- comp assembly --------------------------------------------------------------------------------------------------
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"
def build_comp(tid, slots=None, dur=5.0, canvas="16:9", anchor=None, fps="60000/1001", scale=1, preview=None):
    m = load(tid); M = m.META; css_style, _ = style()
    if canvas not in M["canvas"]: sys.exit(f"{tid} does not support {canvas} (META canvas: {M['canvas']})")
    s = {k: v["example"] for k, v in M["slots"].items()}; s.update(slots or {})
    for k, v in s.items():
        mx = M["slots"].get(k, {}).get("max")
        if mx and isinstance(v, str) and len(v) > mx: print(f"⚠ {tid}: slot '{k}' is {len(v)} chars (max {mx}) — it may not fit", file=sys.stderr)
    dur = max(dur, M.get("min_dur", 2.5)); uid = re.sub(r"[^a-z0-9]", "", tid.lower())[:10] + "x"
    u = Ctx(uid, dur, fps, canvas); w, h = M["box"]
    anchor = anchor or M["anchors"][canvas][0]
    k = fit_scale(canvas, anchor, w, h); x, y = anchor_xy(anchor, canvas, round(w * k), round(h * k))
    inner, css, anim = m.build(s, u)
    W, Hh = CANVAS[canvas]; OW, OH = W * scale, Hh * scale
    bg = (f"background:#111 url('{preview['bg']}') center/cover;" if preview else "background:transparent;")
    seek = (f"\nwindow.__pv_t={preview['t']};tl.seek({preview['t']});" if preview else "")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"/>
<meta name="viewport" content="width={OW}, height={OH}"/>
<title>{tid}</title>
<script src="{GSAP}"></script>
<style>
body{{margin:0;{bg}}}
#root{{position:relative;width:{OW}px;height:{OH}px;overflow:hidden;}}
.clip{{position:absolute;inset:0;}}
.stage{{position:absolute;left:0;top:0;width:{W}px;height:{Hh}px;transform:scale({scale});transform-origin:0 0;}}
{css_style}
#{uid}{{left:{x:.0f}px;top:{y:.0f}px;width:{w}px;height:{h}px;transform:scale({k:.4f});transform-origin:0 0;}}
{css}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-width="{OW}" data-height="{OH}" data-duration="{dur:.4f}">
  <section id="{uid}-clip" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="1">
    <div class="stage">
      <div class="tpl" id="{uid}">
        <div id="{uid}-in">
{inner}
        </div>
      </div>
    </div>
  </section>
</div>
<script>
window.__timelines = window.__timelines || {{}};
const F = {u.F:.10f}, DUR = {dur:.4f};
const tl = gsap.timeline({{ paused: true }});
tl.fromTo("#{uid}-in", {{opacity:0, y:{M.get('enter_y', 24)}}}, {{opacity:1, y:0, duration:12*F, ease:"{u.ease(12)}"}}, 0);
{anim}
tl.to("#{uid}-in", {{opacity:0, y:-14, duration:14*F, ease:"{u.ease(14)}"}}, DUR-16*F);
tl.set("#{uid}-in", {{opacity:0}}, DUR-0.0005);
window.__timelines["main"] = tl;{seek}
</script>
</body></html>
""", M, dur

def copy_fonts(dst_dir):
    d = os.path.join(dst_dir, "assets", "fonts", "default-style"); os.makedirs(d, exist_ok=True)
    for p in glob.glob(os.path.join(FONT_SRC, "*.ttf")): shutil.copy2(p, d)

# ---- commands -------------------------------------------------------------------------------------------------------
def cmd_list(a):
    rows = []
    for tid in all_ids():
        M = load(tid).META
        if a.category and M["category"] != a.category: continue
        rows.append({k: M[k] for k in ("id", "name", "category", "size", "box", "canvas", "use_when", "min_dur")} | {"slots": {k: v.get("example") for k, v in M["slots"].items()}})
    if a.json: print(json.dumps(rows, indent=1)); return
    for r in rows: print(f"{r['category']:8} {r['id']:28} {r['size']:6} {r['box'][0]}×{r['box'][1]:<5} {r['use_when']}")
    print(f"\n{len(rows)} templates")

def cmd_comp(a):
    slots = json.load(open(a.slots)) if a.slots else {}
    doc, M, dur = build_comp(a.id, slots, a.dur, a.canvas, a.anchor, a.fps, a.scale)
    os.makedirs(os.path.join(a.out, "compositions"), exist_ok=True); copy_fonts(a.out)
    p = os.path.join(a.out, "compositions", f"{a.name or a.id}.html"); open(p, "w").write(doc)
    print(f"{p}  ({dur:.2f}s, {a.canvas})")

def still(tid, canvas="16:9", t=None, out=None, frame=0, slots=None):
    M = load(tid).META; t = t if t is not None else M.get("hold_t", min(3.5, M.get("min_dur", 2.5) + 1.2))
    dur = max(t + 1.0, M.get("min_dur", 2.5))
    os.makedirs(os.path.join(HERE, ".work"), exist_ok=True); work = tempfile.mkdtemp(prefix="tplstill-", dir=os.path.join(HERE, ".work"))
    bgs = FRAMES[canvas]; bg = bgs[frame % len(bgs)]
    shutil.copy2(bg, os.path.join(work, "bg.jpg")); copy_fonts(work)
    doc, _, _ = build_comp(tid, slots, dur, canvas, None, "60000/1001", 1, {"bg": "bg.jpg", "t": t})
    open(os.path.join(work, "index.html"), "w").write(doc)
    W, Hh = CANVAS[canvas]; png = os.path.join(work, "shot.png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={W},{Hh}",
                    f"--user-data-dir={os.path.join(work, 'chrome')}",                  # own profile: parallel stills don't collide
                    "--virtual-time-budget=5000", f"--screenshot={png}", "file://" + os.path.join(work, "index.html")],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = out or os.path.join(HERE, "gallery", f"{tid}{'' if canvas == '16:9' else '_916'}.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    vf = "scale=960:-2" if canvas == "16:9" else "scale=540:-2"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", png, "-vf", vf, "-q:v", "4", out], check=True)
    shutil.rmtree(work, ignore_errors=True); return out

def cmd_still(a): print(still(a.id, a.canvas, a.t, a.out, slots=json.load(open(a.slots)) if a.slots else None))

BANNED = [(r"#fff\b|#ffffff\b|\bwhite\b(?!-)", "pure white (motion-craft #1) — use var(--txt)"),
          (r"Math\.random|Date\.now|performance\.now|requestAnimationFrame", "non-deterministic (must be seek-safe)"),
          (r"onUpdate", "onUpdate never fires on seek — use u.count / tl.set"),
          (r"backdrop-filter", "backdrop-filter is invisible in an alpha render"),
          (r"(?<![&\w])#[0-9a-fA-F]{3,8}\b", "raw hex color — use the style tokens (var(--accent) …) so a new pick restyles it"),
          (r"font-family\s*:\s*['\"]?(?!var\()", "raw font-family — use .hf / .bf / .bb or var(--head-font)"),
          (r"purple|violet|#8b5cf6|#7c3aed", "no purple")]
REQ_META = ["id", "name", "category", "size", "box", "canvas", "anchors", "use_when", "min_dur", "slots"]
def check_one(tid, lint=False):
    errs = []; m = load(tid); M = m.META
    for k in REQ_META:
        if k not in M: errs.append(f"META missing '{k}'")
    if errs: return errs
    if M["id"] != os.path.basename(tid)[:-3] if tid.endswith(".py") else M["id"] != tid: errs.append(f"META id '{M['id']}' ≠ file name")
    if M["category"] not in CATEGORIES: errs.append(f"category must be one of {CATEGORIES}")
    if M["size"] not in SIZES: errs.append(f"size must be one of {list(SIZES)}")
    for k, v in M["slots"].items():
        if "example" not in v: errs.append(f"slot '{k}' has no example")
        elif v.get("max") and isinstance(v["example"], str) and len(v["example"]) > v["max"]: errs.append(f"slot '{k}' example longer than its max")
    for canvas in M["canvas"]:
        u = Ctx("chk", 5.0, "60000/1001", canvas); s = {k: v["example"] for k, v in M["slots"].items()}
        try: inner, css, anim = m.build(s, u)
        except Exception as e: errs.append(f"build({canvas}) raised {e!r}"); continue
        for pat, why in BANNED:
            for part, name in ((css, "css"), (inner, "html"), (anim, "anim")):
                if re.search(pat, part, re.I if "white" in pat or "purple" in pat else 0): errs.append(f"{name}: {why}")
        if "chk" not in anim and anim.strip(): errs.append("anim selectors must use the u.id prefix")
        if canvas not in M["anchors"]: errs.append(f"anchors has no list for {canvas}"); continue
        for anc in M["anchors"][canvas]:
            w, h = M["box"]; k = fit_scale(canvas, anc, w, h)
            try: x, y = anchor_xy(anc, canvas, round(w * k), round(h * k))
            except KeyError: errs.append(f"unknown anchor '{anc}' for {canvas}"); continue
            W, Hh = CANVAS[canvas]
            if canvas == "16:9" and (x < 110 or y < 100 or x + w > 1810 or y + h > 970): errs.append(f"{anc}: box leaves title-safe")
            if canvas == "9:16" and (y < 200 or y + h * k > 900): errs.append(f"{anc}: box leaves the 9:16 safe band")
    if lint and not errs:
        for canvas in M["canvas"]:
            os.makedirs(os.path.join(HERE, ".work"), exist_ok=True); work = tempfile.mkdtemp(prefix="tpllint-", dir=os.path.join(HERE, ".work")); copy_fonts(work)
            doc, _, _ = build_comp(tid, None, max(5.0, M["min_dur"]), canvas)
            open(os.path.join(work, "index.html"), "w").write(doc)
            r = subprocess.run(["npx", "hyperframes@0.7.92", "lint", work, "--json"], capture_output=True, text=True)
            try:
                found = json.loads(r.stdout[r.stdout.index("{"):]) if "{" in r.stdout else {}
                bad = [f for f in found.get("findings", []) if f.get("severity") == "error"]
                errs += [f"lint({canvas}): {f.get('message')}" for f in bad]
            except Exception: errs += [] if r.returncode == 0 else [f"lint({canvas}) failed: {r.stdout[-300:]} {r.stderr[-300:]}"]
            shutil.rmtree(work, ignore_errors=True)
    return errs

def cmd_check(a):
    ids = list(all_ids()) if a.ids == ["all"] else a.ids; bad = 0
    for tid in ids:
        e = check_one(tid, a.lint); bad += bool(e)
        print(("✓ " if not e else "✗ ") + tid + ("" if not e else "\n    " + "\n    ".join(e)))
    print(f"\n{len(ids) - bad}/{len(ids)} pass"); sys.exit(1 if bad else 0)

def cmd_render(a):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "workflows", "status")); import status
    with status.step(os.path.abspath(a.hf_dir), "render", "hf-render", label="Rendering graphics parts"):   # the job dashboard
        return _cmd_render(a)

def _cmd_render(a):
    if subprocess.run(["python3", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "workflows", "diskguard.py"), "--quiet"]).returncode: sys.exit("✗ not enough disk space (diskguard)")   # ≥ 30 GB free before rendering
    """Render a job's part comps to alpha ProRes, ALL AT ONCE. Each part is an independent HyperFrames
    render whose output doesn't depend on what else is running (frame-md5 verified against one-at-a-time
    renders), so the parts run concurrently instead of back to back.
    Worker count is PINNED (default 6), never auto: HyperFrames splits the frames into one range per worker
    and the first frame of a range can rasterize soft shadows a hair differently, so the pixels depend on
    the worker count (measured: 6 explicit == auto's usual 6, byte-identical; 2 differs by <=3/255). Auto
    calibration picks the count from the CURRENT machine load, so pinning also makes renders repeatable,
    and it skips the ~1.7 s calibration. --workers 0 = HyperFrames auto."""
    from concurrent.futures import ThreadPoolExecutor
    hfd = os.path.abspath(a.hf_dir); ids = a.ids or [os.path.splitext(os.path.basename(p))[0]
                                                      for p in sorted(glob.glob(os.path.join(hfd, "compositions", "*.html")))]
    os.makedirs(os.path.join(hfd, "renders", "parts"), exist_ok=True)
    def one(pid):
        r = subprocess.run(["npx", "hyperframes@0.7.92", "render", ".", "-c", f"compositions/{pid}.html",
                            "-o", f"renders/parts/{pid}.mov", "--format", "mov", "--fps", a.fps, "-q", "standard", "--quiet",
                            *(["--workers", str(a.workers)] if a.workers else [])],
                           cwd=hfd, capture_output=True, text=True)
        return pid, r.returncode, (r.stdout + r.stderr)[-1500:]
    bad = 0
    with ThreadPoolExecutor(max_workers=a.jobs or len(ids)) as ex:
        for pid, rc, log in ex.map(one, ids):
            print(f"{'✓' if rc == 0 else '✗'} {pid} → renders/parts/{pid}.mov", flush=True)
            if rc: bad += 1; print(log, file=sys.stderr)
    sys.exit(1 if bad else 0)

def cmd_gallery(a):
    rows = []
    for i, tid in enumerate(all_ids()):
        M = load(tid).META; shots = [os.path.basename(still(tid, "16:9", frame=i))] if "16:9" in M["canvas"] else []
        if "9:16" in M["canvas"]: shots.append(os.path.basename(still(tid, "9:16")))
        rows.append((M, shots)); print("still", tid, flush=True)
    cards = "\n".join(f"""<figure data-cat="{M['category']}"><div class="shots">{''.join(f'<img loading="lazy" src="{s}">' for s in shots)}</div>
<figcaption><b>{H.escape(M['name'])}</b> <code>{M['id']}</code> <span>{M['category']} · {M['size']} · {M['box'][0]}×{M['box'][1]} · {' '.join(M['canvas'])}</span><br>{H.escape(M['use_when'])}</figcaption></figure>""" for M, shots in rows)
    open(os.path.join(HERE, "gallery", "index.html"), "w").write(f"""<!doctype html><meta charset="utf-8"><title>Template Gallery</title>
<style>body{{margin:0;padding:20px;background:#101214;color:#e7e8ea;font:14px/1.45 system-ui,sans-serif}}h1{{font-size:18px}}
nav button{{background:#1b1e22;color:inherit;border:1px solid #2a2f36;border-radius:8px;padding:6px 12px;margin:0 6px 14px 0;cursor:pointer}}
nav button.on{{background:#e7e8ea;color:#111}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(480px,1fr));gap:16px}}
figure{{margin:0;background:#171a1e;border:1px solid #262a30;border-radius:10px;overflow:hidden}}.shots{{display:flex;gap:2px;background:#000;align-items:flex-start}}
.shots img{{display:block;min-width:0}}.shots img:first-child{{flex:16}}.shots img+img{{flex:5.06}}figcaption{{padding:10px 12px;color:#9aa0a8}}figcaption b{{color:#e7e8ea}}
code{{color:#e7e8ea;font-size:12px}}figcaption span{{float:right;font-size:12px}}</style>
<h1>Motion-graphics templates ({len(rows)}) · styled by presets/default-style.css</h1>
<nav>{''.join(f'<button data-c="{c}">{c}</button>' for c in ['all'] + CATEGORIES)}</nav><main>{cards}</main>
<script>document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{{document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('on',x===b));
document.querySelectorAll('figure').forEach(f=>f.style.display=(b.dataset.c==='all'||f.dataset.cat===b.dataset.c)?'':'none')}});document.querySelector('nav button').classList.add('on')</script>""")
    write_catalog(); print("gallery/index.html + CATALOG.md")

def write_catalog():
    lines = ["# Template catalog", "", "Generated by `render.py gallery` (do not hand-edit). Styled entirely by `presets/default-style.css`.",
             "Pick by `use_when`; fill the slots; `render.py comp <id> --slots s.json --out projects/<job>/hf-graphics`.", ""]
    for cat in CATEGORIES:
        rows = [load(t).META for t in all_ids() if load(t).META["category"] == cat]
        if not rows: continue
        lines += [f"## {cat} ({len(rows)})", "", "| id | size | box | canvas | use when | slots |", "|---|---|---|---|---|---|"]
        for M in rows:
            sl = ", ".join(f"`{k}`" + (f"≤{v['max']}" if v.get("max") else "") for k, v in M["slots"].items())
            lines.append(f"| `{M['id']}` | {M['size']} | {M['box'][0]}×{M['box'][1]} | {' '.join(M['canvas'])} | {M['use_when']} | {sl} |")
        lines.append("")
    open(os.path.join(HERE, "CATALOG.md"), "w").write("\n".join(lines))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("list"); p.add_argument("--json", action="store_true"); p.add_argument("--category"); p.set_defaults(fn=cmd_list)
    p = sp.add_parser("comp"); p.add_argument("id"); p.add_argument("--out", required=True); p.add_argument("--slots"); p.add_argument("--example", action="store_true")
    p.add_argument("--dur", type=float, default=5.0); p.add_argument("--canvas", default="16:9"); p.add_argument("--anchor"); p.add_argument("--name")
    p.add_argument("--fps", default="60000/1001"); p.add_argument("--scale", type=int, default=1); p.set_defaults(fn=cmd_comp)
    p = sp.add_parser("still"); p.add_argument("id"); p.add_argument("--canvas", default="16:9"); p.add_argument("--t", type=float); p.add_argument("--out"); p.add_argument("--slots"); p.set_defaults(fn=cmd_still)
    p = sp.add_parser("check"); p.add_argument("ids", nargs="+"); p.add_argument("--lint", action="store_true"); p.set_defaults(fn=cmd_check)
    p = sp.add_parser("render"); p.add_argument("hf_dir"); p.add_argument("ids", nargs="*"); p.add_argument("--fps", default="60000/1001")
    p.add_argument("--jobs", type=int, default=0, help="max parts at once (default: all)")
    p.add_argument("--workers", type=int, default=6, help="Chrome workers per part, pinned (0 = HyperFrames auto)"); p.set_defaults(fn=cmd_render)
    p = sp.add_parser("gallery"); p.set_defaults(fn=cmd_gallery)
    a = ap.parse_args(); a.fn(a)
