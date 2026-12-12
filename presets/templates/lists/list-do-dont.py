"""Do / don't: two columns split by a rule, each under a solid glyph header (accent check / negative cross)."""
META = {
    "id": "list-do-dont",
    "name": "Do / don't",
    "category": "lists",
    "size": "M",
    "box": [660, 330],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "contrasting what to do vs what to avoid, 1-4 short items per side",
    "min_dur": 4.0,
    "hold_t": 2.2,
    "slots": {
        "do_label":   {"type": "text", "max": 10, "example": "Do"},
        "dont_label": {"type": "text", "max": 10, "example": "Don't"},
        "do":   {"type": "list", "max_items": 4, "max": 20, "example": ["Answer in 5 minutes", "Text, then call", "Ask for the review"]},
        "dont": {"type": "list", "max_items": 4, "max": 20, "example": ["Wait until Monday", "Send a PDF quote", "Chase with discounts"]},
    },
}

_CHECK = "9,18.5 12.2,15.3 15.6,18.7 23.8,10.5 27,13.7 15.6,25.1"
_CROSS = "11.3,8.5 18,15.2 24.7,8.5 27.5,11.3 20.8,18 27.5,24.7 24.7,27.5 18,20.8 11.3,27.5 8.5,24.7 15.2,18 8.5,11.3"


def _fit(text, base, width, k=0.56, floor=22):
    return max(floor, min(base, int(width / max(1, len(text) * k))))


def build(s, u):
    do, dont = [str(x) for x in s["do"]][:4], [str(x) for x in s["dont"]][:4]
    fs = min([_fit(t, 30, 292) for t in do + dont] or [30])

    def glyph(gid, pts, var):
        return (f'<svg class="gs" id="{gid}" viewBox="0 0 36 36" width="40" height="40"><circle cx="18" cy="18" r="18" '
                f'style="fill:var({var})"/><polygon points="{pts}" style="fill:var(--bg)"/></svg>')

    def col(key, label, items, pts, var, cls):
        rows = "".join(f'<div class="bb ts {u.id}-i {cls}" id="{u.id}-{key}{i}">{u.esc(t)}</div>' for i, t in enumerate(items))
        return (f'<div class="{u.id}-col"><div class="{u.id}-hd">{glyph(f"{u.id}-g{key}", pts, var)}'
                f'<span class="hf ts {u.id}-lb" id="{u.id}-l{key}">{u.esc(label)}</span></div>{rows}</div>')
    html = f"""
  <div class="{u.id}-cols">
    {col("d", s["do_label"], do, _CHECK, "--accent", "")}
    <div class="gs {u.id}-div" id="{u.id}-div"></div>
    {col("x", s["dont_label"], dont, _CROSS, "--neg", "")}
  </div>"""
    css = f"""
.{u.id}-cols{{display:grid;grid-template-columns:1fr 3px 1fr;column-gap:30px;}}
.{u.id}-hd{{display:flex;align-items:center;gap:14px;margin-bottom:22px;}}
.{u.id}-hd svg{{flex:none;display:block;}}
.{u.id}-lb{{font-size:calc(44px*var(--head-scale));line-height:1;color:var(--txt);}}
.{u.id}-div{{background:color-mix(in srgb,var(--txt) 45%,transparent);}}
.{u.id}-i{{font-size:{fs}px;line-height:1.2;color:var(--txt);margin-bottom:18px;text-wrap:nowrap;}}"""
    anim = (u.stamp(f"#{u.id}-gd", 6, "{opacity:0, scale:0.2, rotation:-35, transformOrigin:'50% 50%'}", "{opacity:1, scale:1, rotation:0}", 6) +
            u.stamp(f"#{u.id}-ld", 8) +
            u.stamp(f"#{u.id}-div", 8, "{scaleY:0, transformOrigin:'50% 0%'}", "{scaleY:1}", 10) +
            u.stamp(f"#{u.id}-gx", 10, "{opacity:0, scale:0.2, rotation:35, transformOrigin:'50% 50%'}", "{opacity:1, scale:1, rotation:0}", 6) +
            u.stamp(f"#{u.id}-lx", 12))
    for i in range(max(len(do), len(dont))):
        at = 16 + 8 * i
        if i < len(do): anim += u.stamp(f"#{u.id}-d{i}", at, "{opacity:0, x:-12}", "{opacity:1, x:0}", 6)
        if i < len(dont): anim += u.stamp(f"#{u.id}-x{i}", at + 4, "{opacity:0, x:12}", "{opacity:1, x:0}", 6)
    return html, css, anim
