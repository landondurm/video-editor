#!/usr/bin/env python3
"""build.py <job>/hf-graphics [ids…] — Layout A window parts (nick-saraev-longform; see ../STYLE.md). First built on
meta-ads-ai-customers-2027-v2.

Every time Lance looks down at his script the edit CUTS to Layout A: the screen recording / animation in the big
rounded window on the left (this part), his face in the small box on the right (assemble.py crops it from the base),
over a blurred backdrop; when he looks back up it cuts back to full face. One transparent part per look-down.
(Lance, 2026-12-16: "Don't pop a window over his face". The earlier pop-over version is build.popup.py.)

  python3 hf-graphics/plan.py     → hf-graphics/windows.json (look-downs × storyboard, phrase-anchored times)
  python3 hf-graphics/build.py    → compositions/<id>.html + parts.json
  python3 ../../presets/templates/render.py render hf-graphics --fps 60000/1001

windows.json: {"windows": [{id, start, end, [dock], scenes: [...], [cursor], [cursor_hide]}]}  (cut-timeline seconds)
  scene (page): {at, kind:"page", img, url, title, [y0], [scroll:[[t,y]...]], [rings:[[t0,t1,x,y,w,h]...]]}
  scene (anim): {at, kind:"anim", anim:"<lib name>", title, params:{...}}   → anims.py ANIMS[name](sid, p, a, dur, L)
  cursor: [[t, x, y, "click"|""], ...] in content coords (page px = content px: pages are 1600 wide)
Scenes play in order; a scene runs from its `at` to the next scene's `at` (a cut = a navigation / app switch).
dock = "right": a compact window beside the face (where Lance asks for an on-screen pop-up while looking up).

Geometry (1920×1080, preset Layout A): window x 32–1652 (1620 wide), y 34 → bleeds 40 px off the bottom, radius 18.
Inside, the 1600-px design space (pages, rings, cursor, animations) is scaled ×1.0125 to the 1620 window.
Face box (assemble.py): x 1633–1874, y 365–799, overlapping the window's right edge."""
import html as H, json, math, os, random, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anims import ANIMS, ANIM_CSS

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 60000 / 1001; F = 1 / FPS
GSAP = "https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"
WX, WY, WWIN, WHGT = 32, 34, 1568, 916      # Layout A window (Lance's spacing rule 2026-12-16: x 32–1600, y 34–950,
                                              # a clear 33 px gap to the face box at x 1633, captions in the band below)
K = WWIN / 1600                               # design space (1600 wide) → window
WW = 1600
BAR, ADDR = 40, 44
CH = round((WHGT - BAR) / K) - ADDR           # content height in design px
OPEN, CLOSE = 0.0, 0.0                        # hard cut in and out (preset: cut, don't animate, between layouts)
ACCENT = "#2D7BFF"


# ---- human cursor ---------------------------------------------------------------------------------------------------
def cursor_track(points, seed, dur):
    """Per-frame cursor (x, y, press) from waypoints. Between waypoints: a cubic Bézier bowed to one side (people move
    in arcs, never rulers), timed with minimum-jerk (slow start, fast middle, slow arrival → it slows down before the
    click), long moves overshoot a few px and settle. While holding: a 1–2 px drift. Press = the frames of a click."""
    rnd = random.Random(seed); fr = []
    pts = sorted(points, key=lambda p: p[0])
    def mj(u): return 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5
    segs = []
    for (t0, x0, y0, _), (t1, x1, y1, c1) in zip(pts, pts[1:]):
        d = math.hypot(x1 - x0, y1 - y0)
        mv = min(t1 - t0, max(0.35, 0.22 + d / 1500))         # movement time grows with distance (Fitts-ish)
        ts = t1 - mv
        bow = rnd.uniform(0.10, 0.22) * d * rnd.choice((-1, 1))
        nx, ny = (-(y1 - y0) / d, (x1 - x0) / d) if d else (0, 0)
        c1p = (x0 + (x1 - x0) * 0.3 + nx * bow, y0 + (y1 - y0) * 0.3 + ny * bow)
        c2p = (x0 + (x1 - x0) * 0.75 + nx * bow * 0.5, y0 + (y1 - y0) * 0.75 + ny * bow * 0.5)
        ov = min(10, d * 0.02)
        segs.append((ts, t1, (x0, y0), c1p, c2p, (x1, y1), ov))
    clicks = [p[0] for p in pts if p[3] == "click"]
    n = int(round(dur * FPS)) + 1
    for i in range(n):
        t = i * F
        x, y = pts[0][1], pts[0][2]
        for ts, t1, p0, a, b, p1, ov in segs:
            if t >= t1:
                x, y = p1
            elif t >= ts:
                u = (t - ts) / (t1 - ts); s = mj(u)
                if ov and u > 0.7:
                    s = s + ov / max(1, math.hypot(p1[0] - p0[0], p1[1] - p0[1])) * math.sin((u - 0.7) / 0.3 * math.pi)
                m = 1 - s
                x = m ** 3 * p0[0] + 3 * m * m * s * a[0] + 3 * m * s * s * b[0] + s ** 3 * p1[0]
                y = m ** 3 * p0[1] + 3 * m * m * s * a[1] + 3 * m * s * s * b[1] + s ** 3 * p1[1]
                break
            else:
                break
        if not any(ts <= t < t1 for ts, t1, *_ in segs):        # idle hand drift
            x += 1.3 * math.sin(t * 1.7 + seed) + 0.6 * math.sin(t * 4.1 + 2 * seed)
            y += 1.0 * math.sin(t * 1.3 + 3 * seed) + 0.5 * math.sin(t * 3.7 + seed)
        press = any(c <= t < c + 0.11 for c in clicks)
        fr.append((round(x, 1), round(y, 1), 1 if press else 0))
    return fr, clicks


CURSOR_SVG = ('<svg width="26" height="34" viewBox="0 0 26 34"><path d="M2 2 L2 27 L8.5 21 L13 31.5 L17.5 29.5 L13 19.5 '
              'L22 19.5 Z" fill="#111" stroke="#f4f2ee" stroke-width="2" stroke-linejoin="round"/></svg>')

CSS = f"""
@font-face{{font-family:IN;src:url(../assets/fonts/Inter-400.ttf);font-weight:400}}
@font-face{{font-family:IN;src:url(../assets/fonts/Inter-700.ttf);font-weight:700}}
@font-face{{font-family:SG;src:url(../assets/fonts/SpaceGrotesk-700.ttf);font-weight:700}}
body{{margin:0;background:transparent}}
#root{{position:relative;width:1920px;height:1080px;overflow:hidden;font-family:IN,sans-serif}}
.clip{{position:absolute;inset:0}}
#share{{position:absolute;left:{(1920 - 360) // 2}px;top:0;width:360px;height:40px;border-radius:0 0 12px 12px;
  background:#1c8f4e;color:#f4f2ee;font:700 15px/40px IN;text-align:center;letter-spacing:.01em;
  box-shadow:0 6px 18px rgba(0,0,0,.35)}}
#share i{{display:inline-block;width:9px;height:9px;border-radius:50%;background:#f4f2ee;margin-right:9px;vertical-align:1px}}
#share b{{font-weight:400;opacity:.85;margin-left:12px;padding-left:12px;border-left:1px solid rgba(255,255,255,.35)}}
#wrap{{position:absolute;left:{WX}px;top:{WY}px;width:{WWIN}px;height:{WHGT}px}}
#win{{position:absolute;inset:0;border-radius:18px;overflow:hidden;
  background:#121419;box-shadow:0 34px 90px rgba(0,0,0,.6),0 0 0 1px rgba(255,255,255,.08);transform-origin:50% 45%}}
#bar{{position:absolute;left:0;top:0;right:0;height:{BAR}px;background:#24272d;border-bottom:1px solid #15171a;z-index:3}}
#bar .dots{{position:absolute;left:16px;top:14px}}
#bar .dots i{{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px}}
#bar .t{{position:absolute;left:0;right:0;top:0;text-align:center;font:400 14px/40px IN;color:#b9bec7}}
#bar .t span{{position:absolute;left:0;right:0;opacity:0}}
#bar .rec{{position:absolute;right:16px;top:11px;height:18px;padding:0 9px;border-radius:9px;background:rgba(31,157,85,.18);
  color:#5fd394;font:700 11px/18px IN;letter-spacing:.06em}}
#addr{{position:absolute;left:0;right:0;top:0;height:{ADDR}px;background:#2d3036;z-index:2}}
#addr .url{{position:absolute;left:96px;right:120px;top:8px;height:28px;border-radius:14px;background:#1d1f23;color:#d6d9de;
  font:400 14px/28px IN;white-space:nowrap;overflow:hidden}}
#addr .url:before{{content:"";position:absolute;left:14px;top:9px;width:9px;height:10px;border:2px solid #8b9099;border-radius:3px}}
#addr .url span{{position:absolute;left:36px;top:0;opacity:0}}
#addr .nav{{position:absolute;left:18px;top:12px;color:#8b9099;font:700 16px/20px IN;letter-spacing:14px}}
#content{{position:absolute;left:0;top:{BAR}px;width:{WW}px;height:{ADDR + CH}px;overflow:hidden;background:#121419;transform:scale({K:.5f});transform-origin:0 0}}
.scene{{position:absolute;left:0;width:{WW}px;opacity:0;overflow:hidden;transform-origin:50% 40%}}
.scene.pg{{top:{ADDR}px;height:{CH}px;background:#fff}}
.scene.an{{top:0;height:{ADDR + CH}px;background:#121419}}
.page{{position:absolute;left:0;top:0;width:{WW}px}}
.page img{{display:block;width:{WW}px}}
.ring{{position:absolute;border:4px solid {ACCENT};border-radius:12px;box-shadow:0 0 0 7px rgba(45,123,255,.2);opacity:0}}
#cur{{position:absolute;left:0;top:0;width:26px;height:34px;transform-origin:3px 3px;filter:drop-shadow(0 2px 3px rgba(0,0,0,.35));z-index:5}}
.pulse{{position:absolute;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:3px solid {ACCENT};opacity:0;z-index:4}}
{ANIM_CSS}
"""


def comp(w):
    t0 = w["start"] - OPEN; dur = (w["end"] + CLOSE) - t0
    L = lambda t: t - t0                                        # cut-timeline seconds → comp seconds
    sc = w["scenes"]; body = []; js = []; titles = []; urls = []
    for k, s in enumerate(sc):
        a = max(0.0, L(s["at"])) if k else 0.0
        b = L(sc[k + 1]["at"]) if k + 1 < len(sc) else dur + 1
        sid = f"s{k}"
        titles.append(f'<span id="tt{k}">{H.escape(s.get("title", ""))}</span>')
        if s["kind"] == "page":
            urls.append(f'<span id="u{k}">{H.escape(s.get("url", ""))}</span>')
            rings = []
            rl = sorted(s.get("rings", []), key=lambda r: r[0])
            rl = [[r[0], min(r[1], rl[n + 1][0] - 0.05) if n + 1 < len(rl) else r[1], *r[2:]] for n, r in enumerate(rl)]
            for j, (r0, r1, x, y, ww, hh) in enumerate(rl):
                rings.append(f'<div class="ring" id="{sid}r{j}" style="left:{x - 8}px;top:{y - 8}px;width:{ww + 16}px;height:{hh + 16}px"></div>')
                js.append(f'tl.fromTo("#{sid}r{j}",{{opacity:0,scale:1.06}},{{opacity:1,scale:1,duration:.25,ease:"power2.out",immediateRender:false}},{L(r0):.4f});')
                js.append(f'tl.to("#{sid}r{j}",{{opacity:0,duration:.2}},{L(r1):.4f});')
            # rings sit inside the page div so they scroll with it
            body.append(f'<div class="scene pg" id="{sid}"><div class="page" id="{sid}p">'
                        f'<img src="../assets/pages/{H.escape(s["img"])}">{"".join(rings)}</div></div>')
            js.append(f'tl.set("#{sid}p",{{y:{-s.get("y0", 0)}}},0);')
            prev = s.get("y0", 0)
            for tb, yb in s.get("scroll", []):
                d = max(0.3, min(1.0, abs(yb - prev) / 1400 + 0.35))     # trackpad flick: quick, eased stop
                js.append(f'tl.to("#{sid}p",{{y:{-yb},duration:{d:.3f},ease:"power3.out"}},{L(tb):.4f});')
                prev = yb
            js.append(f'tl.fromTo("#{sid}",{{scale:1}},{{scale:1.025,duration:{max(0.5, b - a):.3f},ease:"none",immediateRender:false}},{a:.4f});')
            js.append(f'tl.set(["#u{k}","#addr"],{{opacity:1}},{a:.4f});')
            if k + 1 < len(sc): js.append(f'tl.set("#u{k}",{{opacity:0}},{b - 0.0005:.4f});')
        else:
            h, ajs = ANIMS[s["anim"]](sid, s.get("params", {}), a, b - a, L)
            body.append(f'<div class="scene an" id="{sid}">{h}</div>')
            js.append(ajs)
            js.append(f'tl.set("#addr",{{opacity:0}},{a:.4f});')
        js.append(f'tl.set(["#{sid}","#tt{k}"],{{opacity:1}},{a:.4f});')
        if k + 1 < len(sc): js.append(f'tl.set(["#{sid}","#tt{k}"],{{opacity:0}},{b - 0.0005:.4f});')
    cur_js = ""; pulses = ""
    if w.get("cursor"):
        pts = [[L(p[0]), p[1], p[2], p[3] if len(p) > 3 else ""] for p in w["cursor"]]
        pts = [[0, pts[0][1], pts[0][2], ""]] + pts
        tr, clicks = cursor_track(pts, zlib.crc32(w["id"].encode()) % 997, dur)
        tr = [(x, y + ADDR, p) for x, y, p in tr]                # page coords → under the address row
        pulses = "".join(f'<div class="pulse" id="pl{i}"></div>' for i in range(len(clicks)))
        # one set per frame on frame-integer times (−0.5 ms guard): seek-safe. (An onUpdate driver does NOT work:
        # timeline.seek() suppresses callbacks, so the cursor never moved in a render.)
        cur_js = (f"const CUR={json.dumps(tr, separators=(',', ':'))};const FF={F:.10f};"
                  f"CUR.forEach((c,i)=>tl.set('#cur',{{x:c[0],y:c[1],scale:c[2]?0.86:1}},Math.max(0,i*FF-0.0005)));")
        for i, c in enumerate(clicks):
            k = min(len(tr) - 1, int(round(c * FPS))); x, y = tr[k][0], tr[k][1]
            cur_js += (f'tl.set("#pl{i}",{{left:{x + 3},top:{y + 3}}},0);'
                       f'tl.fromTo("#pl{i}",{{opacity:.7,scale:.3}},{{opacity:0,scale:1.25,duration:.42,ease:"power2.out",immediateRender:false}},{c:.4f});')
        for h0, h1 in w.get("cursor_hide", []):                 # cursor off (e.g. over an animation scene)
            cur_js += f'tl.set("#cur",{{opacity:0}},{max(0, L(h0)):.4f});tl.set("#cur",{{opacity:1}},{L(h1):.4f});'
    cursor_html = f'{pulses}<div id="cur">{CURSOR_SVG}</div>' if w.get("cursor") else ""
    dock = w.get("dock")
    wrap_style = ' style="left:1262px;top:96px;transform:scale(.37);transform-origin:0 0"' if dock == "right" else ""
    share = share_in = share_out = ""            # Layout A: no screen-share tab
    return f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"/><meta name="viewport" content="width=1920, height=1080"/>
<title>{w['id']}</title><script src="{GSAP}"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-width="1920" data-height="1080" data-duration="{dur:.4f}">
 <section id="{w['id']}-clip" class="clip" data-start="0" data-duration="{dur:.4f}" data-track-index="1">
  {share}
  <div id="wrap"{wrap_style}><div id="win">
   <div id="bar"><div class="dots"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div>
    <div class="t">{''.join(titles)}</div><div class="rec">● LIVE</div></div>
   <div id="content">{''.join(body)}
    <div id="addr" style="opacity:0"><div class="nav">‹ › ↻</div><div class="url">{''.join(urls)}</div></div>
    {cursor_html}</div>
  </div></div>
 </section>
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
const DUR = {dur:.4f};
{'' if w.get("continues") else 'tl.fromTo("#win",{y:10},{y:0,duration:.25,ease:"power2.out"},0);   // hard cut in, a small settle'}
{share_in}
{chr(10).join(js)}
{cur_js}

{share_out}
tl.set("#win",{{opacity:0}},DUR-0.0005);
window.__timelines["main"] = tl;
</script></body></html>
""", t0, dur


def main():
    hf = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else sys.exit(__doc__)
    spec = json.load(open(os.path.join(hf, "windows.json")))
    os.makedirs(os.path.join(hf, "compositions"), exist_ok=True)
    only = set(sys.argv[2:]); parts = []
    for w in spec["windows"]:
        html, t0, dur = comp(w)
        parts.append({"id": w["id"], "start": round(t0, 4), "dur": round(dur, 4), "open": [w["start"], w["end"]],
                      "dock": w.get("dock")})
        if only and w["id"] not in only: continue
        open(os.path.join(hf, "compositions", f"{w['id']}.html"), "w").write(html)
    json.dump({"fps": "60000/1001", "parts": parts}, open(os.path.join(hf, "parts.json"), "w"), indent=1)
    print(f"{len(parts)} window parts → compositions/ + parts.json")


if __name__ == "__main__":
    main()
