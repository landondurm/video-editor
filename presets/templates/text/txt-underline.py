"""Highlighted phrase: a short right-aligned line, words stamped in, then an accent underline draws under the key words."""
META = {
    "id": "txt-underline",
    "name": "Underlined phrase",
    "category": "text",
    "size": "S",
    "box": [500, 260],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third-r", "callout-r"], "9:16": ["top"]},
    "use_when": "a short punchline or takeaway (a complete sentence, ≤ 8 words) where 1-3 words carry the weight",
    "min_dur": 2.8,
    "hold_t": 2.2,
    "slots": {
        "eyebrow": {"type": "text", "max": 20, "example": "The takeaway"},
        "phrase":  {"type": "text", "max": 40, "example": "Follow up within five minutes."},
        "hi":      {"type": "text", "max": 20, "example": "five minutes", "note": "the words of phrase to underline (must appear in phrase)"},
    },
}

def build(s, u):
    p = s["phrase"].strip(); hi = (s.get("hi") or "").strip()
    size = 50 if len(p) <= 30 else 42
    # split into: before / hi / after; the hi run is one inline-block so its underline never breaks across lines
    if hi and hi in p:
        a, b = p.split(hi, 1)
        parts = [(w, False) for w in a.split()] + [(hi, True)] + [(w, False) for w in b.split()]
    else:
        parts = [(w, False) for w in p.split()]
    glue = bool(hi and hi in p and p.split(hi, 1)[1][:1] not in ("", " "))   # "minutes." : no space before the "."
    spans = ""
    for w, is_hi in parts:
        if is_hi:
            spans += f'<span class="{u.id}-w {u.id}-hi">{u.esc(w)}<span class="gs" id="{u.id}-ul"></span></span>' + ("" if glue else " ")
        else:
            spans += f'<span class="{u.id}-w">{u.esc(w)}</span> '
    html = f"""
  <div class="eyebrow ts" id="{u.id}-e">{u.esc(s['eyebrow'])}</div>
  <div class="hf ts" id="{u.id}-p">{spans}</div>"""
    css = f"""
#{u.id}{{text-align:right;display:flex;flex-direction:column;justify-content:flex-end;}}
#{u.id}-e{{color:var(--txt);margin-bottom:12px;}}
#{u.id}-p{{width:500px;font-size:calc({size}px*var(--head-scale));line-height:1.18;}}
.{u.id}-w{{display:inline-block;}}
.{u.id}-hi{{position:relative;color:var(--txt);}}
#{u.id}-ul{{position:absolute;left:0;right:0;bottom:-2px;height:7px;background:var(--accent);display:block;}}"""
    anim = u.stamp(f"#{u.id}-e", 4, "{opacity:0, x:10}", "{opacity:1, x:0}", frames=6)
    for i in range(len(parts)):
        anim += u.stamp(f"#{u.id}-p .{u.id}-w:nth-child({i + 1})", 10 + 3 * i, "{opacity:0, y:10}", "{opacity:1, y:0}", frames=4)
    t = 10 + 3 * len(parts) + 4
    anim += u.set(f"#{u.id}-ul", "{scaleX:0, transformOrigin:'0 50%'}", 0)
    anim += u.tween(f"#{u.id}-ul", "{scaleX:1}", t, 10)
    return html, css, anim
