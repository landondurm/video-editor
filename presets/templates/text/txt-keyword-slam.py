"""Keyword slam: one huge word slammed in (scale-down stamp), a small kicker above it, an accent full-stop block after it."""
META = {
    "id": "txt-keyword-slam",
    "name": "Keyword slam",
    "category": "text",
    "size": "L",
    "box": [1000, 300],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third", "top-center"], "9:16": ["top"]},
    "use_when": "ONE word the whole point hangs on (\"Consistency.\", \"Speed.\"), said with emphasis; the kicker sets it up in a few words",
    "min_dur": 2.5,
    "hold_t": 1.8,
    "slots": {
        "kicker": {"type": "text", "max": 30, "example": "The one thing that wins"},
        "word":   {"type": "text", "max": 13, "example": "Speed"},
    },
}

def build(s, u):
    w = s["word"].strip()
    size = max(110, min(230, round(930 / (max(1, len(w)) * 0.62))))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-k"><span class="{u.id}-sq gs"></span>{u.esc(s['kicker'])}</div>
  <div class="{u.id}-wrow"><span class="hf ts" id="{u.id}-w">{u.esc(w)}</span><span class="gs" id="{u.id}-stop"></span></div>"""
    stop = round(size * 0.16)
    css = f"""
#{u.id}-k{{display:flex;align-items:center;gap:14px;color:var(--txt);padding-left:6px;}}
.{u.id}-sq{{display:block;width:12px;height:12px;background:var(--accent);}}
.{u.id}-wrow{{display:flex;align-items:baseline;gap:{round(size * 0.05)}px;margin-top:4px;}}
#{u.id}-w{{display:block;font-size:calc({size}px*var(--head-scale));line-height:0.98;letter-spacing:-0.045em;}}
#{u.id}-stop{{display:block;width:{stop}px;height:{stop}px;background:var(--accent);}}"""
    anim = (u.stamp(f"#{u.id}-k", 4, "{opacity:0, x:-14}", "{opacity:1, x:0}", frames=6) +
            u.stamp(f"#{u.id}-w", 12, "{opacity:0, scale:1.35, transformOrigin:'0% 70%'}", "{opacity:1, scale:1}", frames=4) +
            u.stamp(f"#{u.id}-stop", 18, "{scale:0, transformOrigin:'50% 50%'}", "{scale:1}", frames=4))
    return html, css, anim
