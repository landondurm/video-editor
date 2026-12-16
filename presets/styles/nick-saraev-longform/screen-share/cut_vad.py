# /// script
# dependencies = ["numpy"]
# ///
"""cut_vad.py <job> — the v2 cutter: cut ONLY between words, padded, every edge checked against Silero VAD.

Input  cut/picks.json   [{"utt": "C0355-0042", "from": "phrase"|null, "to": "phrase"|null, "section": s, "note": n}, ...]
       (utterances = transcript/words.vad.json, one per Silero-VAD speech group, decoded alone so retakes never merge)
Output cut/cuts.vad.json (EDL for splice.sh, REFINE=0), cut/cut-check.md (every edge + the VAD check),
       cut/removed-parts.md (every removed stretch > 3 s: timestamp + what was said), cut/retakes-dropped.md.

Edges:  a pick's first word = the first word of its VAD region → edge = VAD start − PAD_IN; else (a dropped word
        precedes it in the same breath) → the quietest 10 ms inside the word gap; gap < MIN_GAP → flagged.
        Same for the out-edge with PAD_OUT. Edges never reach a dropped word or the previous kept piece.
Pauses: inside a kept span, a VAD silence ≥ PAUSE is cut, leaving KEEP_AFTER after speech and KEEP_BEFORE before it.
Check:  every VAD speech region overlapping a kept word must lie fully inside the kept audio → else ✗ listed."""
import difflib, json, os, re, subprocess, sys
import numpy as np

J = os.path.abspath(sys.argv[1]); SR = 16000
PAD_IN, PAD_OUT, MIN_GAP, PAUSE, KEEP_AFTER, KEEP_BEFORE = 0.12, 0.15, 0.06, 0.60, 0.15, 0.12
WV = {os.path.splitext(c["clip"])[0]: c["words"] for c in json.load(open(os.path.join(J, "transcript", "words.vad.json")))["clips"]}
VAD = json.load(open(os.path.join(J, "transcript", "vad.json")))
PICKS = json.load(open(os.path.join(J, "cut", "picks.json")))
norm = lambda s: re.sub(r"[^a-z0-9%]", "", s.lower())
GROUPS = {}
for _c, _regs in VAD.items():
    g = []
    for a, b in _regs:
        if g and a - g[-1][1] < 0.35 and b - g[-1][0] <= 25: g[-1][1] = b
        else: g.append([a, b])
    GROUPS[_c] = g
def ugroup(utt):
    c, k = utt.split("-"); return GROUPS[c][int(k)]
_pcm = {}
def pcm(c):
    if c not in _pcm:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", c + ".MP4"), "-ac", "1", "-ar", str(SR),
                              "-f", "s16le", "-"], capture_output=True).stdout
        _pcm[c] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return _pcm[c]
def quietest(c, a, b):
    x = pcm(c)[int(a * SR):int(b * SR)]
    if len(x) < 160: return (a + b) / 2
    e = np.convolve(x ** 2, np.ones(160) / 160, "valid"); return a + (int(np.argmin(e)) + 80) / SR
def region(c, t):
    for a, b in VAD[c]:
        if a - 0.02 <= t <= b + 0.02: return a, b
def fmt(t): return f"{int(t // 60)}:{t % 60:05.2f}"

# ---- resolve picks to word index ranges ---------------------------------------------------------------------------
def find(ws, lo, hi, phrase, last=False):
    p = [norm(x) for x in phrase.split()]
    idx = [i for i in range(lo, hi - len(p) + 2) if [norm(ws[i + k]["w"]) for k in range(len(p))] == p]
    if not idx: sys.exit(f"phrase not found {phrase!r} in {' '.join(w['w'] for w in ws[lo:hi + 1])}")
    return idx[-1] if last else idx[0]
spans = []
for pk in PICKS:
    c = pk["utt"].split("-")[0]; ws = WV[c]
    ids = [i for i, w in enumerate(ws) if w["utt"] == pk["utt"]]
    if not ids: sys.exit(f"no words in {pk['utt']}")
    lo, hi = ids[0], ids[-1]
    if pk.get("thru"):                                       # extend through a later utterance (one continuous read)
        hi = [i for i, w in enumerate(ws) if w["utt"] == pk["thru"]][-1]
    i = find(ws, lo, hi, pk["from"].lstrip("@"), pk["from"].startswith("@")) if pk.get("from") else lo
    j = (find(ws, lo, hi, pk["to"], True) + len(pk["to"].split()) - 1) if pk.get("to") else hi
    spans.append({"clip": c, "i": i, "j": j, "from_phrase": pk.get("from"), "to_phrase": pk.get("to"),
                  **{k: pk.get(k) for k in ("section", "note", "utt", "thru")}})
REASONS = json.load(open(os.path.join(J, "cut", "removed-reasons.json"))) if os.path.exists(os.path.join(J, "cut", "removed-reasons.json")) else {}
def reason(c, a, text):
    for k, v in REASONS.items():                              # manual: "C0355@123" (raw seconds, ±2 s)
        kc, kt = k.split("@")
        if kc == c and abs(float(kt) - a) <= 2: return v
    t = text.lower()
    if "note for the editor" in t or "make sure you do that, editor" in t: return "Lance's note to the editor (asked to be cut)"
    if re.search(r"\bcut (that|this)\b|\bcut\.|\bnope\b|\bredo\b|pause\.|fuck|don't like that|too much", t): return "flub + his cut cue"
    if "camera issue" in t or "sorry about that" in t: return "camera-issue apology"
    return ""

# ---- edges ----------------------------------------------------------------------------------------------------------
flags = []; pieces = []
for k, s in enumerate(spans):
    c, ws = s["clip"], WV[s["clip"]]; w0, w1 = ws[s["i"]], ws[s["j"]]
    prev_end = ws[s["i"] - 1]["end"] if s["i"] > 0 else 0.0
    next_start = ws[s["j"] + 1]["start"] if s["j"] + 1 < len(ws) else len(pcm(c)) / SR
    ra = region(c, w0["start"]) or (w0["start"], w0["end"])
    ug = ugroup(s["utt"]); ug_end = ugroup(s["thru"])[1] if s.get("thru") else ug[1]
    if not s.get("from_phrase"):                              # starts at the utterance start: use its VAD group start
        prev_g = max([b for a, b in VAD[c] if b <= ug[0] + 1e-6] or [0.0])
        st = max(ug[0] - PAD_IN, prev_g + 0.02)
    elif prev_end < ra[0] - 0.01:                                # first word opens its breath group
        st = max(ra[0] - PAD_IN, prev_end + 0.02, max([b for a, b in VAD[c] if b <= ra[0] + 1e-6] or [0.0]) + 0.02)
    else:                                                      # a dropped word right before it: cut in the gap
        gap = w0["start"] - prev_end
        st = quietest(c, prev_end, w0["start"]) if gap > 0 else w0["start"]
        if gap < MIN_GAP: flags.append(f"tight in-cut {c} {fmt(w0['start'])} (gap {gap * 1000:.0f} ms) before “{w0['w']}”")
    rb = region(c, w1["end"]) or (w1["start"], w1["end"])
    if s.get("note") == "end_at_clip_end":                     # the camera stopped mid-word: keep to the last frame
        en = len(pcm(c)) / SR
    elif not s.get("to_phrase"):                              # runs to the utterance end: use its VAD group end
        # (word alignment can place a last word early: "…about 133" ended 0.2 s before "133" was spoken)
        next_g = min([a for a, b in VAD[c] if a >= ug_end - 1e-6] or [len(pcm(c)) / SR + 1])
        en = min(ug_end + PAD_OUT, next_g - 0.02, len(pcm(c)) / SR)
    elif next_start > rb[1] + 0.01:
        en = min(rb[1] + PAD_OUT, next_start - 0.02, min([a for a, b in VAD[c] if a >= rb[1] - 1e-6 and a > rb[0]] or [1e9]) - 0.02)
    else:
        gap = next_start - w1["end"]
        en = quietest(c, w1["end"], next_start) if gap > 0 else w1["end"]
        if gap < MIN_GAP: flags.append(f"tight out-cut {c} {fmt(w1['end'])} (gap {gap * 1000:.0f} ms) after “{w1['w']}”")
    # wordless speech right before/after the piece (a breath-led onset, a word alignment put elsewhere): include it,
    # never clip it. A region holding a DROPPED word is never pulled in.
    dropped_mid = [(w["start"] + w["end"]) / 2 for k2, w in enumerate(ws) if not (s["i"] <= k2 <= s["j"])]
    wordless = lambda a, b: not any(a - 0.3 <= m <= b + 0.3 for m in dropped_mid)   # alignment can be ~0.2 s off
    for a, b in sorted(VAD[c], reverse=True):
        if b <= st + 0.02 and st - b < 0.6 and wordless(a, b): st = max(a - PAD_IN, prev_end + 0.02)
    for a, b in sorted(VAD[c]):
        if a >= en - 0.02 and a - en < 0.6 and wordless(a, b): en = min(b + PAD_OUT, next_start - 0.02, len(pcm(c)) / SR)
    # pauses inside: VAD silences ≥ PAUSE between the kept words
    kept_words = ws[s["i"]:s["j"] + 1]
    regs = [r for r in VAD[c] if r[1] > st and r[0] < en]
    cuts = []
    for (a1, b1), (a2, b2) in zip(regs, regs[1:]):
        if a2 - b1 >= PAUSE and not any(b1 < (w["start"] + w["end"]) / 2 < a2 for w in kept_words):
            cuts.append((b1 + KEEP_AFTER, a2 - KEEP_BEFORE))
    edges = [st] + [x for cpair in cuts for x in cpair] + [en]
    for q in range(0, len(edges), 2):
        txt = " ".join(w["w"] for w in kept_words if edges[q] - 0.05 <= w["start"] < edges[q + 1])
        pieces.append({"clip": c + ".MP4", "start": round(edges[q], 3), "end": round(edges[q + 1], 3), "transcript": txt,
                       "section": s["section"], "utt": s["utt"], "no_refine": True})

# overlap guard between consecutive pieces of one clip (never lay the same frames down twice)
for p, q in zip(pieces, pieces[1:]):
    if p["clip"] == q["clip"] and q["start"] < p["end"] and q["start"] > p["start"]:
        m = round((p["end"] + q["start"]) / 2, 3); p["end"] = q["start"] = m

# ---- VAD check: every speech region that holds a kept word is fully kept --------------------------------------------
kept = {}
for p in pieces: kept.setdefault(p["clip"][:5], []).append((p["start"], p["end"]))
def covered(c, a, b):
    return sum(max(0, min(b, y) - max(a, x)) for x, y in kept[c]) >= (b - a) - 0.01
bad = []
for s in spans:
    c, ws = s["clip"], WV[s["clip"]]
    for w in ws[s["i"]:s["j"] + 1]:
        r = region(c, (w["start"] + w["end"]) / 2)
        if r and not covered(c, *r):
            # allowed only when the region also holds a DROPPED word (a deliberate in-breath cut): then the kept word itself must be covered
            others = [x for x in ws if r[0] - 0.02 <= (x["start"] + x["end"]) / 2 <= r[1] + 0.02 and not (ws.index(x) >= s["i"] and ws.index(x) <= s["j"])]
            if not others or not covered(c, w["start"] - 0.03, w["end"] + 0.03):
                bad.append(f"{c} {fmt(r[0])}–{fmt(r[1])} speech partly removed around “{w['w']}”")
for c, segs_ in kept.items():
    for a, b in VAD[c]:
        if covered(c, a, b): continue
        near = any(abs(a - y) < 0.35 or abs(x - b) < 0.35 or (x < b and a < y) for x, y in segs_)
        has_dropped = any(a - 0.3 <= (w["start"] + w["end"]) / 2 <= b + 0.3 for w in WV[c])
        if near and not has_dropped: bad.append(f"{c} {fmt(a)}–{fmt(b)} wordless speech next to a kept piece is not kept")
bad = sorted(set(bad))

json.dump({"segments": pieces}, open(os.path.join(J, "cut", "cuts.vad.json"), "w"), indent=1)
tot = sum(p["end"] - p["start"] for p in pieces)
with open(os.path.join(J, "cut", "cut-check.md"), "w") as f:
    f.write(f"# Cut check — {len(spans)} picks → {len(pieces)} pieces, {fmt(tot)}\n\n")
    f.write(f"VAD check: {'✓ no kept speech region is partly removed' if not bad else '✗ ' + str(len(bad)) + ' problems'}\n\n")
    for b in bad: f.write(f"- ✗ {b}\n")
    f.write("\n## Tight cuts (inside one breath, word gap < 60 ms)\n" + ("".join(f"- {x}\n" for x in flags) or "none\n"))

# ---- removed parts (> 3 s) and dropped retakes -----------------------------------------------------------------------
kept_text = [(p["clip"][:5], p["start"], p["transcript"]) for p in pieces]
def similar_kept(text):
    best = (0, None)
    for c, t, kt in kept_text:
        r = difflib.SequenceMatcher(None, norm(text) if False else text.lower(), kt.lower()).find_longest_match(0, len(text), 0, len(kt))
        sc = r.size / max(12, len(text))
        if sc > best[0]: best = (sc, (c, t, kt))
    return best
rows, retakes = [], []
for c in WV:
    ws = WV[c]; keptw = set()
    for s in spans:
        if s["clip"] == c: keptw.update(range(s["i"], s["j"] + 1))
    run = []
    def flush():
        if not run: return
        a, b = ws[run[0]]["start"], ws[run[-1]]["end"]; text = " ".join(ws[i]["w"] for i in run)
        sc, m = similar_kept(text)
        kind = f"earlier take → kept: {m[0]} {fmt(m[1])} “{m[2][:90]}”" if sc >= 0.45 else ""
        r0 = reason(c, a, text); kind = r0 or kind
        if kind: retakes.append((c, a, b, text, kind))
        if b - a > 3.0: rows.append((c, a, b, text, kind))
    for i, w in enumerate(ws):
        if i in keptw: flush(); run = []
        else:
            if run and w["start"] - ws[run[-1]]["end"] > 2.5: flush(); run = []
            run.append(i)
    flush()
with open(os.path.join(J, "cut", "removed-parts.md"), "w") as f:
    f.write(f"# Removed parts longer than 3 s — {len(rows)} stretches (raw timestamps, clip m:ss)\n\n| # | clip | raw time | length | what was said | why removed |\n|---|---|---|---|---|---|\n")
    for n, (c, a, b, t, kind) in enumerate(sorted(rows), 1):
        f.write(f"| {n} | {c} | {fmt(a)}–{fmt(b)} | {b - a:.1f}s | {t} | {kind or 'NEEDS A REASON'} |\n")
# retakes, grouped by the line they're a take of (the kept take first, then every dropped take, short false starts too)
groups = {}
FILLER = re.compile(r"^(thank you( for watching)?|thanks for watching|um+|uh+|ahem|hmm+|no|so|okay|right|ah|oh|what|amen|the end|any|end|and|but|uh-huh|that's all)[.!?…]*$", re.I)
for c, a, b, t, kind in sorted(retakes):
    m = re.search(r"kept[,:]? \(?(.*)", kind) if kind else None
    if not m or "note to the editor" in kind or "rejects" in kind or "cue" in kind and "earlier" not in kind: continue
    if FILLER.match(t.strip()): continue                      # hallucinated filler / noise, not a take of anything
    key = re.sub(r"\)$", "", m.group(1)).strip()
    tm = re.search(r"(C03\d\d) (\d+):(\d+\.\d)", key)
    sec = int(tm.group(2)) * 60 + float(tm.group(3)) if tm else 0
    gk = next((k for k in groups if tm and k[0] == tm.group(1) and abs(k[1] - sec) <= 1.5), (tm.group(1), sec) if tm else key)
    lab = key[:key.index("”") + 1] if "”" in key else key
    g = groups.setdefault(gk, {"label": lab, "rows": []})
    if lab.endswith("…”") is False and g["label"].endswith("”") is False: g["label"] = lab
    g["rows"].append((c, a, b, t))
with open(os.path.join(J, "cut", "retakes-dropped.md"), "w") as f:
    nd = sum(len(v["rows"]) for v in groups.values())
    f.write(f"# Retakes dropped — {nd} dropped takes of {len(groups)} lines (the LAST clean take of each line is kept)\n\n")
    for k, (gk, g) in enumerate(sorted(groups.items(), key=lambda kv: (kv[1]["rows"][0][0], kv[1]["rows"][0][1])), 1):
        f.write(f"**{k}. KEPT {g['label']}**\n")
        for c, a, b, t in sorted(g["rows"]): f.write(f"- dropped {c} {fmt(a)}–{fmt(b)}: {t}\n")
        f.write("\n")
print(f"{len(spans)} picks → {len(pieces)} pieces, {fmt(tot)}; VAD check: {len(bad)} problems; {len(flags)} tight cuts; "
      f"{len(rows)} removed parts > 3 s; {sum(len(v['rows']) for v in groups.values())} retakes of {len(groups)} lines dropped")
