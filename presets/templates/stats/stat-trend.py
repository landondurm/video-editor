"""Number + trend: right-aligned figure with an up/down delta marker and a sparkline that draws on underneath."""
META = {
    "id": "stat-trend",
    "name": "Number with trend line",
    "category": "stats",
    "size": "M",
    "box": [620, 380],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "a metric that moved over time (grew or dropped) where the trajectory matters: monthly revenue, reply rate, cost per lead",
    "min_dur": 3.2,
    "hold_t": 2.4,
    "slots": {
        "eyebrow": {"type": "text", "max": 22, "example": "Monthly leads"},
        "prefix":  {"type": "text", "max": 1, "example": ""},
        "value":   {"type": "number", "max": 5, "example": 412, "note": "the current figure; counts up"},
        "suffix":  {"type": "text", "max": 2, "example": ""},
        "delta":   {"type": "text", "max": 6, "example": "+38%", "note": "starts with - or − → the marker points down"},
        "points":  {"type": "list", "max_items": 12, "example": [120, 150, 140, 190, 230, 220, 290, 340, 412],
                    "note": "4-12 numbers, oldest first; only the shape is drawn"},
        "label":   {"type": "text", "max": 40, "example": "since we switched to the new offer"},
    },
}

def _dec(v):
    return min(2, len(str(v).split(".")[1])) if isinstance(v, float) and not float(v).is_integer() else 0

def build(s, u):
    v = float(s["value"]); d = _dec(s["value"]); txt = f"{v:,.{d}f}"
    down = str(s["delta"]).strip()[:1] in "-−"
    pts = [float(p) for p in s["points"]][:12] or [0, 1]
    if len(pts) < 2: pts = pts * 2
    lo, hi = min(pts), max(pts); span = (hi - lo) or 1
    W, Hh, pad = 600, 110, 10
    xy = [(pad + i * (W - 2 * pad) / (len(pts) - 1), pad + (Hh - 2 * pad) * (1 - (p - lo) / span)) for i, p in enumerate(pts)]
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in xy)
    ex, ey = xy[-1]
    tri = "0,0 22,0 11,-18" if not down else "0,-18 22,-18 11,0"
    chars = len(txt) + 0.6 * (len(s["prefix"]) + len(s["suffix"]))
    fs = min(150, 430 / (max(1, chars) * 0.57))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-e">{u.esc(s['eyebrow'])}</div>
  <div class="{u.id}-row">
    <div class="{u.id}-delta" id="{u.id}-d">
      <svg class="gs" width="22" height="18" viewBox="0 -18 22 18"><polygon points="{tri}" style="fill:var(--accent)"/></svg>
      <span class="hf ts acc">{u.esc(s['delta'])}</span>
    </div>
    <div class="hf ts {u.id}-num" id="{u.id}-num"><span class="{u.id}-aff">{u.esc(s['prefix'])}</span><span id="{u.id}-n">{txt}</span><span class="{u.id}-aff">{u.esc(s['suffix'])}</span></div>
  </div>
  <svg class="gs {u.id}-spark" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}">
    <line x1="{pad}" y1="{Hh - 1}" x2="{W - pad}" y2="{Hh - 1}" style="stroke:color-mix(in srgb,var(--txt) 30%,transparent);stroke-width:2"/>
    <path id="{u.id}-line" d="{path}" pathLength="100" style="fill:none;stroke:var(--txt);stroke-width:5;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:100;stroke-dashoffset:0"/>
    <circle id="{u.id}-dot" cx="{ex:.1f}" cy="{ey:.1f}" r="9" style="fill:var(--accent)"/>
  </svg>
  <div class="bf ts" id="{u.id}-lab">{u.esc(s['label'])}</div>"""
    css = f"""
#{u.id}-in{{display:flex;flex-direction:column;align-items:flex-end;text-align:right;}}
.{u.id}-row{{display:flex;align-items:baseline;justify-content:flex-end;gap:22px;margin-top:6px;}}
.{u.id}-delta{{display:flex;align-items:center;gap:8px;font-size:calc(38px*var(--head-scale));letter-spacing:-0.02em;}}
.{u.id}-num{{font-size:calc({fs:.0f}px*var(--head-scale));line-height:.95;letter-spacing:-0.045em;text-wrap:nowrap;font-variant-numeric:tabular-nums;}}
.{u.id}-aff{{font-size:.6em;}}
.{u.id}-spark{{display:block;margin-top:14px;overflow:visible;}}
#{u.id}-lab{{font-size:28px;line-height:1.3;margin-top:16px;max-width:600px;}}"""
    anim = (u.stamp(f"#{u.id}-e", 6) +
            u.stamp(f"#{u.id}-num", 10, "{opacity:0, y:16}", "{opacity:1, y:0}") +
            u.count(f"#{u.id}-n", 0, v, 10, 42, decimals=d) +
            u.set(f"#{u.id}-line", "{strokeDashoffset:100}", 0) +
            u.tween(f"#{u.id}-line", "{strokeDashoffset:0}", 14, 36) +
            u.stamp(f"#{u.id}-dot", 50, "{opacity:0, scale:0, transformOrigin:'50% 50%'}", "{opacity:1, scale:1}", 6) +
            u.stamp(f"#{u.id}-d", 52, "{opacity:0, y:%d}" % (10 if not down else -10), "{opacity:1, y:0}") +
            u.stamp(f"#{u.id}-lab", 30))
    return html, css, anim
