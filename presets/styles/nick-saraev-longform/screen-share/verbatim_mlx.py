# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["mlx-whisper", "numpy"]
# ///
"""verbatim_mlx.py <job> [edl.json] — same as verbatim.py (VERBATIM words of every kept piece: disfluent prompt, no
context carry-over, word timestamps → cut/verbatim.json) on the Mac's GPU via MLX large-v3 (~20× faster than CPU)."""
import json, os, subprocess, sys
import numpy as np, mlx_whisper
J = os.path.abspath(sys.argv[1]); SR = 16000
EDL = sys.argv[2] if len(sys.argv) > 2 else os.path.join(J, "transcript", "cuts.json")
OUT = os.environ.get("OUT", os.path.join(J, "cut", "verbatim.json"))
PROMPT = ("Um, so, so let me, let me start. Like, like, for for for example, I- I mean, we we just, uh, we had, "
          "you know, it's it's like... So so the the first thing, the first thing is, um, yeah.")
segs = json.load(open(EDL))["segments"]; pcm = {}
def audio(c):
    if c not in pcm:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", c), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                             capture_output=True).stdout
        pcm[c] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return pcm[c]
out = []
for k, s in enumerate(segs):
    x = audio(s["clip"])[int(s["start"] * SR):int(s["end"] * SR)]
    r = mlx_whisper.transcribe(x, path_or_hf_repo="mlx-community/whisper-large-v3-mlx", initial_prompt=PROMPT, word_timestamps=True,
                               condition_on_previous_text=False, temperature=0, language="en")
    ws = [{"w": w["word"].strip(), "start": round(s["start"] + w["start"], 3), "end": round(s["start"] + w["end"], 3),
           "p": round(w.get("probability", 0), 3)} for sg in r["segments"] for w in sg.get("words", [])]
    out.append({"k": k, "clip": s["clip"], "start": s["start"], "end": s["end"], "words": ws})
    if k % 25 == 0: print(f"{k}/{len(segs)}", flush=True)
json.dump({"pieces": out}, open(OUT, "w"), indent=1)
print("→", OUT)
