# /// script
# dependencies = ["numpy"]
# ///
"""edge_scan.py <job> [--fix] — find (and fix) piece edges that clip a word.

The misfire it targets (cut_vad.py, 2026-12-17): a pick that starts/ends at its utterance boundary takes its edge from the
Silero speech GROUP (start − PAD_IN / end + PAD_OUT) and ignores the words. Silero hears soft onsets ("by", "they",
"put", "and") 100–200 ms late and soft endings early, so the piece starts after the first word began or ends before the
last word finished. Brent long-forms: "[by] themselves", "[They] fail", "[Put] them together", "objection" cut off.

Scan: at every piece edge, the raw audio's 10 ms RMS just inside the edge (first/last 30 ms of the piece) against the
clip's speech threshold (its 10th-percentile floor + 18 dB). An edge in speech = a clipped word.
Fix (--fix): move the edge OUTWARD to the quietest 10 ms point within 0.6 s that is below the threshold, never into a
word that isn't this piece's (a dropped take), never across the neighbouring piece from the same clip; then re-measure.
Writes v2/pieces.json in place (backup v2/fixes/pieces.before-edge-fix.json) and prints every move."""
import json, os, shutil, subprocess, sys
import numpy as np

J = os.path.abspath(sys.argv[1]); FIX = "--fix" in sys.argv; SR = 16000
PJ = os.path.join(J, "v2", "pieces.json"); spec = json.load(open(PJ)); pieces = spec["pieces"]
WV = {os.path.splitext(c["clip"])[0]: [w for w in c["words"] if "start" in w]
      for c in json.load(open(os.path.join(J, "transcript", "words.vad.json")))["clips"]}
_pcm = {}
def pcm(c):
    if c not in _pcm:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", c + ".MP4"), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                             capture_output=True).stdout
        _pcm[c] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return _pcm[c]
def rms(c, a, b):
    x = pcm(c)[max(0, int(a * SR)):int(b * SR)]; return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9) if len(x) else -120
_thr = {}
def thr(c):
    if c not in _thr:
        x = pcm(c); n = len(x) // 160; e = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9)
        _thr[c] = float(np.percentile(e, 10)) + 18
    return _thr[c]
fmt = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
def inside_in(p): return max(rms(p["clip"], p["in"] + k * 0.01, p["in"] + k * 0.01 + 0.01) for k in range(3))
def inside_out(p): return max(rms(p["clip"], p["out"] - (k + 1) * 0.01, p["out"] - k * 0.01) for k in range(3))

def joined(i, side):
    """a continuous split: this edge and its neighbour's share one boundary in the source (no audio is removed there)"""
    j = i - 1 if side == "in" else i + 1
    if not 0 <= j < len(pieces) or pieces[j]["clip"] != pieces[i]["clip"]: return False
    return abs((pieces[j]["out"] if side == "in" else pieces[j]["in"]) - pieces[i][side]) < 0.02
def scan():
    t, out = 0.0, []
    for i, p in enumerate(pieces):
        c = p["clip"]
        li, lo = inside_in(p), inside_out(p)
        if li > thr(c) and not joined(i, "in"): out.append((t, i, "in", li))
        if lo > thr(c) and not joined(i, "out"): out.append((t + p["out"] - p["in"], i, "out", lo))
        t += p["out"] - p["in"]
    return out

def owned(p):
    """words this piece owns: its own utterance's words (a pick may stop short of them, so only those inside or touching)"""
    return [w for w in WV[p["clip"]] if w.get("utt") == p.get("utt")]

def fix_edge(i, side):
    p = pieces[i]; c = p["clip"]; T = thr(c); W = WV[c]; mine = {id(w) for w in owned(p)}
    if side == "in":
        # limit: the end of the nearest earlier word that isn't this utterance's, and the previous same-clip piece's out
        lim = max([w["end"] for w in W if w["end"] <= p["in"] + 0.05 and id(w) not in mine] + [p["in"] - 0.6])
        if i > 0 and pieces[i - 1]["clip"] == c and pieces[i - 1]["out"] <= p["in"]: lim = max(lim, pieces[i - 1]["out"])
        cand = [p["in"] - k * 0.005 for k in range(1, int((p["in"] - lim) / 0.005))]
    else:
        lim = min([w["start"] for w in W if w["start"] >= p["out"] - 0.05 and id(w) not in mine] + [p["out"] + 0.6])
        if i + 1 < len(pieces) and pieces[i + 1]["clip"] == c and pieces[i + 1]["in"] >= p["out"]: lim = min(lim, pieces[i + 1]["in"])
        cand = [p["out"] + k * 0.005 for k in range(1, int((lim - p["out"]) / 0.005))]
    quiet = [x for x in cand if rms(c, x - 0.005, x + 0.005) < T]
    if not quiet: return None
    # the first quiet point reached going outward that's followed by ≥ 40 ms of quiet (a real gap, not a stop consonant)
    for x in quiet:
        a, b = (x - 0.04, x) if side == "in" else (x, x + 0.04)
        if rms(c, a, b) < T: return round(x - (0.03 if side == "in" else -0.03), 3) if (lim < x - 0.03 if side == "in" else x + 0.03 < lim) else round(x, 3)
    return round(quiet[0], 3)

PICKS = {pk["utt"]: pk for pk in json.load(open(os.path.join(J, "cut", "picks.json")))}
def dropped_owned():
    """words of a piece's own utterance left OUTSIDE it although the pick takes the utterance from its start (from=None) or
    to its end (to=None): a soft first/last word Silero didn't hear. Confirmed with audio (≥ 60 ms over the threshold)."""
    out, t = [], 0.0
    first = {}; last = {}
    for i, p in enumerate(pieces): first.setdefault(p.get("utt"), i); last[p.get("utt")] = i
    for i, p in enumerate(pieces):
        c, u = p["clip"], p.get("utt"); pk = PICKS.get(u, {}); W = [w for w in WV[c] if w.get("utt") == u]
        if first.get(u) == i and not pk.get("from") and W:
            miss = [w for w in W if (w["start"] + w["end"]) / 2 < p["in"]]
            if miss and loud_ms(c, miss[0]["start"] - 0.05, p["in"]) >= 60: out.append((t, i, "in", miss))
        if last.get(u) == i and not pk.get("to") and not pk.get("thru") and W:
            miss = [w for w in W if (w["start"] + w["end"]) / 2 > p["out"]]
            if miss and loud_ms(c, p["out"], miss[-1]["end"] + 0.05) >= 60: out.append((t + p["out"] - p["in"], i, "out", miss))
        t += p["out"] - p["in"]
    return out
def loud_ms(c, a, b):
    if b <= a: return 0
    x = pcm(c)[int(a * SR):int(b * SR)]; n = len(x) // 160
    return 10 * int(np.sum(20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9) > thr(c))) if n else 0
DROP = dropped_owned()
print(f"{os.path.basename(J)}: {len(DROP)} soft first/last words left outside their piece")
for t, i, side, miss in DROP:
    p = pieces[i]; print(f"  {fmt(t)}  {p['id']:14s} {side:3s} raw {fmt(p[side])}  dropped: {' '.join(w['w'] for w in miss)}"
                         f"  ({miss[0]['start']:.2f}–{miss[-1]['end']:.2f})")
def gap_speech():
    """speech inside a SHORT removed gap (< 2 s) between consecutive pieces of one clip: a word cut out whole"""
    out, t = [], 0.0
    for i, (p, q) in enumerate(zip(pieces, pieces[1:])):
        t += p["out"] - p["in"]
        if p["clip"] == q["clip"] and 0 < q["in"] - p["out"] < 2.0:
            ms = loud_ms(p["clip"], p["out"], q["in"])
            if ms >= 60: out.append((t, i, ms, [w["w"] for w in WV[p["clip"]] if w["end"] > p["out"] and w["start"] < q["in"]]))
    return out
GAPS = gap_speech()
print(f"{os.path.basename(J)}: {len(GAPS)} short removed gaps hold speech")
for t, i, ms, ws in GAPS:
    print(f"  {fmt(t)}  {pieces[i]['id']:14s}| {pieces[i + 1]['id']:14s} raw {fmt(pieces[i]['out'])}–{fmt(pieces[i + 1]['in'])}  {ms} ms speech  words: {' '.join(ws) or '(none aligned)'}")
hits = scan()
print(f"{os.path.basename(J)}: {len(hits)} piece edges land in speech")
for t, i, side, lv in hits:
    p = pieces[i]; w = [x["w"] for x in WV[p["clip"]] if (x["start"] - 0.25 <= p[side] <= x["end"] + 0.25)]
    print(f"  {fmt(t)}  {p['id']:14s} {side:3s} raw {fmt(p[side])}  {lv:6.1f} dB (thr {thr(p['clip']):.1f})  near: {' '.join(w)}")
if FIX and hits:
    os.makedirs(os.path.join(J, "v2", "fixes"), exist_ok=True)
    shutil.copy(PJ, os.path.join(J, "v2", "fixes", "pieces.before-edge-fix.json"))
    moved = []
    for t, i, side, lv in hits:
        p = pieces[i]; new = fix_edge(i, side)
        if new is None: print(f"  ✗ {p['id']} {side}: no quiet point within reach, left as is"); continue
        moved.append((p["id"], side, p[side], new)); p[side] = new
    json.dump(spec, open(PJ, "w"), indent=1)
    for pid, side, a, b in moved: print(f"  moved {pid:14s} {side:3s} {a:.3f} → {b:.3f} ({(b - a) * 1000:+.0f} ms)")
    left = scan(); print(f"after fix: {len(left)} edges still in speech")
    for t, i, side, lv in left: print(f"  ⚠ {fmt(t)} {pieces[i]['id']} {side} {lv:.1f} dB")
