"""Chapter strip: "02 / 04" numeral, a rule, then every step name in a row; the current one is lit and underlined."""
META = {
    "id": "proc-chapter",
    "name": "Chapter breadcrumb strip",
    "category": "process",
    "size": "strip",
    "box": [1500, 110],
    "canvas": ["16:9"],
    "anchors": {"16:9": ["top-band", "lower-third"]},
    "use_when": "a long video moves into the next part of a multi-step method: shows where we are in all the steps",
    "min_dur": 3.0,
    "hold_t": 2.0,
    "slots": {
        "steps": {"type": "list", "max_items": 5, "max": 14, "example": ["Get the lead", "Qualify fast", "Send the quote", "Follow up"],
                  "note": "every step name, in order (2-5)"},
        "current": {"type": "number", "max": 1, "example": 2, "note": "1-based index of the step starting now"},
    },
}


def build(s, u):
    steps = [str(x) for x in (s["steps"] or [])][:5] or ["Step"]
    n = len(steps); cur = min(max(1, int(s.get("current") or 1)), n)
    items = ""
    for i, t in enumerate(steps):
        k = i + 1
        cls = "bb ts " + (f"{u.id}-now" if k == cur else f"mut {u.id}-off")
        under = f'<span class="gs {u.id}-ul" id="{u.id}-ul"></span>' if k == cur else ""
        items += f'<div class="{cls} {u.id}-it" id="{u.id}-i{i}">{u.esc(t)}{under}</div>'
    html = f"""
  <div class="{u.id}-w">
    <div class="{u.id}-numb" id="{u.id}-nb"><span class="hf ts acc {u.id}-big">{cur:02d}</span><span class="hf ts mut {u.id}-of">/{n:02d}</span></div>
    <div class="gs {u.id}-rule" id="{u.id}-rule"></div>
    <div class="{u.id}-row">{items}</div>
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:1500px;height:110px;display:flex;align-items:center;gap:34px;}}
.{u.id}-numb{{display:flex;align-items:baseline;gap:6px;flex:none;}}
.{u.id}-big{{font-size:calc(68px*var(--head-scale));line-height:1;}}
.{u.id}-of{{font-size:calc(30px*var(--head-scale));line-height:1;}}
.{u.id}-rule{{width:3px;height:64px;flex:none;border-radius:2px;background:color-mix(in srgb,var(--txt) 70%,transparent);}}
.{u.id}-row{{display:flex;align-items:center;gap:38px;text-wrap-mode:nowrap;}}
.{u.id}-it{{position:relative;font-size:28px;line-height:1.2;}}
.{u.id}-now{{color:var(--txt);}}
.{u.id}-off{{opacity:.72;}}
.{u.id}-ul{{position:absolute;left:0;right:0;bottom:-14px;height:5px;border-radius:3px;background:var(--accent);}}"""
    anim = u.stamp(f"#{u.id}-nb", 4, "{opacity:0, x:-14}", "{opacity:1, x:0}")
    anim += u.stamp(f"#{u.id}-rule", 8, "{scaleY:0, transformOrigin:'50% 50%'}", "{scaleY:1}", frames=6)
    for i in range(n):
        anim += u.stamp(f"#{u.id}-i{i}", 12 + 4 * i, "{opacity:0, x:-10}", "{opacity:1, x:0}")
    anim += u.stamp(f"#{u.id}-ul", 16 + 4 * n, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", frames=8)
    return html, css, anim
