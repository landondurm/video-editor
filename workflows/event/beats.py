# /// script
# requires-python = ">=3.10"
# dependencies = ["librosa", "numpy", "soundfile"]
# ///
"""
event/beats.py — beat grid + energy map for an EVENT-mode music bed (music-led edits).

  uv run workflows/event/beats.py projects/<job>/audio/<track>
      → projects/<job>/audio/beats.json : tempo, beat times, downbeat estimate (bar phase picked
        by onset strength), per-bar RMS energy (dB) and novelty so music-only stretches can be
        cut on beats and the bed can start/end on musical boundaries.

Event mode only; the talking-head pipeline never reads this.
"""
import json, os, sys
import librosa, numpy as np

path = sys.argv[1]
y, sr = librosa.load(path, sr=22050, mono=True)
dur = len(y) / sr
oenv = librosa.onset.onset_strength(y=y, sr=sr)
tempo, beats = librosa.beat.beat_track(onset_envelope=oenv, sr=sr, units="frames")
bt = librosa.frames_to_time(beats, sr=sr)
tempo = float(np.atleast_1d(tempo)[0])
# downbeat phase: of the 4 possible phases, the one whose beats carry the most low-band onset energy
S = np.abs(librosa.stft(y))
low = librosa.onset.onset_strength(S=librosa.amplitude_to_db(S[:40]), sr=sr)
strength = [low[beats[p::4]].mean() for p in range(4)]
phase = int(np.argmax(strength))
downbeats = bt[phase::4]
rms = librosa.feature.rms(y=y)[0]; rt = librosa.times_like(rms, sr=sr)
bars = []
for a, b in zip(downbeats[:-1], downbeats[1:]):
    m = (rt >= a) & (rt < b)
    bars.append({"t": round(float(a), 3), "db": round(float(20 * np.log10(rms[m].mean() + 1e-9)), 1)})
for i in range(1, len(bars)):
    bars[i]["jump"] = round(bars[i]["db"] - bars[i - 1]["db"], 1)
out = os.path.join(os.path.dirname(path), "beats.json")
json.dump({"track": os.path.basename(path), "duration": round(dur, 3), "tempo": round(tempo, 2),
           "beat_period": round(60 / tempo, 4), "beats": [round(float(t), 3) for t in bt],
           "downbeat_phase": phase, "downbeats": [round(float(t), 3) for t in downbeats], "bars": bars},
          open(out, "w"), indent=1)
print(f"{out}\ntempo {tempo:.2f} BPM, {len(bt)} beats, {len(downbeats)} bars, duration {dur:.1f}s")
