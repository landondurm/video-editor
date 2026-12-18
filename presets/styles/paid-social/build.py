#!/usr/bin/env python3
"""build.py — the paid-social style (presets/styles/paid-social/STYLE.md) as one HyperFrames composition per job.

  python3 presets/styles/paid-social/build.py build  <plan.json>            → <job>/styles/paid-social/ (index.html, assets, sfx.json)
  python3 presets/styles/paid-social/build.py stills <plan.json> [t,t,…]    → …/stills/*.png + stills/sheet.jpg (no video render)
  python3 presets/styles/paid-social/build.py render <plan.json>            → <job>/outputs/<job>.paid-social.mp4 (voice + SFX mixed)
  python3 presets/styles/paid-social/build.py mix    <plan.json>            → redo only the audio mix over the existing renders/silent.mp4

plan.json (paths relative to the job folder):
  {"base": "outputs/<job>.mp4", "words": "outputs/<job>.transcript.json",
   "face": {"cx": 572, "cy": 778, "h": 285},          1080×1920 coords (workflows/face-frame.py: center / box height ÷ 2 for 4K)
   "fps": "30000/1001",
   "accent": ["weeks", "hour"],                       optional: the one accent word per caption phrase (else: a number, else the longest)
   "beats": [{"t0": 0, "t1": 2.05, "move": "punch", "why": "…", …move params}, …]}
  cards: each card is a capture ("img") or, when there's none, a text face ("text" + optional "icon" glyph)
  "layout": {…} overrides params.json layout for this plan (e.g. a tight close-up: punch_scale 1.12, split_face_y 560)

Moves (params in STYLE.md "Moves"): punch · count · phone · cards · steps · stack, plus a "stamp" on any split beat.
Layout follows the move: punch = full-frame face punch-in, stack = layer-stack outro, everything else = SPLIT (dark glow panel
on top, talking head in the bottom panel, never covered). Every pop/entrance writes an SFX event; render mixes them under the voice.
Nothing here reads or writes any other preset."""
import html as H, json, math, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CMD, PLAN = sys.argv[1], os.path.abspath(sys.argv[2])
P = json.load(open(PLAN)); JOB = os.path.abspath(P.get("job") or os.path.dirname(os.path.dirname(os.path.dirname(PLAN))))
J = lambda p: p if os.path.isabs(p) else os.path.join(JOB, p)
OUT = os.path.join(JOB, "styles", "paid-social"); NAME = os.path.basename(JOB)
S = json.load(open(os.path.join(HERE, "params.json")))
W, HH, SEAM = 1080, 1920, S["layout"]["seam_y"]
FPS = P.get("fps", "30000/1001")

def probe_dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                capture_output=True, text=True).stdout)

# ---------------------------------------------------------------- words → caption phrases (one accent each)
WORDS = [dict(w) for w in json.load(open(J(P["words"])))["words"] if w.get("type", "word") == "word"]
for src, dst in P.get("join", []):                                 # brand fixes the transcript missed: "First gen" → "FirstGen"
    pat = src.lower().split(); i = 0
    while i <= len(WORDS) - len(pat):
        if [re.sub(r"[^\w]", "", w["text"]).lower() for w in WORDS[i:i + len(pat)]] == pat:
            tail = re.sub(r"^[\w']+", "", WORDS[i + len(pat) - 1]["text"])
            WORDS[i:i + len(pat)] = [{**WORDS[i], "text": dst + tail, "end": WORDS[i + len(pat) - 1]["end"]}]
        i += 1
STOP = set("a an and the to of in on for is it you your i we our be at as or so but that this with are was".split())
def phrases():
    out, cur = [], []
    for i, w in enumerate(WORDS):
        if cur and (len(cur) == S["captions"]["max_words"] or w["start"] - WORDS[cur[-1]]["end"] > 0.35
                    or re.search(r"[.,!?;:]$", WORDS[cur[-1]]["text"])):
            out.append(cur); cur = []
        cur.append(i)
    if cur: out.append(cur)
    acc = [a.lower() for a in P.get("accent", [])]
    res = []
    for ph in out:
        txt = [re.sub(r"[^\w$%'-]", "", WORDS[i]["text"]).lower() for i in ph]
        pick = next((k for k, t in enumerate(txt) if t in acc), None)
        if pick is None: pick = next((k for k, t in enumerate(txt) if re.search(r"\d|^(one|two|three|four|five|six|seven|eight|nine|ten)$", t)), None)
        if pick is None:
            cand = [k for k, t in enumerate(txt) if t not in STOP]
            pick = max(cand, key=lambda k: len(txt[k])) if cand else None
        res.append((ph, pick))
    return res

# ---------------------------------------------------------------- camera geometry per layout (1080 coords of the base)
F = {"cx": 540, "cy": 760, "h": 300, **P.get("face", {})}
def cam_tf(layout):
    """(box_top, box_h, scale, tx, ty) — the video is laid out 1080×1920 at (tx,ty) scaled by `scale` inside the cam box"""
    L = {**S["layout"], **P.get("layout", {})}            # a plan may re-tune framing for tighter footage (punch_scale, *_face_y)
    if layout == "split":
        top, h = SEAM, HH - SEAM; sc = L["split_scale"]; fy = L["split_face_y"]
    else:
        top, h = 0, HH; sc = L["punch_scale"]; fy = L["punch_face_y"]
    tx = min(0, max(W - sc * W, W / 2 - sc * F["cx"])); ty = min(0, max(h - sc * HH, fy - sc * F["cy"]))
    return top, h, sc, tx, ty
def layout_of(b): return {"punch": "full", "stack": "stack"}.get(b["move"], "split")

# ---------------------------------------------------------------- moves → (html, js) at absolute time
SFX = []
def sfx(t, name, gain=None): SFX.append({"t": round(t, 3), "sfx": name, "gain": gain if gain is not None else S["sfx"]["gain"][name]})
def esc(s): return H.escape(str(s))
def pop(sel, t, scale=0.6, dur=0.32, sound="pop", **extra):
    if sound: sfx(t, sound)
    return f'tl.fromTo("{sel}",{{scale:{scale},autoAlpha:0}},{{scale:1,autoAlpha:1,duration:{dur},ease:"back.out(2.2)"}},{t:.3f});'

def asset(p):
    """copy a job image into the comp's assets/ and return its relative src"""
    src = J(p); os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    dst = os.path.join(OUT, "assets", os.path.basename(src)); shutil.copy(src, dst); return "assets/" + os.path.basename(src)

def m_punch(i, b):
    t0, t1 = b["t0"], b["t1"]; h, js = [], []
    if b.get("pill"):
        n, ttl = b["pill"]
        h.append(f'<div class="pill" id="b{i}-pill"><span class="n">{esc(n)}</span><span class="t">{esc(ttl)}</span><i class="ul"></i><i class="sheen"></i></div>')
        js.append(pop(f"#b{i}-pill", t0 + 0.12, 0.5, 0.4))
        js.append(f'tl.fromTo("#b{i}-pill .ul",{{scaleX:0}},{{scaleX:1,duration:.5,ease:"power3.out"}},{t0 + .45:.3f});')
        js.append(f'tl.fromTo("#b{i}-pill .sheen",{{xPercent:-160}},{{xPercent:260,duration:.9,ease:"power2.inOut",repeat:{max(0, int((t1 - t0 - .6) / 2) - 1)},repeatDelay:1.1}},{t0 + .55:.3f});')
        js.append(f'tl.to("#b{i}-pill",{{y:-10,duration:{t1 - t0 - 0.6:.2f},ease:"sine.inOut"}},{t0 + 0.55:.3f});')
    if b.get("rec"):
        h.append(f'<div class="rec" id="b{i}-rec"><i class="c tl"></i><i class="c tr"></i><i class="c bl"></i><i class="c br"></i>'
                 f'<span class="r"><b></b>REC <em id="b{i}-tc">00:00:00</em></span><span class="q">4K · 30</span></div>')
        js.append(f'tl.fromTo("#b{i}-rec",{{scale:1.08,autoAlpha:0}},{{scale:1,autoAlpha:1,duration:.3,ease:"power3.out"}},{t0 + .05:.3f});')
        js.append(f'(()=>{{const o={{v:0}};tl.to(o,{{v:{t1 - t0:.2f},duration:{t1 - t0:.2f},ease:"none",onUpdate:()=>{{const s=Math.floor(o.v);'
                  f'document.getElementById("b{i}-tc").textContent="00:00:"+String(12+s).padStart(2,"0")}}}},{t0:.3f})}})();')
        js.append(f'tl.to("#b{i}-rec .r b",{{opacity:.15,duration:.5,repeat:{int((t1 - t0) / .5)},yoyo:true,ease:"steps(1)"}},{t0:.3f});')
    return h, js

def m_count(i, b):
    t0, t1 = b["t0"], b["t1"]; at = b.get("at", t0 + 0.2); d = b.get("dur", 0.9)
    longest = len(f'{b.get("prefix", "")}{int(b["to"]):,}{b.get("suffix", "")}')    # fit the final value inside the ring
    fs = min(170, int(170 * 6 / max(6, longest)))
    big = f'<div class="big" id="b{i}-n" style="font-size:{fs}px">{esc(b.get("prefix", ""))}<span id="b{i}-v">{b.get("from", 0)}</span>{esc(b.get("suffix", ""))}</div>'
    lab = f'<div class="lab" id="b{i}-l">{esc(b.get("label", ""))}</div>'
    chips = "".join(f'<div class="tile" id="b{i}-c{k}"><span class="ic">{esc(c.get("icon", ""))}</span><span>{esc(c["text"])}</span></div>'
                    for k, c in enumerate(b.get("chips", [])))
    dots = "".join(f'<i class="pt" id="b{i}-d{q}"></i>' for q in range(10))
    h = [f'<svg class="cring" viewBox="0 0 600 600"><circle cx="300" cy="300" r="270" class="tr"/><circle cx="300" cy="300" r="270" class="fg" id="b{i}-cr"/></svg>'
         f'<div class="burst" id="b{i}-bu">{dots}</div><div class="stat">{big}{lab}</div>' + (f'<div class="tiles">{chips}</div>' if chips else "")]
    js = [pop(f"#b{i}-n", at - 0.1, 0.7, 0.3, "whoosh"),
          f'(()=>{{const o={{v:{b.get("from", 0)}}};tl.to(o,{{v:{b["to"]},duration:{d},ease:"power2.out",onUpdate:()=>{{'
          f'document.getElementById("b{i}-v").textContent=Math.round(o.v).toLocaleString("en-US")}}}},{at:.3f})}})();']
    steps = max(1, min(12, int(abs(b["to"] - b.get("from", 0)))))
    for k in range(steps): sfx(at + d * (1 - (1 - (k + 1) / steps) ** 0.5) - 0.02, "tick")
    js.append(f'tl.fromTo("#b{i}-l",{{y:24,autoAlpha:0}},{{y:0,autoAlpha:1,duration:.35,ease:"power3.out"}},{b.get("label_at", at + .25):.3f});')
    js.append(f'tl.fromTo("#b{i}-cr",{{strokeDashoffset:1697}},{{strokeDashoffset:0,duration:{d + .1:.2f},ease:"power2.out"}},{at:.3f});')
    js.append(f'tl.to(".cring",{{rotation:90,duration:{max(.5, t1 - t0):.2f},ease:"none"}},{t0:.3f});')
    for q in range(10):
        ang = q / 10 * 6.2832
        js.append(f'tl.fromTo("#b{i}-d{q}",{{x:0,y:0,autoAlpha:1,scale:1}},{{x:{math.cos(ang) * 330:.0f},y:{math.sin(ang) * 330:.0f},autoAlpha:0,scale:.3,duration:.7,ease:"power3.out",immediateRender:false}},{at + d:.3f});')
    for k, c in enumerate(b.get("chips", [])): js.append(pop(f"#b{i}-c{k}", c["at"]))
    js.append(f'tl.to("#b{i}-n",{{scale:1.04,duration:{max(.3, t1 - at - d):.2f},ease:"sine.inOut"}},{at + d:.3f});')
    return h, js

def m_phone(i, b):
    t0, t1 = b["t0"], b["t1"]; src = asset(b["img"])
    h = [f'<div class="phone3d" id="b{i}-ph"><div class="phone"><div class="notch"></div><div class="scr"><img id="b{i}-img" src="{src}"></div></div></div>']
    js = [f'tl.fromTo("#b{i}-ph",{{y:260,rotationY:-38,rotationX:18,autoAlpha:0}},{{y:0,rotationY:-16,rotationX:8,autoAlpha:1,duration:.55,ease:"power3.out"}},{t0 + .05:.3f});',
          f'tl.to("#b{i}-ph",{{rotationY:-6,rotationX:4,duration:{t1 - t0 - .6:.2f},ease:"sine.inOut"}},{t0 + .6:.3f});',
          f'tl.to("#b{i}-img",{{yPercent:-{b.get("scroll", 38)},duration:{t1 - t0 - .9:.2f},ease:"power1.inOut"}},{t0 + .7:.3f});']
    sfx(t0 + .05, "whoosh")
    for k, tg in enumerate(b.get("tags", [])):
        h.append(f'<div class="tag tag-l" id="b{i}-t{k}" style="top:{tg.get("y", 300 + 170 * k)}px">{esc(tg["text"])}</div>')
        js.append(pop(f"#b{i}-t{k}", tg["at"]))
    return h, js

def m_cards(i, b):
    t0, t1 = b["t0"], b["t1"]; cards = b["cards"]; n = len(cards); h, js = [], []
    for k, c in enumerate(cards):
        off = (k - (n - 1) / 2) * min(460, 900 / max(1, n - 1)) / 330
        words = "".join(f'<i class="w">{esc(w)}</i> ' for w in str(c.get("text", "")).split())
        face = (f'<img src="{asset(c["img"])}">' if c.get("img") else            # no capture: a text face (icon + word)
                f'<div class="face"><span class="ic">{esc(c.get("icon", ""))}</span><b>{words}</b></div>')
        h.append(f'<div class="card3d" id="b{i}-k{k}">{face}<i class="sheen"></i>' + (f'<div class="cl">{esc(c["label"])}</div>' if c.get("label") else "") + '</div>'
                 f'<div class="ring" id="b{i}-r{k}" style="left:{540 + off * 330:.0f}px;top:530px"></div>')
        js.append(f'tl.fromTo("#b{i}-k{k}",{{x:{off * 330 + (600 if off >= 0 else -600):.0f},rotationY:{-60 if off >= 0 else 60},autoAlpha:0}},'
                  f'{{x:{off * 330:.0f},rotationY:{-22 * off if n > 1 else -14:.0f},autoAlpha:1,duration:.35,ease:"power3.out"}},{c["at"]:.3f});')
        sfx(c["at"], "swipe")
        live = max(.3, t1 - c["at"] - .36); a0 = c["at"] + .36
        js += [f'tl.fromTo("#b{i}-r{k}",{{scale:.4,autoAlpha:.9}},{{scale:1.7,autoAlpha:0,duration:.6,ease:"power2.out",immediateRender:false}},{c["at"] + .2:.3f});',
               f'tl.fromTo("#b{i}-k{k} .w",{{y:34,autoAlpha:0}},{{y:0,autoAlpha:1,duration:.28,stagger:.07,ease:"back.out(2)"}},{c["at"] + .15:.3f});',
               f'tl.fromTo("#b{i}-k{k} .cl",{{scale:.5,autoAlpha:0}},{{scale:1,autoAlpha:1,duration:.3,ease:"back.out(2.4)"}},{c["at"] + .45:.3f});',
               f'tl.to("#b{i}-k{k}",{{y:-18,rotationY:"+=9",rotationX:5,duration:{live / max(1, round(live / 1.4)):.2f},ease:"sine.inOut",yoyo:true,repeat:{max(1, round(live / 1.4)) - 1}}},{a0:.3f});',
               f'tl.fromTo("#b{i}-k{k} .ic",{{scale:1}},{{scale:1.16,duration:.45,ease:"sine.inOut",yoyo:true,repeat:{max(1, int(live / .45)) - 1}}},{a0:.3f});',
               f'tl.fromTo("#b{i}-k{k} .sheen",{{xPercent:-160}},{{xPercent:260,duration:.8,ease:"power2.inOut",repeat:{max(0, int(live / 1.6) - 1)},repeatDelay:.8}},{a0:.3f});']
        if c.get("label"): sfx(c["at"] + .45, "pop")
    if b.get("focus") is not None:
        k = b["focus"]; at = b.get("focus_at", t1 - .6)
        js.append(f'tl.to("#b{i}-k{k}",{{scale:1.18,rotationY:0,x:0,zIndex:9,duration:.4,ease:"power3.out"}},{at:.3f});')
        js.append(f'tl.fromTo("#b{i}-r{k}",{{x:{-(k - (n - 1) / 2) * min(460, 900 / max(1, n - 1)):.0f},scale:.5,autoAlpha:1}},{{scale:2.1,autoAlpha:0,duration:.7,ease:"power2.out",immediateRender:false}},{at + .1:.3f});')
        for o in range(n):
            if o != k: js.append(f'tl.to("#b{i}-k{o}",{{autoAlpha:.22,scale:.9,duration:.4}},{at:.3f});')
        sfx(at, "pop")
    return h, js

def m_steps(i, b):
    """tiles in a centred, wrapping row (4 → 2 + 2 under the middle; 5 → 3 + 2), text centred under the numeral; the tile
    being said lights up while the earlier ones settle, every tile bobs, and a progress bar fills as the list builds"""
    t0, t1 = b["t0"], b["t1"]; st = b["steps"]; n = len(st); cols = 2 if n == 4 else min(3, n)
    h = [f'<div class="grid" style="width:{cols * 280 + (cols - 1) * 26}px">']; js = []
    for k, s in enumerate(st):
        h.append(f'<div class="step" id="b{i}-s{k}"><b>{k + 1}</b><span>{esc(s["text"])}</span></div>')
        js.append(pop(f"#b{i}-s{k}", s["at"], 0.5))
        js.append(f'tl.to("#b{i}-s{k}",{{y:-10,duration:.9,ease:"sine.inOut",yoyo:true,repeat:{max(1, int((t1 - s["at"]) / .9)) - 1}}},{s["at"] + .3 + k * .15:.3f});')
        js.append(f'tl.to("#b{i}-s{k}",{{borderColor:"rgba(180,109,255,1)",boxShadow:"0 0 60px rgba(137,19,235,.75)",duration:.2}},{s["at"]:.3f});')
        if k: js.append(f'tl.to("#b{i}-s{k - 1}",{{borderColor:"rgba(255,255,255,.12)",boxShadow:"0 0 34px rgba(137,19,235,.18)",opacity:.62,duration:.3}},{s["at"]:.3f});')
    h.append(f'</div><div class="prog"><i id="b{i}-pb"></i></div>')
    for k, s in enumerate(st):
        js.append(f'tl.to("#b{i}-pb",{{width:"{(k + 1) / n * 100:.1f}%",duration:.35,ease:"power2.out"}},{s["at"]:.3f});')
    return h, js

def m_stack(i, b):
    t0, t1 = b["t0"], b["t1"]; h, js = [], []
    layers = b["layers"]
    for k, L in enumerate(layers):
        src = f'<img src="{asset(L["img"])}">' if L.get("img") else ""
        h.append(f'<div class="layer" id="b{i}-y{k}">{src}<span class="lt">{esc(L["text"])}</span></div>')
    return h, js            # the stack lives in the camera rig (see stack_js); text tags pop there

def stack_js(i, b):
    t0, t1 = b["t0"], b["t1"]; L = len(b["layers"]); js = []
    peel, gap = t0 + 0.35, S["stack"]["gap"]
    js.append(f'tl.set("#stackwrap",{{autoAlpha:1}},{t0:.3f});')
    js.append(f'tl.to("#rig",{{rotationX:{S["stack"]["rx"]},rotationZ:{S["stack"]["rz"]},scale:{S["stack"]["scale"]},x:{S["stack"]["x"]},y:{S["stack"]["y"]},duration:.45,ease:"power3.inOut"}},{t0:.3f});')
    sfx(t0, "whoosh")
    for k in range(L):
        js.append(f'tl.fromTo("#b{i}-y{k}",{{z:0,autoAlpha:0}},{{z:{-(k + 1) * gap},autoAlpha:1,duration:.4,ease:"power3.out"}},{peel + k * .07:.3f});')
        js.append(f'tl.fromTo("#b{i}-y{k} .lt",{{scale:.4,autoAlpha:0}},{{scale:1,autoAlpha:1,duration:.25,ease:"back.out(2)"}},{peel + .15 + k * .09:.3f});')
        sfx(peel + .15 + k * .09, "pop")
    if b.get("collapse", True) and t1 - t0 > 1.6:
        c = t1 - .55
        for k in range(L): js.append(f'tl.to("#b{i}-y{k}",{{z:0,autoAlpha:0,duration:.35,ease:"power3.in"}},{c:.3f});')
        js.append(f'tl.to("#rig",{{rotationX:0,rotationZ:0,scale:.62,x:0,y:-40,duration:.45,ease:"power3.inOut"}},{c:.3f});'); sfx(c, "thud")
    return js

def m_stamp(i, b):
    s = b["stamp"]; sfx(s["at"], "thud")
    return ([f'<div class="stamp" id="b{i}-st" style="top:{s.get("y", 560)}px">{esc(s["text"])}</div>'],
            [f'tl.fromTo("#b{i}-st",{{scale:1.9,autoAlpha:0,rotation:-14}},{{scale:1,autoAlpha:1,rotation:-6,duration:.22,ease:"power4.in"}},{s["at"]:.3f});',
             f'tl.to("#b{i}-st",{{scale:1.05,duration:.8,ease:"sine.inOut",yoyo:true,repeat:1}},{s["at"] + .25:.3f});',
             f'tl.fromTo("#gfx",{{x:-10}},{{x:0,duration:.25,ease:"elastic.out(1.2,0.3)",immediateRender:false}},{s["at"] + .22:.3f});',
             f'tl.fromTo("#panel",{{filter:"brightness(1.9)"}},{{filter:"brightness(1)",duration:.35,ease:"power2.out",immediateRender:false}},{s["at"] + .22:.3f});'])

MOVES = {"punch": m_punch, "count": m_count, "phone": m_phone, "cards": m_cards, "steps": m_steps, "stack": m_stack}

# ---------------------------------------------------------------- the composition
def build():
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True); SFX.clear()
    base = os.path.join(OUT, "assets", "base.mp4"); dur = probe_dur(J(P["base"]))
    if not os.path.exists(base) or os.path.getmtime(base) < os.path.getmtime(J(P["base"])):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", J(P["base"]), "-vf", "scale=1080:1920:flags=lanczos,format=yuv420p",
                        "-r", FPS, "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-g", "15", "-an", base], check=True)
    font = os.path.join(REPO, "brand", "firstgen", "fonts", "Sora.ttf"); shutil.copy(font, os.path.join(OUT, "assets", "Sora.ttf"))
    beats = sorted(P["beats"], key=lambda b: b["t0"])
    for a, c in zip(beats, beats[1:]):
        if a["move"] == c["move"]: sys.exit(f"✗ {a['move']} twice in a row at {a['t0']}/{c['t0']}: vary the move")
    gfx, js, stack_html = [], [], ""
    cam = {"full": cam_tf("full"), "split": cam_tf("split"), "stack": cam_tf("full")}
    prev = None
    for i, b in enumerate(beats):
        lay = layout_of(b); t0, t1 = b["t0"], b["t1"]
        h, j = MOVES[b["move"]](i, b)
        if b.get("stamp"): h2, j2 = m_stamp(i, b); h += h2; j += j2
        if b["move"] == "stack":
            stack_html = "".join(h); j += stack_js(i, b); h = []
        if lay == "split":                                       # constant motion: the panel pushes in, particles drift up
            pts = "".join(f'<i class="pz" id="b{i}-z{q}" style="left:{(q * 137 + i * 53) % 1000 + 40}px;top:{(q * 211 + i * 97) % 520 + 300}px;'
                          f'width:{4 + q % 4 * 2}px;height:{4 + q % 4 * 2}px"></i>' for q in range(14))
            h = [f'<div class="field">{pts}</div>'] + h
            for q in range(14):
                js.append(f'tl.fromTo("#b{i}-z{q}",{{y:0,autoAlpha:0}},{{y:-{120 + q % 5 * 40},autoAlpha:{.25 + q % 3 * .15},duration:{t1 - t0:.2f},ease:"none"}},{t0:.3f});')
            js.append(f'tl.fromTo("#b{i}",{{scale:1}},{{scale:1.035,duration:{t1 - t0:.2f},ease:"none",transformOrigin:"540px 520px"}},{t0:.3f});')
        gfx.append(f'<section class="beat {lay}" id="b{i}">{"".join(h)}</section>')
        js.append(f'tl.set("#b{i}",{{autoAlpha:1}},{t0:.3f});tl.set("#b{i}",{{autoAlpha:0}},{t1:.3f});')
        js += j
        top, hh, sc, tx, ty = cam[lay]
        push = S["layout"]["push"]
        js.append(f'tl.set("#cam",{{top:{top},height:{hh}}},{t0:.3f});'
                  f'tl.set("#base",{{x:{tx:.1f},y:{ty:.1f},scale:{sc}}},{t0:.3f});'
                  f'tl.fromTo("#push",{{scale:1}},{{scale:{1 + push * (t1 - t0):.4f},duration:{t1 - t0:.3f},ease:"none"}},{t0:.3f});')
        js.append(f'tl.set("#seam",{{autoAlpha:{1 if lay == "split" else 0}}},{t0:.3f});')
        if prev is not None and prev != lay and lay != "stack": sfx(t0, "swipe", S["sfx"]["gain"]["cut"])
        prev = lay
    # captions
    caps = []
    PH = phrases(); lay_at = lambda t: next((layout_of(b) for b in beats if b["t0"] <= t < b["t1"]), "split")
    for p, (ph, acc) in enumerate(PH):
        s0 = WORDS[ph[0]]["start"]; e = PH[p + 1][0][0] if p + 1 < len(PH) else None
        s1 = min(WORDS[e]["start"], WORDS[ph[-1]]["end"] + 0.6) if e is not None else dur
        lay = lay_at(s0); y = S["captions"]["y"][lay]
        chips = "".join(f'<span class="chip{" acc" if k == acc else ""}" id="w{ph[k]}">{esc(re.sub(r"[.,!?;:]+$", "", WORDS[ph[k]]["text"]).upper())}</span>'
                        for k in range(len(ph)))
        caps.append(f'<div class="cap" id="c{p}" style="top:{y}px">{chips}</div>')
        js.append(f'tl.set("#c{p}",{{autoAlpha:1}},{s0:.3f});tl.set("#c{p}",{{autoAlpha:0}},{s1:.3f});')
        for k in ph: js.append(f'tl.fromTo("#w{k}",{{scale:.55,autoAlpha:0}},{{scale:1,autoAlpha:1,duration:.14,ease:"back.out(2.5)"}},{WORDS[k]["start"]:.3f});')
    # glow drift (the panel never sits still)
    js.append(f'tl.fromTo("#g1",{{x:-60,y:-20}},{{x:80,y:40,duration:{dur:.2f},ease:"sine.inOut"}},0);'
              f'tl.fromTo("#g2",{{x:60,y:30}},{{x:-90,y:-30,duration:{dur:.2f},ease:"sine.inOut"}},0);')
    C = S["color"]
    css = open(os.path.join(HERE, "style.css")).read()
    for k, v in C.items(): css = css.replace(f"{{{k}}}", v)
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width={W}, height={HH}">
<title>{esc(NAME)} · paid-social</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>{css}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-width="{W}" data-height="{HH}" data-duration="{dur:.3f}">
<div id="panel"><div class="glow" id="g1"></div><div class="glow" id="g2"></div><div class="grain"></div></div>
<div id="stage"><div id="rig"><div id="stackwrap">{stack_html}</div>
<div id="cam"><div id="push"><video id="base" src="assets/base.mp4" muted playsinline data-start="0" data-duration="{dur:.3f}" data-track-index="0"></video></div></div>
</div></div>
<div id="seam"></div>
<div id="gfx">{''.join(gfx)}</div>
<div id="caps">{''.join(caps)}</div>
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{paused:true}});
gsap.set(".beat,.cap,#stackwrap",{{autoAlpha:0}});
{chr(10).join(js)}
tl.set({{}},{{}},{dur:.3f});
window.__timelines["main"] = tl;
</script></body></html>"""
    open(os.path.join(OUT, "index.html"), "w").write(doc)
    json.dump({"duration": dur, "events": sorted(SFX, key=lambda e: e["t"])}, open(os.path.join(OUT, "sfx.json"), "w"), indent=1)
    print(f"✓ {OUT}/index.html · {len(beats)} beats · {len(PH)} caption phrases · {len(SFX)} SFX events")
    return dur

def stills(ts):
    build()
    sd = os.path.join(OUT, "stills"); shutil.rmtree(sd, ignore_errors=True); os.makedirs(sd)
    r = subprocess.run(["npx", "hyperframes@0.7.92", "snapshot", ".", "--at", ",".join(f"{t:.2f}" for t in ts)], cwd=OUT,
                       capture_output=True, text=True)
    print(r.stdout[-1500:], r.stderr[-1500:])
    snaps = sorted(os.path.join(OUT, "snapshots", f) for f in os.listdir(os.path.join(OUT, "snapshots"))
                   if re.match(r"frame-\d+-at-", f))[:len(ts)]                  # the CLI adds an end frame after these
    for k, s in enumerate(snaps): shutil.copy(s, os.path.join(sd, f"still-{k + 1:02d}-{ts[k]:.2f}s.png"))
    print("stills →", sd, len(snaps))

def render():
    sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status   # the job dashboard
    with status.step(JOB, "checks", "anim-qa", label="Animation + layout QA"):
        if subprocess.run(["python3", os.path.join(REPO, "workflows", "diskguard.py"), "--quiet"]).returncode: sys.exit("✗ not enough disk space (diskguard)")   # ≥ 30 GB free before rendering
        # animation + layout QA on the built composition BEFORE the render (workflows/qc/anim_qa.mjs): text out of its box,
        # counts off-centre / too wide for the ring, items visible before their moment, beats where nothing moves
        build()
        qa = subprocess.run(["node", os.path.join(REPO, "workflows", "qc", "anim_qa.mjs"), OUT, PLAN])
        if qa.returncode == 1 and os.environ.get("ANIM_QA_ACCEPT") != "1":
            try: n = len(json.load(open(os.path.join(OUT, "anim-qa.json"))))
            except Exception: n = "some"
            status.block(JOB, "check", f"animation QA found {n} issue(s): styles/paid-social/anim-qa.json (ANIM_QA_ACCEPT=1 renders anyway)")
            sys.exit("✗ animation QA found issues (above; workflows/qc/anim_qa.mjs). Fix them, or render anyway with ANIM_QA_ACCEPT=1.")
    with status.step(JOB, "render", "paid-social-render", label="Rendering the paid-social short"):
        dur = build(); silent = os.path.join(OUT, "renders", "silent.mp4"); os.makedirs(os.path.dirname(silent), exist_ok=True)
        subprocess.run(["npx", "hyperframes@0.7.92", "render", ".", "-o", silent, "--fps", FPS, "-q", "high"], cwd=OUT, check=True)
        mix(dur)

def mix(dur=None):
    """voice + every SFX event under the rendered picture (renders/silent.mp4); `mix` alone redoes only this step"""
    silent = os.path.join(OUT, "renders", "silent.mp4")
    if dur is None: dur = build()
    ev = json.load(open(os.path.join(OUT, "sfx.json")))["events"]
    ins = ["-i", silent, "-i", J(P["base"])]; flt = []
    for k, e in enumerate(ev):
        ins += ["-i", os.path.join(HERE, "sfx", e["sfx"] + ".wav")]
        flt.append(f"[{k + 2}:a]aresample=48000,volume={e['gain']}dB,adelay={int(e['t'] * 1000)}:all=1[s{k}]")
    mix = "".join(f"[s{k}]" for k in range(len(ev)))
    flt.append(f"[1:a]aresample=48000[v];[v]{mix}amix=inputs={len(ev) + 1}:normalize=0:duration=first,"
               f"aresample=192000,alimiter=limit=0.7943:level=disabled:attack=5:release=50:asc=1:latency=1,aresample=48000[a]")
    # ×4 oversampled, −2 dBFS (−1.5 still left an SFX transient at −0.5 dBTP): a 48 kHz sample-peak limit at −1 dB came out at +0.1 dBFS after AAC (inter-sample peaks)
    out = os.path.join(JOB, "outputs", f"{NAME}.paid-social.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(flt), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{dur:.3f}", out], check=True)
    print("✓", out)

if CMD == "build": build()
elif CMD == "stills": stills([float(x) for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else [])] or
                             [round((b["t0"] + b["t1"]) / 2, 2) for b in sorted(P["beats"], key=lambda b: b["t0"])])
elif CMD == "render": render()
elif CMD == "mix": mix()
else: sys.exit(__doc__)
