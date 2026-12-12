"""2x2 grid of short points, each led by a solid geometric glyph (circle, square, triangle, diamond) in the accent."""
META = {
    "id": "list-grid",
    "name": "2x2 point grid",
    "category": "lists",
    "size": "L",
    "box": [1000, 330],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third", "lower-third-r"], "9:16": ["top"]},
    "use_when": "2-4 parallel pillars/features, each a short name plus one explaining line (what's included, the 4 parts)",
    "min_dur": 4.0,
    "hold_t": 2.2,
    "slots": {
        "title": {"type": "text", "max": 30, "example": "What the system covers"},
        "items": {"type": "list", "max_items": 4, "max": 36, "note": "each {title ≤18, line ≤36}",
                  "example": [{"title": "Missed calls", "line": "Texted back in under a minute"},
                              {"title": "Reviews", "line": "Asked for the same day"},
                              {"title": "Quotes", "line": "Followed up until they answer"},
                              {"title": "Rebooking", "line": "Reminders before they forget"}]},
    },
}

_GLYPHS = ['<circle cx="22" cy="22" r="20" style="fill:var(--accent)"/>',
           '<rect x="4" y="4" width="36" height="36" rx="4" style="fill:var(--accent)"/>',
           '<polygon points="22,3 42,39 2,39" style="fill:var(--accent)"/>',
           '<polygon points="22,1 43,22 22,43 1,22" style="fill:var(--accent)"/>']


def _fit(text, base, width, k=0.6, floor=22):
    return max(floor, min(base, int(width / max(1, len(text) * k))))


def build(s, u):
    items = []
    for it in s["items"][:4]:
        items.append(it if isinstance(it, dict) else {"title": str(it), "line": ""})
    tfs = min([_fit(str(it.get("title", "")), 36, 380) for it in items] or [36])
    cells = "".join(
        f'<div class="{u.id}-cell"><svg class="gs" id="{u.id}-g{i}" viewBox="0 0 44 44" width="44" height="44">{_GLYPHS[i % 4]}</svg>'
        f'<div><div class="hf ts {u.id}-tt" id="{u.id}-tt{i}">{u.esc(it.get("title", ""))}</div>'
        f'<div class="bf ts {u.id}-ln" id="{u.id}-ln{i}">{u.esc(it.get("line", ""))}</div></div></div>'
        for i, it in enumerate(items))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div>
  <div class="{u.id}-grid">{cells}</div>"""
    css = f"""
#{u.id}-title{{margin-bottom:24px;}}
.{u.id}-grid{{display:grid;grid-template-columns:1fr 1fr;column-gap:48px;row-gap:30px;}}
.{u.id}-cell{{display:grid;grid-template-columns:44px 1fr;column-gap:20px;align-items:start;}}
.{u.id}-cell svg{{display:block;margin-top:2px;}}
.{u.id}-tt{{font-size:calc({tfs}px*var(--head-scale));line-height:1.1;color:var(--txt);text-wrap:nowrap;}}
.{u.id}-ln{{font-size:24px;line-height:1.3;margin-top:6px;color:var(--txt);text-wrap:balance;}}"""
    anim = u.stamp(f"#{u.id}-title", 6)
    for i in range(len(items)):
        at = 10 + 6 * i
        anim += u.stamp(f"#{u.id}-g{i}", at, "{opacity:0, scale:0, rotation:-90, transformOrigin:'50% 50%'}",
                        "{opacity:1, scale:1, rotation:0}", 6)
        anim += u.stamp(f"#{u.id}-tt{i}", at + 2, "{opacity:0, x:-10}", "{opacity:1, x:0}", 6)
        anim += u.stamp(f"#{u.id}-ln{i}", at + 5, "{opacity:0, y:8}", "{opacity:1, y:0}", 6)
    return html, css, anim
