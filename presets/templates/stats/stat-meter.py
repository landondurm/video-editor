"""Goal meter: a figure out of a target with a horizontal bar filling toward a goal tick, percent at the far end."""
META = {
    "id": "stat-meter",
    "name": "Progress to goal",
    "category": "stats",
    "size": "M",
    "box": [660, 230],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "lower-third-r", "callout-r"], "9:16": ["top"]},
    "use_when": "progress toward a stated target (raised X of Y, booked 34 of 50 slots, $68k toward a $100k month)",
    "min_dur": 3.2,
    "hold_t": 2.4,
    "slots": {
        "label":  {"type": "text", "max": 28, "example": "December revenue goal"},
        "prefix": {"type": "text", "max": 1, "example": "$"},
        "value":  {"type": "number", "max": 5, "example": 68, "note": "counts up"},
        "goal":   {"type": "number", "max": 5, "example": 100},
        "suffix": {"type": "text", "max": 2, "example": "k"},
    },
}

def _dec(v):
    return min(2, len(str(v).split(".")[1])) if isinstance(v, float) and not float(v).is_integer() else 0

def build(s, u):
    v, g = float(s["value"]), float(s["goal"]) or 1.0; d = _dec(s["value"]); dg = _dec(s["goal"])
    frac = max(0.0, min(1.0, v / g)); pct = round(100 * v / g)
    pre, suf = u.esc(s["prefix"]), u.esc(s["suffix"])
    vt, gt = f"{s['prefix']}{v:,.{d}f}{s['suffix']}", f"/{s['prefix']}{g:,.{dg}f}{s['suffix']}"
    fs = min(84, (660 - 150) / ((len(vt) + 0.5 * len(gt)) * 0.58))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-e">{u.esc(s['label'])}</div>
  <div class="{u.id}-row">
    <div class="hf ts {u.id}-fig" id="{u.id}-fig">{pre}<span id="{u.id}-n">{v:,.{d}f}</span>{suf}<span class="mut {u.id}-of">&thinsp;/&thinsp;{pre}{g:,.{dg}f}{suf}</span></div>
    <div class="hf ts acc {u.id}-pct" id="{u.id}-pct"><span id="{u.id}-p">{pct}</span>%</div>
  </div>
  <div class="{u.id}-track gs" id="{u.id}-track">
    <div class="{u.id}-fill" id="{u.id}-fill" style="width:{frac * 100:.2f}%"></div>
    <div class="{u.id}-tick" id="{u.id}-tick"></div>
  </div>"""
    css = f"""
#{u.id}-in{{padding-top:6px;}}
.{u.id}-row{{display:flex;align-items:baseline;justify-content:space-between;margin-top:14px;}}
.{u.id}-fig{{font-size:calc({fs:.0f}px*var(--head-scale));line-height:1;letter-spacing:-0.04em;text-wrap:nowrap;font-variant-numeric:tabular-nums;}}
.{u.id}-of{{font-size:.5em;letter-spacing:-0.02em;}}
.{u.id}-pct{{font-size:calc(48px*var(--head-scale));letter-spacing:-0.03em;font-variant-numeric:tabular-nums;}}
.{u.id}-track{{position:relative;height:18px;margin-top:22px;margin-right:6px;background:color-mix(in srgb,var(--txt) 24%,transparent);border-radius:9px;}}
.{u.id}-fill{{position:absolute;left:0;top:0;bottom:0;background:var(--accent);border-radius:9px;}}
.{u.id}-tick{{position:absolute;right:-6px;top:-12px;width:6px;height:42px;background:var(--txt);border-radius:3px;}}"""
    anim = (u.stamp(f"#{u.id}-e", 4) +
            u.stamp(f"#{u.id}-fig", 8) +
            u.count(f"#{u.id}-n", 0, v, 8, 42, decimals=d) +
            u.stamp(f"#{u.id}-track", 12, "{opacity:0, scaleX:.6, transformOrigin:'0 50%'}", "{opacity:1, scaleX:1}", 8) +
            u.stamp(f"#{u.id}-tick", 18, "{opacity:0, scaleY:0}", "{opacity:1, scaleY:1}", 6) +
            u.stamp(f"#{u.id}-fill", 18, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 36) +
            u.stamp(f"#{u.id}-pct", 18) +
            u.count(f"#{u.id}-p", 0, pct, 18, 36))
    return html, css, anim
