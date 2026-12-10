# To-do

Open work on the editor itself (not per-job notes; those live in `projects/<job>/NOTES.md`).

## Step 6: research (skipped for now, 2026-12-10)

From the 8-step optional-features program. Skipped at the user's call; pick it up when they say so.
**First:** check whether Sandcastles.ai has a plugin for the data part, and report the options to the user before
building anything. Do not build until they choose.

## Publish step: untested against Instagram (2026-12-10)

`workflows/publish/publish.py` is built and tested LOCALLY only (15/15: the storyboard records the approved file's
SHA-256; queue refuses flagged/unreviewed beats, a re-rendered file, a long caption, a bad time; queue copies the exact
bytes; `due` leaves posts before their time, refuses withdrawn approvals and changed media, and stops at the upload).
Nothing has been uploaded and no Composio call was made by it. Composio is installed and logged in, and @lanceengelman
(Creator) is connected (`ca_9RXgLCpdrFxs`), but these parts have never run for real:
- the upload (`INSTAGRAM_POST_IG_USER_MEDIA` with `video_file`) and the response field that holds the container id;
- the processing poll (`INSTAGRAM_GET_POST_STATUS`, deprecated; fallback not wired);
- the publish call, the permalink read, and the insights pull (metric names and the response shape);
- whether hashtags in a caption need encoding (the tool says "# becomes %23").
**Next, when the user says so:** `due --stop-before-publish` on one approved test video (an unpublished container,
expires in 24 h), then fix whatever the real responses show. The test video set up for it: Landon's clip 2,
`projects/landon-generator-dashboard-explainer/outputs/shorts/2-your-customer-makes-the-rules.final.mp4`, storyboard
`storyboard/short-2-your-customer-makes-the-rules/` (not approved yet).

## Trial reels (publish step)

Meta's Instagram API supports trial reels (`trial_params` with `graduation_strategy` MANUAL or SS_PERFORMANCE on the Reel
container, since Dec 2025), but Composio's `INSTAGRAM_POST_IG_USER_MEDIA` doesn't pass `trial_params`. Possible route:
`composio proxy` to `POST /<ig_id>/media` with `trial_params` + a resumable upload of the file. Unverified: test the
proxy route with an unpublished container before wiring it into `workflows/publish/publish.py`.

## FirstGen card redesign

**When:** after the cleaning-ad hook test is done. Until then the FirstGen brand kit is temporarily exempt from the
no-box rule (RULES.md, 2026-12-10), so nothing below changes yet.

**Why:** RULES.md: no text in a plain box for anything the editor designs on its own (hook cards, titles, graphics);
use type with its own outline/shadow over the footage. These FirstGen overlay components
(`workflows/remotion-overlays/src/firstgen/`) put text on a plain panel. The redesign also updates the card family in
`brand/firstgen/BRAND-VIDEO.md` (screen label, chapter title card, audience question), which currently asks for cards.

| # | Component | What's boxed now | Redesign? |
|---|---|---|---|
| 1 | `Text.tsx` · `Text` (card mode) | headline lines in the house card: black 85 %, rounded, 3 px purple left rule (`ui.tsx` `Card`) | yes |
| 2 | `Text.tsx` · `Disclaimer` | the ads' legal line on a black 85 % strip | **no**: disclaimers are always exempt |
| 3 | `Word.tsx` · `Word` | big words on a dark `#18181B` rounded card | yes |
| 4 | `Steps.tsx` · `Steps` (card mode) | numbered step list in the house card | yes |
| 5 | `Code.tsx` · `Code` | code / file listing in the house card | yes |
| 6 | `Levels.tsx` · `GWords` (panel mode) | kinetic words on a black 82 % panel, purple left edge | yes |
| 7 | `Levels.tsx` · `GComment` | "Comment below" + prompt on a black 85 % panel; white 1–4 chips | yes |
| 8 | `Levels.tsx` · `GStamp` | "LEVEL 1" label, black on a white rounded box | yes |
| 9 | `Portrait.tsx` · `PCard` | level title on a black 86 % pill, purple bottom edge | yes |
| 10 | `AppUI3.tsx` · `Strip` | the hook's disclaimer on a black 85 % strip | **no**: disclaimers are always exempt |

Not in scope: the full-frame modes (`Text`/`Steps`/`GWords` full, `EndCard`: type on a black frame, not a box),
`Short.tsx` `ZHook`/`ZText` (plain type), product screen recreations (`AppUI*`, `ShortB`, `fgclean/*`: screens, not
text boxes), `Viz`/`Anim` (charts, icons), `Captions.tsx` (captions are exempt).
