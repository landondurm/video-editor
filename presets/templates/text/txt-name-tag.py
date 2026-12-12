"""Name lower-third: an accent bar, then the name slides out from behind it (from the left edge), the title under it."""
META = {
    "id": "txt-name-tag",
    "name": "Name lower-third",
    "category": "text",
    "size": "strip",
    "box": [900, 170],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["lower-third", "lower-third-r"]},
    "use_when": "introducing who is speaking (or a guest) the first time they appear: name + job title",
    "min_dur": 3.0,
    "hold_t": 2.0,
    "slots": {
        "name":  {"type": "text", "max": 26, "example": "Brent Morales"},
        "title": {"type": "text", "max": 44, "example": "Founder, Morales Home Services"},
    },
}

def build(s, u):
    name = s["name"].strip()
    size = max(46, min(84, round(820 / (max(1, len(name)) * 0.6))))   # long names shrink to stay inside the strip
    html = f"""
  <div class="{u.id}-row">
    <span class="gs" id="{u.id}-bar"></span>
    <div class="{u.id}-txt">
      <div class="{u.id}-mask"><div class="hf ts" id="{u.id}-name">{u.esc(name)}</div></div>
      <div class="{u.id}-mask"><div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div></div>
    </div>
  </div>"""
    css = f"""
.{u.id}-row{{display:flex;align-items:stretch;gap:22px;height:170px;}}
#{u.id}-bar{{display:block;width:8px;background:var(--accent);}}
.{u.id}-txt{{display:flex;flex-direction:column;justify-content:center;min-width:0;}}
.{u.id}-mask{{overflow:hidden;padding:6px 40px 12px 20px;margin:0 -40px 0 -20px;}}
#{u.id}-name{{font-size:calc({size}px*var(--head-scale));line-height:1.02;}}
#{u.id}-title{{margin-top:2px;color:var(--txt);}}"""
    anim = (u.stamp(f"#{u.id}-bar", 2, "{scaleY:0, transformOrigin:'50% 100%'}", "{scaleY:1}", frames=6) +
            u.stamp(f"#{u.id}-name", 8, "{xPercent:-105}", "{xPercent:0}", frames=8) +
            u.stamp(f"#{u.id}-title", 16, "{xPercent:-105}", "{xPercent:0}", frames=8))
    return html, css, anim
