# /// script
# dependencies = ["numpy"]
# ///
"""disfluency.py <job> [verbatim.json] [edl.json] — Lance's rules 1–3 (2026-12-16), applied across the WHOLE cut:
  1 repeated starts: a line started more than once → keep only the last start that flows into the full sentence
  2 stutters: a word repeated back to back → keep it once
  3 jumbled parts: a sentence falls apart and he restarts → cut from the last clean word to where clean speech resumes
Reads the VERBATIM words of every kept piece (cut/verbatim.py), finds the removals, cuts each at the quietest point of
the word gap on both sides (never inside a kept word), and writes the new EDL + a report.
  → cut/cuts.disfl.json (EDL to splice, REFINE=0), cut/disfluency-report.md
Deliberate repetition is kept (WHITELIST); a first try that ends a full sentence (. ? !) is parallel structure, not a
restart ("Is it because…? Is it because…?"), so it's kept too."""
import json, os, re, subprocess, sys
import numpy as np
J = os.path.abspath(sys.argv[1]); SR = 16000
VB = json.load(open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(J, "cut", "verbatim.json")))["pieces"]
EDL = json.load(open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(J, "transcript", "cuts.json")))["segments"]
FILL = {"and", "so", "but", "like", "um", "uh", "or", "now", "okay", "yeah"}
WHITELIST = [("boom",), ("step",), ("ding",), ("you", "have", "to", "fail"), ("fail",), ("very",)]
norm = lambda w: re.sub(r"[^a-z0-9$%']", "", w.lower().replace("’", "'"))
terminal = lambda w: bool(re.search(r"[.?!]$", w)) and not w.endswith("...") and not w.endswith("…")
cutoff = lambda w: w.endswith("-") or w.endswith("—")
toks = []                                                  # timeline-ordered verbatim words
for pc in VB:
    for w in pc["words"]:
        if norm(w["w"]): toks.append({**w, "k": pc["k"], "n": norm(w["w"])})
N = len(toks); drop = set(); why = {}
def wl(seq): return any(tuple(seq[:len(x)]) == x for x in WHITELIST)
# rule 2: stutters (also catches "I- I")
for i in range(N - 1):
    a, b = toks[i], toks[i + 1]
    SK = [tuple(x) for x in (json.load(open(os.path.join(J, "cut", "disfl-decisions.json"))).get("stutter_keep", [])
                             if os.path.exists(os.path.join(J, "cut", "disfl-decisions.json")) else [])]
    if a["k"] == b["k"] and (a["n"] == b["n"] or (cutoff(a["w"]) and b["n"].startswith(a["n"]))) and b["start"] - a["end"] < 1.0 \
            and not wl([a["n"]]) and (a["k"], a["n"]) not in SK and (-1, a["n"]) not in SK and not terminal(a["w"]):
        drop.add(i); why.setdefault(i, "stutter")
# rules 1 + 3: a start said again shortly after → keep the last start. Precision first (2026-12-16 lesson: a plain
# n-gram repeat also matches parallel structure — "one for cleaning, one for painting", "creating the ad and creating the
# offer" — which must stay). A repeat is a RESTART only if the first try is a cut-off copy of the second (≥ 80 % of its
# words match the second, position by position) and doesn't finish a sentence, or its extra words are just fillers.
# Anything else is a CANDIDATE for review: cut/disfl-decisions.json {"<cut m:ss> <first words>": "cut"|"keep"}.
FILLW = {"uh", "um", "you", "know", "like", "i", "mean", "so", "and", "or"}
DEC = json.load(open(os.path.join(J, "cut", "disfl-decisions.json"))) if os.path.exists(os.path.join(J, "cut", "disfl-decisions.json")) else {}
TXT_DEC = {k.split(":", 1)[1]: v for k, v in DEC.items() if ":" in k and isinstance(v, str)}
cands = []
changed = True
while changed:
    changed = False
    live = [i for i in range(N) if i not in drop]
    for n in range(6, 1, -1):
        for x in range(len(live) - n):
            for y in range(x + n, min(len(live) - n + 1, x + n + 10)):
                A_ = [toks[live[x + q]]["n"] for q in range(n)]; B_ = [toks[live[y + q]]["n"] for q in range(n)]
                if A_ != B_ or wl(A_): continue
                span = live[x:y]
                if toks[span[-1]]["start"] - toks[span[0]]["start"] > 8: continue
                pc0 = VB[toks[span[0]]["k"]]
                if any(pc0["clip"] == c_ and a_ <= toks[span[0]]["start"] <= b_ for c_, a_, b_ in DEC.get("ignore_src", [])): continue
                first = [toks[i]["n"] for i in span]; second = [toks[i]["n"] for i in live[y:y + len(span)]]
                match = sum(1 for u, v in zip(first, second) if u == v) / len(first)
                ends_sentence = terminal(toks[span[-1]]["w"]) or any(terminal(toks[i]["w"]) for i in span[n - 1:-1])
                extra = first[n:]
                auto = (match >= 0.8 and not ends_sentence) or (extra and all(e in FILLW for e in extra) and not ends_sentence) \
                       or any(cutoff(toks[i]["w"]) for i in span)
                key = f"{toks[span[0]]['k']}:{' '.join(first[:4])}"
                d = DEC.get(key) or TXT_DEC.get(key.split(":", 1)[1])          # text-keyed fallback survives a re-cut
                if d == "keep" or (not auto and d != "cut"):
                    if key not in [c[0] for c in cands]: cands.append((key, span, live[y], match))
                    continue
                rm = list(span)
                p = live[x - 1] if x > 0 else None
                if p is not None and toks[p]["n"] in FILL and (x < 2 or terminal(toks[live[x - 2]]["w"])): rm.insert(0, p)
                for i in rm: drop.add(i); why.setdefault(i, f"restart ×{n}" + (" (reviewed)" if d == "cut" else ""))
                changed = True; break
            if changed: break
        if changed: break
for k_, phrase in DEC.get("manual", []):
    last = phrase.startswith("@"); pp = [norm(x) for x in phrase.lstrip("@").split()]; ids = [i for i in range(N) if toks[i]["k"] == k_]
    hits = [ids[q] for q in range(len(ids) - len(pp) + 1) if [toks[ids[q + r]]["n"] for r in range(len(pp))] == pp]
    hit = (hits[-1] if last else hits[0]) if hits else None          # "@phrase" = its last occurrence in the piece
    if hit is None: print(f"⚠ manual removal not found in piece {k_}: {phrase!r}"); continue
    for i in range(hit, hit + len(pp)): drop.add(i); why[i] = "jumble (reviewed)"
for i in range(N):
    if cutoff(toks[i]["w"]) and i not in drop: drop.add(i); why[i] = "cut-off word"
# group consecutive drops into removal spans (within one piece or across a piece boundary)
spans = []
for i in sorted(drop):
    if spans and spans[-1][-1] == i - 1: spans[-1].append(i)
    else: spans.append([i])
_pcm = {}
def pcm(c):
    if c not in _pcm:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(J, "raw", c), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                             capture_output=True).stdout
        _pcm[c] = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    return _pcm[c]
def quiet(c, a, b):
    if b - a < 0.012: return (a + b) / 2
    x = pcm(c)[int(a * SR):int(b * SR)]; e = np.convolve(x ** 2, np.ones(160) / 160, "valid")
    return a + (int(np.argmin(e)) + 80) / SR if len(e) else (a + b) / 2
cuts = {}                                                  # piece k → list of (remove_from, remove_to) in source s
rep = []
for sp in spans:
    f, l = toks[sp[0]], toks[sp[-1]]
    prv = toks[sp[0] - 1] if sp[0] > 0 else None; nxt = toks[sp[-1] + 1] if sp[-1] + 1 < N else None
    for k in sorted({toks[i]["k"] for i in sp}):
        pc = EDL[k]; c = pc["clip"]
        ins = [toks[i] for i in sp if toks[i]["k"] == k]
        a_lo = prv["end"] if prv and prv["k"] == k else pc["start"]
        a = quiet(c, max(a_lo, ins[0]["start"] - 0.25), ins[0]["start"]) if a_lo < ins[0]["start"] else ins[0]["start"]
        if not (prv and prv["k"] == k): a = pc["start"]
        b_hi = nxt["start"] if nxt and nxt["k"] == k else pc["end"]
        b = quiet(c, ins[-1]["end"], min(b_hi, ins[-1]["end"] + 0.25)) if b_hi > ins[-1]["end"] else ins[-1]["end"]
        if not (nxt and nxt["k"] == k): b = pc["end"]
        cuts.setdefault(k, []).append((round(a, 3), round(b, 3)))
    ctx_b = " ".join(t["w"] for t in toks[max(0, sp[0] - 6):sp[0]]); ctx_a = " ".join(t["w"] for t in toks[sp[-1] + 1:sp[-1] + 7])
    rep.append((f["k"], f["start"], " ".join(toks[i]["w"] for i in sp), why[sp[0]], ctx_b, ctx_a))
new = []
for k, pc in enumerate(EDL):
    parts = [(pc["start"], pc["end"])]
    for a, b in sorted(cuts.get(k, [])):
        nxtp = []
        for s, e in parts:
            if b <= s or a >= e: nxtp.append((s, e)); continue
            if a - s > 0.05: nxtp.append((s, a))
            if e - b > 0.05: nxtp.append((b, e))
        parts = nxtp
    for s, e in parts:
        new.append({**pc, "start": round(s, 3), "end": round(e, 3), "no_refine": True})
json.dump({"segments": new}, open(os.path.join(J, "cut", "cuts.disfl.json"), "w"), indent=1)
pos = {}; t = 0.0
for k, pc in enumerate(EDL): pos[k] = (t, pc["start"]); t += pc["end"] - pc["start"]
fmt = lambda s: f"{int(s // 60)}:{s % 60:04.1f}"
with open(os.path.join(J, "cut", "disfluency-report.md"), "w") as f:
    f.write(f"# Disfluency pass — {len(rep)} removals ({sum(len(s) for s in spans)} words)\n\n| cut time | rule | removed | …before | after… |\n|---|---|---|---|---|\n")
    for k, st, txt, r, b_, a_ in rep:
        f.write(f"| {fmt(pos[k][0] + st - pos[k][1])} | {r} | **{txt}** | …{b_} | {a_}… |\n")
with open(os.path.join(J, "cut", "disfluency-candidates.md"), "w") as f:
    f.write("# Repeats NOT auto-cut (parallel structure or unclear) — reviewed by hand in cut/disfl-decisions.json\n\n| key | match | text |\n|---|---|---|\n")
    for key, span, y, m in cands:
        f.write(f"| {key} | {m:.0%} | {' '.join(toks[i]['w'] for i in span)} **‖** {' '.join(t['w'] for t in toks[y:y + 8])} |\n")
print(f"{len(cands)} review candidates → cut/disfluency-candidates.md")
print(f"{len(rep)} removals ({sum(len(s) for s in spans)} words); {len(EDL)} → {len(new)} pieces, "
      f"{fmt(sum(p['end'] - p['start'] for p in new))} → cut/cuts.disfl.json + cut/disfluency-report.md")
