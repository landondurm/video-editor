# Audio enhancement (step 2.5) — Auphonic

Running record for the proposed post-splice audio pass through Auphonic.
Kept updated in place; do not re-explain in chat.

> ## ⚠ THIS STEP REQUIRES A PAID AUPHONIC PLAN
>
> On free credits, Auphonic appends a ~6.408 s **jingle watermark** to
> every output ("Includes Jingle: only free credits were used. Upgrade to
> remove it" — shown on the web results page). The jingle is a fixed
> 307,618-sample tail that breaks the length lock and desyncs everything
> downstream that anchors to `cuts.json` seconds. **Do not run the audio
> enhancement step against a free-tier account.** Verify the account is
> on a paid plan before enabling the step in the pipeline.

## Status

**Two known blockers on the Simple API path.**

1. **Free-tier jingle.** Auphonic's free tier silently appends a fixed
   307,618-sample (6.408708 s) audio jingle to every output. The web
   results page states this plainly ("Includes Jingle: only free credits
   were used. Upgrade to remove it") — the Simple API's JSON response
   does not: `multi_input_files`, `chapters`, `outgoing_services`,
   `metadata`, `algorithms`, `/api/services.json`, and all preset fields
   are empty of any hint. **Only a paid plan removes it.** Verified
   with two independent inputs (29.813 s butt-concat and 30.000 s
   continuous slice), same +307,618-sample delta on both, tails
   correlate at Pearson +1.0000 across runs — same jingle audio every
   time. Body of the output is length-locked and content-locked:
   `output[0:input_length]` matches the input at lag 0 with Pearson
   +0.82–0.86.

2. **Simple API silently ignores per-request `algorithms` overrides.**
   Submitting the same input twice, once with plain form and once with
   `algorithms={"fadetime": 0}`, produced two outputs that are
   functionally identical (Pearson +0.999948 across the first 100 ms,
   max sample delta 26/32767). Both outputs apply a fade-in ramp on
   the input: peak at sample 0 is ~−61 dBFS while the input's own
   peak at sample 0 is −2.46 dBFS. The ramp reaches input level by
   ~100 ms. **This attenuates the acoustic onset of the first word**
   in the input by 30–60 dB — unacceptable for the pipeline. To
   defeat it, either bake `fadetime=0` into the preset in the web UI,
   or switch to the JSON API (`POST /api/productions.json` with a
   JSON algorithms body).

Once both are resolved (paid plan + fadetime baked or JSON API in
use), the pipeline plan is viable — Auphonic returns
sample-accurate body length. Re-verification required after fix.

**Lesson learned (loud):** when Auphonic output is unexpected, read
the web results page (`data.status_page`) FIRST. The jingle cause
was printed there in plain English while three rounds of API
inspection and cross-correlation danced around it. The Simple API
response strips a lot of user-facing context the web UI shows.

Analysis errors I made along the way, kept as history so the next
person doesn't repeat them:
1. First read the +6.408 s as interior time-stretch. Fixed by
   comparing input and output samples end-to-end.
2. Then read it as a PREFIX at the head of the file. Came from the
   arithmetic identity `1,738,648 − 307,618 = 1,431,030` — I
   mis-treated "trimmed tail equals input length" as "input plays
   from that offset." Cross-correlation showed the input actually
   plays from sample 0.
3. Then guessed at an account-level intro asset, ruling it out via
   API inspection. It was a free-tier watermark surfaced only in the
   web UI, not the API — a category I hadn't considered.

---

## The test — inputs & method

- Source: `/Users/lanceengelman/Desktop/Videos/C0111.MP4` (Sony XAVC, 48 kHz PCM s16be, stereo)
- Slice: 3 consecutive raw-time segments from
  `projects/five-stage-client-process/transcript/cuts.json`, no
  refinement, no snap:
  - 294.94465 → 304.45415 (9.510 s)
  - 384.4841 → 401.5011 (17.017 s)
  - 404.37063 → 407.65725 (3.287 s)
  → butt-concat, 29.813125 s total, 2 internal joints.
- Written to `projects/five-stage-client-process/audio/lengthlock-in.wav`
  as PCM s24le, 48 kHz, 2ch (24-bit chosen so the round-trip carries no
  extra quantization vs. the source's 16-bit LSBs — pure zero-pad).
- Native rate 48 kHz matched the target — no resampling.

Why raw (not a rendered `outputs/<job>.mp4`): under the plan, the
step 2 splice's static amplify + hard limiter is disabled when Auphonic
runs, so what production audio actually looks like into Auphonic is
UNNORMALIZED. Rendered output would be already-limited (wrong input
profile, meaningless loudness readback). Butt-splice joints from raw
carry cut seams but no crossfade to damage — see "Not yet tested" for
the follow-on that does need a real J-cut render.

## Auphonic call — what worked

```
POST https://auphonic.com/api/simple/productions.json
Authorization: bearer <redacted>
Form fields:
  preset=<AUPHONIC_PRESET_UUID from .env>       # the "long form" preset
  title=lengthlock-test
  algorithms={"fadetime": 0}                    # accepted at form layer, IGNORED by engine — see below
  input_file=@lengthlock-in.wav
  action=start
```

Response: `status_code=200`, empty `form_errors`, new production
`uuid=8ywRtKJZUx3sFWdsbNMMxm`, `status=1 Waiting`. Polled
`GET /api/production/<uuid>.json` — status went 1 → 3 (Done) inside a
few seconds. Two output files as spec'd: `wav-24bit` (`lengthlock-in.wav`)
and `stats` (`lengthlock-in.json`), fetched with `curl -L -H
"Authorization: bearer $AUPHONIC_API_KEY"` (the Authorization header
must ride the redirect).

## Preset audit (`long form`, uuid tail `so5eWd`)

Matches spec on: leveler on, `loudnesstarget=-14`, `maxpeak=-1.0`,
`loudnessmethod=dialog`, `filtering=true`/`filtermethod=autoeq`,
`denoise=true`/`denoisemethod=dynamic`, `denoiseamount=12`,
`deverbamount=6`, `debreathamount=-1` (breaths off), all cutters
false (`cutter`, `silence_cutter`, `filler_cutter`, `cough_cutter`,
`music_cutter`), 2 outputs (WAV 24-bit + stats JSON), speech
recognition off, no outgoing services.

**One mismatch flagged, not fixed:** `cut_mode="apply_cuts"` in
the preset; spec called for `"export_uncut"`. Functionally moot with
all cutters off (no cuts get produced to apply), but the setting is
wrong — call before we ship the step.

## Length lock — measured

Substitution note: this ffmpeg 8.1 build does not accept
`-count_samples`. For PCM WAV, `duration_ts` equals samples/channel
(stream tbn = 1/sample_rate). Used that.

**Test A (lengthlock)** — 3-segment butt-concat of raw C0111.MP4:

| | codec | rate | ch | samples/ch | duration |
|---|---|---|---|---|---|
| Input  | pcm_s24le | 48000 | 2 | **1,431,030** | 29.813125 s |
| Output | pcm_s24le | 48000 | 2 | **1,738,648** | 36.221833 s |
| Delta  | — | — | — | **+307,618** | **+6.408708 s** |

**Test B (lengthlock2)** — single continuous 30 s slice from raw
C0111.MP4 (`ffmpeg -ss 320 -t 30`, no concat):

| | codec | rate | ch | samples/ch | duration |
|---|---|---|---|---|---|
| Input  | pcm_s24le | 48000 | 2 | **1,440,000** | 30.000000 s |
| Output | pcm_s24le | 48000 | 2 | **1,747,618** | 36.408708 s |
| Delta  | — | — | — | **+307,618** | **+6.408708 s** |

**Test C (lengthlock3, post-upgrade resubmit)** — same lengthlock2
input, plain form:

| | codec | rate | ch | samples/ch | duration |
|---|---|---|---|---|---|
| Input  | pcm_s24le | 48000 | 2 | **1,440,000** | 30.000000 s |
| Output | pcm_s24le | 48000 | 2 | **1,747,618** | 36.408708 s |
| Delta  | — | — | — | **+307,618** | **+6.408708 s** |

Still +307,618. Landon upgraded the account, but at the time of Test C
the API-side account state still shows the same recurring credit balance
and the jingle still lands. Either the plan change hadn't propagated to
this API key yet, or the paid plan requires a re-issued key / a config
step we haven't done. **Do not treat Test C as a re-verification;
re-run once the plan is confirmed active on the API side** (check
`/api/user.json` for a plan/subscription indicator, or just confirm the
delta is 0 on a fresh submission).

Identical delta to the sample across three different inputs and two
different construction methods. Rules out any concat-side bug and
proves the +6.408 s is the Auphonic-side jingle asset,
content-independent.

Cross-correlation (Pearson at lag 0, ffmpeg-decoded mono @48k,
mean-centered / unit-variance):

- `out[0:input_len]     vs input[0:input_len]`  = **+0.86** (Test A) / **+0.82** (Test B)
  — input plays end-to-end at output position 0, re-leveled but not
  time-shifted.
- `out[input_len:end]   vs input[0:307618]`     = **−0.007** (Test A)
  — appended jingle is NOT a duplicate of input's head.
- `out[input_len:end]   vs input[end-307618:end]` = **−0.001** (Test A)
  — nor of input's tail. Unrelated content.
- `test_A_tail vs test_B_tail vs test_C_tail`   = **+0.9966 / +1.0000**
  — the appended jingle asset is the SAME (byte-for-byte identical
  between B and C) across runs. A fixed piece of audio.
- Appended-tail acoustics: RMS −17.4 dBFS, peak −0.9 dBFS, 82.5%
  nonzero-sample fraction, no silence at −50 dB. Real speech-level
  content.

Auphonic's own stats JSON confirmed each input was measured at its
true length. Stale-upload dead. Interior time-stretch dead.
Concat-artifact dead. It's the free-tier jingle.

## Loudness / true peak (from `lengthlock-stats.json`)

Input measurements:
- loudness: −10.59 LUFS, LRA 1.14 LU, SNR 8.93 dB, speech 100%

Output measurements:
- **loudness: −14.0 LUFS ✓**
- **peak: −1.0 dBTP ✓**
- LRA 1.61 LU, gain applied mean −2.98 dB (min −3.24, max −2.66), PLR 13.0 LU

Loudness spec is honored perfectly. Length is the only failure.

## Cuts, breaths, misc from stats

- `cuts: []` — no cuts detected/applied (matches all-cutters-off).
- `breath_times_s`: 3 breath positions detected but `debreathamount=-1`
  means untouched — no removals.
- `music_speech`: one speech block 0.0–29.0 s (matches input,
  interior — nothing about the output timeline).
- `noise_hum_reduction`: denoise ran across 0.0–29.813 s ("Speech Model"),
  no dehum. Denoise coverage matches input length; the extra output
  time is padding/rerender, not additional processed content.
- No production warnings, no error.

## Gotchas hit

- **Preset UUID != production UUID.** First submission used the wrong
  UUID (turned out not to belong to any preset on this account) —
  API returned `Could not create production from preset` with empty
  `form_errors`. Debug path: `GET /api/user.json` to confirm auth,
  then `GET /api/presets.json` to list preset UUIDs by name.
- **The free-tier jingle is not surfaced in the API response.** The
  web results page states the reason plainly; the JSON does not.
  Every API field I checked (`multi_input_files`, `chapters`,
  `outgoing_services`, `algorithms`, `metadata`, `services`, preset
  top-level) was empty of any hint. **When output length ≠ input
  length and the API looks clean, open the production's `status_page`
  URL in a browser BEFORE spending time on cross-correlation.**
- **Simple API silently ignores per-request `algorithms` overrides.**
  Form layer accepts `algorithms={"fadetime": 0}` with empty
  `form_errors`; the engine does nothing with it. Two productions
  from the same input, with and without the override, come back
  functionally identical (Pearson +0.999948, max sample delta
  26/32767). To override per-run algorithms, use the JSON API
  (`POST /api/productions.json` with an algorithms body). To lock
  a value into every run, bake it into the preset via the web UI.
- **A fade-in ramp is applied to every input on this preset.** ~60 dB
  attenuation at sample 0 climbing to input level by ~100 ms. Not
  overridable from the Simple API (see above). This eats the acoustic
  onset of the first word in every clip. Fix in the preset (set
  `fadetime=0` via web UI) or move to JSON API.
- **`data.length` on a completed production is the OUTPUT length,
  not the input.** Auphonic doesn't expose input length as a
  top-level field (`input_file_length` / `input_file_size` /
  `checksum` all absent). The authoritative measurement of what
  Auphonic actually processed is in the stats JSON at
  `<filename>.statistics.format.length_sec` — use that to verify a
  stale/wrong upload didn't happen.
- **`data.length` on a completed production is the OUTPUT length,
  not the input.** Auphonic doesn't expose input length as a
  top-level field (`input_file_length` / `input_file_size` /
  `checksum` all absent). The authoritative measurement of what
  Auphonic actually processed is in the stats JSON at
  `<filename>.statistics.format.length_sec` — use that to verify a
  stale/wrong upload didn't happen.
- **`curl -L` needs the Authorization header preserved on redirect.**
  The download URL redirects to a signed S3 URL; the header must ride
  through, so use `curl -L -H "Authorization: bearer $KEY"` (curl
  keeps custom headers by default on same-host redirects; use
  `--location-trusted` if crossing hosts and the token is required —
  we didn't need it here).
- **`ffprobe -count_samples` doesn't exist in ffmpeg 8.1.** Use
  `stream=duration_ts` on the PCM WAV — same number, no round-trip
  through `duration × sample_rate` floating-point.
- **Auphonic credits:** account had 1.65 credits at start; the test
  consumed 0.05 credits. Budget for real runs before automating.

## Not yet tested

- **Length lock re-verified with the jingle actually gone.** The
  paid-plan upgrade apparently hadn't propagated to this API key at
  Test C time (delta was still +307,618). Once the plan is active on
  the API side, resubmit `lengthlock2-in.wav` and confirm the delta
  is 0 samples.
- **fadetime baked into the preset OR the JSON API path.** Simple
  API's per-request `algorithms` override is confirmed inert; pick
  one of the two workarounds and verify the first 100 ms of the
  output tracks the input (no ramp attenuation).
- **Denoiser damage to the J-cut room-tone crossfades.** This slice was
  a **butt-splice** from raw (three ranges concat'd directly, no
  frame-snap, no equal-power 15 ms room-tone crossfade). The whole
  point of splice.sh's crossfade is that continuing raw room tone
  hides the seam; the risk with Auphonic is that its dynamic denoiser
  reclassifies that few-tens-of-ms overlap ambience as noise and
  gates/thins it, re-opening the dropout the crossfade closes. A
  butt-splice has no such overlap to damage. The next test needs a
  real spliced render (`splice.sh` output) as its input.
- **Length lock on a full-length job** (this was ~30 s — behavior may
  differ on 5+ min).
- **Behavior with any of the cutters enabled**, or with the correct
  `cut_mode="export_uncut"` set.
- **JSON API path** as an alternative if we need per-request algorithm
  control.

## Files

- `projects/five-stage-client-process/audio/lengthlock-in.wav` — Test A input (butt-concat)
- `projects/five-stage-client-process/audio/lengthlock-out.wav` — Test A output
- `projects/five-stage-client-process/audio/lengthlock-stats.json` — Auphonic stats for Test A
- `projects/five-stage-client-process/audio/lengthlock-out.waveform.png` — Auphonic waveform image for Test A
- `projects/five-stage-client-process/audio/lengthlock2-in.wav` — Test B input (continuous 30 s)
- `projects/five-stage-client-process/audio/lengthlock2-out.wav` — Test B output
- `projects/five-stage-client-process/audio/lengthlock3-out.wav` — Test C output (post-upgrade resubmit, plain form)
- `projects/five-stage-client-process/audio/lengthlock4-out.wav` — Test C fadetime-override output (`algorithms={"fadetime": 0}`)

Output WAVs left in place — the last 6.408708 s of each contains the
free-tier jingle.

## Next

1. Landon confirms the paid-plan upgrade is actually active on the
   API side (check `/api/user.json` for a plan/subscription
   indicator, or just look at the results-page banner on a fresh
   submission).
2. Fix fadetime: either set `fadetime=0` on the `long form` preset
   in the web UI, or move the step to the JSON API. Pick one before
   the first pipeline-integrated run.
3. Resubmit `lengthlock2-in.wav` and verify: output samples ==
   input samples, and the first 100 ms of the output tracks the
   input in level (no ramp).
4. If clean, move on to the J-cut denoiser test on a real spliced
   render.

---

## Splice reuse question — can we render `outputs/five-stage-client-process.mp4` from the existing transcript?

Asked separately, not acted on. Findings:

**Yes — with no new transcription and no WhisperX venv build.**

- `transcribe.sh` (lines 62–67) short-circuits when
  `<job>/transcript/words.json` exists: it copies the canonical to
  `/tmp/video-editor/<job>/words.json` and exits. **The WhisperX venv
  (~torch/faster-whisper/wav2vec2, several GB, minutes to build) is
  never touched on this path.** `words.json` is already present at
  `projects/five-stage-client-process/transcript/words.json`.
- `splice.sh` reads `words.json` directly from the durable path (line
  41 falls back to `$JOB_DIR/transcript/words.json`), so `refine-cuts.py`
  runs against the cached transcript with no re-transcription.
- Beyond ffmpeg + ffprobe, the splice-side scripts (`refine-cuts.py`,
  `export-transcript.py`, `audio-qa.py`) are stdlib-only Python — no
  venv, no third-party deps.

Tools already installed on this box: ffmpeg 8.1 ✓, ffprobe 8.1 ✓,
system python3 ✓, uv ✓ (uv wouldn't even be invoked on the cached
path).

Two setup items are still needed to get from where we are to a
render:
1. **Raw clip discoverable.** `cuts.json` references `C0111.MP4`
   by basename; `splice.sh` looks in `<job>/raw/` first, else
   `<job>/`. The file exists at
   `/Users/lanceengelman/Desktop/Videos/C0111.MP4` — a symlink into
   `projects/five-stage-client-process/raw/C0111.MP4` is enough.
2. **`cuts.json` in the /tmp scratch spot.** `splice.sh` reads
   `/tmp/video-editor/<job>/cuts.json` (line 25). Copy the durable
   `projects/five-stage-client-process/transcript/cuts.json` there
   first. `mkdir -p /tmp/video-editor/five-stage-client-process &&
   cp .../transcript/cuts.json /tmp/video-editor/.../cuts.json`.

`.setup-complete` marker missing (fresh install) is not blocking for
this narrow render — the marker gates full onboarding, but the
splice path only needs the tools listed above and they're all
present.

Estimated render: 1–2 minutes on this Mac (h264_videotoolbox 8 Mbps,
~4 min of finished cut). No new external installs.
