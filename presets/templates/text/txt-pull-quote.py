"""Pull quote: an oversized solid-fill quote mark, the quote stamped in word by word, a dashed attribution."""
META = {
    "id": "txt-pull-quote",
    "name": "Pull quote",
    "category": "text",
    "size": "M",
    "box": [680, 440],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "the speaker quotes someone else (or a line worth repeating) word for word, one or two sentences",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "quote": {"type": "text", "max": 120, "example": "Most people overestimate what they can do in a year and underestimate ten."},
        "by":    {"type": "text", "max": 36, "example": "Bill Gates"},
    },
}

def build(s, u):
    q = s["quote"].strip()
    n = len(q)
    size = 54 if n <= 55 else 46 if n <= 85 else 40           # longer quote, smaller type: stays inside 680 x 440
    words = "".join(f'<span class="{u.id}-w">{u.esc(w)}</span> ' for w in q.split())
    # solid "66" quote mark: two filled commas (round head + curved tail), no strokes
    comma = "M30 96a30 30 0 1 1 0-60c3 0 6 .5 8 1C33 22 22 12 8 6L12 0c30 10 48 36 48 66a30 30 0 0 1-30 30z"
    html = f"""
  <svg class="gs" id="{u.id}-mark" viewBox="0 0 136 96" width="118" height="84">
    <path d="{comma}" style="fill:var(--accent)"/><path d="{comma}" transform="translate(76 0)" style="fill:var(--accent)"/>
  </svg>
  <div class="hf ts" id="{u.id}-q">{words}</div>
  <div class="{u.id}-by"><span class="gs" id="{u.id}-dash"></span><span class="eyebrow ts" id="{u.id}-name">{u.esc(s['by'])}</span></div>"""
    css = f"""
#{u.id}-mark{{display:block;margin:0 0 18px 0;}}
#{u.id}-q{{width:680px;font-size:calc({size}px*var(--head-scale));line-height:1.1;color:var(--txt);}}
.{u.id}-w{{display:inline-block;}}
.{u.id}-by{{display:flex;align-items:center;gap:16px;margin-top:26px;}}
#{u.id}-dash{{width:44px;height:4px;background:var(--accent);display:block;}}
#{u.id}-name{{color:var(--txt);}}"""
    anim = u.stamp(f"#{u.id}-mark", 4, "{opacity:0, scale:0.6, transformOrigin:'0 100%'}", "{opacity:1, scale:1}", frames=6)
    nw = len(q.split()); step = 2 if nw <= 16 else 1.5
    for i in range(nw):
        anim += u.stamp(f"#{u.id}-q .{u.id}-w:nth-child({i + 1})", round(12 + i * step), "{opacity:0, y:8}", "{opacity:1, y:0}", frames=4)
    t = round(12 + nw * step) + 4
    anim += (u.stamp(f"#{u.id}-dash", t, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", frames=6) +
             u.stamp(f"#{u.id}-name", t + 4, "{opacity:0, x:-10}", "{opacity:1, x:0}", frames=6))
    return html, css, anim
