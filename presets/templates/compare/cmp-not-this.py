"""One inline sentence across a wide band: 'Not X.' (struck, muted) | 'Y.' big."""
META = {
    "id": "cmp-not-this",
    "name": "Not X. Y.",
    "category": "compare",
    "size": "strip",
    "box": [1680, 110],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["top-center", "lower-third"]},
    "use_when": "a one-line correction the speaker says as a contrast: 'it's not X, it's Y' / 'not more ads, faster follow-up'",
    "min_dur": 3.0,
    "hold_t": 2.2,
    "slots": {
        "not_word": {"type": "text", "max": 8, "example": "Not", "note": "the negating word as spoken (Not / Never / Stop)"},
        "x": {"type": "text", "max": 18, "example": "more ads."},
        "y": {"type": "text", "max": 22, "example": "Faster follow-up."},
    },
}

def build(s, u):
    i = u.id
    html = f"""
  <div class="{i}-row">
    <span class="bb ts mut {i}-not" id="{i}-not">{u.esc(s['not_word'])}</span>
    <span class="{i}-xw" id="{i}-xw"><span class="hf ts mut {i}-x">{u.esc(s['x'])}</span><span class="{i}-st gs" id="{i}-st"></span></span>
    <span class="{i}-bar gs" id="{i}-bar"></span>
    <span class="hf ts {i}-y" id="{i}-y">{u.esc(s['y'])}</span>
  </div>"""
    css = f"""
.{i}-row{{display:flex;align-items:center;justify-content:center;gap:26px;height:110px;}}
.{i}-row > *{{flex:0 0 auto;}}
.{i}-not{{font-size:36px;text-transform:uppercase;letter-spacing:2px;}}
.{i}-xw{{position:relative;}}
.{i}-x{{font-size:calc(50px*var(--head-scale));}}
.{i}-st{{position:absolute;left:-6px;right:-6px;top:54%;height:5px;margin-top:-2px;background:var(--neg);border-radius:2px;transform-origin:0 50%;}}
.{i}-bar{{width:12px;height:76px;background:var(--accent);transform:skewX(-14deg);margin:0 10px;}}
.{i}-y{{font-size:calc(76px*var(--head-scale));line-height:1;}}"""
    anim = (u.stamp(f"#{i}-not", 6) +
            u.stamp(f"#{i}-xw", 10) +
            u.stamp(f"#{i}-st", 18, "{scaleX:0}", "{scaleX:1}", 12) +
            u.stamp(f"#{i}-bar", 32, "{scaleY:0}", "{scaleY:1}", 6) +
            u.stamp(f"#{i}-y", 36, "{opacity:0, x:-18}", "{opacity:1, x:0}"))
    return html, css, anim
