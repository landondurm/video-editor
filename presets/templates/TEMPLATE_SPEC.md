# Template spec — how a motion-graphics template is written

Every template in `presets/templates/<category>/<id>.py` follows this contract so the editor can pick it, fill it and
render it with one command. Worked example: [`text/_example-label.py`](text/_example-label.py) (files starting with `_`
are not in the catalog).

## The look comes from the style, never from the template
Templates are styled ONLY through `presets/default-style.css` (saved by `workflows/style-picker/`). A new pick
restyles all of them, so a template never contains a hex color, `white`, or a font name. Use:

| Need | Use |
|---|---|
| colours | `var(--accent)` (hero) · `var(--accent2)` (secondary) · `var(--txt)` · `var(--muted)` · `var(--pos)` (green: ONLY a genuine "free/unlocked/win" payoff) · `var(--neg)` (red: negation / strike / "bad") · `var(--surf)` `var(--surf2)` · `color-mix(in srgb, var(--accent) 30%, transparent)` for tints |
| text classes | `.hf` headline face · `.bf` body · `.bb` body bold · `.eyebrow` · `.head` · `.body` · `.acc .acc2 .mut .pos .neg` colour helpers |
| shadows | `.ts` on every text element (type-only style needs it to read over footage) · `.gs` on shapes/lines/bars |
| a card behind content | `.surface` (it is invisible in the current "No box" style, a panel in the others). Never draw your own text box. |
| scale | multiply big headline/number sizes by `var(--head-scale)`: `font-size:calc(96px*var(--head-scale))` |

Current pick (Dec 2026): Space Grotesk 700 + Inter · Ink & Coral · **No box (type only)** — text sits straight on the
footage with a shadow. RULES.md also forbids text in a plain box, so don't fake one with a background.

## META
```python
META = {
  "id": "stat-ring",                 # == file name, kebab-case, unique across ALL categories
  "name": "Percent ring",
  "category": "stats",               # stats | compare | lists | process | text
  "size": "S",                       # S ≤520×320 · M ≤700×480 · L ≤1000×640 · strip (wide band) · column (tall narrow)
  "box": [420, 300],                 # footprint in 1920×1080 px. ALL content stays inside it at max-length slots.
  "canvas": ["16:9", "9:16"],
  "anchors": {"16:9": ["callout-r", "callout-l"], "9:16": ["top"]},   # first = default
  "use_when": "one percentage the speaker says out loud",              # the editor picks by this line: be specific
  "min_dur": 3.0,                    # in-animation + a readable hold
  "hold_t": 2.2,                     # optional: when the gallery still is taken (everything in)
  "slots": {"value": {"type": "number", "max": 3, "example": 73}, "label": {"type": "text", "max": 30, "example": "of leads never get a call back"}},
}
```
Slot types: `text` (string, `max` chars), `number`, `list` (list of strings or dicts; give `max_items` and per-item
`max`). Every slot has a realistic `example`. Copy always comes from slots; never hard-code words (glyphs like `vs`,
`→`, `✓` built as shapes are fine).

**Anchors** (box top-left is computed for you):
- 16:9 (1920×1080): `callout-r` (right-aligned to x1800, y150) · `callout-l` (x120, y150) · `lower-third` (x120, bottom
  at y950) · `lower-third-r` · `top-center` / `top-band` (centred, y110) · `column-r` / `column-l` (y130). Title-safe:
  the box must stay inside x110–1810, y100–970. Callouts sit beside the speaker, never over the face.
- 9:16 (1080×1920): `top` (centred in the graphic band y200→880) · `top-left`. Boxes are auto-scaled to fit 900×680.
  The face is the bottom half; nothing goes below y880.

## build(s, u) → (html, css, anim)
- `s`: the slot values (examples filled in for anything not given).
- `u.id`: a unique prefix. **Every id/class you create and every selector in `anim` starts with `u.id`**
  (`#{u.id}-num`, `.{u.id}-row`) so several comps never collide.
- `u.esc(text)`: HTML-escape every slot you print.
- Motion helpers (frame numbers on the base fps; F = one frame):
  - `u.stamp(sel, at, frm="{opacity:0, y:10}", to="{opacity:1, y:0}", frames=8)` — a stepped entrance.
  - `u.tween(sel, "{...props}", at, frames)` — a stepped tween (fills, draws, moves).
  - `u.set(sel, "{...props}", at)` — a discrete set.
  - `u.count(sel, start, end, at, frames, fmt="{v}%", decimals=0, group=True)` — a count-up as discrete `tl.set`s (`group=False` drops the thousands comma, e.g. a year).
  - `u.ease(frames)` — the posterized ease string if you write a raw `tl.` call.
- The renderer already does the root entrance (fade + 24 px rise, 12 frames), the exit (14 frames before the end) and
  the hard-kill. You only stamp the INSIDE: elements in 2–6 frames apart, entrance only, all in by ~frame 60.
- Deterministic only: no `Math.random`, `Date`, `requestAnimationFrame`, `onUpdate`, CSS `@keyframes`/transitions,
  `backdrop-filter`. Shapes as inline SVG or divs. Icons/props are SOLID FILL, never stroked outlines (motion-craft #9);
  lines, rings, arrows-as-lines are fine as strokes.
- Restraint (motion-craft): one accent per graphic, no glow piles, no gradients beyond a faint tint, no 3D, no emoji.

## Testing your template
```bash
python3 presets/templates/render.py check <id> --lint          # static rules + both canvases + hyperframes lint
python3 presets/templates/render.py still <id> --out /tmp/x.jpg [--canvas 9:16] [--slots max.json] [--t 1.0]
python3 presets/templates/render.py comp <id> --out projects/<job>/hf-graphics --slots s.json --dur 6 [--anchor callout-l]
```
Look at the stills (16:9 AND 9:16, with example slots AND max-length slots): nothing clipped, nothing overlapping,
readable over the footage, the box honest.

SVG note: CSS variables don't work in presentation attributes — write `style="fill:var(--accent)"`, not `fill="var(--accent)"`.
