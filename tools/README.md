# tools/: optional animation tools

Four **optional** graphics tools, each in its own isolated environment inside its folder. The everyday pipeline
doesn't need any of them: `./check-setup.sh` reports the same with or without this folder.

**Wired into the graphics step (2026-12-17): Manim + Shotcraft, timed by librosa.** One entry point,
[`overlay.py`](overlay.py):

```bash
python3 tools/overlay.py beats projects/<job>/audio/<music>.wav --out projects/<job>/audio/beats.json [--bpm-prior 120]
python3 tools/overlay.py render manim BeatFlow --props g3.props.json --t0 12.4 --dur 5 \
        --beats projects/<job>/audio/beats.json --fps <base fps> --size 1080x1920 \
        --out projects/<job>/hf-graphics/renders/parts/g3.mov
python3 tools/overlay.py render shotcraft BeatPump --props g5.props.json --t0 30.1 --dur 4 --beats … --out …/g5.mov
```

- **beats**: librosa → `beats.json` (`tempo`, `beats`, `downbeats`, `onsets`, seconds on the music's own clock;
  offset them if the bed doesn't start at 0). Pass `--bpm-prior` near the real tempo: 8th-note hats lock it to
  double time otherwise.
- **render**: hands the scene its props plus the beats/downbeats inside `[t0, t0+dur]` (seconds from the part's
  start), renders with alpha, and normalizes to the part contract every overlay here uses: **ProRes 4444
  `yuva444p10le`, the base's exact rational fps and size, exactly round(dur × fps) frames, alpha checked** (the
  graphic must cover 0.2–60 % of the frame on average, or the render fails). Writes `<id>.overlay.json` next to it.
- **into the cut**: the `.mov` is a normal overlay part: place it at `t0` in the job's assemble with
  `overlay=0:0:enable='between(t,t0,t0+dur)':eof_action=pass` (never leave `eof_action` at its default,
  `workflows/incremental-graphics.md`).
- **placement**: overlays have nothing behind them at render time, so every panel carries its own dark fill.
  Give the scene the clear band to live in (`top`/`bottom` pixel rows for Manim, `y`/`size` for BeatPump),
  **measured on the job's footage: never over the face** (short-form also inside the y 200–880 safe band).
- **scenes**: Manim `BeatFlow` (`manim/overlay_scenes.py`: title + steps, each node pops on a beat, the last one
  breathes on the beat; `direction: "row"` for shallow bands). Shotcraft `BeatPump` (`shotcraft/comp/BeatPump.tsx`,
  from the recipe `type-rhythm-sync` font-weight-pump: the word's stroke thickens on every beat in Sora variable,
  purple accent on downbeats, a sub-line rises word by word, a step row ticks the beats). New scenes: a `BeatScene`
  subclass in `overlay_scenes.py`, or a Remotion comp registered in `shotcraft/comp/Root.tsx` with `calculateMetadata`
  reading `dur/fps/w/h` from props.
- **in graphics-plan**: a beat opts in with `"engine": "manim" | "shotcraft"`, `"scene"`, `"props"` (instead of a
  HyperFrames template); everything else (timing, anchor away from the face, one idea per beat) is unchanged.
- Tests (2026-12-17, over hey-cleaners-most-website + the meta-ads music bed at 117 bpm):
  `~/Downloads/overlay-tests/{manim,shotcraft}-overlay-test.mp4` + `both-stills.jpg`.

**Installed, not wired:** react-three-rapier (`r3f-rapier/`): opaque renders only, run by hand.
**Removed (2026-12-17):** Pixel FX.

Shared rules:
- No global installs. Python tools are uv projects (`.venv/` in the folder); JS tools are npm projects
  (`node_modules/` in the folder). Re-create an env with `uv sync` / `npm ci --ignore-scripts` in that folder.
- Exact versions pinned; lockfiles (`uv.lock`, `package-lock.json`) are the source of truth.
- `tools/.gitignore` ignores envs, `renders/`, `out/`, `dist/`, caches. Test renders live in `<tool>/tests/`.
- Disk: about 0.9 GB for the four together (sizes below). `overlay.py` clears Remotion's `node_modules/.cache`.

| tool | version | env | size | test |
|---|---|---|---|---|
| Manim | manim 0.22.1 (Python 3.12) | `tools/manim/.venv` | 230 MB | `tools/manim/tests/manim-test.mp4` |
| librosa | librosa 1.1.0 (Python 3.14) | `tools/librosa/.venv` | 296 MB | `tools/librosa/tests/librosa-test.mp4` |
| Shotcraft | video-shotcraft @ `16e66b0`, Remotion 4.0.484 | `tools/shotcraft/node_modules` | 227 MB | `tools/shotcraft/tests/shotcraft-test.mp4` |
| r3f-rapier | @react-three/rapier 2.2.0, fiber 9.8.2, three 0.187.0 | `tools/r3f-rapier/node_modules` | 121 MB | `tools/r3f-rapier/tests/r3f-rapier-test.mp4` |

---

## Manim (`tools/manim/`)

- **Repo:** [ManimCommunity/manim](https://github.com/ManimCommunity/manim), PyPI `manim==0.22.1`. **License:** MIT.
- **Size:** 230 MB (`.venv`).
- **Good at:** diagrams that build, flows, charts, geometric explainers, number/graph animation.
- **Run (from `tools/manim/`):**
  ```bash
  uv run manim render test_scene.py FirstGenFlow          # -> renders/videos/test_scene/1920p30/FirstGenFlow.mp4
  uv run manim render --transparent --format mov test_scene.py FirstGenFlow   # alpha .mov for overlay
  ```
  `manim.cfg` sets 1080x1920 / 30 fps / `#0B0912` / output in `renders/`. For 16:9 jobs pass
  `-r 1920,1080` and use `frame_width 16`.
- **Into the pipeline:** render with `--transparent --format mov` → ProRes 4444 alpha → overlay part in the
  incremental assemble. Or opaque `.mp4` as a full-frame segment.
- **Install notes / caveats:**
  - **No LaTeX** installed on purpose. Never use `MathTex`/`Tex`, and note that `BarChart`, `Axes` number
    labels, `DecimalNumber`, `Integer` also call LaTeX under the hood. Build charts from `Rectangle` +
    `Text`, counters with `ValueTracker` + `always_redraw(Text(...))` (see `test_scene.py`).
  - Fonts: `manimpango.register_font("…/Sora.ttf")` then `Text(..., font="Sora")`.
  - `pycairo` has no macOS wheel; it builds from source against Homebrew `cairo`. The build needs pkg-config:
    `pyproject.toml` adds the PyPI `pkgconf` wheel as an extra build dependency (in the isolated build env),
    and `build-pc/` holds three stub `.pc` files for macOS's system zlib/bzip2/expat. Re-sync with:
    `PKG_CONFIG_PATH=$PWD/build-pc:/opt/homebrew/lib/pkgconfig:/opt/homebrew/share/pkgconfig uv sync`
    (needs `brew` cairo present, which it already is).
- **Red flags:** none dangerous. Manim calls `pypi.org/pypi/manim/json` after each CLI render to check for
  updates; disabled in `manim.cfg` (`notify_outdated_version = False`).

## librosa (`tools/librosa/`)

- **Repo:** [librosa/librosa](https://github.com/librosa/librosa), PyPI `librosa==1.1.0` (+ `pillow==13.0.0`
  for the test renderer). **License:** ISC.
- **Size:** 296 MB (`.venv`, mostly numba/llvmlite/scipy/scikit-learn).
- **Good at:** analysis only: tempo/beats, onsets, RMS loudness, spectral bands. No drawing.
- **Run (from `tools/librosa/`):**
  ```bash
  uv run python beat_viz.py                              # synthesized 100 bpm beat -> tests/librosa-test.mp4
  uv run python beat_viz.py --audio projects/<job>/audio/music.wav --out renders/viz.mp4 --bpm-prior 120
  ```
  Writes `<out>.analysis.json` next to the video: `tempo`, `beat_times`, `onset_times`, and per-hop
  `frame_times` / `rms` / `onset_env` / `mel16` (16 bands, 0..1 each). The test visual: a ring pulsing on
  every beat with a 1-2-3-4 counter, 16 mel bars, an onset flash, an RMS meter, the beat grid. Drawn with
  Pillow, piped to ffmpeg with the audio muxed in.
- **Into the pipeline:** the **JSON** is the product. HyperFrames/Remotion/ffmpeg graphics read
  `beat_times` / `onset_times` to land pops, cuts and pulses on the music (e.g. under `background-music`).
  For a ready-made visual, render it opaque, or add an alpha path and overlay it.
- **Caveats:** `beat_track` locks onto double time when hats run on 8ths. Pass a tempo prior
  (`--bpm-prior`, librosa's `start_bpm`): 100 → 99.4 bpm detected on the test beat, the default prior gave 198.8.
  Requires Python ≥ 3.13 (uses the uv-managed 3.14).
- **Red flags:** none. `pooch` (a dependency) only downloads if you call `librosa.example()`/`librosa.ex()`,
  which nothing here does.

## Video Shotcraft (`tools/shotcraft/`)

- **Repo:** [Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft), vendored
  from commit `16e66b021d9d33096c06a45afcfe5615e581dc72` into `src/` (recipe cards in `src/references/shots/`,
  Remotion demos in `src/demos/`, the Ink Press template in `src/template/`). **License:** Apache-2.0.
- **Remotion license:** Remotion (`remotion` / `@remotion/cli` 4.0.484) is **free for individuals and
  companies of up to 3 people**. Larger companies need a paid Remotion company license. Nothing was
  accepted or registered on your behalf.
- **Size:** 227 MB (205 MB `node_modules` + 11 MB trimmed `src/`). `npm install --ignore-scripts`: the only
  install script in the tree is esbuild's `postinstall` (`node install.js`, a binary-path check/optimization).
  It's skipped and esbuild still works through its `@esbuild/darwin-arm64` package.
- **Good at:** 150 tuned motion recipes (typography, camera, transitions, UI entrances, data, light,
  rhythm, outros) as frame-pure Remotion components.
- **Run (from `tools/shotcraft/`):**
  ```bash
  npx remotion render comp/index.ts FlyingWords916 renders/flying-words.mp4 \
    --browser-executable="$HOME/.cache/hyperframes/chrome/chrome-headless-shell/mac_arm-152.0.7928.2/chrome-headless-shell-mac-arm64/chrome-headless-shell"
  rm -rf node_modules/.cache                                       # bundler cache, about 100 MB per render
  npx remotion studio comp/index.ts                                # live preview
  ```
  The test is the `flying-words` recipe re-staged for 9:16 (`comp/FlyingWords916.tsx`): FirstGen keywords
  fly through a purple depth tunnel behind a static "More calls. More jobs." lockup, Sora loaded from
  `public/fonts/`. 300 frames = 3 whole seamless loop cycles. `--browser-executable` reuses the headless
  shell HyperFrames already downloaded (leave it off and Remotion downloads its own, about 90 MB, into
  `node_modules/.remotion`). The final `tests/` copy was re-encoded with bt709 tags (Remotion's own
  output is `yuvj420p`, untagged).
- **Using another recipe:** read the card in `src/references/shots/<category>/<card>.md`, copy its `.tsx`
  from `src/demos/…` into `comp/` (plus the `_fixtures` it imports), register it in `comp/Root.tsx`.
  Demos are authored at 1920x1080: re-stage centre/spread for 9:16 as done in `FlyingWords916.tsx`.
- **Into the pipeline:** for an overlay, render with alpha (`--codec prores --prores-profile 4444
  --pixel-format yuva444p10le --image-format png` and no opaque background) → `.mov` overlay part; or
  opaque `.mp4` as a full-frame segment/takeover.
- **Red flags / what was removed:** the upstream repo includes an **Upload-Post social publisher**
  (`publish/upload_post.py`, reads `UPLOAD_POST_API_KEY`), a **Freesound** download CLI
  (`assets/scripts/sfx-source.py`), a JianYing draft exporter and a browser workbench. **All removed from the
  vendored copy**, along with translated READMEs, gallery media, sponsor/WeChat images and BGM.
  Never re-add the publish or Freesound paths or configure API keys for them. Remotion's renderer can POST
  usage events to `remotion.pro`, **but only when a `licenseKey` is passed**. None is configured, so nothing is sent.
  `src/SKILL.md` is upstream's agent skill: it sits here as reference only and is not installed into
  `.claude/skills/`. It tells agents to ask for a "mode" before working; ignore that when using single recipes.

## react-three-rapier (`tools/r3f-rapier/`)

- **Repo:** [pmndrs/react-three-rapier](https://github.com/pmndrs/react-three-rapier), npm
  `@react-three/rapier@2.2.0` (gitHead `ae5c3fede5ca489fd7eaa8271e9d9c5eabc88e98`), with
  `@react-three/fiber@9.8.2`, `three@0.187.0`, `react`/`react-dom@19.3.1`, Rapier
  `@dimforge/rapier3d-compat@0.19.2` (WASM inlined, no fetch). Build/render: `esbuild@0.28.2`,
  `puppeteer-core@26.2.0`. **Licenses:** MIT (rapier bindings, fiber, three, react), Apache-2.0
  (Rapier WASM, puppeteer-core).
- **Size:** 121 MB. `npm install --ignore-scripts`. Only esbuild has an install script (skipped, works
  without it). `puppeteer-core` downloads **no** browser: it drives the installed Google Chrome.
- **Good at:** real rigid-body physics in 3D: things falling, stacking, colliding, toppling, ragdoll-ish
  pile-ups, kinetic logo/letter drops.
- **Run (from `tools/r3f-rapier/`):**
  ```bash
  node render.mjs                                  # -> tests/r3f-rapier-test.mp4 (about 50 s)
  node render.mjs --out renders/drop.mp4 --seconds 6
  CHROME=/path/to/chrome node render.mjs           # another Chrome/Chromium
  ```
  How it's deterministic: `<Canvas frameloop="never">` + `<Physics paused timeStep={1/60}>`. For every video
  frame, `window.__frame(i)` calls `useRapier().step(1/60)` twice, then `advance()` renders once, and puppeteer
  screenshots the canvas → PNG → ffmpeg. No wall clock, no rAF, seeded cube rain, so the same file every run.
  The test: FIRSTGEN letter blocks (Sora on a canvas texture, rotation locked to the screen plane so letters
  stay readable) drop and stack, then light purple/white cubes rain in through the 10 s.
- **Into the pipeline:** opaque segment as is. For an overlay, set `gl={{ alpha: true }}`, drop the
  `<color attach="background">`, screenshot with `omitBackground: true`, and encode
  `-c:v prores_ks -profile:v 4444 -pix_fmt yuva444p10le` → `.mov` overlay part.
- **Caveats:** uses `--use-angle=metal` (GPU WebGL in headless Chrome). If WebGL fails on another machine,
  drop that flag (SwiftShader fallback, slower). Chrome writes a throwaway profile to `dist/chrome-profile`,
  deleted after each run. `@react-three/rapier`'s package.json has no `license` field. The repo is MIT.
- **Red flags:** none.

---

### Not installed (on purpose)
Blender, Blender MCP and Lemo Opuscar were explicitly out of scope and are not installed.
