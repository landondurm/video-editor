"""Worked example (not in the catalog: files starting with _ are skipped). Copy this shape for every template."""
META = {
    "id": "_example-label",
    "name": "Label (example)",
    "category": "text",
    "size": "M",                       # S | M | L | strip | column
    "box": [620, 260],                 # the footprint in 1920×1080 comp px; content must stay inside it
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},   # first = default
    "use_when": "naming the topic of a section in 2-5 words",
    "min_dur": 2.5,                    # seconds the in-animation + a readable hold need
    "hold_t": 2.0,                     # (optional) when the still is taken: everything fully in
    "slots": {
        "eyebrow": {"type": "text", "max": 22, "example": "My sales process"},
        "title":   {"type": "text", "max": 28, "example": "5 stages, more clients"},
        "hi":      {"type": "text", "max": 14, "example": "more clients", "note": "words of title to colour accent (optional)"},
    },
}

def build(s, u):
    t = u.esc(s["title"])
    if s.get("hi") and s["hi"] in s["title"]:
        t = t.replace(u.esc(s["hi"]), f'<span class="acc">{u.esc(s["hi"])}</span>')
    html = f"""
  <div class="{u.id}-top"><span class="dot {u.id}-a"></span><span class="eyebrow ts {u.id}-a">{u.esc(s['eyebrow'])}</span></div>
  <div class="rule gs" id="{u.id}-rule"></div>
  <div class="head ts" id="{u.id}-h">{t}</div>"""
    css = f"""
.{u.id}-top{{display:flex;align-items:center;gap:14px;}}
#{u.id}-h{{font-size:calc(64px*var(--head-scale));}}"""
    anim = (u.stamp(f".{u.id}-a", 8) +
            u.stamp(f"#{u.id}-rule", 12, "{scaleX:0, transformOrigin:'0 50%'}", "{scaleX:1}") +
            u.stamp(f"#{u.id}-h", 16))
    return html, css, anim
