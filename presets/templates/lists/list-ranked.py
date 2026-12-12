"""Top-3 ranking, right aligned: the number one item is the biggest type on screen, each rank below steps down."""
META = {
    "id": "list-ranked",
    "name": "Top 3 ranked",
    "category": "lists",
    "size": "L",
    "box": [760, 520],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "a ranking: the speaker names the best/biggest 2-3 of something in order (top 3, number one is...)",
    "min_dur": 3.5,
    "hold_t": 2.0,
    "slots": {
        "title": {"type": "text", "max": 24, "example": "Best lead sources"},
        "items": {"type": "list", "max_items": 3, "max": 14, "example": ["Referrals", "Google reviews", "Door hangers"],
                  "note": "in rank order, number one first"},
    },
}


def build(s, u):
    items = [str(x) for x in s["items"]][:3]
    base = [128, 84, 58]
    fs, prev = [], None
    for i, t in enumerate(items):
        f = base[i]
        f = min(f, int((760 - 0.62 * f - 30) / max(1, len(t) * 0.6)))   # text + its numeral stay inside the box width
        if prev: f = min(f, int(prev * 0.74))                           # rank order always reads in type size
        f = max(f, 28); fs.append(f); prev = f
    rows = "".join(
        f'<div class="{u.id}-row" style="font-size:calc({fs[i]}px*var(--head-scale))">'
        f'<span class="hf ts {u.id}-t" id="{u.id}-t{i}">{u.esc(t)}</span>'
        f'<span class="hf acc ts {u.id}-n" id="{u.id}-n{i}">{i + 1}</span></div>'
        for i, t in enumerate(items))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div>
  <div class="{u.id}-list">{rows}</div>"""
    css = f"""
#{u.id}-title{{text-align:right;margin-bottom:10px;}}
.{u.id}-list{{display:flex;flex-direction:column;align-items:flex-end;gap:10px;}}
.{u.id}-row{{display:flex;align-items:baseline;gap:0.24em;line-height:1.02;}}
.{u.id}-t{{color:var(--txt);text-wrap:nowrap;}}
.{u.id}-n{{min-width:0.62em;text-align:right;}}"""
    anim = u.stamp(f"#{u.id}-title", 6)
    for i in range(len(items)):
        at = 10 + 6 * i
        anim += u.stamp(f"#{u.id}-n{i}", at, "{opacity:0, y:-24}", "{opacity:1, y:0}", 6)
        anim += u.stamp(f"#{u.id}-t{i}", at + 3, "{opacity:0, x:24}", "{opacity:1, x:0}", 8)
    return html, css, anim
