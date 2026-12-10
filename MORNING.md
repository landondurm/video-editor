# MORNING — Brent FirstGen ads + explainer (overnight run, 2026-11-23 23:34 → 2026-11-24 01:23 ET)

Both videos are finished, QC'd, and exported. Everything below was decided without you; each call is
logged with its reason. Job notes: `projects/brent-hook-test-ads/NOTES.md`, `projects/brent-process-explainer/NOTES.md`.

## Outputs

**Ads — 15 videos, 1080×1920 H.264 (no ProRes, per your ruling), −1 dBTP limiter, Auphonic voice**
`projects/brent-hook-test-ads/v2/final/<niche>/firstgen-<niche>-<hook>.mp4`, copies in `~/Downloads/brent-firstgen-ads/`

| Hook | Painters | Tree service | Cleaning |
|---|---|---|---|
| H1 zero-risk ("I'll build your … website in about 40 minutes. Don't love it? Get every cent back.") | 38.8 s | 40.8 s | 41.1 s |
| H2 best-in-town ("The best … in town keeps losing jobs to the one with the better website.") | 37.4 s | 39.6 s | 39.8 s |
| H3 web guy ("Every web guy says your site is working. Ask him to show you.") | 37.5 s | 38.7 s | 39.1 s |
| H4 price-first ("[Trade], I'll tell you the price before the pitch, $197 …") | 38.3 s | 40.0 s | 39.3 s |
| H5 phone ("This is what your customers see before they call you, be honest.") | 37.4 s | 38.5 s | 39.0 s |

Plus `painters/alt-3m14s-read/` (Downloads: `alt-painters-3m14s-read/`) — the same 5 painters ads with your 3:14.0 pick (see judgment call 1).
720p previews: `v2/preview/`. QC: `v2/final/qc/qc.txt` + `cut-frames.jpg`.

**Explainer — 2:03.4 (1:59.9 cut + 3.5 s end card)**
`projects/brent-process-explainer/v2/final/`
- `brent-process-explainer_master_1440p.mov` — ProRes 422 HQ 2560×1440 59.94, Auphonic voice untouched (24-bit, mono), 10.95 GB
- `brent-process-explainer_upload_1440p.mp4` — H.264 2560×1440 ~33 Mbps, AAC 320k dual-mono, −14.7 LUFS, −3.6 dBTP (limiter at −1)
Copies in `~/Downloads/brent-firstgen-explainer/`. Preview: `v2/preview/brent-process-explainer.preview.mp4`.

## Check these first (things I'd want a human ear/eye on)

1. **Painters "first version" line (00:52 log).** Your pick, 3:14.0 (C0331), is a *reading take*: Brent looks down at the
   script for ~4 s of it (gaze.py missed it; caught on full-frame QC). Your brief says throw out reading takes, so the
   primary painters ads use the trade-free "First version is ready in about 40 minutes and nothing goes live until you
   approve it" read (C0333 6:15.8, eyes on lens). The 3:14.0 versions are in `painters/alt-3m14s-read/` if you prefer.
2. **Explainer ≈0:47, "…upload that in there"** — cut mid-flow before "and it'll customize the website based on your
   logo and colors" (logo colours are NOT applied automatically in the product). No silence there; the cut is on a
   −37 dB dip. Listen for an abrupt ending.
3. **Explainer ending** ends on "…Any questions at all, click that." — the clip runs out mid-"answer", and the clean
   retake (C0342) says the Ask button is "in the bottom right hand corner", which isn't where it is in the dashboard.
4. **Tree H1** is two pieces: his tree first sentence + "Don't love it? Get every cent back." from the cleaning read two
   minutes later (the tree read glances sideways for 0.6 s on that line). Same wording, same setup; a jump cut.
5. **Painters H4** uses "$197 per month" (13:16.1), not the "bucks a month" read the producer liked: that one has the
   producer's "Perfect." 140 ms after it, overlapping the tail.
6. **H5 phone** shows Brent's made-up "Wren & Ladder Painting" mock site — a *painting* site in the tree and cleaning ads too.

## Numbers Brent says out loud (check with Brent)

- Ads: **$197 / "197 bucks" a month**, **30 days** (money back), **about 40 minutes** (first version), "a site from **2012**".
  All match firstgen.dev/go: "$197/mo. No contract. 30-day money-back guarantee." / "Not happy in the first 30 days?
  Email us and we refund every cent." / first version "about 40 minutes".
- Explainer: **about 40 minutes** (build), **5 p.m. on Fridays** (an example, not an offer term).
- On screen in the ads: only the H1 disclaimer, verbatim from firstgen.dev/go: **"$197/mo. No contract. 30-day
  money-back guarantee."** No trade numbers anywhere.

## Every judgment call (time ET)

- 23:36 **Edited from the card** (your ruling). `raw/` are symlinks to `/Volumes/Brand 2`; nothing was written to the card.
  **Keep the card mounted** to re-render anything.
- 23:36 **The ads were shot vertical** (−90° rotation flag → native 2160×3840). 1080×1920 is a 2× downscale, no upscale.
- 23:37 **Fixed a repo bug**: `workflows/gaze.py` and `workflows/prerender.py` ignored the rotation flag (rotated clips
  decoded as garbage). Both now swap w/h for ±90°. Unrotated jobs are unaffected.
- 23:45 **Both videos are FirstGen.** The explainer is the post-signup "while your site is being built" video for the
  cold-call / website (free trial) funnel — Lance on tape: "This video isn't going in the ad funnel."
- 23:50 **Ads' terms = firstgen.dev/go** (the ad landing page: pay $197 at signup, 30-day money-back, no free trial;
  Lance on tape: "The ad funnels, they're buying immediately"). Putting "30-day free trial, card on file" on an ad that
  lands on /go would be false, so the ads carry no trial wording. The explainer (trial funnel) shows the trial steps.
- 23:55 **Fact-checked every line against firstgen-platform + firstgen.dev code.** Cut from the explainer as untrue or
  unsupported: "services in the specific cities you work in" (no town pages on new sites), "…customize the website
  based on your logo and colors", "how much you paid for it", "we used to work with people on very high retainers /
  taken the best performing websites in the entire world / years of experience", "it learns and adapts", "bottom
  right-hand corner". The producer's own reads (logo 3:34.0, "We build painters…" 2:58.2) were thrown out by speaker ID.
- **Takes: eye line first, then delivery / last take** (scores in `v2/candidates.scored.json`). **H3** (you asked to
  compare): 12:26.3 = 56 % on-lens with a 0.8 s look-away; 11:23.3 = 78 % with a 0.45 s look-away — both fail, so H3 is
  **11:11.2** ("Every web guy says your site is working. Ask him to show you."): 93 %, after the producer's delivery notes.
- **Tree "first version" line**: both tree reads fail eye line (42 % / 73 %); the line has no trade in it, so tree uses
  the clean C0333 6:15.8 read. Cleaning uses its own last read (7:10.0, "it doesn't go live…").
- **Cleaning "we build" line**: 7:02.3 has a 3.6 s stretched "cleaning" (hidden stall) → used 6:53.0.
- **B4 price line**: WhisperX stamped "Here we go." 0.9 s late, so the in point was measured on the audio envelope.
- **Framing**: ads loose (one base zoom 1.07–1.09, ±1 % pulse), face locked at its median; explainer 1.26–1.34 with
  ±3 % pulse, face at 38 % across so graphics sit right. **Laptop at the ads' lower-left edge stays sliced by the frame**:
  removing it needs ~1.4× zoom (breaks "loose"); it can't be fully in (it runs past the source edge).
- **Grade**: founder recipe (contrast 1.06 @ 42 %, sat 1.05, warm +3) on the ads; explainer warm +1.5 / sat 1.03 after
  the tightest-shot skin check read ruddy.
- **Audio**: R channel only for the Auphonic hand-off (the two channels are different mics, corr 0.84–0.92; SNR within
  1 dB; R better on 2 of 3 measured clips — a sum would comb-filter). Auphonic ran via the API (`workflows/auphonic-run.sh`,
  new); jingle offset 307,618 samples, zero drift on both. Upload copies: mono voice → dual-mono at −3 dB, then the
  −1 dBFS true-peak limiter (my first pass copied mono to both channels at full level: −12 LUFS; fixed → −14.7/−15).
- **Ad visuals**: firstgen.dev's own renders (dashboard, new-lead text, leads table with "Came from", "Set up your site /
  Approve & go live") and FirstGen's made-up sample sites (wren-ladder-painting, ringcount-trees, fern-fold-cleaning),
  in a card in the lower half, clear of his face; no text graphics. Captions on (Sora, under the cards, inside the safe zone).
- **Explainer on-screen text** = exact app / firstgen.dev labels (step rail, "I have a domain" / "Get me one — Included
  with your plan", "Add your logo — It goes at the top of your site and in your dashboard.", "Change my site", "Improve my
  site", "Nothing goes live until you press Publish.", the real ready text "Your site's ready, take a look"), except
  section eyebrows and one sub-line I wrote: "Building your site now" under "Set up". Full-screen beats: leads table,
  two sample sites, "Ask FirstGen" (it also covers a 0.27 s glance).
- **Brand font**: the kit says **Sora**, firstgen.dev uses **Geist**. Followed the kit (authority for brand jobs; matches
  the walkthrough video). Swap = one constant in `workflows/remotion-overlays/src/firstgen/brand.ts`.

## QC done (in place of your reviews)

- Every cut: first + last frame face crops at full resolution (ads `v2/final/qc/cut-frames.jpg`, 44/44, all 20 ads ✓ in `qc.txt`; explainer 26/26)
  plus full-frame strips of every piece to catch script reading (that's how the 3:14.0 read was caught).
- Every final: exact frame count, bt709 tags, 59.94, loudness/true peak, no black/frozen frames (explainer's flagged
  ones are the full-screen text beat + full-screen leads table, by design), no audio dropouts.
- Overlay stills at full res for every explainer graphic (`brent-process-explainer/v2/final/qc/layer-*.jpg`): FirstGen
  spelled right in captions + end card, nothing over his face, captions never cross a cut.

## Repo changes (uncommitted)

`workflows/gaze.py`, `workflows/prerender.py` (rotation fix) · new `workflows/auphonic-run.sh` ·
new `workflows/remotion-overlays/src/firstgen/` (FirstGen overlay set incl. FgStack) · job folders
`projects/brent-hook-test-ads/`, `projects/brent-process-explainer/` (build/QC scripts in `v2/`). Nothing committed or pushed.

---

# Round 2 (2026-11-24, your notes) — what changed

**Previews (720p, final audio):** `~/Downloads/brent-firstgen-previews-r2/` — `ads/<niche>/…720p.mp4` (20: 15 + 5 painters
alternates) and `brent-process-explainer.preview.mp4`. Finals re-rendered and re-copied to `~/Downloads/brent-firstgen-ads/` and
`~/Downloads/brent-firstgen-explainer/` (round-1 files overwritten). **New animations are pitched, not built:
`ANIMATION-PITCH.md`** (10 ads ideas, 12 explainer ideas, my picks starred) — approve/cut each and I'll build only those.

## Ads
- **Tree "zero risk" hook:** the cut between "…in about 40 minutes." and "Don't love it?" went from ~0.42 s of pause to ~0.15 s
  (out 137.74 / in 151.79, both measured on the audio envelope; eyes checked). Tree H1 is now 40.54 s.
- **No stills anywhere in the body.** From "We build [trade]…" to the end of the dashboard line it's one continuous sequence,
  a new shot every ~1.3–2 s, hard cuts inside:
  desktop site scroll → phone site scroll → (live) desktop scroll → phone scroll → "Set up your site" checklist ticking with the
  cursor clicking **Approve & go live on Brent's word "approve"** → scroll into the site's quote form → the new-lead text
  arriving on a phone (typing dots, then the bubble) → leads sliding into the table ("Came from") → the dashboard counting up
  with the chart growing.
- **Scrolls are longer and smooth:** pre-rendered videos (`v2/make_scrolls.py`) moving a whole number of pixels per frame at
  constant speed — no resampling, no stutter. The UI windows are animated recreations of firstgen.dev's own renders (new
  `workflows/remotion-overlays/src/firstgen/AppUI.tsx`, in Geist, the product's font), with sample data per trade (painting /
  tree removal / deep cleaning leads, demo names, 555 numbers). Still no text graphics (only the H1 disclaimer).
- B1 ("Homeowners look you up…", 9 s) and the price / CTA stay on Brent — those slots are in the pitch (A1–A4, A7–A9).

## Explainer
- **Site scrolls:** constant-speed videos. Measured on the final: the panel scroll moves 3.99 px every frame (std 0.01), the
  full-screen scrolls exactly 5.00 px/frame — no stutter.
- **Texts:** a phone with the message coming in (typing dots, then the bubble) — "Your site's ready, take a look:" + link
  (the real ready-text template).
- **No stills:** every window animates — set-up checklist + Approve click (on "approve"), dashboard counting up, the editor
  typing the request then Publish → Published, the domain and logo cards, the phone site scrolling.
- **Full-screen leads rebuilt:** light ground, FirstGen lockup + purple rule, "Every lead, and where it came from", the table
  large and centred, four new leads sliding in at the top with a slow push (no held frames).
- **1:36–1:44:** the sample sites now run as ONE full-screen sequence (painter → cleaning → tree, hard cuts, no Brent in
  between), then it cuts back to Brent once. (A phone-site panel comes in beside him at 1:46 on "how it functions…".)
- **Ending:** switched to the clean C0342 retake — "While you're waiting, if you have any questions at all, in the bottom right
  hand corner, there's an Ask FirstGen button. You click that and get all the answers to your questions." (full sentence, eyes on
  lens, out on silence before the producer's "Perfect."). The Ask FirstGen button (as on firstgen.dev) pops in bottom-right with
  an arrow drawing to it as he says "bottom right". ⚠ **This read is only true once the button IS bottom-right in the dashboard**
  (today it's an "Ask" chip in the top bar) — your note says that's where it will be.
- Explainer is now 2:06.6 (2:03.1 cut + 3.5 s end card).

## Audio — ⚠ Auphonic is out of credits
- The account has 0.031 h left and Auphonic refuses every new production ("Your audio is longer than your available credits"),
  even a 9 s file. I did not buy credits.
- **Ads:** no new pass needed — the tightened tree cuts sit inside the old ones, so their cleaned audio was trimmed straight from
  the existing Auphonic output (sample-exact; lag-0 correlation checked).
- **Explainer:** everything up to the ending is the existing Auphonic audio. **The new ending (C0342, 9.4 s) is NOT through
  Auphonic:** local cleanup instead (high-pass 70 Hz, FFT denoise 12 dB, gentle compression, loudness matched to the cleaned
  neighbouring piece: −15.4 LUFS, −1 dBTP). Listen to the last 9 s. To fix properly after adding credits:
  `workflows/auphonic-run.sh projects/brent-process-explainer/v2/audio/brent-process-explainer_for-auphonic.wav <out.wav>`, then
  `auphonic-sync.py` and `build_explainer.py final <synced.wav>` (≈ 2 min of credit).

## QC (round 2)
- Ads: 20/20 ✓ (frame counts, tags, −14.8 to −15.1 LUFS, ≤ −3.6 dBTP, **no black or frozen stretches**, no dropouts); cut frames
  unchanged except the two tree pieces (eyes checked at the new in/out).
- Explainer: 7,589 frames = 2:06.61 ✓, bt709 tags ✓, upload −14.8 LUFS / −3.6 dBTP, master −14.7 LUFS, **no frozen stretches** (the
  first round-2 render held the leads table 0.5–0.9 s between arrivals — fixed with four spaced arrivals + a slow push), no dropouts.

---

# Round 3 (2026-11-24) — what changed

**Previews (720p, final audio):** `~/Downloads/brent-firstgen-previews-r3/` — `ads/<niche>/…720p.mp4` (20) and
`brent-process-explainer.preview.mp4`. Finals re-rendered and re-copied (`~/Downloads/brent-firstgen-ads/`,
`~/Downloads/brent-firstgen-explainer/`). The round-2 preview folder was removed (superseded).

## Ads
- **One device per stretch, one transition.** Body = ONE phone from "Homeowners look you up…" through "We build [trade] a real
  website…" (0–11.6 s), one eased hand-off, then ONE desktop through the dashboard line. No desktop/mobile ping-pong.
- **Built from the pitch (approved):**
  - A1–A4 on the phone, each beat cued to his words: "Homeowners look you up…" → the search types "[trade] near me" and results
    load · "…and if they find nothing," → the first listing has Call / Directions / Share and **No website** · "or if the website
    looks like it's from 2012," → the next result's site loads slowly, then a dated, janky made-up page · "they move on to the next
    guy." → back, tap the next result → FirstGen's clean sample site, which keeps scrolling under "We build…".
  - A5: "…people go to your website and they request a quote…" → the sample site's quote form fills in (name, phone, job) and
    "Request an estimate" is clicked on "quote".
  - A9: "Click learn more below." → firstgen.dev/go on a phone, a tap on its real button "Build my website", a down-arrow.
- **Every animation matches the words, holds ≥ ~2 s and eases in/out** (shots cross-dissolve 0.28 s). Cut as quick/thrown-in: the
  new-lead text (Brent never mentions a text, and it forced a device switch) and the extra phone/desktop scroll alternation.
  Desktop stretch: live site (3.4 s) → set-up + Approve click on "approve" (2.6 s) → quote form (3.3 s) → lead lands in the table on
  "it goes into your… dashboard" (2.7 s) → dashboard counting up on "so you don't have to take anybody's word for it" (2.4 s).
- Made-up businesses in the search (e.g. "Bright Coat Painting", "Summit Painting Co.", "Tall Oak Tree Care", "Tidy Nest
  Cleaning") — invented names with 555 numbers; the third result is FirstGen's own sample business (Wren & Ladder / Ringcount /
  Fern & Fold). The /go screen shows only its eyebrow, headline, button and price line (its description claims "every service and
  town its own page", which new sites don't get).

## Explainer
- **~1:38 flash removed.** Cause: back-to-back layers with separately rounded lengths left a ONE-FRAME gap at hard cuts, so Brent
  flashed through. Fixed in the renderer (`Stack.tsx`: each layer ends on its rounded end frame) — this also protects the ads.
- **Sites:** two only (painter → cleaning, hard cut, never back), then one cut back to Brent.
- **Arrow redone:** one clean quadratic curve, stroke = the button's border weight (3.5 px at 1080), arrowhead on the curve's end
  tangent, tip stopping just short of the button's top; it draws on first (0.7 s), then the button pops in. Routed from above so it
  stays clear of the captions.
- **Built from the pitch (approved):**
  - X2 build steps — "We're building your site." with the real steps (Researching your business → Designing your site → …,
    `lib/funnel/build-steps.ts`) ticking and the bar filling, then the ready text on the phone.
  - X3 domain connect — over "If you own your domain… connect it right here": the real connect flow (A @ 76.76.21.21 and CNAME www
    cname.vercel-dns.com, Copy → Copied, Check now → "Your records are right"), then "Get me one" for no-domain.
  - X7 editor demo — his own example types in on "Let's say…": "We close at 5 on Fridays now" → "Friday hours: closes at 5 PM" →
    Publish → Published.
  - X11 phone tap — on "…how it functions, meaning people actually click…": a tap on "Get a quote" on the cleaning sample site
    (the second site, not the first) and a new lead lands in the dashboard ("Came from: Google Maps").

## Audio — your Auphonic ending is in
- **Verified it's the processed file:** −16.5 LUFS (raw export −24.1), peak −0.7 dBFS (raw −4.4), noise floor −72.7 dB (raw −40.8),
  +307,617 samples = Auphonic's 6.41 s padding (at the END this time).
- **Sync:** GCC-PHAT cross-correlation → offset 0 samples; start / middle / end windows all +0 samples (correlation 0.79 / 0.79 /
  0.84) → no drift. Trimmed to exactly the cut's 450,050 samples.
- **Level at the join:** +1.6 dB to match e10 (−15.4 LUFS); the −1 dBFS true-peak limiter then lands it at −15.9 LUFS (0.5 dB under,
  inaudible).
- ⚠ **Room tone:** your run gated the pauses to near-digital silence (floor −85.8 dB) while the rest of the explainer's Auphonic pass
  keeps natural room tone (≈ −41 dB) — a 45 dB drop at the cut would sound like a vacuum. I bedded matched room tone underneath
  (taken from the pauses of the same full-file Auphonic pass, chained with 40 ms crossfades, set to e10's level): the ending's
  floor is now −40.8 dB vs −41.0 dB. Your processed voice itself is untouched apart from the +1.6 dB and the limiter.
  (A 9 s file gives Auphonic's adaptive denoiser almost nothing to learn the room from — that's the likely cause.)
- File: `projects/brent-process-explainer/v2/audio/brent-process-explainer_auphonic-r3-synced.wav`; the local-cleanup version is retired.

## QC (round 3)
- Ads: 20/20 ✓ — exact frame counts, bt709, −14.8 to −15.1 LUFS, ≤ −3.6 dBTP, no black / frozen stretches, no dropouts; 44/44 cut
  frames eyes-open (unchanged pieces). Frame strips of all three niches checked: phone stretch → one transition → desktop.
- Explainer: 7,589 frames = 2:06.61 ✓, bt709 ✓, upload −14.8 LUFS / −3.6 dBTP, master −14.8 LUFS / −0.9 dBTP, no frozen stretches,
  no dropouts; full-res frames of every new animation and the arrow checked.

