"""Question callout: a giant accent "?" glyph on the outside edge, the question right-aligned against it, word by word."""
META = {
    "id": "txt-question",
    "name": "Question callout",
    "category": "text",
    "size": "M",
    "box": [660, 360],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "the speaker asks the viewer (or themselves) a question out loud before answering it",
    "min_dur": 3.0,
    "hold_t": 2.4,
    "slots": {
        "kicker":   {"type": "text", "max": 20, "example": "Ask yourself"},
        "question": {"type": "text", "max": 66, "example": "Would you hire you at the price you charge?"},
    },
}

def build(s, u):
    q = s["question"].strip()
    size = 48 if len(q) <= 44 else 40
    words = "".join(f'<span class="{u.id}-w">{u.esc(w)}</span> ' for w in q.split())
    html = f"""
  <div class="{u.id}-row">
    <div class="{u.id}-txt">
      <div class="eyebrow ts" id="{u.id}-k">{u.esc(s['kicker'])}</div>
      <div class="hf ts" id="{u.id}-q">{words}</div>
    </div>
    <div class="hf ts acc" id="{u.id}-qm">?</div>
  </div>"""
    css = f"""
.{u.id}-row{{display:flex;align-items:center;justify-content:flex-end;gap:26px;height:360px;}}
.{u.id}-txt{{width:440px;text-align:right;}}
#{u.id}-k{{color:var(--txt);margin-bottom:12px;}}
#{u.id}-q{{font-size:calc({size}px*var(--head-scale));line-height:1.08;}}
.{u.id}-w{{display:inline-block;}}
#{u.id}-qm{{font-size:330px;line-height:.8;letter-spacing:0;width:190px;text-align:center;}}"""
    anim = (u.stamp(f"#{u.id}-qm", 4, "{opacity:0, rotation:-14, scale:0.7, transformOrigin:'50% 80%'}", "{opacity:1, rotation:0, scale:1}", frames=6) +
            u.stamp(f"#{u.id}-k", 10, "{opacity:0, x:10}", "{opacity:1, x:0}", frames=6))
    for i in range(len(q.split())):
        anim += u.stamp(f"#{u.id}-q .{u.id}-w:nth-child({i + 1})", 14 + 2 * i, "{opacity:0, y:8}", "{opacity:1, y:0}", frames=4)
    return html, css, anim
