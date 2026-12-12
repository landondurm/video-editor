"""A vs B: two columns either side of a vertical divider with a 'vs' glyph; the right side is the winner (accent)."""
META = {
    "id": "cmp-split-vs",
    "name": "A vs B split",
    "category": "compare",
    "size": "M",
    "box": [680, 340],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},
    "use_when": "two named options weighed head to head, each with one short value (time, price, count) and a note; the right side wins",
    "min_dur": 3.5,
    "hold_t": 2.4,
    "slots": {
        "a_label": {"type": "text", "max": 16, "example": "Agency"},
        "a_value": {"type": "text", "max": 10, "example": "6 weeks"},
        "a_note":  {"type": "text", "max": 36, "example": "to launch a five-page site"},
        "b_label": {"type": "text", "max": 16, "example": "Our system"},
        "b_value": {"type": "text", "max": 10, "example": "48 hours"},
        "b_note":  {"type": "text", "max": 36, "example": "same site, live and indexed"},
    },
}

def build(s, u):
    i = u.id
    def col(side, cls):
        return f"""
    <div class="{i}-col" id="{i}-{side}">
      <div class="eyebrow ts">{u.esc(s[side + '_label'])}</div>
      <div class="hf ts {i}-v {cls}">{u.esc(s[side + '_value'])}</div>
      <div class="bf ts {i}-n">{u.esc(s[side + '_note'])}</div>
    </div>"""
    html = f"""
  <div class="{i}-g">{col('a', 'mut')}
    <div class="{i}-mid">
      <div class="{i}-ln gs" id="{i}-l1"></div>
      <div class="hf ts mut {i}-vs" id="{i}-vs">vs</div>
      <div class="{i}-ln gs" id="{i}-l2"></div>
    </div>{col('b', 'acc')}
  </div>"""
    css = f"""
.{i}-g{{display:grid;grid-template-columns:1fr 84px 1fr;height:340px;}}
.{i}-col{{display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center;gap:12px;}}
.{i}-v{{font-size:calc(52px*var(--head-scale));line-height:1.02;}}
.{i}-n{{font-size:24px;line-height:1.3;max-width:280px;}}
.{i}-mid{{display:flex;flex-direction:column;align-items:center;padding:10px 0;}}
.{i}-ln{{flex:1;width:2px;background:color-mix(in srgb,var(--txt) 50%,transparent);}}
#{i}-l1{{transform-origin:50% 0;}} #{i}-l2{{transform-origin:50% 100%;}}
.{i}-vs{{font-size:30px;padding:12px 0 16px;}}"""
    anim = (u.stamp(f"#{i}-a", 8, "{opacity:0, x:-14}", "{opacity:1, x:0}") +
            u.stamp(f"#{i}-l1", 12, "{scaleY:0}", "{scaleY:1}", 10) +
            u.stamp(f"#{i}-l2", 12, "{scaleY:0}", "{scaleY:1}", 10) +
            u.stamp(f"#{i}-vs", 18) +
            u.stamp(f"#{i}-b", 24, "{opacity:0, x:14}", "{opacity:1, x:0}"))
    return html, css, anim
