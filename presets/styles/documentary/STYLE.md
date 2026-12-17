# documentary: brand sheet

Built 2026-12-17 from ONE private reference: a 37-minute brand documentary (founder profile, YouTube). The reference
stays on this machine: the video, transcript, music stem, frames and its link all live in `references/documentary/`,
which is gitignored as a whole. This sheet names no one from it and quotes nothing longer than a few words.
**One video only**, so "every video / most / once" below means "all through this film / often / once". Re-check against a
second reference before locking anything.

Measured with `references/analyze.py` (framing, grade, OCR, audio) and `references/doc_extras.py` (every cut, MLX Whisper
transcript, Demucs music/voice split + music map, one keyframe per shot). Numbers are from the 854×480 download.

## Pace (measured)

| | |
|---|---|
| Shots | **1,000 in 37:09 → 26.9 per minute**, median **1.6 s** (p10 0.5 · p25 0.9 · p75 2.8 · p90 4.9 · longest 16 s) |
| Shape over the film | **cold open ~69 shots/min (median 0.5 s)** for the first minute → 31/min (min 1–5) → 27/min (5–20) → 24/min (20–35) → **18/min, 2.6 s median, in the last two minutes** |
| Transitions | ~96 % hard cuts. **34 whip-pan transitions** (motion-blur swish into the next scene; 143 more whips are camera moves inside a shot). **6 fades through black**, all at section breaks. No dissolves. |
| Animated graphics | 4 bursts where a moving graphic plays as its own "shot" (scrapbook collage, a can wiping the frame, a counter) |

## In all of it (the preset is built from these)

- **Run-and-gun, wide and close.** A wide lens held close to the subjects, handheld, walk-and-talk, low angles, people
  talking straight down the barrel. A face is on screen **81 %** of the time (median face ≈ 25 % of frame height).
  Sit-down interviews are medium shots, off-centre, two cameras (wide + tight), sometimes a shot of the camera monitor
  itself.
- **Cut on every line.** Interview answers are chopped into 1–3 s pieces and intercut with reaction shots, inserts of the
  product and the place. Long holds (5–16 s) are kept only for a big statement or the ending.
- **The B-roll is the world, not stock**: the factory, warehouse walls of product, the gym, the cars, the jet, the store
  shelf, the team at desks. Every claim gets its picture within a second.
- **White-page inserts.** Photos, phone videos and screenshots sit as **rounded-corner cards on a plain white page**
  (vertical phone clips centred on white; a short bold caption or number above the card, e.g. a price). This is the
  film's signature graphic device and it appears throughout.
- **Lowercase speaker captions** in the cold open and loud moments: small white text, bottom centre, "name: line".
  Most on-screen text is lowercase (only 10 % of OCR'd lines are uppercase); burned-in phrases sit mid-frame (median
  y 0.51 of the height), white on the picture, ~8 % of frame height.
- **Grade**: mid-dark and muted (L* 41, chroma 11, neutral warmth). Night interiors stay dark; daylight exteriors are
  natural, not pushed.
- **Music never stops.** Measured on the Demucs music stem: music is audible **92 %** of the film and there is **no
  stretch of a second or more with neither voice nor music**. Under speech the bed sits **≈ 11 dB below the voice**
  (−30 vs −18 dBFS on the stems); with no voice it comes **up to voice level** (−18). In effect the bed ducks under talk
  and rises in the gaps.

## Often (used where a beat calls for it)

| Move | Where it shows up | What it does |
|---|---|---|
| **Music drop on the punchline** | 33 drops, e.g. on a joke, a shocked reaction, a price reveal | the bed cuts to nothing right under the line, then comes back |
| **Music in on a narration hinge** | 40 entries, typically on "so while…", "let's go meet…", a new chapter line | a new cue starts on the transition line |
| **Muffled bed** | 44 spans. Short ones (2–8 s) under narrator voice-over and setup lines. Long ones (40–100 s) are dark, band-limited beds under sit-down talk | low-passed music, so the narrator or a story sits on top; it opens back up on the next beat |
| **Swell in a gap** | 12 | the bed jumps up 8 dB+ where nobody talks |
| **Whip-pan transition** | 34 | motion-blur swish from one place to the next, mostly in walk-and-talk scenes |
| **Chapter / lesson cards** | "LESSON n" cards (bold yellow thumbnail-style title over a photo, on white), lowercase question titles ("what is a …?") with a tiny sub-line over inset frames | announce a new section; often followed by a fade through black or a whip |
| **Series badge** | a small logo badge top-right ("… countdown") on some scenes | ties the episode to a series |
| **Big number** | a large number typed out on white or black (a valuation, a count), a dotted 3D map with a store count | one stat, full frame, ~1 s |
| **Cold-open montage** | the first minute: dark handheld night footage with speaker captions → the subject's name in large soft white text over him → a scrapbook collage (photo pinned on a textured background, handwritten notes) → a can wipes the frame → the big number → a rapid lifestyle montage | sets up the whole film in 60 s at ~70 shots a minute |

## Once (not the style, listed so they aren't copied as such)

The stratospheric balloon launch (the film's "moonshot" payoff), the yacht, the polaroid-photo end sequence on black,
the closing logo sting on a light-leak frame. These are content of this film, not devices to repeat.

## How the preset maps to these (when it's applied, after approval)

- **Pace**: target 25–30 shots/min in the body, a much faster cold open (~60+/min for the first minute) and a slower
  last two minutes (≤ 20/min). Never hold a talking shot past ~5 s unless it's the line the section is built on.
- **Graphics**: white-page rounded cards for photos/phone clips/screenshots (the job's own assets), lowercase titles and
  speaker captions, one big-number frame per major stat, chapter cards at section breaks. House rules still apply
  (RULES.md: brand names exact, complete-thought titles, no head crop on cutouts).
- **Transitions: hard cuts are the default** (that's what the reference does, ~96 % of the time). Whip pans between
  places; a fade through black only at a section break. The starfield card (~1.0 s), the inverted flicker (≤ 6 frames)
  and the film burn (`workflows/transitions/`) go **only on section breaks and peaks, never more than 3 per video**; the
  tool enforces the cap and asks for the reason. The reference itself doesn't use them.
- **Music: it cuts out on the punchline, new music on the story-moving line** (RULES.md). A continuous bed about 11 dB
  under the voice, rising in the gaps. On a punchline, joke, shocked reaction or reveal, the bed drops to nothing right
  under the line (33 times in the reference) and comes back on the next line. On a line that moves the story on ("so
  while…", "let's go meet…", a new chapter), a new cue starts on that line (40 times). It's low-passed (muffled) under
  narrator voice-over. Tools: `background-music` + `workflows/music/song.py`. This is the one preset that moves the
  music on purpose; every other job keeps the flat-bed default.
- **Grade**: grade to the room (CLAUDE.md). The reference's muted, mid-dark look is noted, not copied.

## Shooting checklist (so the edit can hold a ~1.6 s median shot)

At ~27 shots a minute, a 20-minute film needs **500+ usable shots**, and interviews only supply about half of them.
Shoot the other half on purpose:

- [ ] **A close-up of everything that gets mentioned.** Every product, number, place, object and screen someone talks
      about: hands on it, the label, the detail, from 2–3 angles. A claim with no picture is a shot you can't cut to.
- [ ] **Walk-and-talks.** The subject talking while moving through each location, wide lens held close. Shoot the
      start and end of every walk, plus the arrival through a door.
- [ ] **Location establishers.** For each place: an exterior wide, an interior wide, a slow move (push or pan), signage
      and the entrance. Day and night if the story crosses both.
- [ ] **Product hero shots.** On a surface, in hand, being opened or used, in bulk (stacks, shelves, pallets), in
      motion (production line, packing).
- [ ] **The world around the subject.** Team at work, desks, screens, phones, the car, the commute, small routines.
      Their reactions too: 3–5 s of listening and laughing for every interview.
- [ ] **Interview coverage.** Two cameras (wide + tight), plus a few seconds of the B-camera framing the setup itself.
- [ ] **Whip-pan handles.** On each location change, a fast pan out at the end of a shot and a fast pan in at the start
      of the next, so the whip transitions cut together.
- [ ] **Phone and archive material.** Old photos, phone videos, screenshots of articles and posts: they become the
      white-page rounded cards.
- [ ] **Silence and space.** 10 s of room tone per location, plus a few slow wides with nobody talking, for the gaps
      where the music rises.
- [ ] **Hold every shot 5–8 s** even though the edit uses ~1.6 s: it leaves room to cut on the action.

## Files (all local, gitignored)

`references/documentary/analysis/`: `style.json` (analyze.py), `<video id>-cuts.json` (every cut + kind + shot
length), `transcript.{json,txt}`, `music_map.{json,png}` + `music-stem.wav`. `references/documentary/frames/`: one
keyframe per shot + 22 contact sheets.
