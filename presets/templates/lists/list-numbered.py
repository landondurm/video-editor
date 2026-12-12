"""Numbered list: big solid accent numerals hanging in their own column, one line of copy each, left aligned."""
META = {
    "id": "list-numbered",
    "name": "Numbered list",
    "category": "lists",
    "size": "M",
    "box": [620, 460],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "the speaker counts through 2-5 ordered steps or points out loud (first, second, third...)",
    "min_dur": 3.5,
    "hold_t": 2.0,
    "slots": {
        "title": {"type": "text", "max": 26, "example": "Before you post a reel"},
        "items": {"type": "list", "max_items": 5, "max": 26,
                  "example": ["Hook in the first second", "Cut every pause", "Caption the whole thing", "End on the payoff"]},
    },
}


def _fit(text, base, width, k=0.62, floor=22):
    return max(floor, min(base, int(width / max(1, len(text) * k))))


def build(s, u):
    items = [str(x) for x in s["items"]][:5]
    fs = min(_fit(t, 34, 500) for t in items) if items else 34
    rows = "".join(
        f'<div class="{u.id}-row"><div class="hf acc ts {u.id}-n" id="{u.id}-n{i}">{i + 1:02d}</div>'
        f'<div class="bb ts {u.id}-t" id="{u.id}-t{i}">{u.esc(t)}</div></div>'
        for i, t in enumerate(items))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div>
  <div class="{u.id}-list">{rows}</div>"""
    css = f"""
#{u.id}-title{{margin:0 0 18px 4px;}}
.{u.id}-list{{display:flex;flex-direction:column;gap:6px;}}
.{u.id}-row{{display:grid;grid-template-columns:104px 1fr;align-items:center;height:74px;}}
.{u.id}-n{{font-size:calc(64px*var(--head-scale));line-height:1;}}
.{u.id}-t{{font-size:{fs}px;line-height:1.15;color:var(--txt);text-wrap:nowrap;}}"""
    anim = u.stamp(f"#{u.id}-title", 6)
    for i in range(len(items)):
        at = 10 + 5 * i
        anim += u.stamp(f"#{u.id}-n{i}", at, "{opacity:0, x:-18}", "{opacity:1, x:0}", 6)
        anim += u.stamp(f"#{u.id}-t{i}", at + 3, "{opacity:0, x:-10}", "{opacity:1, x:0}", 8)
    return html, css, anim
