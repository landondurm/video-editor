# Permanent editing rules

Rules from storyboard notes marked **permanent rule** (`workflows/storyboard/`). Read this file before every edit, on
every job, together with CLAUDE.md and the job's NOTES.md. A rule here beats a preset default; the user's own words in
the current request beat a rule here. One-time fixes are not recorded here (they live in the job's review.json/NOTES.md).

- No text in a plain box. Applies to the house presets and to anything the editor designs on its own (hook cards,
  titles, graphics): use type with its own outline/shadow over the footage. **Exempt:** captions (the locked explainer
  caption style, white on a black box, stays as it is) and the four reference presets in `presets/styles/` (hormozi,
  nick-saraev, graphic-heavy, minolee), which keep their own look, boxes included: picking one means that look is wanted.  
  _(from the hey-cleaners-most-website · v1 storyboard review, hook card, 2026-12-10)_
  - **Disclaimers and legal lines are always exempt**, in every preset, like captions.
  - **Product screen recreations are fine**: dashboards, websites, forms and other recreated app screens count as
    screens, not text boxes.
  - **The FirstGen brand kit (`brand/firstgen/`) is TEMPORARILY exempt** for FirstGen jobs: its card family stays until
    the cleaning-ad hook test is done, then it gets a redesign to follow this rule (`TODO.md` → FirstGen card redesign).  
  _(user decisions, 2026-12-10)_
- Hook card and title text must be a complete thought, in EVERY preset, the four reference presets included. Never cut
  it off mid-sentence: use a short version that reads complete on its own (e.g. "Most website companies take six
  weeks."); if none fits, no hook card / title + a storyboard flag.  
  _(from the hey-cleaners-most-website · v1 storyboard review, hook card, 2026-12-10)_
- Brand names are always spelled exactly as in `presets/brand-terms.json` (it starts with **FirstGen**: one word,
  capital G, never "First gen" / "first-gen"). The transcript is corrected against that list before captions, titles or
  graphics are built; add every new brand/product name to it.  
  _(from the hey-cleaners-most-website storyboard review, captions, 2026-12-10)_
- **Never crop the head on a cutout.** A cut-out speaker always shows the full head and hair: no straight-line clip from a
  box, mask or band edge, and never off the top of the frame. Captions and graphics keep a small gap above the head (move
  them up or nudge the speaker down). Check every cut-out shot frame by frame (count matte pixels clipped in the head
  area / at the top edge) before review.  
  _(from the hey-cleaners-most-website style comparison, nick-saraev box shots, 2026-12-10)_
- **Vlog projects only (project type check below): never leave a jump cut visible.** Applies when a cut removes a real chunk (about 1 s or
  more of source: a retake, an aside, a dead stretch) from one continuous shot, same camera and same framing, so the two
  sides would visibly jump. **Doesn't count:** small trims inside a sentence (pause/filler tightening), cuts between
  different cameras or framings, cuts already hidden by a layout change or a full-frame screen. **Scope:** vlog-style
  jobs only (casual on-camera talk, day-in-the-life, behind-the-scenes: the user calls it a vlog or the footage reads as
  one). Explainers, long-form teaching, TikTok/raw, script-takes and screen-plus-cam keep their own rules unless asked.
  Cover each such cut, first option that works:
  1. **B-roll** from the job's footage folder (`projects/<job>/broll/`, or B-roll clips in `raw/`), about 1 s centred on
     the cut point (~0.5 s each side), picked for what's being said.
  2. **No usable B-roll → a graphic** covering the same ~1 s, in the job's graphic style, about what's said there.
  3. **A graphic doesn't fit → punch-in 110–120 %** on the incoming piece, alternating on every other cut
     (100 → 115 → 100 …), framed on the face, never cropping the head.
  **Audio under the cover:** the two voice clips crossfade over a few frames (2–4 frames, ~70–130 ms; `"xfade"` on the
  joint in `cuts.json`), over continuing room tone: no gap, no clipped word. Check every covered cut with `audio-qa.py`
  and by ear.  
  _(user request, 2026-12-16; before/after demo: `projects/meta-ads-ai-customers-2027-v2/jumpcut-demo/`)_
- **Vlog projects only: cut on action.** At every cut between two DIFFERENT shots, motion around the cut is measured and
  the picture cut moves to about a third into the movement, so the motion carries across the cut instead of the cut
  landing after the action has finished. No movement within ~0.5 s of the cut → the cut is left alone. The audio cut
  never moves: it's a split edit (`"vshift"` on the incoming segment, applied by `splice.sh`), so sync holds, the
  timeline length is unchanged, and a speaker's lips are never shown moving under the other shot's audio. Same-shot cuts
  belong to the jump-cut rule above. **Never** on talking-head, FirstGen or the faceless Remotion videos.
  Run: `uv run workflows/cut-on-action.py <job>` (dry run: report + before/after strips in `projects/<job>/cut-on-action/`),
  then `--apply` and `REFINE=0 splice.sh <job>`. Flat-render path only: the Premiere/CapCut/Resolve replays and
  `render-chunks.py` don't apply vshifts (render-chunks refuses them).
  _(user request, 2026-12-17)_
- **"vlog" is a project type, checked before either vlog rule runs.** `python3 workflows/project-type.py <job>
  --require vlog` must pass: the type is recorded in `projects/<job>/job.json` (`--set vlog`) and unset means NOT a vlog.
  Set it only when the user calls the job a vlog or the footage plainly reads as one, and say so in the report. A
  FirstGen job (job.json `"brand": "firstgen"` or NOTES.md naming `brand/firstgen`), a talking-head job and a
  faceless-remotion job always fail the check, whatever else they say.
  _(user request, 2026-12-17)_
- **Lemo Opuscar is for hand-made videos only.** Use it (from `~/lemo-opuscar`, pinned) only on a video an editor makes
  by hand in this repo. Never wire it into the FirstGen platform's automated pages or any automated/render-worker path:
  its style docs are CC BY-NC, and using them inside a service run for commercial advantage needs a paid licence.  
  _(user decision, 2026-12-17)_
- **Every finished render goes to the review page, and open comments are the change list.** After each render, run
  `python3 workflows/review/review.py ship <job> <render> --label "vN: what changed"`. It opens the local review page
  on that version, where the user comments at exact frames. `finalize.sh` still makes the Downloads copy. On the user's
  next message, run `review.py open <job>` first. Its open comments (by version, then timecode and frame) are the change list: apply them,
  render, and `ship` the new version. Then run `review.py resolve <job> <ids> --in vN --note "what changed"` for each
  comment the new version fixes. Don't resolve a comment that wasn't actually fixed. Tool: `workflows/review/`.
  _(user request, 2026-12-17)_
- **Vlog and documentary jobs only: three transitions, never the same one twice in a row.** Tool:
  `uv run workflows/transitions/transition.py <job> <kind> <in.mp4> --at <s> --out <out.mp4>` (refuses unless
  `project-type.py` says vlog or documentary; picture-only, audio stream-copied, the timeline never moves; a ledger in
  `projects/<job>/transitions.json` blocks a repeat of the neighbouring transition).
  1. **Starfield card** (`starfield`), between scenes/chapters: the outgoing shot shrinks into a soft-edged card on a dark
     starfield, the next scene slides in beside it as a card, then fills the frame (~1.0 s: 0.4 s before the cut → 0.6 s after).
  2. **Inverted flicker** (`invert --peak "<why>"`), PEAK beats only: up to 6 frames where the background flips to
     negative while the person stays normal (cut out locally with rembg via `workflows/cutout.py`). **Max 2 per video.**
     It reads on contrasty or colourful backgrounds; on a flat mid-grey wall the negative barely shows, so pick shots
     where it will.
  3. **Film burn** (`burn`), over a cut: a clip from `assets/overlays/burns/` with a Screen blend, its brightest frame on
     the cut; the tool rotates through the folder (`--burn` to choose).  
  _(user request, 2026-12-17)_
- **A song named in a comment comes from `music/` and is cut to its beat.** Run `python3 workflows/music/song.py place
  <job> <video> "<artist - title>" --from/--to …`: it finds the track in `music/` and starts it on a downbeat (librosa)
  under the asked-for section. If it isn't in `music/`, say exactly which file to add (`song.py find` prints it) and
  don't substitute another song. For reels, offer `--no-music`: export without the song plus a note of the song and its
  start time so it can be added in-app.  
  _(user request, 2026-12-17)_
- **Documentary jobs: hard cuts are the default.** The starfield card, the inverted flicker and the film burn go only on
  section breaks and peaks, **never more than 3 per video** (the tool refuses a 4th and needs `--reason` for starfield /
  burn on a documentary job). Whip pans between places and fades through black at section breaks are the other non-cut
  moves (presets/styles/documentary/STYLE.md).  
  _(user request, 2026-12-17)_
- **Documentary music: it cuts out on the punchline and new music starts on the story-moving line.** The bed runs under
  the whole film (about 11 dB under the voice, up in the gaps). On a punchline, joke, shocked reaction or reveal, drop it
  to nothing right under the line and bring it back on the next one. On a line that moves the story on ("so while…",
  "let's go meet…", a new chapter), start a new cue on that line. Low-pass (muffle) it under narrator voice-over.
  Documentary jobs only; every other job keeps the flat-bed default.  
  _(user request, 2026-12-17, from the documentary reference)_
- **Pop-ups beside the speaker's face are animations, never text cards.** On long-form (and any job with side panels),
  every non-full-screen graphic shows the idea moving: a chat that types, a counter that rolls, a before → after swap, a
  flow that draws, a trend line, a gauge, a checklist that ticks, people that pop in
  (`workflows/remotion-overlays/src/firstgen/Viz2.tsx`, placed with `engine.V(...)`). Plain words appearing on a card
  is not an animation. Full-screen beats may stay type-led. Check every text box at full resolution: nothing spills out
  of its card and no number is clipped.  
  _(user request, 2026-12-17, said twice: Brent videos 1 and 2)_
- **Every job (long-form and shorts) is delivered in two passes.**
  **Pass 1 (assembly cut):** most entertaining order, bad takes and dead air cut, transitions, the Auphonic audio, and
  nothing else: no animations, graphics, SFX or captions. Render at 720p, open it in the review player, stop.
  **Review:** the user's frame comments are the animation instructions for pass 2, plus notes on cuts, order or transitions.
  **Pass 2 (full edit):** read every comment with its timestamp; before rendering, list back what will be built at each
  spot and wait for the user to confirm; then build each animation exactly at its comment, apply the cut/order/transition
  notes, add SFX, and add captions on shorts only (long-form gets no burned-in captions: YouTube's captions handle it). No animation that wasn't commented. Render at full
  quality, open it in the review player for Lance's review, and resolve the comments in that version.  
  _(user request, 2026-12-18: "save this as the standard flow")_

