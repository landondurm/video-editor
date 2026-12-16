# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["silero-vad", "torch", "torchaudio", "numpy", "soundfile"]
# ///
"""vad.py <job> — Silero VAD on every raw clip (the ground truth for "is he speaking here").
Sensitive settings (threshold 0.35, min speech 90 ms, min silence 120 ms, no padding: padding is applied by the cutter).
→ transcript/vad.json {clip: [[start, end], ...]} (seconds, source time), plus a report of VAD speech the WhisperX
transcript doesn't cover (gaps ≥ 0.6 s with no word) → transcript/vad-uncovered.json."""
import json, os, subprocess, sys
import numpy as np, torch
from silero_vad import load_silero_vad, get_speech_timestamps

J = os.path.abspath(sys.argv[1]); SR = 16000
model = load_silero_vad()
W = {os.path.splitext(c["clip"])[0]: [w for w in c["words"] if "start" in w]
     for c in json.load(open(os.path.join(J, "transcript", "words.json")))["clips"]}
out, unc = {}, {}
for f in sorted(os.listdir(os.path.join(J, "raw"))):
    if not f.lower().endswith(".mp4"): continue
    c = os.path.splitext(f)[0]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", f), "-map", "0:a:0", "-af", "pan=mono|c0=c1",
                          "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout          # R channel (the Auphonic pick)
    x = torch.from_numpy(np.frombuffer(raw, np.int16).astype(np.float32) / 32768)
    ts = get_speech_timestamps(x, model, sampling_rate=SR, threshold=0.35, min_speech_duration_ms=90,
                               min_silence_duration_ms=120, speech_pad_ms=0, return_seconds=False)
    segs = [[round(t["start"] / SR, 3), round(t["end"] / SR, 3)] for t in ts]
    out[c] = segs
    # VAD speech with no transcript word overlapping it (≥ 0.6 s of speech)
    ws = W.get(c, []); miss = []
    for a, b in segs:
        cov = sum(max(0, min(b, w["end"]) - max(a, w["start"])) for w in ws if w["end"] > a and w["start"] < b)
        if (b - a) - cov >= 0.6 and cov / (b - a) < 0.3: miss.append([a, b])
    m2 = []
    for a, b in miss:
        if m2 and a - m2[-1][1] < 1.0: m2[-1][1] = b
        else: m2.append([a, b])
    unc[c] = m2
    print(f"{c}: {len(segs)} speech regions, {sum(b - a for a, b in segs):.0f}s speech; "
          f"{len(m2)} untranscribed stretches, {sum(b - a for a, b in m2):.0f}s", flush=True)
json.dump(out, open(os.path.join(J, "transcript", "vad.json"), "w"))
json.dump(unc, open(os.path.join(J, "transcript", "vad-uncovered.json"), "w"), indent=1)
