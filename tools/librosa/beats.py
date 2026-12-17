"""beats.py — beat timing for the graphics step (librosa). Writes JSON only; nothing is drawn here.

  uv run --project tools/librosa python tools/librosa/beats.py <audio> --out <job>/audio/beats.json [--bpm-prior 100]

→ {"audio", "tempo", "beats": [s…], "downbeats": [s…], "onsets": [s…], "duration"}
beats   = librosa beat_track (pass --bpm-prior when the hats run on 8ths: it locks to double time otherwise)
downbeats = every 4th beat, phase picked by the strongest onset energy (bar starts for accents)
tools/overlay.py reads this and hands each graphic the beats inside its own window."""
import argparse, json
import numpy as np, librosa

ap = argparse.ArgumentParser(); ap.add_argument("audio"); ap.add_argument("--out", required=True)
ap.add_argument("--bpm-prior", type=float, default=120.0); a = ap.parse_args()
y, sr = librosa.load(a.audio, sr=22050, mono=True)
env = librosa.onset.onset_strength(y=y, sr=sr)
tempo, frames = librosa.beat.beat_track(onset_envelope=env, sr=sr, start_bpm=a.bpm_prior, units="frames")
beats = librosa.frames_to_time(frames, sr=sr)
phase = int(np.argmax([env[frames[p::4]].sum() for p in range(4)])) if len(frames) >= 8 else 0
onsets = librosa.onset.onset_detect(onset_envelope=env, sr=sr, units="time")
out = {"audio": a.audio, "tempo": round(float(np.atleast_1d(tempo)[0]), 2), "beats": [round(float(b), 4) for b in beats],
       "downbeats": [round(float(b), 4) for b in beats[phase::4]], "onsets": [round(float(o), 4) for o in onsets],
       "duration": round(len(y) / sr, 3)}
json.dump(out, open(a.out, "w"), indent=1)
print(f"✓ {a.out}: {out['tempo']} bpm · {len(out['beats'])} beats · {len(out['downbeats'])} downbeats · {len(out['onsets'])} onsets")
