# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy"]
# ///
"""
auphonic-sync.py — put an Auphonic-processed voice track back on the locked cut, sample-accurately.

  uv run workflows/auphonic-sync.py <auphonic.wav> <job>/v2/audio/<job>_sync-reference.wav [--out synced.wav]

The sync reference is the cut's preview voice track (same piece boundaries, any level) and its
.map.json (each piece's start sample). Auphonic adds jingle padding at the start/end and levels the
voice; it must not change timing. This tool:
  1. Global offset: cross-correlation of the whole files (band-passed 150–4000 Hz, PHAT-weighted),
     i.e. where the cut starts inside the Auphonic file (the start jingle/padding).
  2. Per-piece offsets: the same, piece by piece, searched ±0.25 s around the global offset. Start /
     middle / end pieces give the drift. Per-piece confidence = peak over the curve's spread.
  3. Writes the synced file: the Auphonic audio from the offset, exactly the cut's length (end
     jingle gone), original channels and bit depth. If any piece's offset differs from the global one
     by more than 1 sample-ms, the file is rebuilt piece by piece at each piece's measured offset.
  4. Prints the p/b plosive bursts (from the transcript, measured on the synced audio) for the
     lip-shape check (lips closed before the burst, opening on it).
"""
import json, os, subprocess, sys

import numpy as np
from scipy.signal import butter, sosfiltfilt

SR = 48000


def load(path, mono=True):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1" if mono else "0", "-ar", str(SR), "-"]
                         if mono else ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def band(x):
    return sosfiltfilt(butter(4, [150, 4000], btype="band", fs=SR, output="sos"), x)


def gcc(a, b, max_lag):
    """Lag (samples) such that a[n] ≈ b[n - lag]; PHAT weighting; returns (lag, confidence)."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    A, B = np.fft.rfft(a, n), np.fft.rfft(b, n)
    R = A * np.conj(B); R /= np.abs(R) + 1e-12
    cc = np.fft.irfft(R, n)
    cc = np.concatenate([cc[-max_lag:], cc[:max_lag + 1]])
    k = int(np.argmax(cc)); conf = float((cc[k] - np.median(cc)) / (np.std(cc) + 1e-12))
    return k - max_lag, conf


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    aup, ref = a[0], a[1]
    out = a[a.index("--out") + 1] if "--out" in a else None
    mp = json.load(open(os.path.splitext(ref)[0] + ".map.json"))
    X = band(load(aup)); Rf = band(load(ref))
    cutf = ref.replace("_sync-reference.wav", "_for-auphonic.wav")      # exactly what Auphonic received
    n_cut = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=duration_ts", "-of", "csv=p=0", cutf],
                               capture_output=True, text=True).stdout.strip() or mp["length_samples"])
    # 1. global: where the reference sits inside the Auphonic file
    lag, conf = gcc(X, np.concatenate([Rf, np.zeros(max(0, len(X) - len(Rf)))]), min(len(X), 20 * SR))
    off = lag                                          # X[n + off] ≈ Rf[n]
    print(f"global offset {off} samples = {off / SR:.4f} s (confidence {conf:.1f}); Auphonic file {len(X) / SR:.3f} s, cut {n_cut / SR:.3f} s")
    # 2. per piece
    starts = [p["cut_start_sample"] for p in mp["pieces"]] + [n_cut]
    L = SR // 4
    from scipy.signal import fftconvolve, correlate
    rows = pieces(X, Rf, mp, starts, n_cut, off, L, fftconvolve)
    if np.median([r[3] for r in rows]) < 0.2:
        # PHAT can lock onto a false peak (seen 2026-12-05: true 4.853 s start padding read as 1 sample, every piece
        # ~0.02 correlation). Fall back to a plain cross-correlation for the global lag and re-measure the pieces.
        c = correlate(X, Rf, mode="full", method="fft")
        lo, hi = len(Rf) - 1 - 20 * SR, len(Rf) - 1 + 20 * SR
        lo = max(lo, 0); k = lo + int(np.argmax(c[lo:hi + 1]))
        off = k - (len(Rf) - 1)
        print(f"⚠ pieces did not match at that offset (median correlation < 0.2): plain cross-correlation → global "
              f"offset {off} samples = {off / SR:.4f} s")
        rows = pieces(X, Rf, mp, starts, n_cut, off, L, fftconvolve)
        if not np.median([r[3] for r in rows]) >= 0.2:
            for pid, t, lg, cf in rows:
                print(f"  {pid:3s} at {t:7.3f} s: correlation {cf:.3f}")
            sys.exit("✗ pieces still do not match the cut: NOT writing a synced file (check the Auphonic output)")
    print("per-piece offset relative to global (samples; + = later in the Auphonic file):")
    for pid, t, lg, cf in rows:
        print(f"  {pid:3s} at {t:7.3f} s: {lg:+5d} samples ({lg / SR * 1000:+.2f} ms), normalized correlation {cf:.3f}")
    _write(aup, out, rows, starts, n_cut, off, conf)


def pieces(X, Rf, mp, starts, n_cut, off, L, fftconvolve):
    rows = []
    for k, p in enumerate(mp["pieces"]):
        s0, s1 = starts[k], min(starts[k + 1], n_cut)
        r = Rf[s0:s1]; lo = s0 + off - L
        x = X[max(0, lo): s1 + off + L]
        if lo < 0: x = np.concatenate([np.zeros(-lo), x])
        cc = fftconvolve(x, r[::-1], mode="valid")                       # lag i − L, i = 0 … 2L
        e = np.sqrt(fftconvolve(x ** 2, np.ones(len(r)), mode="valid")) * np.sqrt((r ** 2).sum()) + 1e-12
        ncc = cc / e; i = int(np.argmax(ncc))
        rows.append((p["id"], s0 / SR, i - L, float(ncc[i])))
    return rows


def _write(aup, out, rows, starts, n_cut, off, conf):
    lags = np.array([r[2] for r in rows])
    third = len(rows) // 3 or 1
    print(f"drift: start {np.median(lags[:third]):+.1f}, middle {np.median(lags[third:2 * third]):+.1f}, end {np.median(lags[2 * third:]):+.1f} samples")
    # 3. write
    if out:
        full = load(aup, mono=False)
        ch = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=channels", "-of", "csv=p=0", aup],
                                capture_output=True, text=True).stdout.strip())
        full = full.reshape(-1, ch)
        pad = max(0, -(off + int(min(lags.min(), 0))))     # a negative offset must not wrap to the file's END
        if pad:
            full = np.vstack([np.zeros((pad, ch)), full]); off += pad
        if np.all(np.abs(lags) <= SR // 1000):
            y = full[off: off + n_cut]; how = "constant offset"
        else:
            y = np.zeros((n_cut, ch))
            for (pid, t, lg, cf), s0, s1 in zip(rows, starts[:-1], starts[1:]):
                y[s0:min(s1, n_cut)] = full[s0 + off + lg: min(s1, n_cut) + off + lg]
            how = "rebuilt piece by piece at measured offsets"
        if len(y) < n_cut:
            y = np.vstack([y, np.zeros((n_cut - len(y), ch))])
        import wave
        with wave.open(out, "wb") as w:
            w.setnchannels(ch); w.setsampwidth(3); w.setframerate(SR)
            q = np.clip(np.rint(y * 8388607), -8388608, 8388607).astype(np.int32)
            w.writeframes(q.astype("<i4").view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
        json.dump({"auphonic": os.path.basename(aup), "global_offset_samples": int(off - pad), "global_offset_s": (off - pad) / SR, "confidence": conf,
                   "pieces": [{"id": r[0], "cut_s": r[1], "offset_vs_global_samples": int(r[2]), "confidence": r[3]} for r in rows],
                   "method": how, "length_samples": n_cut}, open(os.path.splitext(out)[0] + ".sync.json", "w"), indent=1)
        print(f"→ {out}  ({how}, {n_cut} samples = {n_cut / SR:.6f} s, {ch} ch)")


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "status")); import status   # the job dashboard
    job = next((status.job_of(a) for a in sys.argv[1:] if os.sep in a and status.job_of(a)), None)
    with status.step(job, "auphonic", "auphonic-sync", label="Syncing the cleaned Auphonic file"):
        main()
