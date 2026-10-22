# Unsearchable: video brand kit

Built from the Unsearchable brand book (design system on claude.ai, 2026-10-22) and adapted for 16:9 talking-head videos of Brent Engelman for the Unsearchable Skool community. Exact values are in `brand.json`; logo files are in `logos/`. The pixel sizes below assume a 1920×1080 canvas. Scale them for other delivery sizes.

## Who it's for and how it should feel

Unsearchable is a Skool community where young operators (roughly 18 to 45, just getting into business) learn by watching real businesses built in public. Brent leads it.

The register is **calm confidence**, like an older operator across the table from a younger one. It's direct, specific, unimpressed by hype, and on the viewer's side. The brand book sets three dials: serious but not somber, confident but not cocky, inviting but not open to everyone.

In motion terms, nothing bounces, glitches, shakes, whooshes, or flashes. Graphics arrive with purpose, hold still, and leave quietly. If a graphic would feel at home in a "hustle" reel, it's wrong for this brand.

## Color

- **Black and white carry about 95% of every frame.** Graphics use `brand-white` type, with `brand-black` or a black fade behind it when needed for legibility.
- **Teal (`#19A6A0`) is accent only: one use per graphic.** That use is a teal rule, one teal word, or a teal eyebrow, never two of these together. Teal is never a background fill, never the logo color, and never the caption color.
- `muted` (#9A9A9A) is for eyebrows and meta text. `surface` (#141414) is only for the faint lens-arc motif.
- **Banned:** gradients (with one exception, below), glows, lens flares, 3D or chrome looks, drop shadows on graphics, neon, and multicolor elements.
- **The one allowed gradient** is a black fade that lets footage melt into black behind type. In these videos it fades in from the right edge behind a graphic, mirroring the brand's "photo fades into black on one side" layout.

## Type

- **Display: Audiowide**, uppercase only. Used for graphic headlines and big numbers, at most one display line block per graphic. Never use it for long copy.
- **Text: Inter.** Used for captions, eyebrows, and the occasional short supporting line.
- **Eyebrow treatment:** Inter 600, uppercase, 0.28em tracking, in `muted` or `brand-teal`.
- **Sizes at 1080p (raised 2026-10-22 for phones, since Skool is heavily watched on phones):** eyebrow 30 px, supporting line 38 px, captions 52 px, end-card tagline 30 px. At the old 22 px an eyebrow was ~4.5 pt on a 390-pt-wide phone, i.e. unreadable.
- **Eyebrow rule:** an eyebrow must make sense on its own with the sound off, must not be a sentence fragment ("BUILT THAT COMPANY UP TO" was rejected), and must never repeat the headline.
- The contrast between Audiowide and Inter *is* the look, so never fake a headline in Inter Bold.
- **Words:** plain, concrete, sentence case outside of display type. Spell things out rather than using acronyms. Use "operators," never "entrepreneurs," in any text *we* write (captions still transcribe exactly what Brent says).

## Logo

- Use the files in `logos/`. Never retype "unsearchable" in a font to stand in for the logo.
- Use white versions on dark grounds and black versions on light ones. The logo is one color only.
- **Clear space** is the height of the wordmark's "u" on every side. Around the mark alone, use a quarter of its width.
- **Minimum size:** lockup 120 px wide at 1080p. Below that, use the mark alone.
- Never stretch, rotate, outline, shadow, tint, or place the logo over a busy part of the frame. Never pair it side by side with Brent's "BE" monogram as equals.

## The graphic system (right side of frame)

Brent sits left of center. The right side of the frame is the graphics zone, and graphics never cross into Brent's space. Confirm the zone's exact bounds on stills from the actual footage.

**Stack (left-aligned inside the zone):**
1. Eyebrow (optional): `muted`, or `brand-teal` if it's the graphic's teal use.
2. Headline in Audiowide, 3 to 6 words, uppercase, at most 3 lines.
3. Teal rule: 150×6 px, round caps. It draws left to right on entrance, and it counts as the teal use.
4. Supporting line (optional): Inter 500, at most about 12 words.

**Graphic types to draw from:**
- **Key line:** a short headline of his point, using his words wherever possible.
- **Number:** a big Audiowide figure (for example "$3M") with an Inter label underneath. Only use figures exactly as Brent states them.
  **Fit rule (2026-10-22):** the number is always ONE line, never wrapped, and the number plus its panel
  (40 px padding a side at 1080p) always fits inside the graphics zone and the 96 px safe margin. Default size
  104 px at 1080p (fits "$12 MILLION" in the 784 px zone); if the zone is narrower in a given video or the
  figure is longer, shrink the type to fit. Never let a panel run off the frame.
- **List:** 2 to 4 items that build one at a time as he names them, each with a small teal marker on the active item or a muted marker otherwise. The teal marker counts as the one teal use.
- **Named concept:** an eyebrow plus a term (for example "THE TABLE" or "HELPING VS SERVING").
- **Lens motif (sparingly):** one large, cropped `surface`-colored arc or handle stroke with round caps, partly off-frame behind a graphic. Use it at most two or three times per video, never as wallpaper.

**Legibility (ruling 2026-10-22, Brent / Unsearchable): in bright rooms the DEFAULT is the `brand-black`
panel** (12 px radius at 1080p, ~85 % opacity) behind every right-side graphic, NOT the right-edge fade. A dark
gradient over white doors, glass and stairs reads as a smudge, and the eyebrow disappears into it (checked on
stills of the 2026-10-22 shoot). The fade stays allowed for dark or low-detail backgrounds only.

Original guidance: if the background behind a graphic is busy or bright, add the black fade from the right edge (from 0 at the zone's left edge to roughly 70% black at the frame edge). If that still isn't enough, put the graphic on a `brand-black` panel with 12 px radius at 85% opacity. Text must hold 4.5:1 contrast against what's actually behind it.

## Motion

- **Entrance:** fade in with a 24 px upward slide, 350 to 450 ms, eased out (`cubic-bezier(0.22, 1, 0.36, 1)`). Stagger elements in the stack by about 90 ms. The teal rule draws on over 400 ms.
- **Hold:** completely still while on screen, with no drifting, pulsing, or looping.
- **Exit:** fade out over 220 to 300 ms with no slide (or a slight 8 px drop).
- **Time on screen:** long enough to read twice, about 2 seconds plus 0.3 seconds per word, with a 2.5-second minimum.
- **Timing:** land the entrance on the word that triggers it, give or take 3 frames.
- **Density:** add a graphic where it adds something (a number, a list, a named idea, a key line), not on every sentence. Leave at least 4 seconds between graphics, and never show more than one on screen at a time.
- **Kinetic typography:** no typewriter effects, no word-by-word pops, no shaking. A list may build one item at a time.

## Captions

- Inter 600, `brand-white`, 52 px at 1080p (was 44; raised for phones), sentence case, matching exactly what Brent says (cleaned of "um" and "uh").
- Left-aligned in the lower-left area under Brent, so the right-side graphics zone stays clear. One line, roughly 4 to 6 words per chunk, with breaks at natural phrase boundaries; the line's right edge stays at or left of ~900 px so it always ends before the graphics zone.
- For legibility, use a soft, tight shadow (not a glow): 0 2 px 8 px rgba(0,0,0,.6). If the background is bright, switch to a `brand-black` pill at 70% opacity with `radius-pill`.
- No teal in captions, no word-by-word color highlighting, no emoji.
- Captions can sit alongside a right-side graphic because they're in separate zones, but they must never overlap it on any frame. If a graphic has to go low, lift the captions or pause them for that stretch.
- **Spelling to check every time:** Unsearchable, Skool (the platform, as opposed to "school" in the general sense), Brent Engelman, Lance Engelman, Landon Durm, The Table, founding 50.

## End card

- About 4 seconds. Footage fades to `brand-black` over 500 ms.
- `lockup_white.png` centered at about 34% of frame width, with the tagline below it in eyebrow style in `muted`: "THE NEXT GENERATION OF OPERATORS STARTS HERE."
- **On video end cards the tagline runs on two lines at ~40 px (1080p) for phone legibility** (2026-10-22): "THE NEXT GENERATION" / "OF OPERATORS STARTS HERE", Inter 600, 0.28em tracking, `muted`, centered under the lockup. On one line at 22–30 px it was ~4.5–6 pt on a phone, unreadable. At 40 px the wider line is ~850 px (44 % of frame), comfortably inside ~70 %; going bigger makes the tagline outweigh the 653 px lockup.
- The lockup fades in, and the tagline follows 300 ms later. Hold, then cut.
- No call to action, no "join now," no URL.

## Content rules

- **Earned, not promised.** No income promises, no earnings screenshots, and never the word "passive." On-screen figures appear only exactly as Brent says them. Flag any claim that sounds loose or unverifiable for review rather than putting it on screen.
- Don't invent results or testimonials.
- Brand book (internal): the faith foundation (servanthood, Luke 2:52) belongs inside the classroom. These videos may be classroom content, so if Brent says it, keep it. Never add scripture or faith language he didn't say.
