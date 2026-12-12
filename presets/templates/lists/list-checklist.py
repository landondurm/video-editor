"""Checklist, right aligned: each line lands, then a solid accent check disc stamps in at its right edge."""
META = {
    "id": "list-checklist",
    "name": "Checklist (right)",
    "category": "lists",
    "size": "S",
    "box": [480, 300],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "ticking off 2-4 things that are done, included or required (a short checklist)",
    "min_dur": 3.0,
    "hold_t": 1.8,
    "slots": {
        "title": {"type": "text", "max": 22, "example": "Ready to launch"},
        "items": {"type": "list", "max_items": 4, "max": 22,
                  "example": ["Offer written", "Landing page live", "Follow-up texts set"]},
    },
}

_CHECK = "9,18.5 12.2,15.3 15.6,18.7 23.8,10.5 27,13.7 15.6,25.1"


def _fit(text, base, width, k=0.62, floor=20):
    return max(floor, min(base, int(width / max(1, len(text) * k))))


def build(s, u):
    items = [str(x) for x in s["items"]][:4]
    fs = min(_fit(t, 30, 400) for t in items) if items else 30
    rows = "".join(
        f'<div class="{u.id}-row"><span class="bb ts" id="{u.id}-t{i}">{u.esc(t)}</span>'
        f'<svg class="gs" id="{u.id}-c{i}" viewBox="0 0 36 36" width="36" height="36">'
        f'<circle cx="18" cy="18" r="18" style="fill:var(--accent)"/>'
        f'<polygon points="{_CHECK}" style="fill:var(--bg)"/></svg></div>'
        for i, t in enumerate(items))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div>
  <div class="{u.id}-list">{rows}</div>"""
    css = f"""
#{u.id}-title{{text-align:right;margin-bottom:22px;}}
.{u.id}-list{{display:flex;flex-direction:column;gap:18px;align-items:flex-end;}}
.{u.id}-row{{display:flex;align-items:center;gap:18px;}}
.{u.id}-row span{{font-size:{fs}px;line-height:1.2;color:var(--txt);text-wrap:nowrap;}}
.{u.id}-row svg{{flex:none;display:block;}}"""
    anim = u.stamp(f"#{u.id}-title", 6)
    for i in range(len(items)):
        at = 10 + 6 * i
        anim += u.stamp(f"#{u.id}-t{i}", at, "{opacity:0, x:14}", "{opacity:1, x:0}", 6)
        anim += u.stamp(f"#{u.id}-c{i}", at + 4, "{opacity:0, scale:0.2, rotation:-35, transformOrigin:'50% 50%'}",
                        "{opacity:1, scale:1, rotation:0}", 6)
    return html, css, anim
