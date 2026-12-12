"""Kinetic stacked headline: a two-part headline set one word per row down a tall right-aligned column.
Part one in text colour slides in word by word; part two (the payoff) is the accent and slams in."""
META = {
    "id": "txt-stack-headline",
    "name": "Stacked kinetic headline",
    "category": "text",
    "size": "column",
    "box": [420, 720],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["column-r", "column-l"]},
    "use_when": "a two-part headline / hook said with rhythm, setup then payoff (\"Stop guessing. Start testing.\"); must read as a complete thought",
    "min_dur": 3.2,
    "hold_t": 2.6,
    "slots": {
        "line1": {"type": "text", "max": 24, "example": "Stop guessing prices."},
        "line2": {"type": "text", "max": 18, "example": "Test them."},
    },
}

def build(s, u):
    w1, w2 = s["line1"].split(), s["line2"].split()
    rows = len(w1) + len(w2)
    longest = max(len(w) for w in w1 + w2)
    # fit the longest word to the 420 width and every row to the 720 height (minus the top bar)
    size = int(max(44, min(118, 420 / (longest * 0.62), 660 / (rows * 0.98 + 0.3))))
    rows_html = "".join(f'<div class="hf ts {u.id}-a">{u.esc(w)}</div>' for w in w1)
    rows_html += "".join(f'<div class="hf ts acc {u.id}-b">{u.esc(w)}</div>' for w in w2)
    html = f"""
  <div class="{u.id}-col">
    <span class="gs" id="{u.id}-bar"></span>
    {rows_html}
  </div>"""
    css = f"""
.{u.id}-col{{display:flex;flex-direction:column;align-items:flex-end;justify-content:center;width:420px;height:720px;text-align:right;}}
#{u.id}-bar{{display:block;width:64px;height:6px;background:var(--accent);margin-bottom:{round(size * 0.3)}px;}}
.{u.id}-a,.{u.id}-b{{font-size:calc({size}px*var(--head-scale));line-height:.98;letter-spacing:-0.04em;}}"""
    anim = u.stamp(f"#{u.id}-bar", 2, "{scaleX:0, transformOrigin:'100% 50%'}", "{scaleX:1}", frames=6)
    t = 6
    for i in range(len(w1)):
        anim += u.stamp(f".{u.id}-col .{u.id}-a:nth-of-type({i + 1})", t, "{opacity:0, x:40}", "{opacity:1, x:0}", frames=4); t += 4
    t += 4
    for i in range(len(w2)):
        anim += u.stamp(f".{u.id}-col .{u.id}-b:nth-of-type({len(w1) + i + 1})", t,
                        "{opacity:0, scale:1.4, transformOrigin:'100% 60%'}", "{opacity:1, scale:1}", frames=4); t += 5
    return html, css, anim
