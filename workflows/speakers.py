# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["speechbrain>=1.0", "torch", "torchaudio", "scikit-learn", "numpy"]
# ///
"""
speakers.py — who said each word, with NO Hugging Face token (pyannote, which transcribe.sh
--diarize uses, is gated). Voice fingerprints from SpeechBrain's public ECAPA model
(spkrec-ecapa-voxceleb) over 1.5 s windows of speech, clustered across ALL clips of a job, then
every word in transcript/words.json gets a speaker label + a confidence margin.

  uv run workflows/speakers.py projects/<job>
  → projects/<job>/transcript/speakers.json   (words.json is never touched, so pick timestamps stay valid)
  → prints each cluster's size and a few sample lines, so you can name them (biggest is usually talent)

Why: on a scripted shoot an off-camera producer reads lines and bullet points aloud, and those
reads look exactly like answers in a transcript. Measured on founder-video (2026-10-21): the
producer fed "Most contractors can't." inside what looked like Brent's best read.

Trust it like this: margin ≥ 0.3 is solid; single short words between pauses get no label
(None); a window that straddles both voices can mislabel a word at a speaker change. For any
pick that matters, cross-check loudness: the lav-miked talent sat at ≈ −12 dB speech level, the
off-mic producer at −15 to −22 dB on the same track.
"""
import json, os, subprocess, sys
from collections import Counter

import numpy as np
import torch
from sklearn.cluster import AgglomerativeClustering
from speechbrain.inference.speaker import EncoderClassifier

WIN, HOP, THRESHOLD, MIN_CLUSTER = 1.5, 0.5, 0.8, 10


def audio(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


def windows(words):
    runs, cur = [], None
    for w in words:
        if cur and w["start"] - cur[1] <= 0.3:
            cur[1] = max(cur[1], w["end"])
        else:
            if cur:
                runs.append(cur)
            cur = [w["start"], w["end"]]
    if cur:
        runs.append(cur)
    out = []
    for a, b in runs:
        if b - a < WIN:
            if b - a >= 0.4:
                out.append((a, b))
            continue
        t = a
        while t + WIN <= b + 1e-6:
            out.append((t, t + WIN)); t += HOP
        if t - HOP + WIN < b:
            out.append((b - WIN, b))
    return out


def main():
    job = os.path.abspath(sys.argv[1])
    with open(os.path.join(job, "transcript", "words.json"), encoding="utf-8") as f:
        clips = sorted(json.load(f)["clips"], key=lambda c: c["clip"])
    model = EncoderClassifier.from_hparams(source="speechbrain/spkrec-ecapa-voxceleb",
                                           savedir=os.path.expanduser("~/.cache/video-editor/spkrec-ecapa"),
                                           run_opts={"device": "cpu"})
    wins, embs = [], []
    for ci, c in enumerate(clips):
        path = c.get("path") if c.get("path") and os.path.exists(c["path"]) else os.path.join(job, "raw", c["clip"])
        a = audio(path)
        ws = windows(c["words"])
        print(f"[speakers] {c['clip']}: {len(ws)} windows", file=sys.stderr)
        for k in range(0, len(ws), 64):
            batch = ws[k:k + 64]
            segs = [a[int(s * 16000):int(e * 16000)] for s, e in batch]
            L = max(len(s) for s in segs)
            x = torch.zeros(len(segs), L); lens = torch.zeros(len(segs))
            for i, s in enumerate(segs):
                x[i, :len(s)] = torch.from_numpy(s); lens[i] = len(s) / L
            with torch.no_grad():
                embs.append(model.encode_batch(x, lens).squeeze(1).numpy())
            wins += [(ci, s, e) for s, e in batch]
    E = np.concatenate(embs); E /= np.linalg.norm(E, axis=1, keepdims=True)
    long_idx = [i for i, (_, s, e) in enumerate(wins) if e - s >= 1.0]  # short windows are noisy
    lab = AgglomerativeClustering(n_clusters=None, distance_threshold=THRESHOLD, metric="cosine",
                                  linkage="average").fit_predict(E[long_idx])
    sizes = Counter(lab)
    keep = [k for k, n in sizes.most_common() if n >= MIN_CLUSTER]
    C = np.stack([E[[long_idx[i] for i in range(len(long_idx)) if lab[i] == k]].mean(0) for k in keep])
    C /= np.linalg.norm(C, axis=1, keepdims=True)
    names = {k: f"S{n}" for n, k in enumerate(keep)}  # S0 = most speech
    out = {}
    for ci, c in enumerate(clips):
        idx = [i for i, (cj, _, _) in enumerate(wins) if cj == ci]
        res = []
        for w in c["words"]:
            mid = (w["start"] + w["end"]) / 2
            cov = [i for i in idx if wins[i][1] - 0.05 <= mid <= wins[i][2] + 0.05]
            if not cov:
                res.append({"w": w["w"], "start": w["start"], "end": w["end"], "spk": None, "margin": 0.0}); continue
            v = E[cov].mean(0); v /= np.linalg.norm(v)
            sims = C @ v; o = np.argsort(-sims)
            margin = float(sims[o[0]] - (sims[o[1]] if len(o) > 1 else 0))
            res.append({"w": w["w"], "start": w["start"], "end": w["end"], "spk": names[keep[o[0]]],
                        "margin": round(margin, 3)})
        out[c["clip"]] = res
    dst = os.path.join(job, "transcript", "speakers.json")
    with open(dst, "w", encoding="utf-8") as f:
        json.dump({"method": "speechbrain ECAPA (spkrec-ecapa-voxceleb), 1.5 s windows, cosine agglomerative "
                             f"clustering at {THRESHOLD}", "clips": out}, f, indent=1)
    for k in keep:
        n = names[k]
        sample = [w["w"] for c in out.values() for w in c if w["spk"] == n][:25]
        print(f"{n}: {sizes[k]} windows · “{' '.join(sample)}…”")
    print(f"→ {dst}")


if __name__ == "__main__":
    main()
