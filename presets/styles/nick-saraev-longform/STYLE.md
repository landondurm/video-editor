# nick-saraev-longform — reference style (16:9)

Long-form counterpart of [`../nick-saraev/STYLE.md`](../nick-saraev/STYLE.md) (that one is short-form 9:16 and stays
as it is). Built 2026-12-12 from ONE reference frame Lance supplied: Nick Saraev, "How The #1 AI Engineer in The World
Actually Uses AI", 2:57 / 5:22, plus Lance's brief. One frame is thin evidence: every measurement below is from that
frame, and anything not visible in it is marked **(brief)** or **(assumed)**. Add more reference moments to firm it up.
The image isn't in the repo yet: save it to `references/nick-saraev-longform/` to keep it.

## Layout A — "window + face box" (the default)
Measured on the screenshot (1512×791 crop), converted to a 1920×1080 frame:

| element | screenshot | 1920×1080 | notes |
|---|---|---|---|
| content window | x 25–1300, y 27–790+ | x ≈ 32–1651 (w ≈ 1620), y ≈ 34 → runs off the bottom | rounded corners r ≈ 14 px (≈ 18 px at 1080), dark UI inside; it is a real screen (his was a YouTube page) |
| face box | x 1286–1476, y 267–585 | x ≈ 1633–1874 (w ≈ 241), y ≈ 365–799 (h ≈ 434) | portrait ≈ 0.6 w:h, rounded r ≈ 12 px, soft drop shadow, **overlaps the window's right edge** by ≈ 18 px |
| face crop | — | — | **close**: head + shoulders + top of the mic, head top ≈ 6 % of box height from the top, eyes ≈ 30 % down, centred |
| outer background | blurred soft green (out-of-focus plants) | **varies (ruling)** | not one color: see "Background" below |

- Content sits in the window on the LEFT; the face box sits on the RIGHT, vertically a little above centre.
- The window is NOT fully inside the frame: it bleeds off the bottom edge (and in the reference, the right column of
  the page continues behind the face box), which is what makes it read as "a real screen" rather than a card.
- No border on the face box in the reference (unlike the short-form look B's blue selection frame).

## Background — varies, never locked (Lance's ruling, 2026-12-12)
The reference doesn't keep one backdrop color (this frame is a blurred soft green; Lance's brief remembered it as dark),
so the preset doesn't lock one either. Per section, pick a soft, out-of-focus backdrop that suits it: dark, muted
green, warm grey… Always blurred and low-contrast so the window and face box carry the frame; change it at section
boundaries, not shot to shot.

## Layout B — full-screen content **(brief)**
When a screen or animation needs the room: the content fills the frame, no background, no face box. Cut, don't
animate, between A and B (the reference set uses cuts).

## Everything else
Not visible in one frame, so **(assumed)** from the short-form preset until more references are added: one accent
(bright blue ~#2D7BFF) for annotation (rings, highlights, selection boxes on the real screen), real screens over
stock, small motion (panels slide/scale on the cut), music bed constant and light.
Captions: long-form has none by house default; when a job asks for them, they live in the window's lower band or
under the face box, never over the face (decided per job, see the job's NOTES.md).

## Lance's edit rules — every job in this preset (2026-12-16)
These come from Lance's review of meta-ads-ai-customers-2027-v2 and apply across the WHOLE video, not just the spots he
names. Tools: `screen-share/` (paths below). A rule here beats a preset default; his words in a request beat a rule here.

1. **Repeated starts → keep only the last start that flows into the full sentence** ("so let me, so let me start…" →
   "so let me start…"; "like even just a few years ago, like even just a few years ago you had…" → once).
2. **Stutters → the word once** ("for for for example" → "for example"; "what what what" → "what").
3. **Jumbled parts → cut from the last clean word to where clean speech resumes** (…"makes that happen. [And for you guys,
   I'm just gonna, and just like I know] for you guys, I'm only gonna…" → cut after "happen", resume at "for you guys").
   How rules 1–3 run: transcribe every kept piece VERBATIM (`verbatim_mlx.py`: large-v3 on the GPU with a disfluent
   prompt — normal Whisper cleans stutters away) → `disfluency.py` auto-cuts stutters and restarts whose first try is a
   cut-off copy of the next (≥ 80 % word match, no finished sentence) and lists every other repeat as a candidate; review the
   candidates by hand (`cut/disfl-decisions.json`: cut / keep / exact-phrase manual cuts). **Parallel structure is not a
   restart** — "one for cleaning, one for painting", "creating the ad and creating the offer", "you have to fail ×3",
   "what it is is" stay. Then re-transcribe the new cut and repeat until no repeat is left (3 passes on v2). A repeat
   only one transcriber hears gets cross-checked on a second model before cutting (MLX invented one on v2).
   Every cut sits in a word gap at its quietest 10 ms; the earlier cut rules still hold: cut only between words with
   padding, utterance edges from Silero-VAD groups (`cut_vad.py`), 0 kept speech regions partly removed.
4. **Something on screen almost the whole video** (Nick's way): Layout A (screen/animation window + face box) is the
   DEFAULT, looking at the camera or not. **Full face only 2–3 times** for the biggest moments: the opener, a key story,
   the close. (v2: 0:00–0:17, the Audience Network story, the outro → 94 % Layout A.)
5. **Animations grab attention: every one keeps moving the whole time it's on screen** — builds timed to the words,
   counters, highlights, cursor moves; nothing pops in and sits. Engine-enforced (`anims.py` `_moving`): a slow push-in,
   a drifting light sweep, the newest element breathes until the next lands; page scenes drift and the cursor wanders
   like a reader between waypoints.
6. **No music** unless a job asks for it.
7. **Spacing: graphics and highlight boxes never overlap or touch** — a clear gap (≥ 12 px) between every box, card, ring,
   chip, label, arrow; rings on a list show ONE at a time (never stacked); the window (x 32–1600) keeps a 33 px gap to the
   face box (x 1633) and captions sit in the band under the window. Check every comp before rendering:
   `uv run screen-share/layout_check.py <job>/hf-graphics` (seeks every 0.5 s, fails on any pair closer than 12 px).
8. **Auphonic on the whole final audio** (the raw-gain, one-channel voice of the final cut; no music to mix), synced back
   with `workflows/auphonic-sync.py` (drift must read 0). Check the account has credits for the full length first
   (1 h of credit ≈ 3 twenty-minute videos); if it runs short, hand Lance the file to upload rather than patching.

Privacy on every page in the window: blur customer names, emails and phone numbers — `screen-share/pii_blur.py` OCRs every
page (Apple Vision) and blurs every phone/email line; names get blurred by hand (OCR can't tell a person from a brand).

## Layout A everywhere + full face 2–3 times (built on meta-ads-ai-customers-2027-v2; reworked twice 2026-12-16 per Lance)
**Current behaviour (rule 4 above):** Layout A is the default for the whole video; full face only for the opener, one key
story and the close. The look-down trigger below is kept as a tool (it tells you where he's reading — useful for picking
screen beats) but no longer decides the layout. The storyboard template is
`projects/meta-ads-ai-customers-2027-v2/hf-graphics/plan_full.py` (24 butt-joined parts, frame-exact, 2-frame overlaps).

### (earlier) Look-down → Layout A
For talent who **reads a script below the lens** (Lance does). Every look-down **cuts to Layout A**: the screen recording
(or a Claude-made animation) in the big rounded window on the left, his face in the small box on the right, so he stays
on screen; when he looks back up it **cuts back to full face**. **Never pop a window over his face** (Lance, 2026-12-16:
the first version did, and was rejected). Off unless a job asks for it or the talent reads off a script. Engine: `screen-share/`.

**When it switches — head angle, not eye line.**
- `uv run presets/styles/nick-saraev-longform/screen-share/headpose.py projects/<job>` → `transcript/headpose.json`
  (MediaPipe facial transformation matrix → pitch°, 10 fps, no transcript needed: run it beside transcription).
  gaze.py scores the eye line and can pass a head-down read; this is the trigger.
- `uv run …/screen-share/lookdowns.py projects/<job> sheet <clip>` once per talent: the contact sheet shows which pitch
  sign is "down" (Lance: NEGATIVE). Then a pitch ladder (frames at −8…−15°) sets the boundary: Lance = eyes on the lens to
  −10°, on the page from −11° → a look-down **starts past −11.5° and ends above −9.5°** (hysteresis), runs ≥ 0.5 s.
- `… lookdowns.py projects/<job> map` (after the cut) → `cut/lookdowns.json`: runs mapped through the EDL; look-downs
  < 1.5 s apart on the timeline merge (never switch back and forth in between); every Layout-A stretch ≥ 1.6 s. Check a
  full-frame strip of random frames inside vs outside before building (meta-ads v2: 12/12 and 12/12).
- **Hard cuts both ways** (Layout A rule above: cut, don't animate); the window only settles 10 px over 0.25 s.

**Layout A, as built (1920×1080).**
- Window x 32–1600 (1568 wide), y 34–950, radius 18, deep shadow: macOS title bar (traffic lights, page title, "● LIVE"),
  a Chrome address row for real pages; the 1600-px design space scaled ×0.98 inside. (It used to bleed off the bottom and
  overlap the face box; rule 7 moved it.)
- Face box 241×434 at x 1633, y 365, radius 12, soft drop shadow, a clear 33 px from the window; crop 900 px tall per
  clip (head top ≈ 6 % down: the clip's upright brow line minus half a face — a per-window estimate crops to the eyes
  while he reads), centred on the face (YuNet survey at 2 fps, median per part).
- Backdrop: the same footage, heavily blurred, dimmed and desaturated (soft and out of focus, varies by itself).
- Inside the window: **real Chrome pages** (captures scaled to the window, scrolled like a trackpad flick: power3.out,
  0.3–1 s; accent rings #2D7BFF on what he names, timed to the word) or, when the beat isn't a screen, a **Claude-made
  animation** in the same window (address row hidden, title "Claude — animation"; library `screen-share/anims.py`).
- Paint any baked-in mouse pointer out of a capture (it reads as a second cursor).
- Captions in Layout A sit in the window's lower band on a dark pill (white text over a white page is unreadable),
  never over the face box.

**Cursor movement (human, never a ruler).** `build.py`'s `cursor_track`: each move is a cubic Bézier bowed 10–22 % to
one side; minimum-jerk timing (slow start, fast middle, **slow arrival before the click**); movement time grows with
distance (~0.22 s + d/1500); long moves overshoot a few px and settle; 1–2 px idle hand drift while holding; a click =
0.86 scale for 110 ms + an accent ring pulse. Seeded per window (crc32 of the id). Per-frame `tl.set`s, never an
`onUpdate` driver (HyperFrames' seek suppresses callbacks). Hidden over animation scenes.

**Running it on a job** (template: `projects/meta-ads-ai-customers-2027-v2/hf-graphics/plan.py`):
storyboard as data in `<job>/hf-graphics/plan.py` (every scene, scroll, ring and click anchored to the words via
`at("phrase")`) → `windows.json` → `python3 presets/styles/nick-saraev-longform/screen-share/build.py <job>/hf-graphics`
→ `python3 presets/templates/render.py render <job>/hf-graphics --fps <base fps>` → composite with the backdrop + face
box: `uv run presets/styles/nick-saraev-longform/screen-share/assemble_a.py projects/<job>` (needs outputs/<job>.mp4, the
synced voice, `cut/captions-band.mov`, `transcript/faces.json`; every layer its own seeked input, `eof_action=pass`).
Chrome captures: only navigate, scroll and set date pickers; blur customer names/emails/phones; a page that can't be
reached is listed, never faked; an on-screen number that doesn't match the audio is flagged with its timestamp.
