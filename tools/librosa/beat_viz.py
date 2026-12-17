"""librosa test: synthesize a 10 s beat, analyze it with librosa, render beat-synced bars/pulses.

Run (from tools/librosa/):  uv run python beat_viz.py [--audio some.wav] [--out tests/librosa-test.mp4]

What librosa does here (analysis only):
  * beat_track  -> tempo + beat times      (drives the ring pulse + beat counter)
  * onset_strength / onset_detect          (drives the flash on every hit)
  * rms                                    (drives the glow / ground level)
  * melspectrogram (16 bands)              (drives the bars)
All of it is also written to <out>.analysis.json: that JSON is how the rest of the pipeline
uses librosa (HyperFrames / Remotion / ffmpeg graphics key their timing off it).
Rendering is plain numpy + Pillow frames piped into ffmpeg (no extra deps).
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import librosa
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FONT = str(REPO / "brand/firstgen/fonts/Sora.ttf")
W, H, FPS, DUR, SR = 1080, 1920, 30, 10.0, 44100
BG, PURPLE, WHITE = (11, 9, 18), (137, 19, 235), (244, 241, 248)


def synth_beat(bpm=100.0, dur=DUR, sr=SR, seed=7):
    """Kick on every beat, closed hat on 8ths, clap on 2 and 4. Pure numpy, deterministic."""
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    y = np.zeros(n, np.float32)
    beat = 60.0 / bpm

    def add(sig, t):
        i = int(t * sr)
        j = min(n, i + len(sig))
        if i < n:
            y[i:j] += sig[: j - i]

    tk = np.arange(int(0.35 * sr)) / sr
    kick = np.sin(2 * np.pi * (45 + 110 * np.exp(-tk * 28)) * tk) * np.exp(-tk * 9)
    th = np.arange(int(0.05 * sr)) / sr
    hat = rng.standard_normal(len(th)) * np.exp(-th * 90)
    hat = np.diff(hat, prepend=0)  # crude high-pass
    tc = np.arange(int(0.18 * sr)) / sr
    clap = rng.standard_normal(len(tc)) * np.exp(-tc * 25)
    k = 0
    t = 0.0
    while t < dur:
        add(0.9 * kick, t)
        if k % 2 == 1:
            add(0.35 * clap, t)
        add(0.18 * hat, t + beat / 2)
        t += beat
        k += 1
    y /= np.max(np.abs(y)) * 1.12
    return y.astype(np.float32)


def analyze(y, sr, bpm_prior=100.0):
    hop = 512
    # start_bpm is the tempo prior: with hats on 8ths the default (120) locks onto double time
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop, start_bpm=bpm_prior)
    beat_t = librosa.frames_to_time(beats, sr=sr, hop_length=hop)
    oenv = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    onsets = librosa.onset.onset_detect(onset_envelope=oenv, sr=sr, hop_length=hop, units="time")
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    mel = librosa.power_to_db(librosa.feature.melspectrogram(y=y, sr=sr, n_mels=16, hop_length=hop), ref=np.max)
    # per-band 0..1 over the clip (each bar uses its own range, so hats/claps move their bars too)
    lo, hi = np.percentile(mel, 5, axis=1, keepdims=True), mel.max(axis=1, keepdims=True)
    mel = (mel - lo) / (hi - lo + 1e-9)
    times = librosa.times_like(rms, sr=sr, hop_length=hop)
    return dict(
        tempo=float(np.atleast_1d(tempo)[0]), beat_times=beat_t.tolist(), onset_times=onsets.tolist(),
        frame_times=times.tolist(), rms=(rms / (rms.max() + 1e-9)).tolist(),
        onset_env=(oenv / (oenv.max() + 1e-9)).tolist(),
        mel16=np.clip(mel, 0, 1).T.tolist(),  # [frame][band] 0..1
    )


def render(a, wav, out):
    ft = np.array(a["frame_times"]); rms = np.array(a["rms"]); mel = np.array(a["mel16"])
    beats = np.array(a["beat_times"]); onsets = np.array(a["onset_times"])
    big = ImageFont.truetype(FONT, 120); mid = ImageFont.truetype(FONT, 46); small = ImageFont.truetype(FONT, 34)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(wav), "-map", "0:v", "-map", "1:a", "-t", str(DUR),
           "-vf", "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p",
           "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    smooth = np.zeros(16)
    for f in range(int(DUR * FPS)):
        t = f / FPS
        i = min(len(ft) - 1, int(np.searchsorted(ft, t)))
        smooth = np.maximum(mel[i], smooth * 0.82)  # fast attack, eased release
        since_beat = t - beats[beats <= t].max() if (beats <= t).any() else 9.0
        since_on = t - onsets[onsets <= t].max() if (onsets <= t).any() else 9.0
        pulse = np.exp(-since_beat * 7.0)
        flash = np.exp(-since_on * 18.0)
        nbeat = int((beats <= t).sum())

        img = Image.new("RGB", (W, H), BG)
        glow = Image.new("RGB", (W, H), (0, 0, 0))
        g = ImageDraw.Draw(glow)
        cx, cy = W // 2, 760
        r = 210 + 120 * pulse
        g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(int(c * (0.35 + 0.65 * pulse)) for c in PURPLE))
        glow = glow.filter(ImageFilter.GaussianBlur(70))
        img = Image.fromarray(np.clip(np.asarray(img, np.int16) + np.asarray(glow, np.int16), 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        # ring + core
        rr = 170 + 70 * pulse
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=WHITE, width=int(4 + 8 * pulse))
        core = 80 + 40 * flash
        d.ellipse([cx - core, cy - core, cx + core, cy + core], fill=PURPLE)
        # beat counter + tempo
        txt = f"{(nbeat - 1) % 4 + 1 if nbeat else 0}"
        d.text((cx, cy), txt, font=big, fill=WHITE, anchor="mm")
        d.text((cx, 300), "BEAT-SYNCED", font=mid, fill=WHITE, anchor="mm")
        d.text((cx, 360), f"librosa  ·  {a['tempo']:.0f} BPM detected", font=small, fill=(170, 150, 200), anchor="mm")
        # 16 mel bars, mirrored from a baseline
        base, bw, gap = 1470, 48, 14
        x0 = cx - (16 * bw + 15 * gap) // 2
        for b in range(16):
            v = float(smooth[b]) ** 1.6
            h = 30 + 380 * v
            x = x0 + b * (bw + gap)
            col = tuple(int(PURPLE[k] + (WHITE[k] - PURPLE[k]) * v * 0.55) for k in range(3))
            d.rounded_rectangle([x, base - h, x + bw, base], radius=10, fill=col)
            d.rounded_rectangle([x, base + 12, x + bw, base + 12 + h * 0.25], radius=8, fill=tuple(c // 3 for c in col))
        # rms ground line + beat ticks
        lvl = float(rms[i])
        d.rectangle([140, 1600, 140 + int(800 * lvl), 1608], fill=WHITE)
        for bt in beats:
            x = 140 + int(800 * bt / DUR)
            d.rectangle([x - 2, 1625, x + 2, 1645], fill=PURPLE if bt > t else WHITE)
        d.rectangle([140 + int(800 * t / DUR) - 1, 1618, 140 + int(800 * t / DUR) + 1, 1652], fill=(255, 255, 255))
        if flash > 0.05:  # onset flash frame edge
            d.rectangle([0, 0, W - 1, H - 1], outline=tuple(int(c * flash) for c in PURPLE), width=int(18 * flash) + 1)
        p.stdin.write(img.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", help="analyze this file instead of the synthesized beat (first 10 s)")
    ap.add_argument("--bpm-prior", type=float, default=100.0, help="tempo prior for beat_track")
    ap.add_argument("--out", default=str(HERE / "tests/librosa-test.mp4"))
    args = ap.parse_args()
    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "beat.wav"
        if args.audio:
            y, _ = librosa.load(args.audio, sr=SR, mono=True, duration=DUR)
        else:
            y = synth_beat()
        sf.write(wav, y, SR)
        a = analyze(y, SR, args.bpm_prior)
        out.with_suffix(".analysis.json").write_text(json.dumps(a))
        print(f"tempo {a['tempo']:.1f} bpm, {len(a['beat_times'])} beats, {len(a['onset_times'])} onsets")
        render(a, wav, out)
    print(out)


if __name__ == "__main__":
    main()
