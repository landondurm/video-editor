"""A spectrum/slider: a ticked track between two end labels, two markers sliding to their positions
(the winner above the track in accent, the other below)."""
META = {
    "id": "cmp-spectrum",
    "name": "Spectrum, two markers",
    "category": "compare",
    "size": "L",
    "box": [1000, 240],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third", "lower-third-r"], "9:16": ["top"]},
    "use_when": "where two players sit on a scale between two extremes ('most shops are here, we're over here')",
    "min_dur": 4.0,
    "hold_t": 3.0,
    "slots": {
        "left_end":  {"type": "text", "max": 16, "example": "All manual"},
        "right_end": {"type": "text", "max": 16, "example": "Fully automated"},
        "a_label":   {"type": "text", "max": 18, "example": "Most contractors"},
        "a_pos":     {"type": "number", "example": 18, "note": "0-100 along the track"},
        "b_label":   {"type": "text", "max": 16, "example": "You, after this"},
        "b_pos":     {"type": "number", "example": 86, "note": "0-100; the winner (above, accent)"},
    },
}

W, LW = 1000, 380   # track width, label width (labels are clamped inside the box)

def build(s, u):
    i = u.id
    def px(p): return round(W * min(100, max(0, float(p))) / 100)
    xa, xb = px(s["a_pos"]), px(s["b_pos"])
    def lab_left(x): return min(W - LW, max(0, x - LW // 2))
    ticks = "".join(f'<div class="{i}-tick" style="left:{round(W * k / 10) - 1}px"></div>' for k in range(1, 10))
    html = f"""
  <div class="hf ts acc {i}-lb" id="{i}-lb" style="left:{lab_left(xb)}px">{u.esc(s['b_label'])}</div>
  <svg class="gs {i}-pb" id="{i}-pb" style="left:{xb - 14}px" viewBox="0 0 28 24"><polygon style="fill:var(--accent)" points="0,0 28,0 14,24"/></svg>
  <div class="{i}-track gs" id="{i}-track"></div>
  <div id="{i}-ticks">{ticks}</div>
  <svg class="gs {i}-pa" id="{i}-pa" style="left:{xa - 12}px" viewBox="0 0 24 22"><polygon style="fill:var(--txt)" points="12,0 24,22 0,22"/></svg>
  <div class="bb ts {i}-la" id="{i}-la" style="left:{lab_left(xa)}px">{u.esc(s['a_label'])}</div>
  <div class="eyebrow ts {i}-e {i}-el" id="{i}-el">{u.esc(s['left_end'])}</div>
  <div class="eyebrow ts {i}-e {i}-er" id="{i}-er">{u.esc(s['right_end'])}</div>"""
    css = f"""
#{i}-in{{position:relative;width:{W}px;height:240px;}}
#{i}-in > *{{position:absolute;}}
.{i}-lb{{top:0;width:{LW}px;text-align:center;font-size:calc(36px*var(--head-scale));line-height:1.1;}}
.{i}-pb{{top:52px;width:28px;height:24px;}}
.{i}-track{{left:0;top:84px;width:{W}px;height:6px;border-radius:3px;background:color-mix(in srgb,var(--txt) 60%,transparent);transform-origin:0 50%;}}
#{i}-ticks{{left:0;top:78px;width:{W}px;height:18px;}}
.{i}-tick{{position:absolute;top:0;width:2px;height:18px;background:color-mix(in srgb,var(--txt) 45%,transparent);}}
.{i}-pa{{top:100px;width:24px;height:22px;}}
.{i}-la{{top:130px;width:{LW}px;text-align:center;font-size:28px;line-height:1.2;}}
.{i}-e{{top:204px;}}
.{i}-el{{left:0;}} .{i}-er{{right:0;text-align:right;}}"""
    anim = (u.stamp(f"#{i}-track", 6, "{scaleX:0}", "{scaleX:1}", 12) +
            u.stamp(f"#{i}-ticks", 12, "{opacity:0}", "{opacity:1}", 6) +
            u.stamp(f"#{i}-el", 14) + u.stamp(f"#{i}-er", 16) +
            u.stamp(f"#{i}-pa", 20, f"{{opacity:0, x:{-xa}}}", "{opacity:1, x:0}", 16) +
            u.stamp(f"#{i}-la", 34) +
            u.stamp(f"#{i}-pb", 28, f"{{opacity:0, x:{-xb}}}", "{opacity:1, x:0}", 18) +
            u.stamp(f"#{i}-lb", 44))
    return html, css, anim
