"""Mini bar chart: 3-5 labelled vertical bars rising from a baseline, values on top, one bar in the accent."""
META = {
    "id": "stat-bars",
    "name": "Mini bar chart",
    "category": "stats",
    "size": "L",
    "box": [700, 560],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "3-5 quantities compared side by side (channels, months, options) where one clearly wins or the climb is the point",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "title":  {"type": "text", "max": 32, "example": "Leads by source, last 90 days"},
        "prefix": {"type": "text", "max": 1, "example": ""},
        "suffix": {"type": "text", "max": 2, "example": ""},
        "bars":   {"type": "list", "max_items": 5, "item": {"label": {"max": 14}, "value": {"type": "number", "max": 5}},
                   "example": [{"label": "Facebook", "value": 38}, {"label": "Referrals", "value": 61},
                               {"label": "Google", "value": 124}, {"label": "Door hangers", "value": 17}]},
        "hi":     {"type": "number", "max": 1, "example": 3, "note": "which bar (1-5) is the accent; 0 = the tallest"},
    },
}

def _dec(v):
    return min(2, len(str(v).split(".")[1])) if isinstance(v, float) and not float(v).is_integer() else 0

def build(s, u):
    bars = list(s["bars"])[:5] or [{"label": "", "value": 1}]
    vals = [float(b.get("value", 0)) for b in bars]; top = max(vals) or 1
    hi = int(s.get("hi") or 0) or (vals.index(max(vals)) + 1)
    n, GAP = len(bars), 24; colw = (700 - GAP * (n - 1)) / n
    texts = [f"{s['prefix']}{vals[i]:,.{_dec(b.get('value', 0))}f}{s['suffix']}" for i, b in enumerate(bars)]
    vfs = min(52, colw / (max(len(t) for t in texts) * 0.6))
    MAXH = 300; cols = []
    anim = u.stamp(f"#{u.id}-t", 4) + u.stamp(f"#{u.id}-base", 8, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 8)
    for i, b in enumerate(bars):
        v = vals[i]; d = _dec(b.get("value", 0)); h = max(4, round(MAXH * v / top)); acc = hi == i + 1
        cols.append(f"""<div class="{u.id}-col">
      <div class="hf ts {u.id}-val{' acc' if acc else ''}" id="{u.id}-v{i}">{u.esc(s['prefix'])}<span id="{u.id}-n{i}">{v:,.{d}f}</span>{u.esc(s['suffix'])}</div>
      <div class="gs {u.id}-bar{' ' + u.id + '-on' if acc else ''}" id="{u.id}-b{i}" style="height:{h}px"></div>
    </div>""")
        at = 12 + i * 5
        anim += (u.stamp(f"#{u.id}-b{i}", at, "{scaleY:0, transformOrigin:'50% 100%'}", "{scaleY:1}", 24) +
                 u.stamp(f"#{u.id}-v{i}", at + 6, "{opacity:0, y:8}", "{opacity:1, y:0}", 6) +
                 u.count(f"#{u.id}-n{i}", 0, v, at + 6, 24, decimals=d))
    labels = "".join(f'<div class="bb ts {u.id}-lab{" acc" if hi == i + 1 else ""}">{u.esc(b.get("label", ""))}</div>' for i, b in enumerate(bars))
    anim += u.stamp(f".{u.id}-lab", 20, "{opacity:0, y:8}", "{opacity:1, y:0, stagger:4*F}")
    html = f"""
  <div class="eyebrow ts" id="{u.id}-t">{u.esc(s['title'])}</div>
  <div class="{u.id}-plot">{''.join(cols)}</div>
  <div class="gs" id="{u.id}-base"></div>
  <div class="{u.id}-labs">{labels}</div>"""
    css = f"""
.{u.id}-plot,.{u.id}-labs{{display:flex;gap:{GAP}px;}}
.{u.id}-plot{{height:380px;align-items:flex-end;margin-top:16px;}}
.{u.id}-col{{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;}}
.{u.id}-val{{font-size:calc({vfs:.0f}px*var(--head-scale));line-height:1;letter-spacing:-0.035em;margin-bottom:12px;text-wrap:nowrap;font-variant-numeric:tabular-nums;}}
.{u.id}-bar{{width:72%;max-width:110px;background:color-mix(in srgb,var(--txt) 80%,transparent);border-radius:6px 6px 0 0;}}
.{u.id}-on{{background:var(--accent);}}
#{u.id}-base{{height:3px;background:var(--txt);}}
.{u.id}-lab{{flex:1;min-width:0;text-align:center;font-size:23px;line-height:1.15;margin-top:14px;height:54px;overflow:hidden;text-wrap:balance;}}"""
    return html, css, anim
