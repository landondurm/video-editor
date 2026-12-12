"""Review: a row of solid-fill stars (count from a slot), a short quoted review, then the reviewer. Centred."""
META = {
    "id": "txt-review",
    "name": "Review stars + quote",
    "category": "text",
    "size": "L",
    "box": [940, 330],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third-r", "lower-third"], "9:16": ["top"]},
    "use_when": "the speaker reads out or mentions a customer review / rating (stars + one short line + who said it)",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "stars":  {"type": "number", "max": 5, "example": 5, "note": "1-5 filled stars"},
        "quote":  {"type": "text", "max": 80, "example": "They answered on a Sunday and fixed it the same day."},
        "name":   {"type": "text", "max": 24, "example": "Dana Whitfield"},
        "role":   {"type": "text", "max": 30, "example": "Google review"},
    },
}

STAR = "M24 2l6.6 14.2 15.4 1.8-11.4 10.6 3 15.4L24 36.3 10.4 44l3-15.4L2 18l15.4-1.8z"

def build(s, u):
    try: n = int(round(float(s["stars"])))
    except (TypeError, ValueError): n = 5
    n = max(1, min(5, n))
    stars = "".join(f'<svg class="{u.id}-st gs" viewBox="0 0 48 46" width="52" height="50"><path d="{STAR}" style="fill:var(--accent)"/></svg>'
                    for _ in range(n))
    q = s["quote"].strip(); L = len(q)
    size = 52 if L <= 50 else 44
    role = f'<span class="mut">{u.esc(s["role"])}</span>' if s.get("role") else ""
    html = f"""
  <div class="{u.id}-stars">{stars}</div>
  <div class="hf ts" id="{u.id}-q">&ldquo;{u.esc(q)}&rdquo;</div>
  <div class="bb ts" id="{u.id}-who"><span>{u.esc(s['name'])}</span>{'<span class="' + u.id + '-sep"></span>' + role if role else ''}</div>"""
    css = f"""
#{u.id}{{text-align:center;}}
.{u.id}-stars{{display:flex;justify-content:center;gap:10px;}}
#{u.id}-q{{width:940px;margin-top:22px;font-size:calc({size}px*var(--head-scale));line-height:1.1;text-wrap:balance;}}
#{u.id}-who{{display:flex;justify-content:center;align-items:center;gap:14px;margin-top:22px;font-size:26px;}}
.{u.id}-sep{{width:7px;height:7px;border-radius:50%;background:var(--accent);display:block;}}"""
    anim = ""
    for i in range(n):
        anim += u.stamp(f".{u.id}-stars .{u.id}-st:nth-child({i + 1})", 6 + 4 * i,
                        "{opacity:0, scale:0.4, transformOrigin:'50% 50%'}", "{opacity:1, scale:1}", frames=4)
    t = 6 + 4 * n + 2
    anim += u.stamp(f"#{u.id}-q", t, "{opacity:0, y:12}", "{opacity:1, y:0}", frames=8)
    anim += u.stamp(f"#{u.id}-who", t + 10)
    return html, css, anim
