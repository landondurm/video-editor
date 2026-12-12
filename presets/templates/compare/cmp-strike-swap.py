"""Old way struck through in --neg (the strike draws on), an arrow, then the new way big."""
META = {
    "id": "cmp-strike-swap",
    "name": "Old way → new way",
    "category": "compare",
    "size": "S",
    "box": [500, 220],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top-left", "top"]},
    "use_when": "the speaker replaces one habit/tool/method with another: 'stop doing X, do Y instead'",
    "min_dur": 3.0,
    "hold_t": 2.2,
    "slots": {
        "old": {"type": "text", "max": 24, "example": "Cold calling at 9am"},
        "new": {"type": "text", "max": 26, "example": "Texting within 5 minutes"},
    },
}

def build(s, u):
    i = u.id
    html = f"""
  <div><span class="bf ts mut {i}-old" id="{i}-old">{u.esc(s['old'])}<span class="{i}-st gs" id="{i}-st"></span></span></div>
  <div class="{i}-row">
    <svg class="gs {i}-arr" id="{i}-arr" viewBox="0 0 40 40"><polygon style="fill:var(--accent)" points="0,14 22,14 22,3 40,20 22,37 22,26 0,26"/></svg>
    <div class="hf ts {i}-new" id="{i}-new">{u.esc(s['new'])}</div>
  </div>"""
    css = f"""
.{i}-old{{position:relative;display:inline-block;font-size:34px;line-height:1.2;}}
.{i}-st{{position:absolute;left:-6px;right:-6px;top:52%;height:4px;margin-top:-2px;background:var(--neg);border-radius:2px;transform-origin:0 50%;}}
.{i}-row{{display:flex;align-items:flex-start;gap:16px;margin-top:20px;}}
.{i}-arr{{width:40px;height:40px;flex:0 0 40px;margin-top:10px;}}
.{i}-new{{font-size:calc(56px*var(--head-scale));line-height:1.04;}}"""
    anim = (u.stamp(f"#{i}-old", 8) +
            u.stamp(f"#{i}-st", 16, "{scaleX:0}", "{scaleX:1}", 10) +
            u.stamp(f"#{i}-arr", 28, "{opacity:0, x:-12}", "{opacity:1, x:0}", 6) +
            u.stamp(f"#{i}-new", 32))
    return html, css, anim
