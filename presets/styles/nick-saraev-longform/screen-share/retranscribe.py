"""retranscribe.py <job> — transcribe EVERY Silero-VAD speech region on its own (run with the whisperx venv python).

Why: WhisperX's batched pass collapses repeated phrases (retakes) and skipped ~51 s of speech on this job, so the
cut picked earlier takes and never saw some later ones. Here each VAD utterance group (gaps < 0.35 s joined, ≤ 25 s)
is decoded alone with faster-whisper large-v3 (no VAD, no condition-on-previous-text → repeats can't merge), then
word-aligned with wav2vec2. → transcript/words.vad.json (same schema as words.json, + "utt": utterance id per word)."""
import json, os, subprocess, sys
import numpy as np

J = os.path.abspath(sys.argv[1]); SR = 16000; PAD = 0.25
CLIPS = os.environ.get("CLIPS", "C0355,C0356,C0357").split(",")   # C0358 = a separate short, not this video
from faster_whisper import WhisperModel
import whisperx
fw = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("THREADS", "12")))
al, meta = whisperx.load_align_model(language_code="en", device="cpu")
VAD = json.load(open(os.path.join(J, "transcript", "vad.json")))
out = {"engine": "faster-whisper large-v3 per Silero-VAD utterance + wav2vec2 align", "clips": []}
for c in CLIPS:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", c + ".MP4"), "-ac", "1", "-ar", str(SR),
                          "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    groups = []
    for a, b in VAD[c]:
        if groups and a - groups[-1][1] < 0.35 and b - groups[-1][0] <= 25: groups[-1][1] = b
        else: groups.append([a, b])
    words = []
    for k, (a, b) in enumerate(groups):
        a0, b0 = max(0, a - PAD), min(len(x) / SR, b + PAD)
        au = x[int(a0 * SR):int(b0 * SR)]
        segs, _ = fw.transcribe(au, language="en", beam_size=5, vad_filter=False, condition_on_previous_text=False,
                                word_timestamps=True, temperature=0)
        segs = [{"start": s.start, "end": s.end, "text": s.text} for s in segs if s.text.strip()]
        if not segs: continue
        try:
            r = whisperx.align(segs, al, meta, au, "cpu")["segments"]
        except Exception:
            r = []
        for s in r:
            for w in s.get("words", []):
                if "start" in w:
                    words.append({"w": w["word"], "start": round(a0 + w["start"], 3), "end": round(a0 + w["end"], 3),
                                  "prob": round(w.get("score", 0), 3), "utt": f"{c}-{k:04d}"})
        if k % 40 == 0: print(f"{c} {k}/{len(groups)} utterances ({a:.0f}s)", flush=True)
    out["clips"].append({"clip": c + ".MP4", "words": words})
    print(f"{c}: {len(groups)} utterances, {len(words)} words", flush=True)
    json.dump(out, open(os.path.join(J, "transcript", os.environ.get("OUT", "words.vad.json")), "w"))
print("→ transcript/words.vad.json")
