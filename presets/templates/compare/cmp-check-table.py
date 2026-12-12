"""Feature check table: 2 options × up to 4 rows of solid-fill check / cross marks; option B is the winner."""
META = {
    "id": "cmp-check-table",
    "name": "Feature check table",
    "category": "compare",
    "size": "L",
    "box": [720, 450],
    "canvas": ["16:9", "9:16"],
    "anchors": {"16:9": ["lower-third-r", "callout-r"], "9:16": ["top"]},
    "use_when": "two options checked against 3-4 named features or criteria, yes/no each ('they don't, we do')",
    "min_dur": 4.0,
    "hold_t": 3.0,
    "slots": {
        "title":  {"type": "text", "max": 18, "example": "What you get"},
        "a_name": {"type": "text", "max": 10, "example": "Agency"},
        "b_name": {"type": "text", "max": 10, "example": "FirstGen"},
        "rows":   {"type": "list", "max_items": 4, "max": 26,
                   "note": "each {label, a: true|false, b: true|false}",
                   "example": [{"label": "Live in 48 hours", "a": False, "b": True},
                               {"label": "Texts every new lead", "a": False, "b": True},
                               {"label": "Custom domain", "a": True, "b": True}]},
    },
}

CHECK = "4,21 10,15 16,21 30,7 36,13 16,33"
CROSS = "9,4 20,15 31,4 36,9 25,20 36,31 31,36 20,25 9,36 4,31 15,20 4,9"

def _yes(v):
    return v is True or str(v).strip().lower() in ("true", "yes", "y", "1", "✓")

def build(s, u):
    i = u.id
    def mark(ok, winner, rid):
        fill = ("var(--accent)" if winner else "var(--txt)") if ok else "var(--neg)"
        return f'<svg class="gs {i}-mk" id="{rid}" viewBox="0 0 40 40"><polygon style="fill:{fill}" points="{CHECK if ok else CROSS}"/></svg>'
    rows = ""
    for n, r in enumerate(s["rows"][:4]):
        rows += f"""
    <div class="{i}-rule gs" id="{i}-r{n}"></div>
    <div class="bf ts {i}-lab" id="{i}-l{n}">{u.esc(r.get('label', ''))}</div>
    <div class="{i}-c">{mark(_yes(r.get('a')), False, f'{i}-a{n}')}</div>
    <div class="{i}-c">{mark(_yes(r.get('b')), True, f'{i}-b{n}')}</div>"""
    html = f"""
  <div class="{i}-g">
    <div class="eyebrow ts {i}-t" id="{i}-t">{u.esc(s['title'])}</div>
    <div class="hf ts mut {i}-h" id="{i}-ha">{u.esc(s['a_name'])}</div>
    <div class="hf ts acc {i}-h" id="{i}-hb">{u.esc(s['b_name'])}<span class="{i}-ul gs" id="{i}-ul"></span></div>{rows}
  </div>"""
    css = f"""
.{i}-g{{display:grid;grid-template-columns:1fr 150px 150px;align-items:center;}}
.{i}-t{{align-self:end;padding-bottom:22px;}}
.{i}-h{{font-size:calc(32px*var(--head-scale));text-align:center;align-self:end;padding-bottom:22px;position:relative;line-height:1.05;}}
.{i}-ul{{position:absolute;left:50%;bottom:8px;width:56px;height:4px;margin-left:-28px;background:var(--accent);transform-origin:50% 50%;}}
.{i}-rule{{grid-column:1 / -1;height:2px;background:color-mix(in srgb,var(--txt) 30%,transparent);transform-origin:0 50%;}}
.{i}-lab{{font-size:28px;padding:20px 0;line-height:1.2;}}
.{i}-c{{display:flex;justify-content:center;}}
.{i}-mk{{width:40px;height:40px;}}"""
    anim = (u.stamp(f"#{i}-t", 6) + u.stamp(f"#{i}-ha", 8) + u.stamp(f"#{i}-hb", 12) +
            u.stamp(f"#{i}-ul", 16, "{scaleX:0}", "{scaleX:1}", 6))
    for n in range(len(s["rows"][:4])):
        f0 = 18 + n * 8
        anim += (u.stamp(f"#{i}-r{n}", f0, "{scaleX:0}", "{scaleX:1}", 8) + u.stamp(f"#{i}-l{n}", f0 + 2) +
                 u.stamp(f"#{i}-a{n}", f0 + 5, "{opacity:0, scale:0.4}", "{opacity:1, scale:1}", 6) +
                 u.stamp(f"#{i}-b{n}", f0 + 8, "{opacity:0, scale:0.4}", "{opacity:1, scale:1}", 6))
    return html, css, anim
