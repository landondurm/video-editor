"""verify.py <in.json> <out.json> — fresh, per-segment transcription (WhisperX large-v3 + alignment) of each candidate line
on its own audio, so a line is judged by what's actually in that span — the long-file stamps can be ~1 s off on camera
audio (they stitched "…your dashboard" onto a stray "an hour" across a "Nope" retake in the first batch test).
in: [{"id", "path", "t0", "t1"}]  →  out: [{"id", "text", "words": [{"w", "s", "e"}]}] (times on the source clip).
Run with the WhisperX venv: ~/.cache/video-editor/whisperx-venv/bin/python workflows/batch/verify.py in.json out.json"""
import json, sys, subprocess, numpy as np, whisperx
items = json.load(open(sys.argv[1])); m = whisperx.load_model("large-v3", "cpu", compute_type="int8", language="en")
al, meta = whisperx.load_align_model(language_code="en", device="cpu"); out = []
for it in items:
    t0 = max(0.0, it["t0"]); x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-t", f"{it['t1'] - t0:.3f}", "-i", it["path"], "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                                         capture_output=True).stdout, np.float32).copy()
    if len(x) < 3200: out.append({"id": it["id"], "text": "", "words": []}); continue
    r = m.transcribe(x, batch_size=4, language="en"); text = " ".join(s["text"].strip() for s in r["segments"])
    try:
        a = whisperx.align(r["segments"], al, meta, x, "cpu")
        words = [{"w": w["word"], "s": round(w["start"] + t0, 3), "e": round(w["end"] + t0, 3)} for s in a["segments"] for w in s.get("words", []) if "start" in w]
    except Exception: words = []
    out.append({"id": it["id"], "text": text, "words": words}); print(f"{it['id']}: {text}", flush=True)
json.dump(out, open(sys.argv[2], "w"), indent=1)
