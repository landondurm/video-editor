"""Money figure: centred price/revenue with a raised currency mark and a period ('/mo'), short rule, label below."""
META = {
    "id": "stat-money",
    "name": "Money figure",
    "category": "stats",
    "size": "S",
    "box": [500, 300],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "a single amount of money said out loud, especially a price or revenue per period ($497/mo, $12k a month)",
    "min_dur": 3.0,
    "hold_t": 2.2,
    "slots": {
        "currency": {"type": "text", "max": 1, "example": "$"},
        "value":    {"type": "number", "max": 5, "example": 12400, "note": "counts up; use 12.4 + unit 'k' for compact"},
        "unit":     {"type": "text", "max": 2, "example": "", "note": "k, M (optional)"},
        "period":   {"type": "text", "max": 6, "example": "/mo", "note": "/mo, /yr, a year (optional)"},
        "label":    {"type": "text", "max": 44, "example": "in recurring revenue from one service"},
    },
}

def _dec(v):
    return min(2, len(str(v).split(".")[1])) if isinstance(v, float) and not float(v).is_integer() else 0

def build(s, u):
    v = float(s["value"]); d = _dec(s["value"]); txt = f"{v:,.{d}f}"
    chars = len(txt) + len(s["unit"]) + 0.45 * len(s["currency"]) + 0.32 * len(s["period"])
    fs = min(130, 470 / (max(1, chars) * 0.58))
    html = f"""
  <div class="hf ts {u.id}-fig" id="{u.id}-fig">
    <span class="{u.id}-cur acc">{u.esc(s['currency'])}</span><span id="{u.id}-n">{txt}</span><span>{u.esc(s['unit'])}</span><span class="bb {u.id}-per" id="{u.id}-per">{u.esc(s['period'])}</span>
  </div>
  <div class="gs" id="{u.id}-rule"></div>
  <div class="bf ts" id="{u.id}-lab">{u.esc(s['label'])}</div>"""
    css = f"""
#{u.id}-in{{display:flex;flex-direction:column;align-items:center;text-align:center;height:300px;justify-content:center;}}
.{u.id}-fig{{font-size:calc({fs:.0f}px*var(--head-scale));line-height:1;letter-spacing:-0.045em;text-wrap:nowrap;display:flex;align-items:flex-start;font-variant-numeric:tabular-nums;}}
.{u.id}-cur{{font-size:.45em;margin-top:.14em;margin-right:.06em;letter-spacing:0;}}
.{u.id}-per{{font-size:max(26px,.24em);letter-spacing:0;align-self:flex-end;margin:0 0 .5em .3em;color:var(--txt);}}
#{u.id}-rule{{width:64px;height:5px;background:var(--accent);margin:22px 0 18px;}}
#{u.id}-lab{{font-size:28px;line-height:1.28;max-width:460px;}}"""
    anim = (u.stamp(f"#{u.id}-fig", 6, "{opacity:0, y:16}", "{opacity:1, y:0}") +
            u.count(f"#{u.id}-n", 0, v, 6, 42, decimals=d) +
            u.stamp(f"#{u.id}-per", 44, "{opacity:0, x:-8}", "{opacity:1, x:0}", 6) +
            u.stamp(f"#{u.id}-rule", 24, "{scaleX:0, transformOrigin:'50% 50%'}", "{scaleX:1}", 8) +
            u.stamp(f"#{u.id}-lab", 30))
    return html, css, anim
