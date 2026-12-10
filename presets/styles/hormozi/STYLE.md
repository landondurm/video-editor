# hormozi — reference style (Acquisition.com reels)

Built from 5 reels (`references/hormozi/links.txt`, downloaded 2026-12-09): DgnJ56qIuc6, Dglu4u-BAo2, Dgi91wOoxi_,
DggbFd6IJ3R, DgaXBZ9BB0f. **Not one editor:** the account posts reels cut by different editors (Hormozi himself in one,
team members in the others — a desk talk, a whiteboard explainer, a script breakdown, a whiteboard comp breakdown). So
very little is truly shared; the preset is built only from what repeats. Add links → `references/rebuild.sh hormozi`.

## In every video (5/5) — the preset is built from these
- **Captions on the whole time**, centred, sitting **mid-frame over the chest** (y ≈ 0.53–0.67 of the height; never down
  in the bottom-third safe zone). Short: **1–2 lines, ~2–3 words** per caption; a new caption with each phrase, no
  word-by-word karaoke.
- **No caption box.** Legibility comes from a soft drop shadow (or, once, a thick stroke) straight over the picture.
- **Talking head is the picture**: one speaker to camera (or half-turned at a whiteboard), framed waist/chest-up.
- **Bright, clean, neutral-to-warm picture**; no visible grain, no vignette, no colour stylisation.

## In most videos (3–4 of 5) — used where the 5/5 list leaves a choice open
- **Sentence-case white captions with one heavier word** (3/5: the whiteboard explainer, the script breakdown, the comp
  breakdown): a geometric sans (Montserrat-like) at semibold, the key noun/number of each phrase in extra-bold.
- **A red topic label in the first seconds** (3/5): white heavy *italic* caps (Montserrat Black Italic-like) on a
  red rounded rectangle with a dark offset plate behind it — "MY COMPLETE SALES FRAMEWORK", "$100M SALES TEAM /
  OBJECTION HANDLING SCRIPT", "SALES TEAM COMP STRUCTURE (INBOUND)". It names the topic = the hook's context, on screen.
  **In this preset the box and plate are OFF** (RULES.md, 2026-12-10: no text in a plain box for titles): same type,
  white with a black outline + soft shadow, and the text is a complete thought, never a cut-off fragment.
- **Scale jumps at cuts** (4/5): wide ↔ medium ↔ close on the same angle, so every cut reads as a punch-in or pull-out
  (measured face-size ratios 0.5–2.1 at cuts); 2 of those also creep in slowly inside a shot.
- **Fast pace** (3/5 > 20 cuts/min; the other two 11 and 20); no music bed (4/5).

## Only once (not in the preset — listed so they're not mistaken for the style)
- The Hormozi reel (DgaXBZ9BB0f): ALL-CAPS Montserrat-ExtraBold captions with **one keyword in colour** (green, orange or
  yellow), warm grade, a **music bed**, and a **lower-half split screen** of b-roll — rap music-video clips (the topic is
  Eminem), cut-out stills of Eminem pasted over the frame, flanking ⚠ warning-sign emoji stickers. Cut every ~0.2 s in
  the b-roll half.
- The desk talk (DggbFd6IJ3R): **condensed bold caps in yellow with a thick black stroke** (Anton/Bebas-like), one locked
  camera, few cuts, small 8 % punch-ins, no graphics at all.
- The whiteboard explainer (Dgi91wOoxi_): **purple rounded "definition cards"** at caption height (a letter + term in white
  bold caps, a one-line definition under it) for each letter of an acronym; a **hand-drawn line illustration** (stick
  figures, arrows, "HYPOTHETICAL CLOSE") inset over the board; a screenshot of a social post at the very start.
- The script breakdown (Dglu4u-BAo2): the speaker on a white backdrop lower-right, a **numbered script document** (white
  cards, purple [PLACEHOLDER] brackets) building up line by line top-left, the red label pinned at the top the whole time.
- The comp breakdown (DgnJ56qIuc6): a **top/bottom split screen** — speaker on top, a close-up of the marker writing
  "OTE 50 % base / 50 % variable" below.
- An end-card CTA **"comment SALES"** with a comment-bar graphic (avatar, the keyword, a purple send arrow): 2/5.

## Graphics and b-roll, described
This account's graphics are **flat, UI-like and literal**: red rounded labels and purple cards with white heavy type,
document/checklist screenshots built up line by line, a comment-bar mock-up for the CTA, and real whiteboard writing
filmed in close-up. Colour comes only from the graphics (red #E8201A-ish labels, violet #6A2CF0-ish cards, white text);
the footage itself stays neutral. B-roll is rare and topic-literal (the Eminem reel's music-video clips and cut-outs);
most reels have none — the "b-roll" is a second angle of the same speaker or the whiteboard. Nothing is 3D, nothing is
animated beyond pop-in/scale; no transitions other than hard cuts (all 238 detected cuts were hard cuts).

## Measured (references/hormozi/analysis/style.json)
| | DgaXBZ9BB0f | DggbFd6IJ3R | Dgi91wOoxi_ | Dglu4u-BAo2 | DgnJ56qIuc6 |
|---|---|---|---|---|---|
| length | 42 s | 76 s | 130 s | 20 s | 61 s |
| cuts / min | 205* | 11 | 24 | 28 | 20 |
| caption centre (y) | 0.60 | 0.67 | 0.53 | 0.78 | 0.57 |
| caption text height | 5.2 % | 5.0 % | 3.9 % | 2.4 % | 3.8 % |
| loudness | −14.1 | −14.5 | −14.1 | −14.2 | −14.2 LUFS |
| music bed | yes | no | no | no | no |
\* counts the split-screen b-roll half changing every ~0.2 s. SFX density was not measured (the transient counter can't
separate SFX from speech consonants); judge SFX by ear. Measurement vs eye: the analyser called 4/5 captions "on a solid
box" — by eye there's no box in any of them (shadowed text over a bright background fooled the colour test).

## The preset (params.json)
Captions: Montserrat semibold (wght 650), 66 px, white, sentence case, keyword in extra-bold (wght 850), soft shadow, no
box, ≤ 3 words per caption, centred at y 0.57. A red italic-caps topic label for the first ~2.5 s (most videos). Scale
jumps 1.00 ↔ 1.15 at every cut and on a 2.4 s timer inside long shots (to reach the fast pace on footage with few cuts).
No music, no SFX by default.
