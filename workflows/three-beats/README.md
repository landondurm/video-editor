# Three.js beats (optional, graphics step 3b)

Real motion or 3D for a beat that needs it — objects that move in space, a camera that travels, physical drops and
bounces. **Everything else stays on the presets** (`presets/default-overlay-style.md` and the job's locked styles). Never
the default: a beat becomes a Three.js beat only when the graphics plan says so, or when asked by name.

There is no `three` skill in the HyperFrames registry (checked 2026-12-09: `npx skills add … --skill three` → "No
matching skills found"). Three.js runs directly inside a HyperFrames composition, using the same pattern as the
registry's Three.js blocks (`glass-shard-title`, `canopy-part-title`, `wireframe-portal-title`) and HyperFrames' own
**three adapter** (`packages/core/src/runtime/adapters/three.ts`, present in the pinned runtime 0.7.92): on every seek it
sets `window.__hfThreeTime`, dispatches an `hf-seek` event, and holds render-ready until `THREE.DefaultLoadingManager`
has drained.

## The rule: render from HyperFrames time, never from the clock
1. **One paused GSAP timeline** (`gsap.timeline({ paused: true })`) registered at `window.__timelines["<id>"]`. It
   animates a plain state object (`S = { fill: 0, cam: 0, … }`) and any DOM text. Pad it to the beat's duration.
2. **`render(t)` is a pure function of `t` + `S`**: camera, meshes, materials, uniforms, counters — all derived from them.
3. `tl.eventCallback("onUpdate", () => render(tl.time()))` — the timeline drives every repaint.
4. `addEventListener("hf-seek", e => { tl.totalTime(e.detail.time, true); onUpdate(); })` — Studio seeks with GSAP events
   suppressed and sends `hf-seek` instead.
5. First paint from `window.__hfThreeTime ?? tl.time()`; `window.__hf.buildReady["<id>"]` draws at 30/60/90 % and calls
   `renderer.getContext().finish()` so shaders compile before frame 1.
6. Three is pinned by an import map (`three@0.181.2` from jsdelivr, same as the blocks). Loaders, if any, go through
   `THREE.DefaultLoadingManager` (the adapter waits for them).
Forbidden: `requestAnimationFrame`, `renderer.setAnimationLoop`, `Date.now`, `performance.now`, `THREE.Clock`,
`setInterval`, `getDelta/getElapsedTime`, `Math.random` (seed from the index). `node workflows/three-beats/check.mjs
<composition.html>` enforces all of it (and the required pattern); run it before every render.

## Build one
- Start from `workflows/three-beats/template.html` → `projects/<job>/hf-graphics/compositions/<id>.html`. Size = the
  graphic's box in the frame (e.g. the card 994 × 588), duration = the beat, cue times from the job's plan.
- Text stays in HTML (crisp, the job's fonts), 3D is the canvas; keep both readable at phone size (key ≥ 60 px).
- Render like any part: `npx hyperframes@0.7.92 render . -c compositions/<id>.html -o renders/parts/<id>.mov --format
  mov --fps <base fps> -q standard` → alpha ProRes, composited over the base like any overlay part. In an overlay export
  the composition root is transparent: paint backgrounds on an inner element, not on `#root`.
- Determinism check (do it once per new scene): render twice, compare `ffmpeg -f framemd5` — every frame must match.

## Tested (2026-12-09) on brent-cleaning-ads Ad A, beat A8
"30 days completely free with real customers and real leads." (41.59–45.13 s): `projects/brent-cleaning-ads/hf-graphics/
compositions/three-trial.html` — 30 day tiles in a tilted 3D grid light up Day 1 → 30, green lead pins drop and bounce
onto 7 days on "real leads", slow orbit + dolly; same facts and type as the shipped card. 213 frames @ 59.94, rendered in
~6 s; two renders frame-identical (213/213 md5); `check.mjs` ✓. Side by side with the shipped preset card:
`~/Downloads/brent-cleaning-ads/compare-three-vs-preset-A8.mp4`. The shipped ad is unchanged.
