"""Loop: a ring draws on clockwise from 12 o'clock, 3-4 nodes stamp as it passes, arrowheads show the direction."""
import math

META = {
    "id": "proc-cycle",
    "name": "Cycle loop",
    "category": "process",
    "size": "M",
    "box": [700, 480],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "a repeating loop or flywheel where the last step feeds the first (3-4 stages)",
    "min_dur": 4.0,
    "hold_t": 2.6,
    "slots": {
        "center": {"type": "text", "max": 16, "example": "The review loop"},
        "nodes": {"type": "list", "max_items": 4, "max": 14, "example": ["Do the job", "Ask for a review", "Rank higher", "Get more calls"],
                  "note": "3-4 stages, clockwise from the top"},
    },
}


def build(s, u):
    nodes = [str(x) for x in (s["nodes"] or [])][:4] or ["Step"]
    n = len(nodes); cx, cy, r = 350, 240, 148; C = 2 * math.pi * r
    dots, heads, labs = "", "", ""
    for i, t in enumerate(nodes):
        a = math.radians(-90 + 360 * i / n); x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        dots += f'<circle id="{u.id}-d{i}" cx="{x:.1f}" cy="{y:.1f}" r="13" style="fill:var(--accent)"/>'
        am = math.radians(-90 + 360 * (i + 0.5) / n); hx, hy = cx + r * math.cos(am), cy + r * math.sin(am)
        heads += (f'<g transform="translate({hx:.1f} {hy:.1f}) rotate({math.degrees(am) + 90:.1f})">'
                  f'<path id="{u.id}-a{i}" d="M -9 -10 L 11 0 L -9 10 Z" style="fill:var(--txt)"/></g>')
        c, sn = math.cos(a), math.sin(a)
        if abs(c) < 0.35:                                  # top / bottom: centred above or below the node
            st = f"left:{x - 140:.0f}px;width:280px;text-align:center;justify-content:center;"
            st += f"bottom:{480 - (y - 24):.0f}px;" if sn < 0 else f"top:{y + 24:.0f}px;"
        elif c > 0:                                        # right side
            st = f"left:{x + 26:.0f}px;width:{700 - x - 26:.0f}px;text-align:left;top:{y - 50:.0f}px;height:100px;justify-content:flex-start;"
        else:                                              # left side
            st = f"right:{700 - (x - 26):.0f}px;width:{x - 26:.0f}px;text-align:right;top:{y - 50:.0f}px;height:100px;justify-content:flex-end;"
        labs += f'<div class="bb ts {u.id}-lab" id="{u.id}-l{i}" style="{st}">{u.esc(t)}</div>'
    html = f"""
  <div class="{u.id}-w">
    <svg class="gs {u.id}-svg" width="700" height="480" viewBox="0 0 700 480">
      <circle id="{u.id}-ring" cx="{cx}" cy="{cy}" r="{r}" transform="rotate(-90 {cx} {cy})" class="{u.id}-ring" style="stroke-dasharray:{C:.1f} {C:.1f};stroke-dashoffset:{C:.1f}"/>
      {heads}{dots}
    </svg>
    <div class="hf ts {u.id}-ctr" id="{u.id}-c">{u.esc(s['center'])}</div>
    {labs}
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:700px;height:480px;}}
.{u.id}-svg{{position:absolute;left:0;top:0;overflow:visible;}}
.{u.id}-ring{{fill:none;stroke:color-mix(in srgb,var(--txt) 80%,transparent);stroke-width:4;}}
.{u.id}-ctr{{position:absolute;left:{cx - 105}px;top:{cy - 80}px;height:160px;width:210px;display:flex;align-items:center;justify-content:center;text-align:center;
  font-size:calc(36px*var(--head-scale));line-height:1.05;}}
.{u.id}-lab{{position:absolute;display:flex;align-items:center;text-wrap:balance;font-size:27px;line-height:1.15;color:var(--txt);}}"""
    step = 10
    anim = u.stamp(f"#{u.id}-c", 4)
    anim += u.tween(f"#{u.id}-ring", "{strokeDashoffset:0}", 8, step * n)
    for i in range(n):
        at = 8 + step * i
        anim += u.stamp(f"#{u.id}-d{i}", at, "{scale:0, transformOrigin:'50% 50%'}", "{scale:1}", frames=6)
        anim += u.stamp(f"#{u.id}-l{i}", at + 2)
        anim += u.stamp(f"#{u.id}-a{i}", at + step // 2, "{opacity:0}", "{opacity:1}", frames=4)
    return html, css, anim
