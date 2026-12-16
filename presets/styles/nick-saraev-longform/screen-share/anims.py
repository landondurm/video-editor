"""anims.py — the Claude-made animations that play INSIDE the screen-share window when a look-down isn't a screen thing.

ANIMS[name](sid, p, a, dur, L) -> (html, js)
  sid  scene id (prefix every element id with it)      p    params from windows.json
  a    scene start in comp seconds                       dur  scene length (s)
  L    cut-timeline seconds → comp seconds (reveal times in params are cut-timeline seconds, anchored to his words)
Look: dark UI surface (#121419) with a faint dot texture, off-white type (never pure white), one accent (#2D7BFF),
green/red only for ✓/✗. Space Grotesk headings, Inter body. Motion: short eased rises, no bounce spam."""
import html as H

ACC, OK, BAD, TXT, DIM, CARD = "#2D7BFF", "#34c77b", "#ff6b5e", "#ECEAE4", "#8d939e", "#1b1f27"

ANIM_CSS = f"""
.an .bgd{{position:absolute;inset:0;background:radial-gradient(circle,rgba(255,255,255,.05) 1px,transparent 1.4px) 0 0/28px 28px,
  radial-gradient(1200px 700px at 30% 20%,#1a2130 0%,#121419 70%)}}
.an .kick{{position:absolute;left:110px;top:96px;font:700 18px/1 IN;letter-spacing:.16em;text-transform:uppercase;color:{ACC}}}
.an .ttl{{position:absolute;left:110px;top:130px;right:110px;font:700 62px/1.08 SG;color:{TXT};letter-spacing:-.01em}}
.an .rv{{opacity:0}}
.an .list{{position:absolute;left:110px;top:300px;right:110px}}
.an .it{{box-sizing:border-box;display:flex;align-items:center;gap:26px;margin:0 0 26px;padding:22px 30px;border-radius:16px;background:{CARD};
  box-shadow:0 1px 0 rgba(255,255,255,.05) inset,0 12px 30px rgba(0,0,0,.25);font:400 34px/1.2 IN;color:{TXT}}}
.an .it b{{font-weight:700}}
.an .it .sub{{display:block;font-size:22px;color:{DIM};margin-top:6px}}
.an .mk{{flex:0 0 54px;height:54px;border-radius:14px;display:flex;align-items:center;justify-content:center;font:700 30px/1 IN}}
.an .mk.ok{{background:rgba(52,199,123,.15);color:{OK}}} .an .mk.x{{background:rgba(255,107,94,.15);color:{BAD}}}
.an .mk.n{{background:rgba(45,123,255,.16);color:{ACC}}}
.an .strike{{position:absolute;height:6px;background:{BAD};border-radius:3px;transform-origin:0 50%;transform:scaleX(0)}}
.an .big{{position:absolute;left:110px;right:110px;font:700 96px/1.02 SG;color:{TXT}}}
.an .acc{{color:{ACC}}}
.an .barrow{{position:absolute;left:110px;right:110px;height:96px}}
.an .barrow .lb{{position:absolute;left:0;top:0;width:330px;font:700 30px/96px IN;color:{TXT}}}
.an .barrow .tr{{position:absolute;left:350px;right:190px;top:22px;height:52px;border-radius:12px;background:rgba(255,255,255,.05)}}
.an .barrow .fl{{position:absolute;left:0;top:0;bottom:0;border-radius:12px;transform-origin:0 50%;transform:scaleX(0)}}
.an .barrow .vl{{position:absolute;right:0;top:0;width:180px;text-align:right;font:700 40px/96px SG;color:{TXT}}}
.an .src{{position:absolute;left:110px;bottom:60px;font:400 20px/1 IN;color:{DIM}}}
.an .phone{{position:absolute;width:380px;height:760px;border-radius:54px;background:#0b0c0f;
  box-shadow:0 0 0 10px #262a31,0 30px 70px rgba(0,0,0,.5);overflow:hidden}}
.an .phone .scr{{position:absolute;inset:0;background:linear-gradient(160deg,#283246,#151a24)}}
.an .phone .tm{{position:absolute;left:0;right:0;top:70px;text-align:center;font:700 86px/1 SG;color:{TXT}}}
.an .nt{{position:absolute;left:18px;right:18px;padding:18px 20px;border-radius:22px;background:rgba(236,234,228,.92);color:#15171c;
  font:400 19px/1.3 IN;box-shadow:0 10px 30px rgba(0,0,0,.35)}}
.an .nt b{{display:block;font-weight:700;font-size:17px;color:#4a4f58;margin-bottom:4px;letter-spacing:.02em}}
.an .eq{{position:absolute;left:110px;right:110px;top:270px;text-align:center}}
.an .eq .row{{display:flex;justify-content:center;gap:36px;font:700 54px/1.2 SG;color:{TXT}}}
.an .eq .line{{height:6px;margin:26px 120px;background:{TXT};border-radius:3px;transform-origin:50% 50%;transform:scaleX(0)}}
.an .eq .tag{{font:700 26px/1 IN;letter-spacing:.06em;margin-top:14px}}
.an .node{{position:absolute;box-sizing:border-box;width:250px;margin-left:-125px;padding:20px 22px;border-radius:16px;background:{CARD};text-align:center;
  font:700 26px/1.25 IN;color:{TXT};box-shadow:0 12px 30px rgba(0,0,0,.3)}}
.an .chip{{position:absolute;padding:20px 30px;border-radius:999px;background:{CARD};font:700 30px/1 IN;color:{TXT};
  box-shadow:0 12px 30px rgba(0,0,0,.3)}}
.an .card2{{position:absolute;box-sizing:border-box;border-radius:20px;background:{CARD};padding:34px 38px;box-shadow:0 14px 36px rgba(0,0,0,.3)}}
"""


def _rv(sel, t, L, y=22, d=0.45):
    return (f'tl.fromTo("{sel}",{{opacity:0,y:{y}}},{{opacity:1,y:0,duration:{d},ease:"power3.out",immediateRender:false}},'
            f'{L(t):.4f});')


def _head(sid, p, a, L):
    h = '<div class="bgd"></div>'
    js = ""
    if p.get("kicker"):
        h += f'<div class="kick rv" id="{sid}k">{H.escape(p["kicker"])}</div>'; js += _rv(f"#{sid}k", p.get("t_title", 0), L, 10) if p.get("t_title") else f'tl.set("#{sid}k",{{opacity:1}},{a:.4f});'
    if p.get("title"):
        h += f'<div class="ttl rv" id="{sid}t">{p["title"]}</div>'
        js += _rv(f"#{sid}t", p["t_title"], L) if p.get("t_title") else f'tl.fromTo("#{sid}t",{{opacity:0,y:18}},{{opacity:1,y:0,duration:.4,ease:"power3.out",immediateRender:false}},{a + 0.05:.4f});'
    return h, js


def title_list(sid, p, a, dur, L):
    """Title + items that rise in on their words. item: {t, text(html ok), mark: ok|x|n|<text>, sub, strike_t}"""
    h, js = _head(sid, p, a, L)
    top = p.get("top", 300)
    h += f'<div class="list" style="top:{top}px">'
    for i, it in enumerate(p["items"]):
        mk = it.get("mark")
        mkh = {"ok": '<div class="mk ok">✓</div>', "x": '<div class="mk x">✕</div>'}.get(mk, f'<div class="mk n">{H.escape(str(mk))}</div>' if mk else "")
        sub = f'<span class="sub">{it["sub"]}</span>' if it.get("sub") else ""
        h += f'<div class="it rv" id="{sid}i{i}" style="position:relative">{mkh}<div>{it["text"]}{sub}</div>'
        if it.get("strike_t"):
            h += f'<div class="strike" id="{sid}s{i}" style="left:24px;right:24px;top:50%"></div>'
            js += f'tl.to("#{sid}s{i}",{{scaleX:1,duration:.35,ease:"power2.inOut"}},{L(it["strike_t"]):.4f});'
            js += f'tl.to("#{sid}i{i}",{{opacity:.45,duration:.3}},{L(it["strike_t"]) + 0.2:.4f});'
        h += '</div>'
        js += _rv(f"#{sid}i{i}", it["t"], L)
    h += '</div>'
    return h, js


def big(sid, p, a, dur, L):
    """Big statement lines: {lines:[{t, html, top}], bar:{t, pct, label, top}}"""
    h, js = _head(sid, p, a, L)
    for i, ln in enumerate(p["lines"]):
        h += f'<div class="big rv" id="{sid}l{i}" style="top:{ln.get("top", 260 + i * 120)}px;font-size:{ln.get("size", 96)}px">{ln["html"]}</div>'
        js += _rv(f"#{sid}l{i}", ln["t"], L, 26, 0.5)
    if p.get("bar"):
        b = p["bar"]; top = b.get("top", 560)
        h += (f'<div class="barrow rv" id="{sid}b" style="top:{top}px"><div class="lb">{H.escape(b.get("label", ""))}</div>'
              f'<div class="tr"><div class="fl" id="{sid}bf" style="width:{b["pct"]}%;background:{ACC}"></div></div>'
              f'<div class="vl">{b["pct"]}%</div></div>')
        js += _rv(f"#{sid}b", b["t"], L) + f'tl.to("#{sid}bf",{{scaleX:1,duration:1.1,ease:"power2.out"}},{L(b["t"]) + 0.2:.4f});'
    return h, js


def bars(sid, p, a, dur, L):
    """Horizontal bars: {bars:[{t, label, value, display, color, kill_t}], max, source}"""
    h, js = _head(sid, p, a, L)
    mx = p.get("max") or max(b["value"] for b in p["bars"])
    for i, b in enumerate(p["bars"]):
        top = p.get("top", 320) + i * 130; col = b.get("color", ACC)
        h += (f'<div class="barrow rv" id="{sid}r{i}" style="top:{top}px"><div class="lb">{H.escape(b["label"])}</div>'
              f'<div class="tr"><div class="fl" id="{sid}f{i}" style="width:{100 * b["value"] / mx:.1f}%;background:{col}"></div></div>'
              f'<div class="vl" id="{sid}v{i}">{H.escape(b["display"])}</div></div>')
        js += _rv(f"#{sid}r{i}", b["t"], L) + f'tl.to("#{sid}f{i}",{{scaleX:1,duration:.9,ease:"power2.out"}},{L(b["t"]) + 0.15:.4f});'
        if b.get("kill_t"):
            h += f'<div class="strike" id="{sid}k{i}" style="left:110px;right:110px;top:{top + 46}px"></div>'
            js += f'tl.to("#{sid}k{i}",{{scaleX:1,duration:.35,ease:"power2.inOut"}},{L(b["kill_t"]):.4f});'
            js += f'tl.to("#{sid}r{i}",{{opacity:.45,duration:.3}},{L(b["kill_t"]) + 0.2:.4f});'
    if p.get("source"):
        h += f'<div class="src">{H.escape(p["source"])}</div>'
    return h, js


def equation(sid, p, a, dur, L):
    """Hormozi value equation: {t_n1, t_n2, t_d1, t_d2, t_up, t_down}"""
    h, js = _head(sid, {**p, "kicker": p.get("kicker", "The value equation"), "title": p.get("title", "")}, a, L)
    h += (f'<div class="eq"><div class="row"><span class="rv" id="{sid}n1">Dream outcome</span><span class="rv" id="{sid}x">×</span>'
          f'<span class="rv" id="{sid}n2">Perceived likelihood</span></div>'
          f'<div class="tag rv" id="{sid}up" style="color:{OK}">▲ RAISE THESE</div>'
          f'<div class="line" id="{sid}ln"></div>'
          f'<div class="row"><span class="rv" id="{sid}d1">Time delay</span><span class="rv" id="{sid}y">×</span>'
          f'<span class="rv" id="{sid}d2">Effort &amp; sacrifice</span></div>'
          f'<div class="tag rv" id="{sid}dn" style="color:{BAD}">▼ LOWER THESE</div></div>')
    h += '<div class="src">Alex Hormozi, $100M Offers</div>'
    js += _rv(f"#{sid}n1", p["t_n1"], L) + _rv(f"#{sid}x", p["t_n2"], L) + _rv(f"#{sid}n2", p["t_n2"], L)
    js += f'tl.to("#{sid}ln",{{scaleX:1,duration:.5,ease:"power2.inOut"}},{L(p["t_d1"]) - 0.3:.4f});'
    js += _rv(f"#{sid}d1", p["t_d1"], L) + _rv(f"#{sid}y", p["t_d2"], L) + _rv(f"#{sid}d2", p["t_d2"], L)
    js += _rv(f"#{sid}up", p.get("t_up", p["t_n2"] + 1), L, 10) + _rv(f"#{sid}dn", p.get("t_down", p["t_d2"] + 1), L, 10)
    return h, js


def phone(sid, p, a, dur, L):
    """Phone + notifications: {x, time, notes:[{t, app, title, body}], side:{html, t}}"""
    h, js = _head(sid, p, a, L)
    x = p.get("x", 1060)
    h = h.replace('class="ttl rv"', f'class="ttl rv" style="right:{1600 - x + 50}px"').replace('class="kick rv"', f'class="kick rv" style="right:{1600 - x + 50}px"')
    h += f'<div class="phone rv" id="{sid}ph" style="left:{x}px;top:70px"><div class="scr"></div><div class="tm">{H.escape(p.get("time", "9:41"))}</div>'
    for i, n in enumerate(p["notes"]):
        h += f'<div class="nt rv" id="{sid}n{i}" style="top:{200 + i * 134}px"><b>{H.escape(n["app"])}</b><strong>{H.escape(n["title"])}</strong><br>{H.escape(n["body"])}</div>'
        js += _rv(f"#{sid}n{i}", n["t"], L, -24, 0.4)
    h += '</div>'
    js += _rv(f"#{sid}ph", p.get("t_phone", 0) or 0, L, 40, 0.5) if p.get("t_phone") else f'tl.set("#{sid}ph",{{opacity:1}},{a:.4f});'
    for i, sd in enumerate(p.get("side", [])):
        h += f'<div class="big rv" id="{sid}sd{i}" style="top:{sd.get("top", 330 + i * 120)}px;right:auto;width:820px;font-size:{sd.get("size", 64)}px">{sd["html"]}</div>'
        js += _rv(f"#{sid}sd{i}", sd["t"], L)
    return h, js


def loop(sid, p, a, dur, L):
    """Self-improving loop: nodes around a circle + a travelling dot. {nodes:[{t,label}], center, t_spin}"""
    h, js = _head(sid, p, a, L)
    import math
    cx, cy, r = 800, 565, 300; n = len(p["nodes"])
    h += (f'<svg style="position:absolute;left:0;top:0" width="1600" height="860"><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
          f'stroke="rgba(236,234,228,.14)" stroke-width="4" stroke-dasharray="10 12"/>'
          f'<circle id="{sid}dot" cx="{cx}" cy="{cy - r}" r="11" fill="{ACC}" opacity="0"/></svg>')
    h += f'<div class="big rv" id="{sid}c" style="left:{cx - 140}px;width:280px;right:auto;top:{cy - 26}px;text-align:center;font-size:40px">{p.get("center", "")}</div>'
    js += _rv(f"#{sid}c", p.get("t_center", p["nodes"][0]["t"]), L)
    for i, nd in enumerate(p["nodes"]):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
        h += f'<div class="node rv" id="{sid}nd{i}" style="left:{x:.0f}px;top:{y - 40:.0f}px">{nd["label"]}</div>'
        js += _rv(f"#{sid}nd{i}", nd["t"], L, 14)
    # dot travels the loop continuously once the loop is complete (per-frame sets: seek-safe)
    t_spin = L(p.get("t_spin", p["nodes"][-1]["t"] + 0.6)); end = a + dur
    steps = []; t = t_spin
    while t < end:
        ang = -math.pi / 2 + 2 * math.pi * ((t - t_spin) / 3.2)
        steps.append(f"[{t:.3f},{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}]"); t += 1 / 29.97
    js += (f'tl.set("#{sid}dot",{{attr:{{opacity:1}}}},{t_spin:.4f});'
           f'[{",".join(steps)}].forEach(s=>tl.set("#{sid}dot",{{attr:{{cx:s[1],cy:s[2]}}}},s[0]));')
    return h, js


def feed(sid, p, a, dur, L):
    """Feed scroll: generic 'hey local businesses' ad flicks past; 'hey cleaning companies' stops. {t_generic, t_target, t_stop}"""
    h, js = _head(sid, p, a, L)
    h += (f'<div class="phone" id="{sid}ph" style="left:610px;top:40px;opacity:1"><div class="scr" style="background:#f1efe9"></div>'
          f'<div id="{sid}fd" style="position:absolute;left:0;right:0;top:0">')
    posts = [("Local Biz Pro", "Hey local businesses! 👋".replace("👋", ""), "Grow your business online today.", "#c9c4ba"),
             ("Friend", "", "Weekend at the lake", "#a8b5c7"),
             ("FirstGen", "Hey cleaning companies:", "your new site, free for 30 days.", p.get("target_img"))]
    y = 40
    for i, (who, hook, body, col) in enumerate(posts):
        h += (f'<div id="{sid}p{i}" style="position:absolute;left:16px;right:16px;top:{y}px;height:520px;border-radius:18px;background:#fff;'
              f'box-shadow:0 2px 8px rgba(0,0,0,.08);overflow:hidden"><div style="padding:16px 18px;font:700 18px/1 IN;color:#222">{who}</div>' +
              (f'<div style="margin:0 18px;height:300px;border-radius:12px;background:#000 url(../assets/pages/{col}) center 30%/cover"></div>'
               if col and col.endswith(".jpg") else f'<div style="margin:0 18px;height:300px;border-radius:12px;background:{col or ACC}"></div>') +
              f'<div style="padding:16px 18px;font:700 24px/1.25 IN;color:#16181d">{hook}</div>'
              f'<div style="padding:0 18px;font:400 19px/1.3 IN;color:#4a4f58">{body}</div></div>')
        y += 560
    h += '</div></div>'
    h += f'<div class="big rv" id="{sid}g" style="left:80px;right:auto;width:470px;top:300px;font-size:44px;color:{DIM}">“Hey local businesses” → scroll</div>'
    h += f'<div class="big rv" id="{sid}s" style="left:1050px;right:auto;width:470px;top:300px;font-size:44px">“Hey cleaning companies” → <span class="acc">stop</span></div>'
    js += _rv(f"#{sid}g", p["t_generic"], L) + _rv(f"#{sid}s", p["t_target"], L)
    js += f'tl.to("#{sid}fd",{{y:-600,duration:.9,ease:"power2.inOut"}},{L(p["t_generic"]) + 0.6:.4f});'
    js += f'tl.to("#{sid}fd",{{y:-1120,duration:1.1,ease:"power3.out"}},{L(p["t_target"]):.4f});'
    js += f'tl.fromTo("#{sid}p2",{{boxShadow:"0 0 0 0 rgba(45,123,255,0)"}},{{boxShadow:"0 0 0 6px rgba(45,123,255,.9)",duration:.3,immediateRender:false}},{L(p.get("t_stop", p["t_target"] + 1.2)):.4f});'
    return h, js


def images(sid, p, a, dur, L):
    """Row of image cards (e.g. the three cleaning ads): {items:[{t, img, label, sub}], h}"""
    h, js = _head(sid, p, a, L)
    n = len(p["items"]); W = 300; gap = (1600 - n * W) // (n + 1); hh = p.get("h", 533)
    for i, it in enumerate(p["items"]):
        x = gap + i * (W + gap)
        h += (f'<div class="rv" id="{sid}c{i}" style="position:absolute;left:{x}px;top:{p.get("top", 250)}px;width:{W}px">'
              f'<div style="width:{W}px;height:{hh}px;border-radius:22px;overflow:hidden;box-shadow:0 0 0 6px #262a31,0 20px 50px rgba(0,0,0,.45);'
              f'background:#000 url(../assets/pages/{it["img"]}) center/cover"></div>'
              f'<div style="margin-top:22px;text-align:center;font:700 30px/1.1 SG;color:{TXT}">{H.escape(it["label"])}</div>'
              f'<div style="margin-top:8px;text-align:center;font:400 21px/1.3 IN;color:{DIM}">{H.escape(it.get("sub", ""))}</div></div>')
        js += _rv(f"#{sid}c{i}", it["t"], L, 30, 0.5)
    return h, js


def steps(sid, p, a, dur, L):
    """Chips joined by a progress line, lit one by one: {items:[{t,label}], t_done, done}"""
    h, js = _head(sid, p, a, L)
    n = len(p["items"]); x0, x1, y = 170, 1430, p.get("y", 470)
    h += (f'<div style="position:absolute;left:{x0}px;width:{x1 - x0}px;top:{y + 32}px;height:6px;border-radius:3px;background:rgba(255,255,255,.08)">'
          f'<div id="{sid}pl" style="position:absolute;inset:0;border-radius:3px;background:{ACC};transform-origin:0 50%;transform:scaleX(0)"></div></div>')
    for i, it in enumerate(p["items"]):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        h += f'<div class="chip rv" id="{sid}c{i}" style="left:{x:.0f}px;top:{y}px;transform:translateX(-50%)">{H.escape(it["label"])}</div>'
        js += f'tl.fromTo("#{sid}c{i}",{{opacity:0,scale:.85}},{{opacity:1,scale:1,duration:.35,ease:"back.out(1.6)",immediateRender:false}},{L(it["t"]):.4f});'
        if i: js += f'tl.to("#{sid}pl",{{scaleX:{i / (n - 1):.3f},duration:.35,ease:"power2.out"}},{L(it["t"]) - 0.1:.4f});'
    if p.get("done"):
        h += f'<div class="big rv" id="{sid}d" style="top:{y + 190}px;text-align:center;font-size:64px">{p["done"]}</div>'
        js += _rv(f"#{sid}d", p["t_done"], L)
    return h, js


def compare(sid, p, a, dur, L):
    """Two cards side by side: {left:{t,head,body,mark}, right:{...}}"""
    h, js = _head(sid, p, a, L)
    for k, side in (("l", "left"), ("r", "right")):
        c = p[side]; x = 110 if k == "l" else 830
        mk = {"ok": f'<span style="color:{OK}">✓</span> ', "x": f'<span style="color:{BAD}">✕</span> '}.get(c.get("mark"), "")
        h += (f'<div class="card2 rv" id="{sid}{k}" style="left:{x}px;top:{p.get("top", 300)}px;width:680px">'
              f'<div style="font:700 40px/1.15 SG;color:{TXT}">{mk}{c["head"]}</div>'
              f'<div style="margin-top:16px;font:400 28px/1.35 IN;color:{DIM}">{c.get("body", "")}</div></div>')
        js += _rv(f"#{sid}{k}", c["t"], L)
    return h, js


ANIMS = {"title_list": title_list, "big": big, "bars": bars, "equation": equation, "phone": phone, "loop": loop,
         "feed": feed, "images": images, "steps": steps, "compare": compare}


# ======================================================================================================================
# Lance's rule 5 (2026-12-16): every animation keeps moving the whole time it's on screen — builds, highlights,
# counters, cursor moves. Nothing pops in and sits. Every scene is wrapped: a slow push-in on the content, a soft light
# sweep drifting across the background, and the newest built element "breathes" (accent glow) until the next one lands.
# ======================================================================================================================
ANIM_CSS += f"""
.an .mv{{position:absolute;inset:0;transform-origin:50% 45%}}
.an .sweep{{position:absolute;top:-200px;width:900px;height:1300px;left:-900px;
  background:radial-gradient(closest-side,rgba(45,123,255,.10),rgba(45,123,255,0));pointer-events:none}}
.an .glow{{box-shadow:0 0 0 2px rgba(45,123,255,.55),0 12px 30px rgba(0,0,0,.3)}}
.an .num{{font:700 120px/1 SG;color:{TXT};font-variant-numeric:tabular-nums}}
.an .lbl{{font:700 26px/1.2 IN;color:{DIM};letter-spacing:.02em}}
.an .tile{{position:absolute;width:150px;height:150px;border-radius:18px;background:{CARD};display:flex;align-items:center;
  justify-content:center;font:700 34px/1 SG;color:{DIM};box-shadow:0 10px 24px rgba(0,0,0,.3)}}
.an .bub{{position:absolute;padding:24px 30px;border-radius:26px;background:{CARD};font:700 40px/1.2 SG;color:{TXT};
  box-shadow:0 14px 34px rgba(0,0,0,.35)}}
.an .fig{{position:absolute;width:90px;height:150px}}
.an .msg{{position:absolute;max-width:900px;padding:22px 28px;border-radius:20px;font:400 28px/1.4 IN;color:{TXT}}}
"""

def _moving(fn):
    def wrapped(sid, p, a, dur, L):
        h, js = fn(sid, p, a, dur, L)
        h = f'<div class="sweep" id="{sid}sw"></div><div class="mv" id="{sid}mv">{h}</div>'
        js += (f'tl.fromTo("#{sid}mv",{{scale:1}},{{scale:1.04,duration:{max(0.5, dur):.3f},ease:"none",immediateRender:false}},{a:.4f});'
               f'tl.fromTo("#{sid}sw",{{x:0}},{{x:3400,duration:{max(4.0, dur):.3f},ease:"none",immediateRender:false}},{a:.4f});')
        # the newest built element breathes until the next one lands (and the last one until the scene ends)
        builds = sorted(p.get("_builds", []), key=lambda x: x[1])
        for n, (sel, t) in enumerate(builds):
            t0 = L(t) + 0.5; t1 = (L(builds[n + 1][1]) if n + 1 < len(builds) else a + dur) - 0.05
            if t1 - t0 < 0.6: continue
            reps = max(1, int((t1 - t0) / 1.2) - 1)
            js += (f'tl.to("{sel}",{{boxShadow:"0 0 0 3px rgba(45,123,255,.65),0 14px 34px rgba(0,0,0,.35)",duration:.6,'
                   f'ease:"sine.inOut",yoyo:true,repeat:{reps}}},{t0:.4f});tl.set("{sel}",{{boxShadow:""}},{t1:.4f});')
        return h, js
    return wrapped

def _with_builds(fn, picker):
    def f(sid, p, a, dur, L):
        p = dict(p); p["_builds"] = picker(sid, p); return fn(sid, p, a, dur, L)
    return f

def counter(sid, p, a, dur, L):
    """Rolling numbers: {items:[{t, from, to, prefix, suffix, dec, label, x, y, size, dur}], arrows:[{t, x, y, w}]}"""
    h, js = _head(sid, p, a, L)
    for i, it in enumerate(p["items"]):
        x, y = it.get("x", 110), it.get("y", 330)
        h += (f'<div class="rv" id="{sid}c{i}" style="position:absolute;left:{x}px;top:{y}px">'
              f'<div class="num" id="{sid}n{i}" style="font-size:{it.get("size", 120)}px">{it.get("prefix", "")}{it.get("from", 0)}{it.get("suffix", "")}</div>'
              f'<div class="lbl" style="margin-top:14px">{H.escape(it.get("label", ""))}</div></div>')
        js += _rv(f"#{sid}c{i}", it["t"], L)
        d = it.get("dur", 1.2); fr = 30; steps = max(2, int(d * fr)); dec = it.get("dec", 0)
        vals = []
        for k in range(steps + 1):
            u = k / steps; u = 1 - (1 - u) ** 3
            v = it.get("from", 0) + (it["to"] - it.get("from", 0)) * u
            vals.append(f"{v:,.{dec}f}")
        js += (f'[{",".join(json_q(v) for v in vals)}].forEach((v,k)=>tl.set("#{sid}n{i}",{{textContent:"{it.get("prefix", "")}"+v+"{it.get("suffix", "")}"}},'
               f'{L(it["t"]) + 0.15:.4f}+k*{d / steps:.4f}));')
    for i, ar in enumerate(p.get("arrows", [])):
        h += (f'<div class="arw" id="{sid}a{i}" style="position:absolute;left:{ar["x"]}px;top:{ar["y"]}px;width:{ar.get("w", 120)}px;height:6px;'
              f'border-radius:3px;background:{ACC};transform-origin:0 50%;transform:scaleX(0)"></div>')
        js += f'tl.to("#{sid}a{i}",{{scaleX:1,duration:.4,ease:"power2.out"}},{L(ar["t"]):.4f});'
    return h, js

def json_q(v): return '"' + str(v) + '"'

def tiles(sid, p, a, dur, L):
    """n tiles light up; all but `keep` dim + strike at t_cut; kept ones glow. {n, keep, t_all, t_cut, t_win, label_all, label_keep}"""
    h, js = _head(sid, p, a, L)
    n = p.get("n", 15); cols = p.get("cols", 8); x0, y0 = 140, 290
    for i in range(n):
        x = x0 + (i % cols) * 180; y = y0 + (i // cols) * 185
        h += f'<div class="tile" id="{sid}t{i}" style="left:{x}px;top:{y}px;opacity:0">AD {i + 1}</div>'
        js += f'tl.fromTo("#{sid}t{i}",{{opacity:0,scale:.8}},{{opacity:1,scale:1,duration:.25,ease:"back.out(1.6)",immediateRender:false}},{L(p["t_all"]) + i * 0.08:.4f});'
        if i in p.get("keep", []):
            js += (f'tl.to("#{sid}t{i}",{{background:"{ACC}",color:"{TXT}",duration:.3}},{L(p["t_win"]):.4f});'
                   f'tl.to("#{sid}t{i}",{{scale:1.08,duration:.6,ease:"sine.inOut",yoyo:true,repeat:{max(1, int(dur))}}},{L(p["t_win"]) + 0.4:.4f});')
        else:
            js += f'tl.to("#{sid}t{i}",{{opacity:.25,duration:.35}},{L(p["t_cut"]) + (i % 5) * 0.06:.4f});'
    if p.get("caption"):
        h += f'<div class="big rv" id="{sid}cap" style="top:{y0 + ((n - 1) // cols + 1) * 185 + 30}px;font-size:52px">{p["caption"]}</div>'
        js += _rv(f"#{sid}cap", p["t_win"], L)
    return h, js

def funnel(sid, p, a, dur, L):
    """Funnel steps (widths shrink); a leak glows red at t_leak; fixed (green) at t_fix. {steps:[label], leak, t, t_leak, t_fix}"""
    h, js = _head(sid, p, a, L)
    st = p["steps"]; top = 280
    for i, s in enumerate(st):
        w = 1100 - i * 170; x = 800 - w / 2; y = top + i * 112
        h += (f'<div class="it rv" id="{sid}f{i}" style="position:absolute;left:{x:.0f}px;top:{y}px;width:{w}px;height:88px;margin:0;'
              f'justify-content:center;font-weight:700">{H.escape(s)}</div>')
        js += _rv(f"#{sid}f{i}", p["t"] + i * 0.35, L)
    k = p["leak"]
    js += (f'tl.to("#{sid}f{k}",{{background:"rgba(255,107,94,.22)",boxShadow:"0 0 0 3px {BAD}",duration:.3}},{L(p["t_leak"]):.4f});'
           f'tl.to("#{sid}f{k}",{{x:-8,duration:.08,yoyo:true,repeat:7}},{L(p["t_leak"]) + 0.3:.4f});')
    if p.get("t_fix"):
        js += f'tl.to("#{sid}f{k}",{{background:"rgba(52,199,123,.18)",boxShadow:"0 0 0 3px {OK}",x:0,duration:.35}},{L(p["t_fix"]):.4f});'
    return h, js

def chat(sid, p, a, dur, L):
    """Chat with Claude (illustration): messages type out. {msgs:[{t, who:'you'|'claude', text, dur}]}"""
    h, js = _head(sid, p, a, L)
    y = p.get("top", 260)
    for i, m in enumerate(p["msgs"]):
        you = m["who"] == "you"
        bg = "rgba(45,123,255,.18)" if you else CARD
        side = "right:140px" if you else "left:140px"
        h += f'<div class="msg rv" id="{sid}m{i}" style="{side};top:{y}px;background:{bg}"><span id="{sid}mt{i}"></span></div>'
        js += _rv(f"#{sid}m{i}", m["t"], L, 14, 0.3)
        txt = m["text"]; d = m.get("dur", min(2.5, 0.03 * len(txt))); n = max(1, int(d * 30))
        parts = [txt[:max(1, round(len(txt) * (k + 1) / n))] for k in range(n)]
        js += (f'{json.dumps(parts)}.forEach((s,k)=>tl.set("#{sid}mt{i}",{{textContent:s}},{L(m["t"]) + 0.1:.4f}+k*{d / n:.4f}));')
        y += 40 + 40 * (len(txt) // 52 + 1) + 30
    h += '<div class="src">Illustration</div>'
    return h, js

def checkout(sid, p, a, dur, L):
    """A generic checkout card (illustration); wallet buttons slide in at t_pay. {t, t_pay}"""
    h, js = _head(sid, p, a, L)
    h += (f'<div class="card2 rv" id="{sid}co" style="left:470px;top:250px;width:660px">'
          f'<div style="font:700 34px/1.2 SG;color:{TXT}">Start your free 30 days</div>'
          f'<div style="margin-top:22px;height:56px;border-radius:12px;background:rgba(255,255,255,.06)"></div>'
          f'<div style="margin-top:14px;height:56px;border-radius:12px;background:rgba(255,255,255,.06)"></div>'
          f'<div id="{sid}ap" style="margin-top:26px;height:60px;border-radius:12px;background:#ECEAE4;color:#111;font:700 24px/60px IN;text-align:center;opacity:0">  Pay</div>'
          f'<div id="{sid}gp" style="margin-top:14px;height:60px;border-radius:12px;background:#ECEAE4;color:#111;font:700 24px/60px IN;text-align:center;opacity:0">G Pay</div></div>')
    js += _rv(f"#{sid}co", p["t"], L)
    js += (f'tl.fromTo("#{sid}ap",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.35,ease:"power3.out",immediateRender:false}},{L(p["t_pay"]):.4f});'
           f'tl.fromTo("#{sid}gp",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:.35,ease:"power3.out",immediateRender:false}},{L(p["t_pay"]) + 0.35:.4f});')
    h += '<div class="src">Illustration (Apple Pay and Google Pay added at checkout)</div>'
    return h, js

def bubbles(sid, p, a, dur, L):
    """Champagne-glass call-out: a vague bubble gets no response; a specific one builds and one figure lights up.
    {t_vague, t_specific, parts:[{t, text}], t_turn}"""
    h, js = _head(sid, p, a, L)
    for i in range(6):                                     # a crowd of simple figures
        x = 880 + i * 115
        h += (f'<svg class="fig" id="{sid}g{i}" style="left:{x}px;top:{p.get("ytop", 470)}px" viewBox="0 0 90 150"><circle cx="45" cy="28" r="22" fill="#3a404b"/>'
              f'<rect x="18" y="58" width="54" height="86" rx="20" fill="#3a404b"/></svg>')
    h += f'<div class="bub rv" id="{sid}v" style="left:110px;top:300px">“Hey, you.”</div>'
    js += _rv(f"#{sid}v", p["t_vague"], L)
    js += f'tl.to("#{sid}v",{{opacity:.35,duration:.4}},{L(p["t_specific"]) - 0.1:.4f});'
    h += f'<div class="bub rv" id="{sid}s" style="left:110px;top:430px;max-width:640px;font-size:34px"><span id="{sid}st"></span></div>'
    js += _rv(f"#{sid}s", p["t_specific"], L)
    acc = ""
    for pt in p["parts"]:
        acc = (acc + " " + pt["text"]).strip()
        js += f'tl.set("#{sid}st",{{textContent:{json.dumps("“" + acc + "”")}}},{L(pt["t"]):.4f});'
    js += (f'tl.to("#{sid}g3 circle, #{sid}g3 rect",{{attr:{{fill:"{ACC}"}},duration:.3}},{L(p["t_turn"]):.4f});'
           f'tl.to("#{sid}g3",{{y:-18,duration:.35,ease:"power2.out",yoyo:true,repeat:{max(1, int(dur / 0.7))}}},{L(p["t_turn"]) + 0.3:.4f});')
    return h, js

def curve(sid, p, a, dur, L):
    """Spend vs return: the line draws, a dot rides it, the plateau gets marked. {t, t_dot, t_flat, labels}"""
    h, js = _head(sid, p, a, L)
    pts = [(160 + 1200 * u, 780 - 430 * (1 - (1 - u) ** 2.4)) for u in [i / 60 for i in range(61)]]
    path = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    h += (f'<svg style="position:absolute;left:0;top:0" width="1600" height="900">'
          f'<line x1="160" y1="780" x2="1400" y2="780" stroke="rgba(236,234,228,.25)" stroke-width="3"/>'
          f'<line x1="160" y1="780" x2="160" y2="300" stroke="rgba(236,234,228,.25)" stroke-width="3"/>'
          f'<path id="{sid}pa" d="{path}" fill="none" stroke="{ACC}" stroke-width="7" stroke-linecap="round" stroke-dasharray="2000" stroke-dashoffset="2000"/>'
          f'<circle id="{sid}dot" r="13" fill="{TXT}" cx="160" cy="780" opacity="0"/></svg>'
          f'<div class="lbl" style="position:absolute;left:1240px;top:800px">Spend →</div>'
          f'<div class="lbl" style="position:absolute;left:40px;top:540px;transform:rotate(-90deg);transform-origin:0 0">Return</div>')
    js += f'tl.to("#{sid}pa",{{attr:{{"stroke-dashoffset":0}},duration:1.4,ease:"power2.inOut"}},{L(p["t"]):.4f});'
    t0 = L(p["t_dot"]); n = 60; d = max(2.0, L(p.get("t_flat", p["t_dot"] + 4)) - t0)
    js += f'tl.set("#{sid}dot",{{attr:{{opacity:1}}}},{t0:.4f});'
    js += f'{json.dumps([[round(x), round(y)] for x, y in pts])}.forEach((q,k)=>tl.set("#{sid}dot",{{attr:{{cx:q[0],cy:q[1]}}}},{t0:.4f}+k*{d / n:.4f}));'
    if p.get("t_flat"):
        h += f'<div class="big rv" id="{sid}fl" style="left:980px;right:auto;width:520px;top:600px;font-size:44px">{p.get("flat_text", "…until it flattens")}</div>'
        js += _rv(f"#{sid}fl", p["t_flat"], L)
    for i, lb in enumerate(p.get("labels", [])):
        h += f'<div class="big rv" id="{sid}lb{i}" style="left:{lb.get("x", 220)}px;right:auto;width:620px;top:{lb.get("y", 330)}px;font-size:{lb.get("size", 48)}px">{lb["html"]}</div>'
        js += _rv(f"#{sid}lb{i}", lb["t"], L)
    return h, js

def chain(sid, p, a, dur, L):
    """Numbers chain: each node is a FIXED-WIDTH box (number + label centred), arrows live in the 72 px gaps between
    boxes, so nothing can overlap or touch (rule 7); the number size shrinks to fit its box."""
    n = len(p["nodes"]); gap = 1360 / n; bw = gap - 72
    txt = lambda nd: f'{nd.get("prefix", "")}{nd["to"]:,}{nd.get("suffix", "")}'
    size = min(p.get("size", 84), int(bw / (0.66 * max(len(txt(nd)) for nd in p["nodes"]))))
    h, js = _head(sid, p, a, L); y = p.get("y", 400)
    for i, nd in enumerate(p["nodes"]):
        x = 120 + i * gap
        h += (f'<div class="rv" id="{sid}c{i}" style="position:absolute;left:{x:.0f}px;top:{y}px;width:{bw:.0f}px;text-align:center">'
              f'<div class="num" id="{sid}n{i}" style="font-size:{size}px">{nd.get("prefix", "")}{nd.get("from", 0)}{nd.get("suffix", "")}</div>'
              f'<div class="lbl" style="margin-top:14px">{H.escape(nd.get("label", ""))}</div></div>')
        js += _rv(f"#{sid}c{i}", nd["t"], L)
        d = nd.get("dur", 0.9); steps = max(2, int(d * 30)); dec = nd.get("dec", 0)
        vals = [f"{nd.get('from', 0) + (nd['to'] - nd.get('from', 0)) * (1 - (1 - k / steps) ** 3):,.{dec}f}" for k in range(steps + 1)]
        js += (f'{json.dumps(vals)}.forEach((v,k)=>tl.set("#{sid}n{i}",{{textContent:"{nd.get("prefix", "")}"+v+"{nd.get("suffix", "")}"}},'
               f'{L(nd["t"]) + 0.15:.4f}+k*{d / steps:.4f}));')
        if i:
            ax = x - 72 + 14
            h += (f'<div class="arw" id="{sid}a{i}" style="position:absolute;left:{ax:.0f}px;top:{y + size * 0.5:.0f}px;width:44px;height:6px;'
                  f'border-radius:3px;background:{ACC};transform-origin:0 50%;transform:scaleX(0)"></div>')
            js += f'tl.to("#{sid}a{i}",{{scaleX:1,duration:.35,ease:"power2.out"}},{L(nd["t"]) - 0.15:.4f});'
    return h, js

import json
_pick_items = lambda key, pref: (lambda sid, p: [(f"#{sid}{pref}{i}", it["t"]) for i, it in enumerate(p.get(key, []))])
ANIMS.update({
 "title_list": _moving(_with_builds(title_list, _pick_items("items", "i"))),
 "big": _moving(_with_builds(big, _pick_items("lines", "l"))),
 "bars": _moving(_with_builds(bars, _pick_items("bars", "r"))),
 "equation": _moving(equation), "phone": _moving(phone), "loop": _moving(loop), "feed": _moving(feed),
 "images": _moving(_with_builds(images, _pick_items("items", "c"))),
 "steps": _moving(_with_builds(steps, _pick_items("items", "c"))),
 "compare": _moving(_with_builds(compare, lambda sid, p: [(f"#{sid}l", p["left"]["t"]), (f"#{sid}r", p["right"]["t"])])),
 "counter": _moving(_with_builds(counter, _pick_items("items", "c"))), "tiles": _moving(tiles), "funnel": _moving(funnel),
 "chat": _moving(chat), "checkout": _moving(checkout), "bubbles": _moving(bubbles), "curve": _moving(curve),
 "chain": _moving(chain),
})
