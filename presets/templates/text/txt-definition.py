"""Definition: dictionary-entry layout. The word, its word class beside it, a hairline, then a numbered meaning."""
META = {
    "id": "txt-definition",
    "name": "Definition",
    "category": "text",
    "size": "M",
    "box": [640, 360],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "the speaker defines a term or jargon (\"a lead is...\", \"what I mean by churn is...\")",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "word":    {"type": "text", "max": 16, "example": "Churn"},
        "kind":    {"type": "text", "max": 12, "example": "noun", "note": "word class or a short tag"},
        "meaning": {"type": "text", "max": 100, "example": "The share of customers who stop paying you in a given month."},
    },
}

def build(s, u):
    w = s["word"].strip()
    size = max(58, min(96, round(470 / (max(1, len(w)) * 0.6))))
    m = s["meaning"].strip()
    msize = 32 if len(m) <= 70 else 28
    html = f"""
  <div class="{u.id}-head"><span class="hf ts" id="{u.id}-w">{u.esc(w)}</span><span class="bf ts mut" id="{u.id}-kind">{u.esc(s['kind'])}</span></div>
  <div class="gs" id="{u.id}-rule"></div>
  <div class="{u.id}-def"><span class="hf ts acc" id="{u.id}-n">1</span><span class="bf ts" id="{u.id}-m">{u.esc(m)}</span></div>"""
    css = f"""
.{u.id}-head{{display:flex;align-items:baseline;gap:20px;}}
#{u.id}-w{{font-size:calc({size}px*var(--head-scale));line-height:1;}}
#{u.id}-kind{{font-size:28px;letter-spacing:.02em;}}
#{u.id}-rule{{width:640px;height:2px;margin:22px 0 22px;background:color-mix(in srgb,var(--txt) 55%,transparent);}}
.{u.id}-def{{display:flex;gap:18px;align-items:baseline;}}
#{u.id}-n{{font-size:34px;line-height:1;}}
#{u.id}-m{{font-size:{msize}px;line-height:1.32;color:var(--txt);max-width:600px;}}"""
    anim = (u.stamp(f"#{u.id}-w", 4, "{opacity:0, y:12}", "{opacity:1, y:0}", frames=6) +
            u.stamp(f"#{u.id}-kind", 10, "{opacity:0, x:-8}", "{opacity:1, x:0}", frames=6) +
            u.stamp(f"#{u.id}-rule", 14, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", frames=10) +
            u.stamp(f"#{u.id}-n", 22, "{opacity:0, scale:0.5, transformOrigin:'50% 50%'}", "{opacity:1, scale:1}", frames=4) +
            u.stamp(f"#{u.id}-m", 26))
    return html, css, anim
