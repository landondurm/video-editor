"""Before / during / after: three columns split by thin rules with a solid chevron notch; the last column is the payoff."""
META = {
    "id": "proc-triptych",
    "name": "Before / during / after",
    "category": "process",
    "size": "L",
    "box": [1000, 270],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third-r", "lower-third"], "9:16": ["top"]},
    "use_when": "a three-phase change story: how it was, what was done, how it is now",
    "min_dur": 4.0,
    "hold_t": 2.8,
    "slots": {
        "panels": {"type": "list", "max_items": 3, "max": 30,
                   "item": {"tag": {"type": "text", "max": 10}, "head": {"type": "text", "max": 16}, "line": {"type": "text", "max": 30}},
                   "example": [{"tag": "Before", "head": "3 hrs a day", "line": "answering the same questions"},
                               {"tag": "During", "head": "One FAQ page", "line": "built in a single afternoon"},
                               {"tag": "After", "head": "20 min a day", "line": "and the calls that come in close"}],
                   "note": "exactly 3 panels of {tag, head, line}, in time order"},
    },
}


def build(s, u):
    ps = []
    for it in (s["panels"] or [])[:3]:
        if isinstance(it, dict): ps.append((str(it.get("tag", "")), str(it.get("head", "")), str(it.get("line", ""))))
        else: ps.append(("", str(it), ""))
    n = max(1, len(ps)); cw = 1000 / n
    cols, seps = "", ""
    for i, (tg, hd, ln) in enumerate(ps):
        last = i == n - 1
        cols += (f'<div class="{u.id}-col" id="{u.id}-c{i}" style="left:{cw * i + (40 if i else 0):.0f}px;width:{cw - (40 if i else 0) - 24:.0f}px">'
                 f'<div class="eyebrow ts {u.id}-tag">{u.esc(tg)}</div>'
                 f'<div class="hf ts {u.id}-hd{" acc" if last else ""}">{u.esc(hd)}</div>'
                 f'<div class="bf ts {u.id}-ln">{u.esc(ln)}</div></div>')
        if i:
            seps += (f'<div class="gs {u.id}-sep" id="{u.id}-s{i}" style="left:{cw * i:.0f}px"></div>'
                     f'<svg class="gs {u.id}-chev" id="{u.id}-v{i}" style="left:{cw * i - 2:.0f}px" width="20" height="28" viewBox="0 0 20 28">'
                     f'<path d="M 0 0 L 18 14 L 0 28 Z" style="fill:var(--txt)"/></svg>')
    html = f"""
  <div class="{u.id}-w">{seps}{cols}
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:1000px;height:270px;}}
.{u.id}-col{{position:absolute;top:8px;}}
.{u.id}-tag{{font-size:21px;}}
.{u.id}-hd{{text-wrap:balance;font-size:calc(46px*var(--head-scale));line-height:1.02;margin-top:14px;}}
.{u.id}-ln{{text-wrap:balance;font-size:25px;line-height:1.25;margin-top:12px;color:var(--txt);}}
.{u.id}-sep{{position:absolute;top:0;width:3px;height:270px;border-radius:2px;background:color-mix(in srgb,var(--txt) 55%,transparent);}}
.{u.id}-chev{{position:absolute;top:44px;overflow:visible;}}"""
    anim = ""
    for i in range(n):
        at = 6 + 14 * i
        if i:
            anim += u.stamp(f"#{u.id}-s{i}", at - 6, "{scaleY:0, transformOrigin:'50% 0%'}", "{scaleY:1}", frames=8)
            anim += u.stamp(f"#{u.id}-v{i}", at - 2, "{opacity:0, x:-10}", "{opacity:1, x:0}", frames=4)
        anim += u.stamp(f"#{u.id}-c{i}", at, "{opacity:0, x:-14}", "{opacity:1, x:0}")
    return html, css, anim
