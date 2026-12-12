"""Time collapse: one inline line across the top: label · old duration struck through → new duration in the accent."""
META = {
    "id": "stat-time",
    "name": "Before → after time",
    "category": "stats",
    "size": "strip",
    "box": [1360, 130],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["top-center", "lower-third"], "9:16": ["top"]},
    "use_when": "a duration that got cut (or any old→new swap of one figure): '6 weeks down to 2 days', '40 hours to 4'",
    "min_dur": 3.0,
    "hold_t": 2.3,
    "slots": {
        "label":  {"type": "text", "max": 16, "example": "Website launch"},
        "before": {"type": "text", "max": 9, "example": "6 weeks"},
        "after":  {"type": "text", "max": 9, "example": "2 days"},
    },
}

def build(s, u):
    html = f"""
  <div class="{u.id}-line">
    <span class="eyebrow ts {u.id}-lab" id="{u.id}-l">{u.esc(s['label'])}</span>
    <span class="hf ts mut {u.id}-old" id="{u.id}-o">{u.esc(s['before'])}<span class="gs {u.id}-strike" id="{u.id}-x"></span></span>
    <svg class="gs {u.id}-arr" id="{u.id}-a" width="96" height="34" viewBox="0 0 96 34">
      <rect x="0" y="14" width="70" height="6" rx="3" style="fill:var(--txt)"/>
      <polygon points="64,2 96,17 64,32" style="fill:var(--txt)"/>
    </svg>
    <span class="hf ts acc {u.id}-new" id="{u.id}-w">{u.esc(s['after'])}</span>
  </div>"""
    css = f"""
.{u.id}-line{{display:flex;align-items:center;justify-content:center;gap:28px;height:130px;text-wrap:nowrap;}}
.{u.id}-old{{position:relative;font-size:calc(64px*var(--head-scale));letter-spacing:-0.03em;line-height:1;}}
.{u.id}-strike{{position:absolute;left:-6px;right:-6px;top:52%;height:6px;border-radius:3px;background:var(--neg);}}
.{u.id}-new{{font-size:calc(104px*var(--head-scale));letter-spacing:-0.045em;line-height:1;}}
.{u.id}-arr{{flex:none;}}
.{u.id}-lab{{font-size:28px;}}"""
    anim = (u.stamp(f"#{u.id}-l", 4) +
            u.stamp(f"#{u.id}-o", 8) +
            u.stamp(f"#{u.id}-x", 22, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", 10) +
            u.stamp(f"#{u.id}-a", 32, "{opacity:0, x:-16}", "{opacity:1, x:0}", 6) +
            u.stamp(f"#{u.id}-w", 38, "{opacity:0, x:-14}", "{opacity:1, x:0}", 8))
    return html, css, anim
