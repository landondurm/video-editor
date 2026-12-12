"""Agenda / chapter strip across the top: every chapter on one line over a track, the current one lit and underlined."""
META = {
    "id": "list-agenda",
    "name": "Agenda strip",
    "category": "lists",
    "size": "strip",
    "box": [1560, 116],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["top-center", "lower-third"]},
    "use_when": "a chapter marker in a long-form video: show the 2-5 sections and which one is starting now",
    "min_dur": 3.0,
    "hold_t": 1.8,
    "slots": {
        "items": {"type": "list", "max_items": 5, "max": 16, "example": ["The problem", "The offer", "Pricing", "Follow-up"]},
        "current": {"type": "number", "max": 5, "example": 2, "note": "1-based index of the chapter starting now"},
    },
}


def build(s, u):
    items = [str(x) for x in s["items"]][:5]
    n = max(1, len(items))
    cur = min(n, max(1, int(s.get("current") or 1))) - 1
    longest = max([len(t) for t in items] or [8])
    fs = max(24, min(40, int((1560 / n - 50) / (longest * 0.52))))
    cells = "".join(
        f'<div class="{u.id}-c{" " + u.id + "-on" if i == cur else ""}" id="{u.id}-c{i}">'
        f'<span class="bb ts {u.id}-num">{i + 1:02d}</span>'
        f'<span class="hf ts {u.id}-lb">{u.esc(t)}</span></div>'
        for i, t in enumerate(items))
    html = f"""
  <div class="{u.id}-row">{cells}</div>
  <div class="gs {u.id}-track" id="{u.id}-track"></div>
  <div class="gs {u.id}-mark" id="{u.id}-mark"></div>"""
    css = f"""
#{u.id}-in{{position:relative;height:116px;}}
.{u.id}-row{{display:grid;grid-template-columns:repeat({n},1fr);column-gap:24px;}}
.{u.id}-c{{display:flex;flex-direction:column;gap:6px;}}
.{u.id}-num{{font-size:20px;letter-spacing:2px;color:color-mix(in srgb,var(--txt) 70%,var(--muted));}}
.{u.id}-lb{{font-size:calc({fs}px*var(--head-scale));line-height:1.05;color:color-mix(in srgb,var(--txt) 62%,var(--muted));text-wrap:nowrap;}}
.{u.id}-on .{u.id}-lb{{color:var(--txt);}}
.{u.id}-on .{u.id}-num{{color:var(--accent);}}
.{u.id}-track{{position:absolute;left:0;right:0;bottom:8px;height:3px;background:color-mix(in srgb,var(--txt) 40%,transparent);}}
.{u.id}-mark{{position:absolute;bottom:6px;height:7px;background:var(--accent);
  left:calc(({cur} * (100% + 24px)) / {n});width:calc((100% - {24 * (n - 1)}px) / {n});}}"""
    anim = u.stamp(f"#{u.id}-track", 4, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 14)
    for i in range(len(items)):
        anim += u.stamp(f"#{u.id}-c{i}", 8 + 4 * i, "{opacity:0, y:12}", "{opacity:1, y:0}", 6)
    anim += u.stamp(f"#{u.id}-mark", 12 + 4 * n, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 8)
    return html, css, anim
