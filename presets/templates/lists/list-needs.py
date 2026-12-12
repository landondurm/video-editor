"""'What you need' list: item on the left, a dotted leader, the quantity right-aligned in the accent (a spec sheet)."""
META = {
    "id": "list-needs",
    "name": "What you need (quantities)",
    "category": "lists",
    "size": "M",
    "box": [600, 400],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "a requirements / ingredients / budget list where each item has an amount, time or price",
    "min_dur": 3.5,
    "hold_t": 2.0,
    "slots": {
        "title": {"type": "text", "max": 22, "example": "What you need"},
        "items": {"type": "list", "max_items": 5, "max": 22, "note": "each {item ≤22, qty ≤8}",
                  "example": [{"item": "Ad budget", "qty": "$20/day"}, {"item": "Phone line", "qty": "1"},
                              {"item": "Follow-up texts", "qty": "3"}, {"item": "Time to set up", "qty": "2 hrs"}]},
    },
}


def build(s, u):
    items = []
    for it in s["items"][:5]:
        items.append(it if isinstance(it, dict) else {"item": str(it), "qty": ""})
    li = max([len(str(it.get("item", ""))) for it in items] or [10])
    lq = max([len(str(it.get("qty", ""))) for it in items] or [3])
    qfs = max(24, min(36, int(190 / max(1, lq * 0.62))))
    ifs = max(22, min(30, int((600 - lq * qfs * 0.62 - 60) / max(1, li * 0.6))))
    rows = "".join(
        f'<div class="{u.id}-row"><span class="bb ts {u.id}-it" id="{u.id}-i{i}">{u.esc(it.get("item", ""))}</span>'
        f'<span class="gs {u.id}-lead" id="{u.id}-l{i}"></span>'
        f'<span class="hf acc ts {u.id}-q" id="{u.id}-q{i}">{u.esc(it.get("qty", ""))}</span></div>'
        for i, it in enumerate(items))
    html = f"""
  <div class="hf ts {u.id}-h" id="{u.id}-h">{u.esc(s['title'])}</div>
  <div class="gs {u.id}-rule" id="{u.id}-rule"></div>
  {rows}"""
    css = f"""
.{u.id}-h{{font-size:calc(44px*var(--head-scale));line-height:1;color:var(--txt);}}
.{u.id}-rule{{height:4px;background:var(--txt);margin:18px 0 12px;}}
.{u.id}-row{{display:flex;align-items:baseline;gap:14px;height:58px;padding-top:10px;}}
.{u.id}-it{{font-size:{ifs}px;color:var(--txt);text-wrap:nowrap;}}
.{u.id}-lead{{flex:1;min-width:24px;border-bottom:4px dotted color-mix(in srgb,var(--txt) 55%,transparent);transform:translateY(-6px);}}
.{u.id}-q{{font-size:calc({qfs}px*var(--head-scale));line-height:1;text-wrap:nowrap;}}"""
    anim = (u.stamp(f"#{u.id}-h", 6) +
            u.stamp(f"#{u.id}-rule", 8, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 10))
    for i in range(len(items)):
        at = 12 + 5 * i
        anim += u.stamp(f"#{u.id}-i{i}", at, "{opacity:0, x:-10}", "{opacity:1, x:0}", 6)
        anim += u.stamp(f"#{u.id}-l{i}", at + 2, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 6)
        anim += u.stamp(f"#{u.id}-q{i}", at + 5, "{opacity:0, scale:0.6, transformOrigin:'100% 70%'}", "{opacity:1, scale:1}", 6)
    return html, css, anim
