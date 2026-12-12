"""Roadmap: a winding road draws on, stops stamp along it, the travelled part fills accent up to a solid "you are here" pin."""
import math

META = {
    "id": "proc-roadmap",
    "name": "Roadmap, you are here",
    "category": "process",
    "size": "M",
    "box": [680, 340],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "showing how far along a plan or journey we are right now, with what's done and what's still ahead (3-5 stops)",
    "min_dur": 4.0,
    "hold_t": 2.8,
    "slots": {
        "eyebrow": {"type": "text", "max": 24, "example": "The 90-day plan"},
        "stops": {"type": "list", "max_items": 5, "max": 14, "example": ["Set up ads", "First leads", "Hire a tech", "Second truck"],
                  "note": "3-5 stops in order"},
        "here": {"type": "number", "max": 1, "example": 2, "note": "1-based stop we're at now"},
        "here_label": {"type": "text", "max": 14, "example": "You are here"},
    },
}


def build(s, u):
    stops = [str(x) for x in (s["stops"] or [])][:5] or ["Start"]
    n = len(stops); here = min(max(1, int(s.get("here") or 1)), n) - 1
    X0, X1, YC, A = 16, 664, 196, 30
    yf = lambda x: YC + A * math.sin((x - X0) / (X1 - X0) * 2 * math.pi + 0.35)
    pts = [(X0 + (X1 - X0) * k / 160, 0) for k in range(161)]; pts = [(x, yf(x)) for x, _ in pts]
    cum = [0.0]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(xb - xa, yb - ya))
    L = cum[-1]; d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    sx = [70 + 540 * (i / (n - 1) if n > 1 else 0.5) for i in range(n)]
    def arclen(x): return cum[min(160, max(0, round((x - X0) / (X1 - X0) * 160)))]
    Lh = arclen(sx[here])
    dots, labs = "", ""
    for i, (x, t) in enumerate(zip(sx, stops)):
        y = yf(x)
        if i == here: st = "fill:var(--accent)"; r = 14
        elif i < here: st = "fill:var(--txt)"; r = 10
        else: st = "fill:color-mix(in srgb,var(--txt) 55%,transparent)"; r = 10
        dots += f'<circle id="{u.id}-d{i}" cx="{x:.1f}" cy="{y:.1f}" r="{r}" style="{st}"/>'
        labs += (f'<div class="bb ts {u.id}-lab{" " + u.id + "-fut" if i > here else ""}" id="{u.id}-l{i}" '
                 f'style="left:{x - 66:.0f}px;top:{y + 24:.0f}px">{u.esc(t)}</div>')
    hx, hy = sx[here], yf(sx[here])
    pin = (f'<g transform="translate({hx:.1f} {hy - 20:.1f})"><path id="{u.id}-pin" '
           f'd="M 0 0 C -6 -10, -16 -18, -16 -30 A 16 16 0 1 1 16 -30 C 16 -18, 6 -10, 0 0 Z M 0 -36 A 6 6 0 1 0 0.01 -36 Z" '
           f'style="fill:var(--accent);fill-rule:evenodd"/></g>')
    lx = min(max(hx, 110), 680 - 110)
    html = f"""
  <div class="{u.id}-w">
    <div class="eyebrow ts" id="{u.id}-eb">{u.esc(s['eyebrow'])}</div>
    <svg class="gs {u.id}-svg" width="680" height="340" viewBox="0 0 680 340">
      <path id="{u.id}-road" d="{d}" class="{u.id}-road" style="stroke-dasharray:{L:.1f} {L:.1f};stroke-dashoffset:{L:.1f}"/>
      <path id="{u.id}-done" d="{d}" class="{u.id}-done" style="stroke-dasharray:{L:.1f} {L:.1f};stroke-dashoffset:{L:.1f}"/>
      {dots}{pin}
    </svg>
    <div class="bb ts acc {u.id}-here" id="{u.id}-hl" style="left:{lx - 110:.0f}px;top:{hy - 92:.0f}px">{u.esc(s['here_label'])}</div>
    {labs}
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:680px;height:340px;}}
#{u.id}-eb{{position:absolute;left:0;top:0;width:680px;}}
.{u.id}-svg{{position:absolute;left:0;top:0;overflow:visible;}}
.{u.id}-road{{fill:none;stroke:color-mix(in srgb,var(--txt) 45%,transparent);stroke-width:7;stroke-linecap:round;}}
.{u.id}-done{{fill:none;stroke:var(--accent);stroke-width:7;stroke-linecap:round;}}
.{u.id}-lab{{position:absolute;width:132px;text-align:center;text-wrap:balance;font-size:23px;line-height:1.15;color:var(--txt);}}
.{u.id}-fut{{opacity:.75;}}
.{u.id}-here{{position:absolute;width:220px;text-align:center;font-size:22px;letter-spacing:1.5px;text-transform:uppercase;text-wrap-mode:nowrap;}}"""
    D = 30
    anim = u.stamp(f"#{u.id}-eb", 4)
    anim += u.tween(f"#{u.id}-road", "{strokeDashoffset:0}", 6, D)
    for i, x in enumerate(sx):
        at = 6 + round(D * arclen(x) / L)
        anim += u.stamp(f"#{u.id}-d{i}", at, "{scale:0, transformOrigin:'50% 50%'}", "{scale:1}", frames=4)
        anim += u.stamp(f"#{u.id}-l{i}", at + 2)
    anim += u.tween(f"#{u.id}-done", "{strokeDashoffset:" + f"{L - Lh:.1f}" + "}", 38, max(6, round(16 * Lh / L)))
    anim += u.stamp(f"#{u.id}-pin", 50, "{opacity:0, y:-14}", "{opacity:1, y:0}", frames=6)
    anim += u.stamp(f"#{u.id}-hl", 54)
    return html, css, anim
