"""Day span: a row of day ticks stamps in left to right like a calendar filling up, from a small start label to a big end label."""
META = {
    "id": "proc-day-span",
    "name": "Day 1 → Day N span",
    "category": "process",
    "size": "S",
    "box": [500, 280],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "a time span the speaker names (\"day 1 to day 30\", \"week 1 to week 12\") and what happens in it",
    "min_dur": 3.5,
    "hold_t": 2.4,
    "slots": {
        "start": {"type": "text", "max": 8, "example": "Day 1"},
        "end": {"type": "text", "max": 8, "example": "Day 30"},
        "caption": {"type": "text", "max": 34, "example": "from first post to a full calendar"},
    },
}

TICKS = 18


def build(s, u):
    ticks = "".join(f'<div class="{u.id}-tk{" " + u.id + "-last" if i == TICKS - 1 else ""}" id="{u.id}-k{i}"></div>' for i in range(TICKS))
    html = f"""
  <div class="{u.id}-w">
    <div class="gs {u.id}-track">{ticks}</div>
    <div class="gs {u.id}-base" id="{u.id}-base"></div>
    <div class="{u.id}-ends">
      <div class="hf ts {u.id}-a" id="{u.id}-s">{u.esc(s['start'])}</div>
      <div class="hf ts acc {u.id}-b" id="{u.id}-e">{u.esc(s['end'])}</div>
    </div>
    <div class="bf ts {u.id}-cap" id="{u.id}-c">{u.esc(s['caption'])}</div>
  </div>"""
    css = f"""
.{u.id}-w{{position:relative;width:500px;height:280px;}}
.{u.id}-track{{position:absolute;left:0;top:0;width:500px;height:52px;display:flex;justify-content:space-between;align-items:flex-end;}}
.{u.id}-tk{{width:7px;height:28px;border-radius:3px;background:color-mix(in srgb,var(--txt) 85%,transparent);}}
.{u.id}-last{{height:52px;width:9px;background:var(--accent);}}
.{u.id}-base{{position:absolute;left:0;top:60px;width:500px;height:3px;border-radius:2px;background:color-mix(in srgb,var(--txt) 60%,transparent);}}
.{u.id}-ends{{position:absolute;left:0;top:74px;width:500px;display:flex;justify-content:space-between;align-items:baseline;text-wrap-mode:nowrap;}}
.{u.id}-a{{font-size:calc(38px*var(--head-scale));line-height:1;color:var(--txt);}}
.{u.id}-b{{font-size:calc(86px*var(--head-scale));line-height:1;}}
.{u.id}-cap{{position:absolute;right:0;top:178px;width:500px;text-align:right;font-size:28px;line-height:1.25;color:var(--txt);}}"""
    anim = u.stamp(f"#{u.id}-base", 4, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}", frames=2 * TICKS)
    anim += u.stamp(f"#{u.id}-s", 6, "{opacity:0, y:10}", "{opacity:1, y:0}")
    for i in range(TICKS):
        anim += u.stamp(f"#{u.id}-k{i}", 6 + 2 * i, "{scaleY:0, transformOrigin:'50% 100%'}", "{scaleY:1}", frames=4)
    anim += u.stamp(f"#{u.id}-e", 6 + 2 * TICKS)
    anim += u.stamp(f"#{u.id}-c", 10 + 2 * TICKS)
    return html, css, anim
