"""Keyword row: a few short words flowing centred, split by accent slashes. Pure type, no pills."""
META = {
    "id": "list-tags",
    "name": "Keyword row",
    "category": "lists",
    "size": "S",
    "box": [500, 260],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "rattling off 2-5 one- or two-word names fast (channels, tools, services, ingredients)",
    "min_dur": 3.0,
    "hold_t": 1.8,
    "slots": {
        "title": {"type": "text", "max": 24, "example": "Where leads come from"},
        "items": {"type": "list", "max_items": 5, "max": 14, "example": ["Google", "Referrals", "Door hangers", "Facebook"]},
    },
}

_W = 500


def _lines(items, fs, k=0.56):
    """Greedy line count for the centred flow at font size fs (slash separators included)."""
    sep, lines, cur = fs * 1.1, 1, 0.0
    for t in items:
        w = len(t) * fs * k
        if cur and cur + sep + w > _W: lines, cur = lines + 1, w
        else: cur = cur + (sep if cur else 0) + w
    return lines


def build(s, u):
    items = [str(x) for x in s["items"]][:5]
    fs = 30
    for f in (58, 52, 46, 40, 34, 30):
        if _lines(items, f) * f * 1.16 <= 205: fs = f; break
    parts = []                                   # word + its trailing slash wrap together: a slash never starts a line
    for i, t in enumerate(items):
        sep = f'<span class="hf acc ts {u.id}-sep" id="{u.id}-s{i}">/</span>' if i < len(items) - 1 else ""
        parts.append(f'<span class="{u.id}-g"><span class="hf ts {u.id}-w" id="{u.id}-w{i}">{u.esc(t)}</span>{sep}</span>')
    html = f"""
  <div class="eyebrow ts" id="{u.id}-title">{u.esc(s['title'])}</div>
  <div class="{u.id}-flow">{''.join(parts)}</div>"""
    css = f"""
#{u.id}-title{{text-align:center;margin-bottom:18px;}}
.{u.id}-flow{{display:flex;flex-wrap:wrap;justify-content:center;align-items:baseline;column-gap:{round(fs * 0.3)}px;row-gap:4px;
  font-size:calc({fs}px*var(--head-scale));line-height:1.12;}}
.{u.id}-w{{color:var(--txt);text-wrap:nowrap;}}
.{u.id}-g{{display:inline-flex;align-items:baseline;column-gap:{round(fs * 0.3)}px;text-wrap:nowrap;}}"""
    anim = u.stamp(f"#{u.id}-title", 6)
    for i in range(len(items)):
        at = 10 + 5 * i
        if i < len(items) - 1: anim += u.stamp(f"#{u.id}-s{i}", at + 3, "{opacity:0, rotation:-40, transformOrigin:'50% 60%'}", "{opacity:1, rotation:0}", 4)
        anim += u.stamp(f"#{u.id}-w{i}", at, "{opacity:0, y:14}", "{opacity:1, y:0}", 6)
    return html, css, anim
