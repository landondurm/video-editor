"""'1 in N' figure array: a tall column with the ratio as a headline, a grid of solid figures, k of them turned accent."""
META = {
    "id": "stat-dots",
    "name": "1 in N people",
    "category": "stats",
    "size": "column",
    "box": [400, 780],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["column-r", "column-l"], "9:16": ["top"]},
    "use_when": "a ratio of people/customers said as 'one in five', '3 out of 10' (anything about how many of a group)",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "headline": {"type": "text", "max": 12, "example": "1 in 4", "note": "the ratio as said: '1 in 4', '3 of 10'"},
        "k":        {"type": "number", "max": 2, "example": 1, "note": "figures to highlight"},
        "n":        {"type": "number", "max": 2, "example": 4, "note": "figures in the group (2-20); 4 → shown as 4×3=12 when it tiles better"},
        "label":    {"type": "text", "max": 60, "example": "homeowners book the first cleaner who calls them back"},
    },
}

FIG = ('<circle cx="20" cy="11" r="11"/>'
       '<path d="M2 66 V46 A18 18 0 0 1 20 28 A18 18 0 0 1 38 46 V66 Z"/>')

def build(s, u):
    k, n = max(0, int(s["k"])), max(1, int(s["n"]))
    hfs = min(118, 400 / (max(1, len(s['headline'])) * 0.56))
    total = n
    while total < 8: total += n                       # a 1-in-4 reads better as 3 in 12 drawn out: repeat the group
    total = min(total, 20); lit = round(k * total / n)
    cols = 4 if total in (8, 12, 16) else 5
    figs, anim = [], u.stamp(f"#{u.id}-h", 4, "{opacity:0, y:16}", "{opacity:1, y:0}") + u.stamp(f"#{u.id}-rule", 10, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 8)
    # highlight the first figure of each group so the ratio is visible row by row
    step = total / max(1, lit) if lit else 0
    on = {int(i * step) for i in range(lit)}
    for i in range(total):
        hi = f'<g id="{u.id}-on{i}" style="fill:var(--accent);opacity:0">{FIG}</g>' if i in on else ""
        figs.append(f'<svg class="gs {u.id}-fig" width="40" height="66" viewBox="0 0 40 66"><g style="fill:color-mix(in srgb,var(--txt) 70%,transparent)">{FIG}</g>{hi}</svg>')
    anim += u.stamp(f".{u.id}-fig", 14, "{opacity:0, y:10}", "{opacity:1, y:0, stagger:2*F}", 6)
    t_on = 14 + 2 * total + 8
    for j, i in enumerate(sorted(on)): anim += u.set(f"#{u.id}-on{i}", "{opacity:1}", t_on + j * 3)
    anim += u.stamp(f"#{u.id}-lab", t_on + 4)
    html = f"""
  <div class="hf ts {u.id}-h" id="{u.id}-h">{u.esc(s['headline'])}</div>
  <div class="gs" id="{u.id}-rule"></div>
  <div class="{u.id}-grid">{''.join(figs)}</div>
  <div class="bb ts" id="{u.id}-lab">{u.esc(s['label'])}</div>"""
    css = f"""
#{u.id}-in{{display:flex;flex-direction:column;height:780px;justify-content:center;}}
.{u.id}-h{{font-size:calc({hfs:.0f}px*var(--head-scale));line-height:.95;letter-spacing:-0.045em;text-wrap:nowrap;color:var(--accent);}}
#{u.id}-rule{{width:100%;height:3px;background:var(--txt);margin:26px 0 30px;}}
.{u.id}-grid{{display:grid;grid-template-columns:repeat({cols},40px);justify-content:space-between;row-gap:24px;padding:0 {'26' if cols == 4 else '6'}px;}}
#{u.id}-lab{{font-size:30px;line-height:1.28;margin-top:34px;}}"""
    return html, css, anim
