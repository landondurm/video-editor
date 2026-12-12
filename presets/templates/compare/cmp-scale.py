"""A balance: solid-fill fulcrum + beam + two pans; the beam tips toward the heavier (winning) side."""
META = {
    "id": "cmp-scale",
    "name": "Balance scale",
    "category": "compare",
    "size": "M",
    "box": [620, 460],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["callout-l", "callout-r"], "9:16": ["top"]},
    "use_when": "one thing outweighs another ('one good review beats ten ads', 'what matters more'), no numbers needed",
    "min_dur": 4.0,
    "hold_t": 3.0,
    "slots": {
        "title":   {"type": "text", "max": 26, "example": "What actually wins jobs"},
        "a_label": {"type": "text", "max": 18, "example": "Lowest price"},
        "b_label": {"type": "text", "max": 18, "example": "Fastest reply"},
        "heavy":   {"type": "text", "max": 1, "example": "b", "note": "a | b: the side that outweighs (tips down, accent)"},
    },
}

TILT = 9

def build(s, u):
    i = u.id
    heavy = str(s.get("heavy", "b")).lower()
    ang = TILT if heavy == "b" else -TILT
    def pan(side):
        win = side == heavy
        return f"""
      <div class="{i}-pan {i}-p{side}" id="{i}-p{side}">
        <div class="{i}-hang"></div>
        <svg class="{i}-tray" viewBox="0 0 160 36"><path style="fill:{'var(--accent)' if win else 'color-mix(in srgb,var(--txt) 70%,transparent)'}" d="M0,0 H160 A80,36 0 0 1 0,0 Z"/></svg>
        <div class="bb ts {i}-lab {'acc' if win else ''}">{u.esc(s[side + '_label'])}</div>
      </div>"""
    html = f"""
  <div class="hf ts {i}-t" id="{i}-t">{u.esc(s['title'])}</div>
  <svg class="gs {i}-ful" id="{i}-ful" viewBox="0 0 200 270"><polygon style="fill:var(--txt)" points="100,0 140,250 60,250"/><rect style="fill:var(--txt)" x="0" y="252" width="200" height="18" rx="4"/></svg>
  <div class="{i}-beam gs" id="{i}-beam">{pan('a')}{pan('b')}
    <div class="{i}-piv"></div>
  </div>"""
    css = f"""
#{i}-in{{position:relative;width:620px;height:460px;}}
.{i}-t{{position:absolute;left:0;right:0;top:0;text-align:center;font-size:calc(38px*var(--head-scale));line-height:1.1;}}
.{i}-ful{{position:absolute;left:210px;top:190px;width:200px;height:270px;}}
.{i}-beam{{position:absolute;left:100px;top:186px;width:420px;height:10px;border-radius:5px;background:var(--txt);transform-origin:50% 50%;}}
.{i}-piv{{position:absolute;left:50%;top:50%;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;background:var(--txt);}}
.{i}-pan{{position:absolute;top:5px;width:220px;margin-left:-110px;display:flex;flex-direction:column;align-items:center;transform-origin:50% 0;}}
.{i}-pa{{left:0;}} .{i}-pb{{left:420px;}}
.{i}-hang{{width:3px;height:62px;background:color-mix(in srgb,var(--txt) 80%,transparent);}}
.{i}-tray{{width:160px;height:36px;display:block;}}
.{i}-lab{{font-size:26px;line-height:1.2;text-align:center;margin-top:12px;max-width:220px;}}"""
    anim = (u.stamp(f"#{i}-t", 6) + u.stamp(f"#{i}-ful", 8) +
            u.stamp(f"#{i}-beam", 12, "{opacity:0, scaleX:0.5}", "{opacity:1, scaleX:1}", 8) +
            u.stamp(f"#{i}-pa", 18, "{opacity:0, y:-12}", "{opacity:1, y:0}", 6) +
            u.stamp(f"#{i}-pb", 21, "{opacity:0, y:-12}", "{opacity:1, y:0}", 6) +
            u.tween(f"#{i}-beam", f"{{rotation:{ang}}}", 30, 18) +
            u.tween(f".{i}-pan", f"{{rotation:{-ang}}}", 30, 18))
    return html, css, anim
