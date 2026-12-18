# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile"]
# ///
"""voice_hybrid.py <job> <old-pieces.json> <old-auphonic-synced.wav> [--raw-patch clip:a:b …] — re-time a finished
Auphonic voice onto an EDITED cut without sending it back through Auphonic.

Every sample of the new cut (v2/pieces.json) is a raw-clip moment. Where the OLD cut already held that moment, its
Auphonic audio is used (sample-exact, via the old pieces' frame-snapped positions). Where it didn't (a restored word,
an edge moved outward), the raw camera audio fills in: the clip's left channel (the Auphonic hand-off channel), gain-
matched per piece to Auphonic's level on the shared speech, with a soft gate below the room tone (Auphonic gates
pauses to silence). --raw-patch forces raw for a span Auphonic damaged (a soft word tail it gated).
Joins the old cut also had are copied straight through (Auphonic's own crossfade); new joins get 5 ms fades.
Writes v2/audio/<job>_auphonic-synced.wav (the old one is kept as given) and prints every raw-filled span.
Interim only: the clean finish is a new Auphonic pass on prerender.py voice --raw, then auphonic-sync.py."""
import json, os, re, subprocess, sys
from fractions import Fraction
import numpy as np, soundfile as sf

J = os.path.abspath(sys.argv[1]); OLDP, OLDW = sys.argv[2], sys.argv[3]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "status")); import status, atexit   # dashboard
status.begin(J, "auphonic", "voice-hybrid", label="Re-timing the Auphonic voice onto the cut"); _ok = [False]
atexit.register(lambda: status.end(J, "voice-hybrid", ok=_ok[0], msg=None if _ok[0] else "stopped early"))
# --also <pieces.json> <auphonic.wav> (repeatable): an earlier Auphonic pass, tried before the raw for anything the main one
# lacks (user, 2026-12-18: raw camera audio echoes — "not put through Auphonic"; raw is the last resort)
ALSO = [(sys.argv[k + 1], sys.argv[k + 2]) for k, a_ in enumerate(sys.argv) if a_ == "--also"]
patches = []
if "--raw-patch" in sys.argv:
    for a_ in sys.argv[sys.argv.index("--raw-patch") + 1:]:
        if a_.startswith("--"): break
        patches.append((a_.split(":")[0], float(a_.split(":")[1]), float(a_.split(":")[2])))
new = json.load(open(os.path.join(J, "v2", "pieces.json"))); old = json.load(open(OLDP))
fps = Fraction(new["render"]["fps"]); SR = 48000
def bounds(P):
    nf = [round((p["out"] - p["in"]) * float(fps)) for p in P]; F = np.cumsum([0] + nf)
    return nf, [int(v) for v in np.rint(F * SR / float(fps))]
onf, OB = bounds(old["pieces"]); nnf, NB = bounds(new["pieces"])
A, asr = sf.read(OLDW, dtype="float64", always_2d=True); A = A[:, 0]; assert asr == SR
SOURCES = [(old["pieces"], OB, A)]
for pj, wv in ALSO:
    op = json.load(open(pj))["pieces"]; _, ob = bounds(op); aw, _ = sf.read(wv, dtype="float64", always_2d=True)
    SOURCES.append((op, ob, aw[:, 0]))
_raw = {}
def raw(clip):
    if clip not in _raw:
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", clip + ".MP4"), "-map", "0:a:0", "-af", "pan=mono|c0=c0",
                            "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        _raw[clip] = np.frombuffer(b, np.float32).astype(np.float64)
    return _raw[clip]
def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
_room = {}
def room_of(clip):
    if clip not in _room:
        r = raw(clip); n = len(r) // 480
        _room[clip] = float(np.percentile(20 * np.log10(np.sqrt((r[:n * 480].reshape(n, 480) ** 2).mean(1)) + 1e-12), 10))
    return _room[clip]
out = np.zeros(NB[-1]); log = []
src_of = []                                                       # per new piece: (first sample's source, last sample's source)
for k, p in enumerate(new["pieces"]):
    n = NB[k + 1] - NB[k]; t = p["in"] + np.arange(n) / SR
    seg = np.zeros(n); have = np.zeros(n, bool); oidx = np.full(n, -1, np.int64)
    for si, (opcs, ob, AW) in enumerate(SOURCES):
        for q, (a0, a1) in zip(opcs, zip(ob, ob[1:])):
            if q["clip"] != p["clip"]: continue
            lo, hi = q["in"], q["in"] + (a1 - a0) / SR
            m = (t >= lo) & (t < hi) & ~have
            if m.any():
                idx = a0 + np.rint((t[m] - lo) * SR).astype(np.int64); idx = np.clip(idx, 0, len(AW) - 1)
                seg[m] = AW[idx]; have[m] = True
                oidx[m] = idx if si == 0 else -1
                if si > 0 and m.sum() > SR * 0.02: log.append(f"{p['id']:14s} earlier Auphonic pass {t[m][0]:.3f}–{t[m][-1]:.3f} ({m.sum() / SR * 1000:.0f} ms)")
    for c, a, b in patches:
        if c == p["clip"]: have[(t >= a) & (t < b)] = False
    if (~have).any():
        r = raw(p["clip"]); ri = np.clip(np.rint(t * SR).astype(np.int64), 0, len(r) - 1); rs = r[ri]
        # gain: Auphonic vs raw on this piece's shared speech (10 ms frames where raw is speech), else the clip-wide median
        fr = 480; both = np.where(have)[0]
        g = None
        if len(both) > fr * 20:
            ga = [db(seg[i:i + fr]) - db(rs[i:i + fr]) for i in range(0, n - fr, fr) if have[i:i + fr].all() and db(rs[i:i + fr]) > -36]
            if len(ga) >= 10: g = float(np.median(ga))
        if g is None: g = 10.0
        x = rs * 10 ** (g / 20)
        # soft gate: frames under the room tone + 8 dB fade down 24 dB (Auphonic gates pauses to silence)
        room = room_of(p["clip"])                     # the CLIP's room tone: a piece is nearly all speech, its own 10th pct is a word tail
        gate = np.array([1.0 if db(rs[i:i + fr]) > room + 8 else 10 ** (-24 / 20) for i in range(0, n, fr)])
        gate = np.convolve(np.repeat(gate, fr)[:n], np.ones(240) / 240, "same")
        x *= gate
        # 5 ms crossfades wherever the source switches inside the piece
        w = have.astype(float); w = np.convolve(w, np.ones(240) / 240, "same")
        seg = seg * w + x * (1 - w)
        runs = np.flatnonzero(np.diff(np.r_[0, (~have).astype(int), 0]))
        for a, b in zip(runs[::2], runs[1::2]):
            log.append(f"{p['id']:14s} raw {t[a]:.3f}–{t[b - 1]:.3f} ({(b - a) / SR * 1000:.0f} ms) at {NB[k] / SR + a / SR:7.2f}s, gain {g:+.1f} dB")
    out[NB[k]:NB[k + 1]] = seg; src_of.append((oidx[0], oidx[-1]))
# joins: continuous in the old track → untouched; otherwise 5 ms fade out/in
f5 = int(0.005 * SR); ramp = np.linspace(0, 1, f5); nj = 0
for k in range(1, len(new["pieces"])):
    if src_of[k - 1][1] >= 0 and src_of[k][0] >= 0 and src_of[k][0] - src_of[k - 1][1] == 1: continue
    j = NB[k]; out[j - f5:j] *= ramp[::-1]; out[j:j + f5] *= ramp; nj += 1
dst = os.path.join(J, "v2", "audio", f"{os.path.basename(J)}_auphonic-synced.wav")
# the voice's source log, read by workflows/qc/preship.py: raw camera audio in the voice is a HIGH finding (it echoes)
json.dump({"voice": os.path.basename(dst), "raw": [{"piece": l.split()[0], "ms": float(re.search(r"\((\d+) ms\)", l).group(1)),
                                                    "t": float(re.search(r"at\s+([\d.]+)s", l).group(1))}
                                                   for l in log if " raw " in l and re.search(r"\((\d+) ms\)", l)]},
          open(os.path.join(J, "v2", "audio", f"{os.path.basename(J)}_voice-sources.json"), "w"), indent=1)
sf.write(dst, out.astype(np.float32), SR, subtype="PCM_24")
print(f"→ {dst}: {len(out) / SR:.3f} s ({NB[-1]} samples), {len(log)} raw-filled spans, {nj} new joins faded")
for l in log: print("  ", l)
_ok[0] = True
