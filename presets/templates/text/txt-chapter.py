"""Chapter title: a centred number flanked by two drawing rules, the section label, then the chapter title. Centred."""
META = {
    "id": "txt-chapter",
    "name": "Chapter title",
    "category": "text",
    "size": "M",
    "box": [700, 280],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "top-center", "callout-l"], "9:16": ["top"]},
    "use_when": "the video moves into a new numbered part / step / chapter (\"part two: pricing\"); best at a cut or where the frame has headroom",
    "min_dur": 3.0,
    "hold_t": 2.2,
    "slots": {
        "num":   {"type": "text", "max": 3, "example": "02"},
        "label": {"type": "text", "max": 16, "example": "Chapter"},
        "title": {"type": "text", "max": 40, "example": "Why your quotes get ignored"},
    },
}

def build(s, u):
    t = s["title"].strip()
    size = 64 if len(t) <= 22 else 54
    html = f"""
  <div class="{u.id}-top">
    <span class="gs {u.id}-rl" id="{u.id}-rl"></span>
    <span class="hf ts acc" id="{u.id}-num">{u.esc(s['num'])}</span>
    <span class="gs {u.id}-rl" id="{u.id}-rr"></span>
  </div>
  <div class="eyebrow ts" id="{u.id}-lab">{u.esc(s['label'])}</div>
  <div class="hf ts" id="{u.id}-t">{u.esc(t)}</div>"""
    css = f"""
#{u.id}{{text-align:center;}}
.{u.id}-top{{display:flex;align-items:center;justify-content:center;gap:22px;}}
.{u.id}-rl{{display:block;width:90px;height:3px;background:var(--accent);}}
#{u.id}-num{{font-size:calc(72px*var(--head-scale));line-height:1;}}
#{u.id}-lab{{margin-top:10px;color:var(--txt);}}
#{u.id}-t{{width:700px;margin-top:8px;font-size:calc({size}px*var(--head-scale));line-height:1.04;text-wrap:balance;}}"""
    anim = (u.stamp(f"#{u.id}-num", 4, "{opacity:0, scale:1.4, transformOrigin:'50% 50%'}", "{opacity:1, scale:1}", frames=6) +
            u.stamp(f"#{u.id}-rl", 8, "{scaleX:0, transformOrigin:'100% 50%'}", "{scaleX:1}", frames=8) +
            u.stamp(f"#{u.id}-rr", 8, "{scaleX:0, transformOrigin:'0% 50%'}", "{scaleX:1}", frames=8) +
            u.stamp(f"#{u.id}-lab", 14) +
            u.stamp(f"#{u.id}-t", 18, "{opacity:0, y:14}", "{opacity:1, y:0}", frames=8))
    return html, css, anim
