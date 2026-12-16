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
.an .it{{display:flex;align-items:center;gap:26px;margin:0 0 26px;padding:22px 30px;border-radius:16px;background:{CARD};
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
.an .node{{position:absolute;width:300px;margin-left:-150px;padding:20px 22px;border-radius:16px;background:{CARD};text-align:center;
  font:700 26px/1.25 IN;color:{TXT};box-shadow:0 12px 30px rgba(0,0,0,.3)}}
.an .chip{{position:absolute;padding:20px 30px;border-radius:999px;background:{CARD};font:700 30px/1 IN;color:{TXT};
  box-shadow:0 12px 30px rgba(0,0,0,.3)}}
.an .card2{{position:absolute;border-radius:20px;background:{CARD};padding:34px 38px;box-shadow:0 14px 36px rgba(0,0,0,.3)}}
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
    h += f'<div class="phone rv" id="{sid}ph" style="left:{x}px;top:70px"><div class="scr"></div><div class="tm">{H.escape(p.get("time", "9:41"))}</div>'
    for i, n in enumerate(p["notes"]):
        h += f'<div class="nt rv" id="{sid}n{i}" style="top:{210 + i * 118}px"><b>{H.escape(n["app"])}</b><strong>{H.escape(n["title"])}</strong><br>{H.escape(n["body"])}</div>'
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
    cx, cy, r = 800, 520, 250; n = len(p["nodes"])
    h += (f'<svg style="position:absolute;left:0;top:0" width="1600" height="860"><circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
          f'stroke="rgba(236,234,228,.14)" stroke-width="4" stroke-dasharray="10 12"/>'
          f'<circle id="{sid}dot" cx="{cx}" cy="{cy - r}" r="11" fill="{ACC}" opacity="0"/></svg>')
    h += f'<div class="big rv" id="{sid}c" style="left:{cx - 230}px;width:460px;right:auto;top:{cy - 40}px;text-align:center;font-size:44px">{p.get("center", "")}</div>'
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
        h += f'<div class="big rv" id="{sid}d" style="top:{y + 150}px;text-align:center;font-size:64px">{p["done"]}</div>'
        js += _rv(f"#{sid}d", p["t_done"], L)
    return h, js


def compare(sid, p, a, dur, L):
    """Two cards side by side: {left:{t,head,body,mark}, right:{...}}"""
    h, js = _head(sid, p, a, L)
    for k, side in (("l", "left"), ("r", "right")):
        c = p[side]; x = 110 if k == "l" else 830
        mk = {"ok": f'<span style="color:{OK}">✓</span> ', "x": f'<span style="color:{BAD}">✕</span> '}.get(c.get("mark"), "")
        h += (f'<div class="card2 rv" id="{sid}{k}" style="left:{x}px;top:{p.get("top", 300)}px;width:660px">'
              f'<div style="font:700 40px/1.15 SG;color:{TXT}">{mk}{c["head"]}</div>'
              f'<div style="margin-top:16px;font:400 28px/1.35 IN;color:{DIM}">{c.get("body", "")}</div></div>')
        js += _rv(f"#{sid}{k}", c["t"], L)
    return h, js


ANIMS = {"title_list": title_list, "big": big, "bars": bars, "equation": equation, "phone": phone, "loop": loop,
         "feed": feed, "images": images, "steps": steps, "compare": compare}
