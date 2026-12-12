"""Share of a whole: one tall bar split into 2-3 stacked shares, each joined by a thin leader to its big percentage."""
META = {
    "id": "stat-split",
    "name": "Share of a whole",
    "category": "stats",
    "size": "L",
    "box": [620, 540],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "how one total breaks down into 2-3 parts (where the budget goes, where clients come from) as percentages",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "title":    {"type": "text", "max": 36, "example": "Where new clients come from"},
        "segments": {"type": "list", "max_items": 3, "item": {"label": {"max": 22}, "pct": {"type": "number", "max": 3}},
                     "example": [{"label": "Google search", "pct": 54}, {"label": "Referrals", "pct": 31},
                                 {"label": "Everything else", "pct": 15}]},
    },
}

FILLS = ["var(--accent)", "var(--accent2)", "color-mix(in srgb,var(--txt) 55%,transparent)"]

def build(s, u):
    segs = list(s["segments"])[:3] or [{"label": "", "pct": 100}]
    pcts = [max(0.0, float(x.get("pct", 0))) for x in segs]; tot = sum(pcts) or 1
    H, GAP, BW, LX, BLK = 430, 5, 92, 196, 112          # bar height, gap, bar width, label x, label block height
    avail = H - GAP * (len(segs) - 1); y, mids, bars = 0.0, [], []
    for i, p in enumerate(pcts):
        h = avail * p / tot; mids.append(y + h / 2)
        bars.append(f'<div class="gs {u.id}-seg" id="{u.id}-s{i}" style="top:{y:.1f}px;height:{h:.1f}px;background:{FILLS[i]}"></div>')
        y += h + GAP
    # label blocks centred on their segment, pushed apart so they never overlap, kept inside the bar's height
    ly = [m - BLK / 2 for m in mids]
    ly[0] = max(0.0, ly[0])
    for i in range(1, len(ly)): ly[i] = max(ly[i], ly[i - 1] + BLK)          # push down, top clamped at 0
    ly[-1] = min(ly[-1], H - BLK)
    for i in range(len(ly) - 2, -1, -1): ly[i] = min(ly[i], ly[i + 1] - BLK)  # pull up, bottom clamped (3×BLK < H)
    leads, labs, anim = [], [], u.stamp(f"#{u.id}-t", 4)
    for i, x in enumerate(segs):
        ty = ly[i] + 38
        leads.append(f'<polyline id="{u.id}-k{i}" points="{BW + 10},{mids[i]:.1f} {BW + 40},{mids[i]:.1f} {LX - 46},{ty:.1f} {LX - 16},{ty:.1f}" '
                     f'style="fill:none;stroke:color-mix(in srgb,var(--txt) 70%,transparent);stroke-width:2.5;stroke-linejoin:round"/>')
        labs.append(f"""<div class="{u.id}-lb" id="{u.id}-l{i}" style="top:{ly[i]:.1f}px">
      <div class="hf ts {u.id}-pc{' acc' if i == 0 else ''}"><span id="{u.id}-n{i}">{pcts[i]:.0f}</span>%</div>
      <div class="bf ts {u.id}-lt">{u.esc(x.get('label', ''))}</div>
    </div>""")
        at = 10 + i * 10
        anim += (u.stamp(f"#{u.id}-s{i}", at, "{scaleY:0, transformOrigin:'50% 0%'}", "{scaleY:1}", 12) +
                 u.stamp(f"#{u.id}-k{i}", at + 6, "{opacity:0}", "{opacity:1}", 4) +
                 u.stamp(f"#{u.id}-l{i}", at + 6, "{opacity:0, x:-10}", "{opacity:1, x:0}") +
                 u.count(f"#{u.id}-n{i}", 0, pcts[i], at + 6, 24))
    html = f"""
  <div class="eyebrow ts" id="{u.id}-t">{u.esc(s['title'])}</div>
  <div class="{u.id}-body">
    {''.join(bars)}
    <svg class="gs {u.id}-lead" width="{LX}" height="{H}" viewBox="0 0 {LX} {H}">{''.join(leads)}</svg>
    {''.join(labs)}
  </div>"""
    css = f"""
#{u.id}-t{{height:62px;line-height:1.3;}}
.{u.id}-body{{position:relative;height:{H}px;margin-top:24px;}}
.{u.id}-seg{{position:absolute;left:0;width:{BW}px;border-radius:5px;}}
.{u.id}-lead{{position:absolute;left:0;top:0;overflow:visible;}}
.{u.id}-lb{{position:absolute;left:{LX}px;right:0;height:{BLK}px;}}
.{u.id}-pc{{font-size:calc(68px*var(--head-scale));line-height:1;letter-spacing:-0.04em;font-variant-numeric:tabular-nums;}}
.{u.id}-lt{{font-size:27px;line-height:1.2;margin-top:6px;text-wrap:nowrap;}}"""
    return html, css, anim
