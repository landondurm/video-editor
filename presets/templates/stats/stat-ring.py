"""Percent ring: a ring fills to the value while the number counts up inside it; label sits to the right."""
import math
META = {
    "id": "stat-ring",
    "name": "Percent ring",
    "category": "stats",
    "size": "S",
    "box": [500, 250],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "one percentage (0-100) the speaker says, where 'how full' matters: share of leads, completion, retention",
    "min_dur": 3.0,
    "hold_t": 2.3,
    "slots": {
        "value":   {"type": "number", "max": 3, "example": 73, "note": "0-100"},
        "eyebrow": {"type": "text", "max": 16, "example": "No callback"},
        "label":   {"type": "text", "max": 44, "example": "of web leads never hear back from anyone"},
    },
}

def build(s, u):
    v = max(0.0, min(100.0, float(s["value"]))); r = 100; C = 2 * math.pi * r
    html = f"""
  <div class="{u.id}-wrap">
    <div class="{u.id}-ringbox" id="{u.id}-rb">
      <svg class="gs" width="240" height="240" viewBox="0 0 240 240">
        <circle cx="120" cy="120" r="{r}" style="fill:none;stroke:color-mix(in srgb,var(--txt) 22%,transparent);stroke-width:16"/>
        <circle id="{u.id}-arc" cx="120" cy="120" r="{r}" transform="rotate(-90 120 120)"
          style="fill:none;stroke:var(--accent);stroke-width:16;stroke-linecap:round;stroke-dasharray:{C:.2f};stroke-dashoffset:{C * (1 - v / 100):.2f}"/>
      </svg>
      <div class="hf ts {u.id}-num"><span id="{u.id}-n">{v:.0f}</span><span class="{u.id}-pc">%</span></div>
    </div>
    <div class="{u.id}-txt">
      <div class="eyebrow ts {u.id}-t">{u.esc(s['eyebrow'])}</div>
      <div class="bb ts {u.id}-t {u.id}-lab">{u.esc(s['label'])}</div>
    </div>
  </div>"""
    css = f"""
.{u.id}-wrap{{display:flex;align-items:center;gap:30px;height:250px;}}
.{u.id}-ringbox{{position:relative;width:240px;height:240px;flex:none;}}
.{u.id}-num{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:calc(72px*var(--head-scale));letter-spacing:-0.04em;font-variant-numeric:tabular-nums;}}
.{u.id}-pc{{font-size:.5em;margin-left:2px;margin-top:.35em;color:var(--accent);}}
.{u.id}-txt{{width:230px;}}
.{u.id}-lab{{font-size:27px;line-height:1.25;margin-top:10px;}}"""
    anim = (u.stamp(f"#{u.id}-rb", 4, "{opacity:0, scale:.9}", "{opacity:1, scale:1}") +
            u.set(f"#{u.id}-arc", "{strokeDashoffset:%.2f}" % C, 0) +
            u.tween(f"#{u.id}-arc", "{strokeDashoffset:%.2f}" % (C * (1 - v / 100)), 10, 42) +
            u.count(f"#{u.id}-n", 0, v, 10, 42) +
            u.stamp(f".{u.id}-t", 18, "{opacity:0, y:10}", "{opacity:1, y:0, stagger:4*F}"))
    return html, css, anim
