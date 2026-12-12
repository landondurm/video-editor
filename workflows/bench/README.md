# Pipeline benchmark

Times every stage of the editor on one full, fixed job and checks the output didn't change.

- **Job:** `founder-video/raw/C0129.MP4` (114 s, 4K 59.94 HEVC 10-bit, landscape) → a 15 s short-form explainer
  reel: intake → WhisperX → 4-segment rough cut → face-frame → 9:16 reframe → 4 template graphics → locked
  explainer captions → finalize. The judgment steps (cut, graphics plan) are fixtures in `fixtures/`, so every run
  does identical work. Music (optional, off by default) isn't timed.
- **Cold every run:** the job folder, `/tmp/video-editor/bench-reel` and the HyperFrames frame cache are wiped.

```bash
python3 workflows/bench/bench.py --label x [--flow fast|serial] [--orig] [--keep]
bash    workflows/bench/ab.sh <tag> [pairs]      # interleaved before (git HEAD, serial) / after (fast) runs
python3 workflows/bench/compare.py results/a.final.mp4 results/b.final.mp4
```
- `--orig` runs the rough-cut scripts and face-frame **as committed at git HEAD** (the "before").
- `--flow serial` = one stage after another (how the docs used to read); `--flow fast` = the overlapped run order
  in CLAUDE.md.
- **Always compare interleaved runs.** A laptop throttles under back-to-back renders, so the same stage drifts by
  20–40 % over a session; `ab.sh` alternates before/after so drift hits both.
- **Output check:** the Apple hardware encoder isn't deterministic, so two runs of the SAME pipeline differ by SSIM
  ≈ 0.998 mean / 0.992 worst frame, PSNR ≈ 55 dB (the noise floor, baseline vs baseline2), with identical audio.
  A change passes when `compare.py` against a baseline sits inside that floor; every change made here was also
  verified bit-exact at its own stage (frame-md5 / PCM / JSON) where that stage is deterministic.

Results land in `results/<label>.json` (per-stage seconds, logs) + `<label>.final.mp4` / `.base.mp4`.
