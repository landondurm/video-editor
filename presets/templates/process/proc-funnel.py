"""Funnel: solid trapezoid tiers narrow downward, each with a leader line out to its number + label beside it."""
META = {
    "id": "proc-funnel",
    "name": "Funnel tiers",
    "category": "process",
    "size": "M",
    "box": [700, 460],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "numbers that shrink stage by stage (leads → calls → clients), 3-4 tiers with a count each",
    "min_dur": 4.0,
    "hold_t": 2.6,
    "slots": {
        "eyebrow": {"type": "text", "max": 26, "example": "Last month's ad spend"},
        "tiers": {"type": "list", "max_items": 4, "max": 22,
                  "item": {"value": {"type": "text", "max": 7}, "label": {"type": "text", "max": 22}},
                  "example": [{"value": "1,200", "label": "saw the ad"},
                              {"value": "340", "label": "clicked through"},
                              {"value": "86", "label": "booked a call"},
                              {"value": "31", "label": "became clients"}],
                  "note": "list of {value, label}, widest stage first; the last tier is the payoff (accent)"},
    },
}


def build(s, u):
    tiers = []
    for it in (s["tiers"] or [])[:4]:
        if isinstance(it, dict): tiers.append((str(it.get("value", "")), str(it.get("label", ""))))
        else: tiers.append(("", str(it)))
    n = max(1, len(tiers)); top, H, gap, FW, BW, cx = 62, 398, 12, 300, 84, 150
    th = (H - gap * (n - 1)) / n
    polys, leads, labs = "", "", ""
    for i, (v, l) in enumerate(tiers):
        y0 = top + i * (th + gap); y1 = y0 + th
        w0 = FW - (FW - BW) * (i / n); w1 = FW - (FW - BW) * ((i + 1) / n)
        p = round(28 + 72 * (i / (n - 1) if n > 1 else 1))
        fill = f"color-mix(in srgb,var(--accent) {p}%,var(--txt))"
        polys += (f'<polygon id="{u.id}-t{i}" points="{cx - w0 / 2:.1f},{y0:.1f} {cx + w0 / 2:.1f},{y0:.1f} '
                  f'{cx + w1 / 2:.1f},{y1:.1f} {cx - w1 / 2:.1f},{y1:.1f}" style="fill:{fill}"/>')
        ym = (y0 + y1) / 2; xe = cx + (w0 + w1) / 4 + 12
        leads += f'<line id="{u.id}-k{i}" x1="{xe:.1f}" y1="{ym:.1f}" x2="322" y2="{ym:.1f}" pathLength="1" class="{u.id}-lead"/>'
        last = i == n - 1
        labs += (f'<div class="{u.id}-lab" id="{u.id}-l{i}" style="top:{ym - 50:.0f}px">'
                 f'<div class="hf ts {u.id}-val{" acc" if last else ""}">{u.esc(v)}</div>'
                 f'<div class="bb ts {u.id}-cap">{u.esc(l)}</div></div>')
    html = f"""
  <div class="{u.id}-w">
    <div class="eyebrow ts" id="{u.id}-eb">{u.esc(s['eyebrow'])}</div>
    <svg class="gs {u.id}-svg" width="700" height="460" viewBox="0 0 700 460">{polys}{leads}</svg>
    {labs}
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:700px;height:460px;}}
#{u.id}-eb{{position:absolute;left:0;top:0;width:700px;}}
.{u.id}-svg{{position:absolute;left:0;top:0;overflow:visible;}}
.{u.id}-lead{{stroke:color-mix(in srgb,var(--txt) 75%,transparent);stroke-width:2;stroke-dasharray:1 1;stroke-dashoffset:1;}}
.{u.id}-lab{{position:absolute;left:340px;width:360px;height:100px;display:flex;flex-direction:column;justify-content:center;}}
.{u.id}-val{{font-size:calc(46px*var(--head-scale));line-height:1;}}
.{u.id}-cap{{font-size:25px;line-height:1.15;margin-top:4px;color:var(--txt);}}"""
    step = 8
    anim = u.stamp(f"#{u.id}-eb", 4)
    for i in range(n):
        at = 10 + step * i
        anim += u.stamp(f"#{u.id}-t{i}", at, "{opacity:0, y:-12}", "{opacity:1, y:0}", frames=6)
        anim += u.tween(f"#{u.id}-k{i}", "{strokeDashoffset:0}", at + 3, 6)
        anim += u.stamp(f"#{u.id}-l{i}", at + 6, "{opacity:0, x:-12}", "{opacity:1, x:0}")
    return html, css, anim
