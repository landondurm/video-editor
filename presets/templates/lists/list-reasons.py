"""N reasons: oversized accent index numerals side by side, each with a short phrase under it (columns, not rows)."""
META = {
    "id": "list-reasons",
    "name": "Reasons (big numerals)",
    "category": "lists",
    "size": "M",
    "box": [690, 360],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r", "lower-third"], "9:16": ["top"]},
    "use_when": "'there are 2-3 reasons/why' moments: a few parallel short reasons the speaker gives back to back",
    "min_dur": 3.5,
    "hold_t": 2.0,
    "slots": {
        "title": {"type": "text", "max": 28, "example": "Why most ads flop"},
        "items": {"type": "list", "max_items": 3, "max": 30,
                  "example": ["No hook in the first second", "The offer is vague", "Nobody follows up"]},
    },
}


def build(s, u):
    items = [str(x) for x in s["items"]][:3]
    cols = "".join(
        f'<div class="{u.id}-col"><div class="hf acc ts {u.id}-n" id="{u.id}-n{i}">{i + 1}</div>'
        f'<div class="gs {u.id}-tick" id="{u.id}-k{i}"></div>'
        f'<div class="bb ts {u.id}-t" id="{u.id}-t{i}">{u.esc(t)}</div></div>'
        for i, t in enumerate(items))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div>
  <div class="{u.id}-cols">{cols}</div>"""
    css = f"""
#{u.id}-title{{margin-bottom:6px;}}
.{u.id}-cols{{display:grid;grid-template-columns:repeat(3,1fr);column-gap:34px;}}
.{u.id}-n{{font-size:calc(150px*var(--head-scale));line-height:1;margin-left:-6px;}}
.{u.id}-tick{{width:44px;height:4px;background:var(--txt);margin:10px 0 14px;}}
.{u.id}-t{{font-size:26px;line-height:1.25;color:var(--txt);text-wrap:balance;}}"""
    anim = u.stamp(f"#{u.id}-title", 6)
    for i in range(len(items)):
        at = 10 + 6 * i
        anim += u.stamp(f"#{u.id}-n{i}", at, "{opacity:0, y:36, scale:0.86, transformOrigin:'0% 100%'}",
                        "{opacity:1, y:0, scale:1}", 8)
        anim += u.stamp(f"#{u.id}-k{i}", at + 4, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 6)
        anim += u.stamp(f"#{u.id}-t{i}", at + 6, "{opacity:0, y:10}", "{opacity:1, y:0}", 8)
    return html, css, anim
