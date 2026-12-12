"""Vertical timeline: a rail drops top to bottom, each dated milestone stamps in beside its node; the last one is the goal."""
META = {
    "id": "proc-timeline",
    "name": "Dated milestones (vertical)",
    "category": "process",
    "size": "column",
    "box": [440, 720],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["column-r", "column-l"], "9:16": ["top"]},
    "use_when": "a story or plan told as dates or weeks (\"in March we..., by June...\"), 2-5 milestones",
    "min_dur": 4.0,
    "hold_t": 2.6,
    "slots": {
        "eyebrow": {"type": "text", "max": 22, "example": "Our first year"},
        "items": {"type": "list", "max_items": 5, "max": 30,
                  "item": {"date": {"type": "text", "max": 10}, "text": {"type": "text", "max": 30}},
                  "example": [{"date": "Jan", "text": "Started with one truck"},
                              {"date": "Apr", "text": "Hired our first two techs"},
                              {"date": "Aug", "text": "Opened a second location"},
                              {"date": "Dec", "text": "Crossed $1M in revenue"}],
                  "note": "list of {date, text}; the last item is drawn as the goal"},
    },
}


def build(s, u):
    items = []
    for it in (s["items"] or [])[:5]:
        if isinstance(it, dict): items.append((str(it.get("date", "")), str(it.get("text", ""))))
        else: items.append(("", str(it)))
    n = max(1, len(items)); top0 = 64
    rowH = min(160, (720 - top0) / n)
    rows = ""
    for i, (d, t) in enumerate(items):
        y = top0 + rowH * i; last = i == n - 1
        rows += (f'<div class="gs {u.id}-node{" " + u.id + "-goal" if last else ""}" id="{u.id}-d{i}" style="top:{y + 4:.0f}px"></div>'
                 f'<div class="{u.id}-row" id="{u.id}-r{i}" style="top:{y:.0f}px">'
                 f'<div class="hf ts {u.id}-date{" acc" if last else ""}">{u.esc(d)}</div>'
                 f'<div class="bf ts {u.id}-txt">{u.esc(t)}</div></div>')
    railTop, railBot = top0 + 18, top0 + rowH * (n - 1) + 18
    html = f"""
  <div class="{u.id}-w">
    <div class="eyebrow ts" id="{u.id}-eb">{u.esc(s['eyebrow'])}</div>
    <div class="gs {u.id}-rail" id="{u.id}-rail" style="top:{railTop:.0f}px;height:{max(0, railBot - railTop):.0f}px"></div>
    {rows}
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:440px;height:720px;}}
#{u.id}-eb{{position:absolute;left:0;top:0;width:440px;}}
.{u.id}-rail{{position:absolute;left:15px;width:4px;border-radius:2px;background:color-mix(in srgb,var(--txt) 70%,transparent);}}
.{u.id}-node{{position:absolute;left:5px;width:24px;height:24px;border-radius:50%;background:var(--txt);}}
.{u.id}-goal{{left:1px;width:32px;height:32px;margin-top:-4px;background:var(--accent);}}
.{u.id}-row{{position:absolute;left:56px;width:384px;}}
.{u.id}-date{{font-size:calc(40px*var(--head-scale));line-height:1;}}
.{u.id}-txt{{font-size:26px;line-height:1.2;margin-top:6px;color:var(--txt);}}"""
    step = 9
    anim = u.stamp(f"#{u.id}-eb", 4)
    if n > 1:
        anim += u.stamp(f"#{u.id}-rail", 10, "{scaleY:0, transformOrigin:'50% 0%'}", "{scaleY:1}", frames=step * (n - 1))
    for i in range(n):
        at = 10 + step * i
        anim += u.stamp(f"#{u.id}-d{i}", at, "{scale:0}", "{scale:1}", frames=6)
        anim += u.stamp(f"#{u.id}-r{i}", at + 2, "{opacity:0, x:-14}", "{opacity:1, x:0}")
    return html, css, anim
