# /// script
# dependencies = ["numpy"]
# ///
#!/usr/bin/env python3
"""lookdowns.py — every look-down (Lance reading his script) from the head angle, mapped onto the cut timeline.

  python3 cut/lookdowns.py <job> stats             per-clip pitch distribution + the threshold it picks
  python3 cut/lookdowns.py <job> sheet <clip>      contact sheet: frames at the lowest / highest pitch (checks the SIGN)
  python3 cut/lookdowns.py <job> map               → cut/lookdowns.json: source runs + timeline windows

Per clip: pitch (deg, transcript/headpose.json, 10 fps) → 5-sample rolling median → threshold. The threshold splits his
two head states (eyes on the lens vs. head down to the page) with a 1-D 2-means on the pitch; if the two centres are
< MIN_SEP apart (no clear second state) it falls back to median + FALLBACK. Down runs ≥ MIN_RUN s, gaps < MERGE_SRC s
bridged. On the timeline (through transcript/cuts.json): runs separated by < MERGE_TL s merge into one window, and
every window is at least MIN_WIN s (padded symmetrically, clamped to the cut) so it never flashes."""
import json, os, subprocess, sys
import numpy as np

J = os.path.abspath(sys.argv[1]); MODE = sys.argv[2]
SIGN = -1            # CHECKED on the contact sheet (2026-12-15): NEGATIVE pitch = head down → flip so larger = down.
ENTER, EXIT = 11.5, 9.5   # LANCE's calibration (pitch ladder on meta-ads v2): −8/−10° = eyes on the lens, ≤ −11° = page.
                          # New talent/camera height → re-check SIGN with `sheet` and the boundary with a pitch ladder.
                          # Hysteresis: a look-down starts past ENTER and ends back under EXIT (no flicker on small nods).
MIN_SEP, FALLBACK, MIN_RUN, MERGE_SRC, MERGE_TL, MIN_WIN = 6.0, 8.0, 0.5, 0.6, 2.5, 1.6   # MERGE_TL 1.5→2.5 (2026-12-16: a 2.3 s "up" gap at 12:05 was still reading)
HP = json.load(open(os.path.join(J, "transcript", "headpose.json")))


def series(c):
    d = HP[c]; p = np.array([np.nan if v is None else SIGN * v for v in d["pitch"]]); t = np.array(d["t"])
    s = p.copy()
    for i in range(len(p)):
        w = p[max(0, i - 2):i + 3]; w = w[~np.isnan(w)]; s[i] = np.median(w) if len(w) else np.nan
    return t, s


def threshold(s):
    x = s[~np.isnan(s)]; a, b = np.percentile(x, 20), np.percentile(x, 90)
    for _ in range(50):
        m = np.abs(x - a) < np.abs(x - b); a2, b2 = x[m].mean(), x[~m].mean()
        if abs(a2 - a) < 1e-4 and abs(b2 - b) < 1e-4: break
        a, b = a2, b2
    lo, hi = min(a, b), max(a, b)
    if hi - lo >= MIN_SEP: return (lo + hi) / 2, lo, hi, "2-means"
    return float(np.median(x)) + FALLBACK, lo, hi, "fallback"


def runs(t, s, thr):
    """thr is ignored for the decision (kept for the stats print): fixed calibrated ENTER/EXIT with hysteresis."""
    out = []; st = None
    for i, v in enumerate(list(s) + [np.nan]):
        if st is None and not np.isnan(v) and v > ENTER: st = i
        elif st is not None and (np.isnan(v) or v < EXIT): out.append([float(t[st]), float(t[min(i, len(t)) - 1]) + 0.1]); st = None
    merged = []
    for r in out:
        if merged and r[0] - merged[-1][1] < MERGE_SRC: merged[-1][1] = r[1]
        else: merged.append(r)
    return [r for r in merged if r[1] - r[0] >= MIN_RUN]


if MODE == "stats":
    for c in HP:
        t, s = series(c); thr, lo, hi, how = threshold(s)
        r = runs(t, s, thr); x = s[~np.isnan(s)]
        print(f"{c}: n={len(s)} face={len(x) / len(s):.0%} p5={np.percentile(x, 5):.1f} p50={np.median(x):.1f} "
              f"p95={np.percentile(x, 95):.1f} centres {lo:.1f}/{hi:.1f} thr={thr:.1f} ({how}) → {len(r)} runs, "
              f"{sum(b - a for a, b in r):.0f}s down of {t[-1]:.0f}s")
elif MODE == "sheet":
    c = sys.argv[3]; t, s = series(c); ok = ~np.isnan(s); idx = np.argsort(s[ok]); tt = t[ok][idx]
    picks = list(tt[:4]) + list(tt[len(tt) // 2 - 2:len(tt) // 2 + 2]) + list(tt[-4:])
    src = os.path.join(J, "raw", c + ".MP4"); d = os.path.join(J, "cut", "sheets"); os.makedirs(d, exist_ok=True)
    ins = []
    for k, x in enumerate(picks):
        f = os.path.join(d, f"{c}_{k:02d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{x:.2f}", "-i", src, "-frames:v", "1", "-vf", "scale=480:-2", f], check=True)
        ins += ["-i", f]
    out = os.path.join(d, f"{c}_pitch-sheet.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
                    "".join(f"[{i}]" for i in range(12)) + "xstack=inputs=12:layout=" +
                    "|".join(f"{(i % 4) * 480}_{(i // 4) * 270}" for i in range(12)), out], check=True)
    print(out, "rows: lowest pitch · median · highest pitch;", [round(float(s[ok][i]), 1) for i in list(idx[:4]) + list(idx[-4:])])
elif MODE == "map":
    segs = json.load(open(os.path.join(J, "transcript", "cuts.json")))["segments"]
    src_runs = {}
    for c in HP:
        t, s = series(c); thr, *_ = threshold(s); src_runs[c] = runs(t, s, thr)
    tl, pos, hits = [], 0.0, []
    for k, sg in enumerate(segs):
        c = os.path.splitext(sg["clip"])[0]; a, b = sg["start"], sg["end"]
        for ra, rb in src_runs.get(c, []):
            x0, x1 = max(a, ra), min(b, rb)
            if x1 - x0 > 0.15: hits.append([pos + x0 - a, pos + x1 - a, k])
        pos += b - a
    total = pos; win = []
    for h in hits:
        if win and h[0] - win[-1][1] < MERGE_TL: win[-1][1] = max(win[-1][1], h[1]); win[-1][2].append(h[2])
        else: win.append([h[0], h[1], [h[2]]])
    for w in win:
        if w[1] - w[0] < MIN_WIN:
            pad = (MIN_WIN - (w[1] - w[0])) / 2; w[0] = max(0, w[0] - pad); w[1] = min(total, w[1] + pad)
    m2 = []                                                        # padding may bring a neighbour close → merge
    for w in win:                                                  # (never close and reopen inside MERGE_TL)
        if m2 and w[0] - m2[-1][1] < MERGE_TL: m2[-1][1] = max(m2[-1][1], w[1]); m2[-1][2] += w[2]
        else: m2.append(w)
    win = m2
    out = {"source_runs": src_runs, "timeline_total": total,
           "windows": [{"id": f"w{i + 1:02d}", "start": round(a, 3), "end": round(b, 3), "segments": sorted(set(s))}
                       for i, (a, b, s) in enumerate(win)]}
    json.dump(out, open(os.path.join(J, "cut", "lookdowns.json"), "w"), indent=1)
    cov = sum(w["end"] - w["start"] for w in out["windows"])
    print(f"{len(win)} windows, {cov:.0f}s of {total:.0f}s ({cov / total:.0%}) → cut/lookdowns.json")
