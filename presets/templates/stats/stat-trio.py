"""Stat trio: three figures across a lower-third strip, split by thin vertical rules, one figure in the accent."""
import re
META = {
    "id": "stat-trio",
    "name": "Three-stat strip",
    "category": "stats",
    "size": "strip",
    "box": [1560, 190],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["lower-third", "top-band"]},
    "use_when": "the speaker rattles off three results in a row (e.g. clients, revenue, years); one of them is the headline",
    "min_dur": 3.5,
    "hold_t": 2.4,
    "slots": {
        "items": {"type": "list", "max_items": 3, "item": {"value": {"max": 7}, "label": {"max": 30}},
                  "example": [{"value": "140+", "label": "cleaning companies onboarded"},
                              {"value": "$2.1M", "label": "booked revenue in 12 months"},
                              {"value": "9 days", "label": "average time to first job"}]},
        "hi": {"type": "number", "max": 1, "example": 2, "note": "which item (1-3) gets the accent; 0 = none"},
    },
}

_NUM = re.compile(r"^(\D*?)(\d[\d,]*(?:\.\d+)?)(.*)$")

def build(s, u):
    items = list(s["items"])[:3]; hi = int(s.get("hi") or 0)
    cols, anim = [], ""
    for i, it in enumerate(items):
        val = str(it.get("value", "")); m = _NUM.match(val)
        if m:
            num = m.group(2); d = len(num.split(".")[1]) if "." in num else 0
            vh = f'{u.esc(m.group(1))}<span id="{u.id}-n{i}">{u.esc(num)}</span>{u.esc(m.group(3))}'
        else:
            vh = u.esc(val)
        cls = " acc" if hi == i + 1 else ""
        if i: cols.append(f'<div class="gs {u.id}-sep" id="{u.id}-sep{i}"></div>')
        cols.append(f"""<div class="{u.id}-col" id="{u.id}-c{i}">
      <div class="hf ts {u.id}-v{cls}">{vh}</div>
      <div class="bf ts {u.id}-l">{u.esc(it.get('label', ''))}</div>
    </div>""")
        at = 8 + i * 8
        anim += u.stamp(f"#{u.id}-c{i}", at, "{opacity:0, y:14}", "{opacity:1, y:0}")
        if i: anim += u.stamp(f"#{u.id}-sep{i}", at - 2, "{scaleY:0, transformOrigin:'50% 0%'}", "{scaleY:1}", 6)
        if m:
            target = float(num.replace(",", ""))
            anim += u.count(f"#{u.id}-n{i}", 0, target, at, 30, decimals=d, group="," in num)   # "2026" stays comma-free
    html = f'\n  <div class="{u.id}-row">\n    ' + "\n    ".join(cols) + "\n  </div>"
    css = f"""
.{u.id}-row{{display:flex;align-items:center;height:190px;}}
.{u.id}-col{{flex:1;min-width:0;padding:0 44px;}}
.{u.id}-col:first-child{{padding-left:0;}}
.{u.id}-sep{{width:2px;height:132px;background:color-mix(in srgb,var(--txt) 45%,transparent);flex:none;}}
.{u.id}-v{{font-size:calc(92px*var(--head-scale));line-height:1;letter-spacing:-0.04em;text-wrap:nowrap;font-variant-numeric:tabular-nums;}}
.{u.id}-l{{font-size:26px;line-height:1.25;margin-top:12px;}}"""
    return html, css, anim
