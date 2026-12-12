"""Pros / cons stacked in a tall narrow column: plus marks in accent, minus marks in --neg."""
META = {
    "id": "cmp-pros-cons",
    "name": "Pros / cons column",
    "category": "compare",
    "size": "column",
    "box": [440, 720],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["column-r", "column-l"], "9:16": ["top"]},
    "use_when": "the speaker weighs one option's upsides against its downsides (2-3 each), e.g. 'the good / the catch'",
    "min_dur": 4.5,
    "hold_t": 3.4,
    "slots": {
        "title":      {"type": "text", "max": 22, "example": "Hiring a closer"},
        "pros_label": {"type": "text", "max": 14, "example": "Upside"},
        "pros":       {"type": "list", "max_items": 3, "max": 34,
                       "example": ["Calls happen while you work", "Paid on close only", "Scales past you"]},
        "cons_label": {"type": "text", "max": 14, "example": "The catch"},
        "cons":       {"type": "list", "max_items": 3, "max": 34,
                       "example": ["Ramp-up takes a month", "Needs a script and leads"]},
    },
}

def build(s, u):
    i = u.id
    def sec(key, cls):
        items = "".join(f"""
      <div class="{i}-it {i}-{key}i"><span class="{i}-mk {i}-{cls} gs"></span><span class="bf ts {i}-tx">{u.esc(t)}</span></div>"""
                        for t in s[key][:3])
        return f"""
    <div class="{i}-sec">
      <div class="eyebrow ts {'acc' if cls == 'plus' else 'neg'} {i}-sl" id="{i}-{key}l">{u.esc(s[key + '_label'])}</div>
      <div class="{i}-rule gs {i}-{cls}r" id="{i}-{key}r"></div>{items}
    </div>"""
    html = f"""
  <div class="hf ts {i}-t" id="{i}-t">{u.esc(s['title'])}</div>{sec('pros', 'plus')}{sec('cons', 'minus')}"""
    css = f"""
.{i}-t{{font-size:calc(46px*var(--head-scale));line-height:1.05;margin-bottom:34px;}}
.{i}-sec + .{i}-sec{{margin-top:44px;}}
.{i}-rule{{height:3px;margin:12px 0 8px;transform-origin:0 50%;}}
.{i}-plusr{{background:var(--accent);}} .{i}-minusr{{background:var(--neg);}}
.{i}-it{{display:flex;align-items:flex-start;gap:18px;margin-top:16px;}}
.{i}-tx{{font-size:27px;line-height:1.28;}}
.{i}-mk{{position:relative;flex:0 0 22px;width:22px;height:22px;margin-top:6px;}}
.{i}-mk::before,.{i}-mk::after{{content:"";position:absolute;border-radius:2px;}}
.{i}-plus::before{{left:0;right:0;top:8px;height:6px;background:var(--accent);}}
.{i}-plus::after{{top:0;bottom:0;left:8px;width:6px;background:var(--accent);}}
.{i}-minus::before{{left:0;right:0;top:8px;height:6px;background:var(--neg);}}"""
    anim = u.stamp(f"#{i}-t", 6)
    f = 12
    for key in ("pros", "cons"):
        anim += u.stamp(f"#{i}-{key}l", f) + u.stamp(f"#{i}-{key}r", f + 2, "{scaleX:0}", "{scaleX:1}", 8)
        anim += f'tl.fromTo(".{i}-{key}i", {{opacity:0, x:-10}}, {{opacity:1, x:0, duration:8*F, ease:"{u.ease(8)}", stagger:4*F}}, {f + 6}*F);\n'
        f += 6 + 4 * len(s[key][:3]) + 4
    return html, css, anim
