"""Annotation label: a short label + note with a line that draws out to a solid dot, pointing at a spot in frame."""
META = {
    "id": "txt-pointer",
    "name": "Annotation pointer",
    "category": "text",
    "size": "S",
    "box": [520, 300],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r", "lower-third", "lower-third-r"], "9:16": ["top"]},
    "use_when": "naming or pointing at something visible in the shot (a product, a tool on the desk, the speaker); point = right / left / down toward it",
    "min_dur": 2.8,
    "hold_t": 2.0,
    "slots": {
        "label": {"type": "text", "max": 24, "example": "The $40 mic I use"},
        "note":  {"type": "text", "max": 40, "example": "Better than my old $300 setup"},
        "point": {"type": "text", "max": 5, "example": "right", "note": "right | left | down (which way the line runs)"},
    },
}

def build(s, u):
    d = (s.get("point") or "right").strip().lower()
    d = d if d in ("right", "left", "down") else "right"
    note = f'<div class="bf ts" id="{u.id}-n">{u.esc(s["note"])}</div>' if s.get("note") else ""
    html = f"""
  <div class="{u.id}-wrap {u.id}-{d}">
    <div class="{u.id}-txt"><div class="hf ts" id="{u.id}-l">{u.esc(s['label'])}</div>{note}</div>
    <span class="gs" id="{u.id}-line"></span>
    <span class="gs" id="{u.id}-dot"></span>
  </div>"""
    css = f"""
.{u.id}-wrap{{display:flex;align-items:center;gap:16px;width:520px;height:300px;}}
.{u.id}-left{{flex-direction:row-reverse;}}
.{u.id}-down{{flex-direction:column;gap:14px;}}
.{u.id}-txt{{max-width:350px;flex:none;text-wrap:balance;}}
.{u.id}-left .{u.id}-txt{{text-align:right;}}
.{u.id}-down .{u.id}-txt{{max-width:520px;text-align:center;}}
#{u.id}-l{{font-size:calc(40px*var(--head-scale));line-height:1.06;}}
#{u.id}-n{{font-size:26px;line-height:1.3;margin-top:8px;color:var(--txt);}}
#{u.id}-line{{display:block;flex:1;height:3px;min-width:60px;background:var(--txt);}}
.{u.id}-down #{u.id}-line{{width:3px;min-width:0;height:auto;min-height:50px;}}
#{u.id}-dot{{display:block;flex:none;width:20px;height:20px;border-radius:50%;background:var(--accent);}}"""
    origin = {"right": "0% 50%", "left": "100% 50%", "down": "50% 0%"}[d]
    axis = "scaleY" if d == "down" else "scaleX"
    anim = (u.stamp(f"#{u.id}-l", 4, "{opacity:0, y:10}", "{opacity:1, y:0}", frames=6) +
            u.stamp(f"#{u.id}-n", 10) if note else u.stamp(f"#{u.id}-l", 4, "{opacity:0, y:10}", "{opacity:1, y:0}", frames=6))
    anim += u.stamp(f"#{u.id}-line", 16, "{" + axis + ":0, transformOrigin:'" + origin + "'}", "{" + axis + ":1}", frames=10)
    anim += u.stamp(f"#{u.id}-dot", 26, "{opacity:0, scale:0.2, transformOrigin:'50% 50%'}", "{opacity:1, scale:1}", frames=4)
    return html, css, anim
