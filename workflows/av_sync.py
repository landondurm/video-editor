# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy"]
# ///
"""
av_sync.py — align two separately recorded sources (camera + screen recording) by their audio.

  uv run workflows/av_sync.py <ref.wav> <other.wav> [--windows 9] [--out sync.json]

Both inputs mono 16 kHz WAVs (ffmpeg -ac 1 -ar 16000). Finds `offset` such that
  ref_time = other_time + offset
(i.e. other's t=0 sits at `offset` seconds into ref).

1. Coarse: cross-correlate 100 Hz log-energy envelopes of the whole files (FFT), searching every
   lag. Confidence = peak z-score against the rest of the correlation curve.
2. Fine: GCC-PHAT on 20 s windows spread across the overlap (start → end), each searched ±0.5 s
   around the coarse lag, to sample precision. A linear fit of local offset vs time gives the
   drift (ppm); the per-window scatter is the residual.
"""
import argparse, json, sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve

ap = argparse.ArgumentParser()
ap.add_argument("ref"); ap.add_argument("other")
ap.add_argument("--windows", type=int, default=9); ap.add_argument("--out")
a = ap.parse_args()

def load(p):
    sr, x = wavfile.read(p)
    x = x.astype(np.float64)
    if x.ndim > 1: x = x.mean(1)
    return sr, x / (np.abs(x).max() + 1e-9)

sr, R = load(a.ref); sr2, O = load(a.other)
assert sr == sr2, "resample both to the same rate"

def env(x, hop):
    n = len(x) // hop
    e = np.log10((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-8)
    e = e - np.convolve(e, np.ones(200) / 200, mode="same")     # remove slow level drift (2 s)
    return (e - e.mean()) / (e.std() + 1e-9)

hop = sr // 100
er, eo = env(R, hop), env(O, hop)
c = fftconvolve(er, eo[::-1], mode="full")                       # lag index → offset
lags = np.arange(-len(eo) + 1, len(er))
# normalise by overlap length so partial overlaps aren't favoured
ov = np.minimum(len(er), lags + len(eo)) - np.maximum(0, lags)
cn = np.where(ov > 6000, c / np.maximum(ov, 1), 0)              # need ≥ 60 s overlap
i = int(np.argmax(cn)); coarse = lags[i] / 100
rest = np.delete(cn, np.arange(max(0, i - 50), i + 50))
z = (cn[i] - rest.mean()) / (rest.std() + 1e-12)
second = np.sort(rest)[-1]
print(f"coarse offset {coarse:+.2f} s  (peak z {z:.1f}, peak/2nd {cn[i] / second:.2f})")

def gcc(a_, b_, max_lag):
    n = len(a_) + len(b_)
    A = np.fft.rfft(a_, n); B = np.fft.rfft(b_, n)
    X = A * np.conj(B); X /= np.abs(X) + 1e-12
    cc = np.fft.irfft(X, n)
    cc = np.concatenate([cc[-max_lag:], cc[:max_lag + 1]])
    k = int(np.argmax(cc)); peak = cc[k]
    # parabolic sub-sample interpolation
    if 0 < k < len(cc) - 1:
        y0, y1, y2 = cc[k - 1], cc[k], cc[k + 1]
        d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
    else:
        d = 0
    return (k - max_lag + d), peak / (np.median(np.abs(cc)) + 1e-12)

W = 20 * sr; M = sr // 2
o0 = max(0.0, -coarse); o1 = min(len(O) / sr, len(R) / sr - coarse)   # overlap, in other-time
pts = []
for t in np.linspace(o0 + 15, o1 - 35, a.windows):
    s = int(t * sr); seg_o = O[s:s + W]
    r0 = int((t + coarse) * sr) - M; seg_r = R[max(0, r0):r0 + W + 2 * M]
    if len(seg_r) < W + 2 * M: continue
    lag, q = gcc(seg_r, np.pad(seg_o, (M, M)), M)
    off = coarse + lag / sr
    pts.append((float(t), float(off), float(q)))
    print(f"  other t={t:8.1f}s  offset {off:+.4f} s  (gcc peak/median {q:.0f})")
P = np.array(pts)
good = P[P[:, 2] > 8]
slope, icpt = np.polyfit(good[:, 0], good[:, 1], 1) if len(good) >= 2 else (0.0, good[0, 1])
resid = good[:, 1] - (slope * good[:, 0] + icpt)
print(f"fine offset at other t=0: {icpt:+.4f} s · drift {slope * 1e6:+.1f} ppm "
      f"({slope * (o1 - o0) * 1000:+.1f} ms over the overlap) · residual {np.abs(resid).max() * 1000:.1f} ms max")
res = {"coarse_offset_s": coarse, "coarse_z": float(z), "coarse_peak_ratio": float(cn[i] / second),
       "offset_s": float(icpt), "drift_ppm": float(slope * 1e6), "drift_ms_over_overlap": float(slope * (o1 - o0) * 1000),
       "residual_ms_max": float(np.abs(resid).max() * 1000), "windows": [{"other_t": t, "offset_s": o, "gcc_q": q} for t, o, q in pts],
       "overlap_other_s": [o0, o1]}
if a.out:
    json.dump(res, open(a.out, "w"), indent=2)
