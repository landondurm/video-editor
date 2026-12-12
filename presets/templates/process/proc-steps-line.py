"""Horizontal numbered steps on a rail that draws on left to right; each node stamps in as the line reaches it."""
META = {
    "id": "proc-steps-line",
    "name": "Steps on a line",
    "category": "process",
    "size": "L",
    "box": [1000, 260],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third", "lower-third-r"], "9:16": ["top"]},
    "use_when": "the speaker walks through a short ordered process, 2-5 steps said as first / then / finally",
    "min_dur": 3.5,
    "hold_t": 2.4,
    "slots": {
        "eyebrow": {"type": "text", "max": 28, "example": "How we onboard a client"},
        "steps": {"type": "list", "max_items": 5, "max": 16, "example": ["Discovery call", "Site audit", "Launch plan", "Go live"],
                  "note": "2-5 steps, in order"},
    },
}


def build(s, u):
    steps = [str(x) for x in (s["steps"] or [])][:5] or ["Step"]
    n = len(steps); W = 1000; cw = W / n
    cols = ""
    for i, t in enumerate(steps):
        cx = cw * i + cw / 2
        cols += (f'<div class="hf ts {u.id}-num" id="{u.id}-n{i}" style="left:{cx - 60:.0f}px">{i + 1:02d}</div>'
                 f'<div class="gs {u.id}-dot" id="{u.id}-d{i}" style="left:{cx - 13:.0f}px"></div>'
                 f'<div class="bb ts {u.id}-lab" id="{u.id}-l{i}" style="left:{cx - cw / 2 + 6:.0f}px;width:{cw - 12:.0f}px">{u.esc(t)}</div>')
    x0, x1 = cw / 2, W - cw / 2
    html = f"""
  <div class="{u.id}-w">
    <div class="eyebrow ts" id="{u.id}-eb">{u.esc(s['eyebrow'])}</div>
    <div class="gs {u.id}-rail" id="{u.id}-rail" style="left:{x0:.0f}px;width:{max(0, x1 - x0):.0f}px"></div>
    {cols}
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:1000px;height:260px;}}
#{u.id}-eb{{position:absolute;left:0;top:0;width:1000px;text-wrap-mode:nowrap;}}
.{u.id}-num{{position:absolute;top:38px;width:120px;text-align:center;font-size:calc(58px*var(--head-scale));line-height:1;color:var(--txt);}}
.{u.id}-rail{{position:absolute;top:128px;height:4px;border-radius:2px;background:var(--accent);}}
.{u.id}-dot{{position:absolute;top:117px;width:26px;height:26px;border-radius:50%;background:var(--accent);}}
.{u.id}-lab{{position:absolute;top:162px;text-align:center;text-wrap:balance;font-size:30px;line-height:1.16;color:var(--txt);}}"""
    step = 8
    anim = u.stamp(f"#{u.id}-eb", 4)
    if n > 1:
        anim += u.stamp(f"#{u.id}-rail", 10, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", frames=step * (n - 1))
    for i in range(n):
        at = 10 + step * i
        anim += u.stamp(f"#{u.id}-d{i}", at, "{scale:0}", "{scale:1}", frames=6)
        anim += u.stamp(f"#{u.id}-n{i}", at + 2)
        anim += u.stamp(f"#{u.id}-l{i}", at + 4)
    return html, css, anim
