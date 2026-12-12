"""Hero number: one huge figure, left-aligned, eyebrow above and a plain-language label below."""
META = {
    "id": "stat-hero",
    "name": "Hero number",
    "category": "stats",
    "size": "M",
    "box": [640, 420],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top-left", "top"]},
    "use_when": "the ONE number the whole beat hangs on, said out loud (a result, a count, a rate) with a short what-it-means line",
    "min_dur": 3.0,
    "hold_t": 2.2,
    "slots": {
        "eyebrow": {"type": "text", "max": 24, "example": "Close rate"},
        "prefix":  {"type": "text", "max": 1, "example": "", "note": "e.g. $ (optional)"},
        "value":   {"type": "number", "max": 5, "example": 87, "note": "counts up from 0; decimals kept (4.5 → 4.5)"},
        "suffix":  {"type": "text", "max": 2, "example": "%", "note": "e.g. %, x, k (optional)"},
        "label":   {"type": "text", "max": 56, "example": "of booked calls now close on the first meeting"},
    },
}

def _dec(v):
    return min(2, len(str(v).split(".")[1])) if isinstance(v, float) and not float(v).is_integer() else 0

def build(s, u):
    v = float(s["value"]); d = _dec(s["value"]); txt = f"{v:,.{d}f}"
    chars = len(txt) + 0.55 * (len(s["prefix"]) + len(s["suffix"]))
    fs = min(240, 610 / (max(1, chars) * 0.57))           # auto-fit the figure to the 640 box
    html = f"""
  <div class="eyebrow ts" id="{u.id}-e">{u.esc(s['eyebrow'])}</div>
  <div class="hf ts {u.id}-row" id="{u.id}-row"><span class="acc {u.id}-aff">{u.esc(s['prefix'])}</span><span id="{u.id}-n">{txt}</span><span class="acc {u.id}-aff">{u.esc(s['suffix'])}</span></div>
  <div class="gs" id="{u.id}-rule"></div>
  <div class="bf ts" id="{u.id}-lab">{u.esc(s['label'])}</div>"""
    css = f"""
#{u.id}-in{{display:flex;flex-direction:column;align-items:flex-start;}}
.{u.id}-row{{font-size:calc({fs:.0f}px*var(--head-scale));line-height:.9;letter-spacing:-0.045em;margin-top:10px;text-wrap:nowrap;font-variant-numeric:tabular-nums;}}
.{u.id}-aff{{font-size:.55em;letter-spacing:-0.02em;}}
#{u.id}-rule{{width:120px;height:6px;background:var(--accent);margin:22px 0 20px;}}
#{u.id}-lab{{font-size:34px;line-height:1.28;max-width:560px;color:var(--txt);}}"""
    anim = (u.stamp(f"#{u.id}-e", 6) +
            u.stamp(f"#{u.id}-row", 10, "{opacity:0, y:18}", "{opacity:1, y:0}") +
            u.count(f"#{u.id}-n", 0, v, 10, 42, decimals=d) +
            u.stamp(f"#{u.id}-rule", 30, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 10) +
            u.stamp(f"#{u.id}-lab", 36))
    return html, css, anim
