"""Price/time drop, right-aligned: the old figure small and struck (diagonal, --neg), the new one huge in accent,
counting from the old number to the new one when both are numeric."""
import re

META = {
    "id": "cmp-price-tag",
    "name": "Old price → new price",
    "category": "compare",
    "size": "S",
    "box": [480, 280],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-r", "lower-third-r"], "9:16": ["top"]},
    "use_when": "one figure replaced by a better one: a price, a cost or a time that drops (or rises) from X to Y",
    "min_dur": 3.5,
    "hold_t": 2.6,
    "slots": {
        "label": {"type": "text", "max": 22, "example": "A five-page website"},
        "old":   {"type": "text", "max": 10, "example": "$4,500"},
        "new":   {"type": "text", "max": 8, "example": "$497"},
        "note":  {"type": "text", "max": 30, "example": "one time, hosting included"},
    },
}

NUM = re.compile(r"^(\D*?)(\d[\d,]*(?:\.\d+)?)(\D*)$")

def build(s, u):
    i = u.id
    html = f"""
  <div class="eyebrow ts" id="{i}-lab">{u.esc(s['label'])}</div>
  <div class="{i}-ow"><span class="hf ts mut {i}-old" id="{i}-old">{u.esc(s['old'])}<span class="{i}-st gs" id="{i}-st"></span></span></div>
  <div class="hf ts acc {i}-new" id="{i}-new">{u.esc(s['new'])}</div>
  <div class="bb ts {i}-note" id="{i}-note">{u.esc(s['note'])}</div>"""
    css = f"""
#{i}-in{{text-align:right;}}
.{i}-ow{{margin-top:20px;}}
.{i}-old{{position:relative;display:inline-block;font-size:calc(44px*var(--head-scale));line-height:1.05;}}
.{i}-st{{position:absolute;left:-6px;right:-6px;top:50%;height:5px;margin-top:-2px;background:var(--neg);border-radius:2px;transform:rotate(-7deg);transform-origin:0 50%;}}
.{i}-new{{font-size:calc(104px*var(--head-scale));line-height:.96;margin-top:4px;}}
.{i}-note{{font-size:24px;margin-top:12px;}}"""
    anim = (u.stamp(f"#{i}-lab", 6) + u.stamp(f"#{i}-old", 10) +
            u.stamp(f"#{i}-st", 16, "{scaleX:0, rotation:-7}", "{scaleX:1, rotation:-7}", 8) +
            u.stamp(f"#{i}-new", 24, "{opacity:0, y:14}", "{opacity:1, y:0}", 6))
    mo, mn = NUM.match(str(s["old"]).strip()), NUM.match(str(s["new"]).strip())
    if mo and mn:
        n_txt = mn.group(2); dec = len(n_txt.split(".")[1]) if "." in n_txt else 0
        a, b = float(mo.group(2).replace(",", "")), float(n_txt.replace(",", ""))
        fmt = mn.group(1) + "{v}" + mn.group(3)
        anim += u.count(f"#{i}-new", a, b, 24, 20, fmt=fmt, decimals=dec)
    anim += u.stamp(f"#{i}-note", 46)
    return html, css, anim
