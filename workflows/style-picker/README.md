# Default style picker

A local page for choosing the look of the default graphics pass ([`presets/default-overlay-style.md`](../../presets/default-overlay-style.md)):
**30 font pairings, 10 color schemes (no purple, flat colors) and 6 card styles**, each previewed live on three real
default-tier cards (g1–g3 from `five-stage-client-process`, over frames from `founder-video`).

```bash
python3 workflows/style-picker/serve.py        # → http://localhost:8766/  (Ctrl-C to stop)
```
- Hover an option to preview it, click to pick, ↑/↓ to step through a list. "Play entrances" runs the stepped
  build.py motion; "Full frame" shows the whole 1920×1080 frame instead of the callout zone.
- `?font=<id>&scheme=<id>&card=<id>&tab=fonts|schemes|cards` opens on a combo (unsaved).
- **Save as default** writes:
  - `presets/default-style.json`: the picks with every token (earlier saves kept as `default-style.<n>.json`)
  - `presets/default-style.css`: `@font-face` + `:root` tokens + the card classes (`.panel .topline .dot .eyebrow .rule
    .head .royal .body .mrow .mlabel .mpct .meter .cell`). Drop it into a job's build.py CSS in place of the token/panel
    block; placement (`left/top`) stays the job's.
  - `assets/fonts/default-style/*.ttf`: the picked fonts from Google Fonts (copy into the job's `assets/fonts/default-style/`,
    the headless render needs real files).
- Reloading the page starts from the saved default.
- The "No box" card style is the strict reading of RULES.md "no text in a plain box"; the other five are UI panels.
