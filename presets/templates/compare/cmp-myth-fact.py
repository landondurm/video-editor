"""Myth vs fact: a label column and a text column split by a two-tone vertical rule; the fact reads biggest."""
META = {
    "id": "cmp-myth-fact",
    "name": "Myth vs fact",
    "category": "compare",
    "size": "M",
    "box": [680, 320],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "the speaker debunks a common belief and states what's actually true ('people think X, but really Y')",
    "min_dur": 4.0,
    "hold_t": 3.0,
    "slots": {
        "myth_label": {"type": "text", "max": 8, "example": "Myth"},
        "myth":       {"type": "text", "max": 44, "example": "You need a big ad budget to get leads"},
        "fact_label": {"type": "text", "max": 8, "example": "Fact"},
        "fact":       {"type": "text", "max": 40, "example": "Most leads die from slow follow-up"},
    },
}

def build(s, u):
    i = u.id
    html = f"""
  <div class="{i}-g">
    <div class="hf ts neg {i}-lab" id="{i}-ml">{u.esc(s['myth_label'])}</div>
    <div class="{i}-seg {i}-sm gs" id="{i}-ms"></div>
    <div class="bf ts mut {i}-myth" id="{i}-m">{u.esc(s['myth'])}</div>
    <div class="hf ts acc {i}-lab" id="{i}-fl">{u.esc(s['fact_label'])}</div>
    <div class="{i}-seg {i}-sf gs" id="{i}-fs"></div>
    <div class="hf ts {i}-fact" id="{i}-f">{u.esc(s['fact'])}</div>
  </div>"""
    css = f"""
.{i}-g{{display:grid;grid-template-columns:132px 4px 1fr;column-gap:28px;row-gap:30px;}}
.{i}-lab{{font-size:calc(30px*var(--head-scale));text-transform:uppercase;letter-spacing:.04em;text-align:right;padding-top:4px;}}
.{i}-seg{{transform-origin:50% 0;}}
.{i}-sm{{background:color-mix(in srgb,var(--txt) 45%,transparent);}}
.{i}-sf{{background:var(--accent);}}
.{i}-myth{{font-size:30px;line-height:1.3;}}
.{i}-fact{{font-size:calc(46px*var(--head-scale));line-height:1.06;}}"""
    anim = (u.stamp(f"#{i}-ml", 8) + u.stamp(f"#{i}-ms", 10, "{scaleY:0}", "{scaleY:1}", 8) + u.stamp(f"#{i}-m", 12) +
            u.stamp(f"#{i}-fl", 26) + u.stamp(f"#{i}-fs", 28, "{scaleY:0}", "{scaleY:1}", 8) +
            u.stamp(f"#{i}-f", 32, "{opacity:0, x:-14}", "{opacity:1, x:0}"))
    return html, css, anim
