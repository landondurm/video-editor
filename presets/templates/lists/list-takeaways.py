"""Key takeaways in a tall column: one vertical accent rule draws down the left edge, a notch on it marks each point."""
META = {
    "id": "list-takeaways",
    "name": "Key takeaways column",
    "category": "lists",
    "size": "column",
    "box": [460, 660],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["column-l", "column-r"]},
    "use_when": "a recap / summary of 2-5 longer takeaways (a full short sentence each), usually near the end",
    "min_dur": 4.5,
    "hold_t": 2.4,
    "slots": {
        "title": {"type": "text", "max": 18, "example": "Key takeaways"},
        "items": {"type": "list", "max_items": 5, "max": 48,
                  "example": ["Speed to lead beats a lower price", "Text first, the call lands warmer",
                              "Ask for the review the same day"]},
    },
}


def build(s, u):
    items = [str(x) for x in s["items"]][:5]
    rows = "".join(
        f'<div class="{u.id}-it"><div class="gs {u.id}-notch" id="{u.id}-k{i}"></div>'
        f'<div class="bb ts {u.id}-t" id="{u.id}-t{i}">{u.esc(t)}</div></div>'
        for i, t in enumerate(items))
    html = f"""
  <div class="{u.id}-body">
    <div class="gs {u.id}-rule" id="{u.id}-rule"></div>
    <div class="hf ts {u.id}-h" id="{u.id}-h">{u.esc(s['title'])}</div>
    {rows}
  </div>"""
    css = f"""
.{u.id}-body{{position:relative;padding-left:40px;padding-bottom:1px;}}
.{u.id}-rule{{position:absolute;left:0;top:6px;bottom:30px;width:5px;background:var(--accent);}}
.{u.id}-h{{font-size:calc(46px*var(--head-scale));line-height:1;color:var(--txt);margin-bottom:34px;}}
.{u.id}-it{{position:relative;margin-bottom:30px;}}
.{u.id}-notch{{position:absolute;left:-40px;top:14px;width:26px;height:5px;background:var(--accent);}}
.{u.id}-t{{font-size:31px;line-height:1.26;color:var(--txt);text-wrap:pretty;}}"""
    anim = (u.stamp(f"#{u.id}-rule", 4, "{scaleY:0, transformOrigin:'50% 0%'}", "{scaleY:1}", 18) +
            u.stamp(f"#{u.id}-h", 8, "{opacity:0, x:-12}", "{opacity:1, x:0}", 8))
    for i in range(len(items)):
        at = 14 + 6 * i
        anim += u.stamp(f"#{u.id}-k{i}", at, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 4)
        anim += u.stamp(f"#{u.id}-t{i}", at + 2, "{opacity:0, x:-12}", "{opacity:1, x:0}", 8)
    return html, css, anim
