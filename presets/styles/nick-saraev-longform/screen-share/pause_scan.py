# /// script
# dependencies = ["numpy"]
# ///
"""pause_scan.py <job> [pieces.json] — find pause cuts that removed speech.

cut_vad.py cuts every VAD silence ≥ 0.6 s inside a kept line. Its guard (a kept word's MIDPOINT inside the silence)
misfires twice over: Silero misses soft words ("by", "they", "put"), and MLX word timestamps often stretch a word's
start back across the pause, so the midpoint lands outside the "silence". The word gets cut. This scan trusts neither:
for every pause cut (two consecutive pieces of the SAME utterance) it measures the removed raw audio itself and flags
any stretch of ≥ 60 ms over the speech threshold (the clip's own floor + 18 dB), with the words aligned there.
Deliberate removals (separate picks of one utterance) show up too; the words column tells them apart."""
import json, os, subprocess, sys
import numpy as np

J = os.path.abspath(sys.argv[1]); SR = 16000
PJ = sys.argv[2] if len(sys.argv) > 2 else os.path.join(J, "v2", "pieces.json")
pieces = json.load(open(PJ))["pieces"]
WV = {os.path.splitext(c["clip"])[0]: [w for w in c["words"] if "start" in w]
      for c in json.load(open(os.path.join(J, "transcript", "words.vad.json")))["clips"]}
_pcm = {}
def pcm(c):
    if c not in _pcm:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", c + ".MP4"), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                             capture_output=True).stdout
        _pcm[c] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return _pcm[c]
def env(c, a, b):
    x = pcm(c)[int(a * SR):int(b * SR)]; n = len(x) // 160
    return 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9) if n else np.array([])
floor = {}
def thr(c):
    if c not in floor:
        e = env(c, 0, len(pcm(c)) / SR); floor[c] = float(np.percentile(e, 10)) + 18
    return floor[c]
fmt = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
# timeline position of each piece (the cut's own clock), to report where it lands in the video
t, pos = 0.0, {}
for p in pieces: pos[p["id"]] = t; t += p["out"] - p["in"]
hits = []
for p, q in zip(pieces, pieces[1:]):
    if p["clip"] != q["clip"] or p.get("utt") != q.get("utt") or q["in"] <= p["out"]: continue
    c = p["clip"]; e = env(c, p["out"], q["in"]); loud = e > thr(c)
    runs, k = [], 0
    while k < len(loud):
        if loud[k]:
            j = k
            while j < len(loud) and loud[j]: j += 1
            if j - k >= 6: runs.append((p["out"] + k / 100, p["out"] + j / 100))
            k = j
        else: k += 1
    if runs:
        words = [w["w"] for w in WV[c] if w["end"] > p["out"] and w["start"] < q["in"]]
        hits.append((pos[q["id"]], p["id"], q["id"], c, p["out"], q["in"], runs, words))
print(f"{os.path.basename(J)}: {len(hits)} pause cuts removed speech")
for at, a, b, c, o, i, runs, words in hits:
    sp = sum(y - x for x, y in runs)
    print(f"  {fmt(at)}  {a} | {b}   raw {c} {fmt(o)}–{fmt(i)}  speech {sp:.2f}s in {len(runs)} run(s)  words: {' '.join(words) or '(none aligned)'}")
