"""Two horizontal bars, right-aligned, lengths proportional to the values; the winner bar in accent."""
META = {
    "id": "cmp-bars-two",
    "name": "Two-bar comparison",
    "category": "compare",
    "size": "M",
    "box": [660, 320],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "lower-third-r"], "9:16": ["top"]},
    "use_when": "two quantities of the same thing said side by side (hours, dollars, leads) where the size gap is the point",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "title":   {"type": "text", "max": 30, "example": "Time to first reply"},
        "a_label": {"type": "text", "max": 24, "example": "Industry average"},
        "a_value": {"type": "number", "example": 42, "note": "drives the bar length"},
        "a_show":  {"type": "text", "max": 8, "example": "42 hrs", "note": "what is printed"},
        "b_label": {"type": "text", "max": 24, "example": "With the auto-texter"},
        "b_value": {"type": "number", "example": 5},
        "b_show":  {"type": "text", "max": 8, "example": "5 min"},
        "win":     {"type": "text", "max": 1, "example": "b", "note": "a | b: which side is the winner (accent)"},
    },
}

BAR_MAX = 400

def build(s, u):
    i = u.id
    va, vb = float(s["a_value"]), float(s["b_value"]); top = max(va, vb, 1e-9)
    win = str(s.get("win", "b")).lower()
    rows = ""
    for side, v in (("a", va), ("b", vb)):
        w = max(18, round(BAR_MAX * v / top)); won = side == win
        rows += f"""
  <div class="{i}-row">
    <div class="bb ts {i}-lab" id="{i}-l{side}">{u.esc(s[side + '_label'])}</div>
    <div class="{i}-line">
      <div class="hf ts {i}-val {'acc' if won else ''}" id="{i}-v{side}">{u.esc(s[side + '_show'])}</div>
      <div class="{i}-bar gs {i}-{'w' if won else 'l'}" id="{i}-b{side}" style="width:{w}px"></div>
    </div>
  </div>"""
    html = f"""
  <div class="eyebrow ts {i}-t" id="{i}-t">{u.esc(s['title'])}</div>{rows}"""
    css = f"""
#{i}-in{{text-align:right;}}
.{i}-t{{margin-bottom:22px;}}
.{i}-row{{margin-top:22px;}}
.{i}-lab{{font-size:24px;}}
.{i}-line{{display:flex;justify-content:flex-end;align-items:center;gap:18px;margin-top:8px;}}
.{i}-val{{font-size:calc(46px*var(--head-scale));line-height:1;}}
.{i}-bar{{height:28px;border-radius:3px;transform-origin:100% 50%;flex:0 0 auto;}}
.{i}-w{{background:var(--accent);}}
.{i}-l{{background:color-mix(in srgb,var(--txt) 55%,transparent);}}"""
    anim = (u.stamp(f"#{i}-t", 6) +
            u.stamp(f"#{i}-la", 10) + u.stamp(f"#{i}-ba", 14, "{scaleX:0}", "{scaleX:1}", 14) + u.stamp(f"#{i}-va", 24) +
            u.stamp(f"#{i}-lb", 20) + u.stamp(f"#{i}-bb", 26, "{scaleX:0}", "{scaleX:1}", 14) + u.stamp(f"#{i}-vb", 36))
    return html, css, anim
