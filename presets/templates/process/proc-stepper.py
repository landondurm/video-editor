"""Progress stepper: a big "3 / 5" count, a segmented bar filling up to the current step, and that step's name."""
META = {
    "id": "proc-stepper",
    "name": "Step N of M stepper",
    "category": "process",
    "size": "S",
    "box": [480, 320],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top-left", "top"]},
    "use_when": "marking which numbered step the speaker is on now (\"step three...\") when the other steps don't need naming",
    "min_dur": 3.0,
    "hold_t": 2.2,
    "slots": {
        "eyebrow": {"type": "text", "max": 22, "example": "The quote process"},
        "current": {"type": "number", "max": 1, "example": 3, "note": "the step we're on (1-based)"},
        "total": {"type": "number", "max": 1, "example": 5, "note": "how many steps in all (2-8)"},
        "label": {"type": "text", "max": 26, "example": "Follow up the same day"},
    },
}


def build(s, u):
    total = min(max(2, int(s.get("total") or 2)), 8); cur = min(max(1, int(s.get("current") or 1)), total)
    segs = ""
    for i in range(total):
        k = i + 1
        cls = f"{u.id}-done" if k < cur else (f"{u.id}-cur" if k == cur else f"{u.id}-todo")
        segs += f'<div class="{u.id}-sg {cls}" id="{u.id}-g{i}"></div>'
    html = f"""
  <div class="{u.id}-w">
    <div class="eyebrow ts" id="{u.id}-eb">{u.esc(s['eyebrow'])}</div>
    <div class="{u.id}-nums" id="{u.id}-ns"><span class="hf ts acc {u.id}-big" id="{u.id}-n">{cur}</span><span class="hf ts mut {u.id}-of">/ {total}</span></div>
    <div class="gs {u.id}-bar">{segs}</div>
    <div class="bb ts {u.id}-lab" id="{u.id}-l">{u.esc(s['label'])}</div>
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:480px;height:320px;}}
#{u.id}-eb{{position:absolute;left:0;top:0;width:480px;}}
.{u.id}-nums{{position:absolute;left:-6px;top:38px;display:flex;align-items:baseline;gap:14px;}}
.{u.id}-big{{font-size:calc(150px*var(--head-scale));line-height:.86;}}
.{u.id}-of{{font-size:calc(56px*var(--head-scale));line-height:1;}}
.{u.id}-bar{{position:absolute;left:0;top:192px;width:480px;height:12px;display:flex;gap:8px;}}
.{u.id}-sg{{flex:1;height:12px;border-radius:4px;}}
.{u.id}-done{{background:var(--txt);}}
.{u.id}-cur{{background:var(--accent);}}
.{u.id}-todo{{background:color-mix(in srgb,var(--txt) 28%,transparent);}}
.{u.id}-lab{{position:absolute;left:0;top:224px;width:480px;font-size:31px;line-height:1.18;color:var(--txt);}}"""
    anim = u.stamp(f"#{u.id}-eb", 4)
    anim += u.stamp(f"#{u.id}-ns", 6)
    if cur > 1: anim += u.count(f"#{u.id}-n", 1, cur, 6, 6 * (cur - 1))
    for i in range(total):
        anim += u.stamp(f"#{u.id}-g{i}", 10 + 4 * i, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", frames=4)
    anim += u.stamp(f"#{u.id}-l", 14 + 4 * total)
    return html, css, anim
