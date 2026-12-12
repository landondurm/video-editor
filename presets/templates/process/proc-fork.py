"""Decision fork: one input on the left, a line splits into two curved branches, each ending in an outcome and its result."""
META = {
    "id": "proc-fork",
    "name": "Decision fork",
    "category": "process",
    "size": "M",
    "box": [700, 420],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "one situation with two possible moves and what each leads to (\"if you call in 5 min... if you wait...\")",
    "min_dur": 4.0,
    "hold_t": 2.6,
    "slots": {
        "input": {"type": "text", "max": 16, "example": "A lead comes in"},
        "a": {"type": "text", "max": 18, "example": "You call in 5 min"},
        "a_note": {"type": "text", "max": 16, "example": "books 1 in 3", "note": "the good branch (accent)"},
        "b": {"type": "text", "max": 18, "example": "You wait a day"},
        "b_note": {"type": "text", "max": 16, "example": "books 1 in 20", "note": "the bad branch (muted, red note)"},
    },
}


def build(s, u):
    ox, oy, ex, ya, yb = 262, 210, 432, 80, 340
    pa = f"M {ox} {oy} C {ox + 90} {oy}, {ex - 90} {ya}, {ex} {ya}"
    pb = f"M {ox} {oy} C {ox + 90} {oy}, {ex - 90} {yb}, {ex} {yb}"
    html = f"""
  <div class="{u.id}-w">
    <div class="hf ts {u.id}-in" id="{u.id}-in">{u.esc(s['input'])}</div>
    <svg class="gs {u.id}-svg" width="700" height="420" viewBox="0 0 700 420">
      <path id="{u.id}-pb" d="{pb}" pathLength="1" class="{u.id}-p {u.id}-pbs"/>
      <path id="{u.id}-pa" d="{pa}" pathLength="1" class="{u.id}-p {u.id}-pas"/>
      <circle id="{u.id}-o" cx="{ox}" cy="{oy}" r="12" style="fill:var(--txt)"/>
      <circle id="{u.id}-ea" cx="{ex}" cy="{ya}" r="13" style="fill:var(--accent)"/>
      <circle id="{u.id}-eb" cx="{ex}" cy="{yb}" r="11" style="fill:color-mix(in srgb,var(--txt) 70%,transparent)"/>
    </svg>
    <div class="{u.id}-out" id="{u.id}-oa" style="top:{ya - 60}px">
      <div class="hf ts {u.id}-h">{u.esc(s['a'])}</div><div class="bb ts acc {u.id}-n">{u.esc(s['a_note'])}</div></div>
    <div class="{u.id}-out" id="{u.id}-ob" style="top:{yb - 60}px">
      <div class="hf ts {u.id}-h {u.id}-dim">{u.esc(s['b'])}</div><div class="bb ts neg {u.id}-n">{u.esc(s['b_note'])}</div></div>
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:700px;height:420px;}}
.{u.id}-svg{{position:absolute;left:0;top:0;overflow:visible;}}
.{u.id}-p{{fill:none;stroke-width:5;stroke-linecap:round;stroke-dasharray:1 1;stroke-dashoffset:1;}}
.{u.id}-pas{{stroke:var(--accent);}}
.{u.id}-pbs{{stroke:color-mix(in srgb,var(--txt) 60%,transparent);}}
.{u.id}-in{{position:absolute;left:0;top:{oy - 70}px;width:{ox - 26}px;height:140px;display:flex;align-items:center;
  justify-content:flex-end;text-align:right;text-wrap:balance;font-size:calc(38px*var(--head-scale));line-height:1.05;}}
.{u.id}-out{{position:absolute;left:{ex + 26}px;width:{700 - ex - 26}px;height:120px;display:flex;flex-direction:column;justify-content:center;}}
.{u.id}-h{{text-wrap:balance;font-size:calc(32px*var(--head-scale));line-height:1.06;}}
.{u.id}-dim{{color:color-mix(in srgb,var(--txt) 80%,var(--muted));}}
.{u.id}-n{{font-size:24px;line-height:1.2;margin-top:6px;}}"""
    anim = u.stamp(f"#{u.id}-in", 4, "{opacity:0, x:-14}", "{opacity:1, x:0}")
    anim += u.stamp(f"#{u.id}-o", 10, "{scale:0, transformOrigin:'50% 50%'}", "{scale:1}", frames=6)
    anim += u.tween(f"#{u.id}-pa", "{strokeDashoffset:0}", 14, 12)
    anim += u.tween(f"#{u.id}-pb", "{strokeDashoffset:0}", 14, 12)
    anim += u.stamp(f"#{u.id}-ea", 26, "{scale:0, transformOrigin:'50% 50%'}", "{scale:1}", frames=6)
    anim += u.stamp(f"#{u.id}-oa", 28, "{opacity:0, x:-12}", "{opacity:1, x:0}")
    anim += u.stamp(f"#{u.id}-eb", 34, "{scale:0, transformOrigin:'50% 50%'}", "{scale:1}", frames=6)
    anim += u.stamp(f"#{u.id}-ob", 36, "{opacity:0, x:-12}", "{opacity:1, x:0}")
    return html, css, anim
