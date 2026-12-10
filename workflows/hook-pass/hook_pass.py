"""hook_pass.py — the optional organic-style hook pass (workflows/hook-pass/README.md).
  sentences <words.json | <job>.transcript.json> [--clip C0348] [--from 0] [--to 120]
        → every sentence with an id, clip, start/end (word-timed). Read these, classify the opening (Claude's judgement).
  check <hook.json>
        → validates the arrangement: context → lean → snapback, in that order, each from real words in the footage
          (ids + times), context on screen from frame 0; writes <hook.json dir>/hook-flags.json for the storyboard.
          Exit 1 if a part is missing (flagged with a re-record line) — never filled with invented speech.
  edl <hook.json> <cuts.json in> <cuts.json out>
        → rough-cut jobs: puts the hook segments first (in hook order, trimmed) and drops those words from later in the cut.
hook.json: {"source": "...", "parts": {"context": {"ids": [...], "trim": [s, e]?, "why": "..."} | {"missing": true, "rerecord": "..."},
            "lean": {...}, "snapback": {...}}, "on_screen": {"text": "...", "visual": "...", "from": 0}}"""
import json, sys, re, os

def load_words(p, clip=None):
    d = json.load(open(p))
    if "clips" in d:                                            # rough-cut words.json: {"clips": [{"clip", "words": [{w, start, end}]}]}
        for c in d["clips"]:
            if clip and not c["clip"].startswith(clip): continue
            for w in c["words"]:
                if w.get("start") is not None: yield c["clip"].split(".")[0], w["w"], w["start"], w["end"]
    else:                                                       # canonical transcript: {"words": [{word|w, start, end}]}
        for w in d.get("words", d.get("segments", [])):
            if w.get("start") is not None: yield "cut", w.get("w", w.get("word")), w["start"], w["end"]

def sentences(p, clip=None, t0=0.0, t1=1e9):
    out, cur = [], []
    for c, w, s, e in load_words(p, clip):
        if not (t0 <= s <= t1): continue
        if cur and c != cur[-1][0]: out.append(cur); cur = []
        cur.append((c, w, s, e))
        if re.search(r"[.?!]$", w): out.append(cur); cur = []
    if cur: out.append(cur)
    return [{"id": f"S{k:03d}", "clip": x[0][0], "start": round(x[0][2], 2), "end": round(x[-1][3], 2), "text": " ".join(w for _, w, _, _ in x)} for k, x in enumerate(out, 1)]

def check(hp):
    H = json.load(open(hp)); P = H.get("parts", {}); flags, errs, last = [], [], -1
    for k in ("context", "lean", "snapback"):
        p = P.get(k)
        if not p or p.get("missing"):
            line = (p or {}).get("rerecord")
            if not line: errs.append(f"{k}: missing and no re-record line suggested")
            flags.append({"part": k, "missing": True, "rerecord": line, "why": (p or {}).get("why", "")}); continue
        if not p.get("ids") or not p.get("times"): errs.append(f"{k}: must point at real sentence ids + word times (no invented lines)")
        t = p.get("order", 0)
        if t <= last: errs.append(f"{k}: out of order (context → lean → snapback)")
        last = t
    os_ = H.get("on_screen", {})
    if P.get("context") and not P["context"].get("missing") and not (os_.get("text") and os_.get("from", 1) == 0):
        errs.append("context must be on screen as text (+ visual) from frame 0")
    out = os.path.join(os.path.dirname(os.path.abspath(hp)), "hook-flags.json")
    json.dump({"source": H.get("source"), "flags": flags, "on_screen": os_}, open(out, "w"), indent=1)
    for f in flags: print(f"⚑ {f['part']} missing — re-record: “{f['rerecord']}”")
    for e in errs: print(f"✗ {e}")
    if not flags and not errs: print("✓ context → lean → snapback, all from the footage; context on screen from frame 0")
    print(f"→ {out}")
    return 1 if (flags or errs) else 0

def edl(hp, cin, cout):
    H = json.load(open(hp)); C = json.load(open(cin)); segs = C["segments"] if isinstance(C, dict) else C
    hook = []
    for k in ("context", "lean", "snapback"):
        p = H["parts"].get(k)
        if p and not p.get("missing"):
            for a, b in p["times"]: hook.append({"start": a, "end": b, "hook": k, "transcript": p.get("text", ""), **({"clip": p["clip"]} if p.get("clip") else {}), "no_refine": False})
    rest = []
    for s in segs:                                               # drop the hook's words from their old place
        pieces = [(s["start"], s["end"])]
        for h in hook:
            nxt = []
            same = not h.get("clip") or not s.get("clip") or s["clip"].split(".")[0] == h["clip"].split(".")[0]
            for a, b in pieces:
                if not same or h["end"] <= a or h["start"] >= b: nxt.append((a, b)); continue
                if a < h["start"] - 0.05: nxt.append((a, h["start"]))
                if h["end"] + 0.05 < b: nxt.append((h["end"], b))
            pieces = nxt
        rest += [{**s, "start": a, "end": b} for a, b in pieces if b - a > 0.5]   # < 0.5 s = the gap between hook parts
        for h in hook:                                         # name the hook's clip the way the cut list does (C0348 → C0348.MP4)
            if h.get("clip") and s.get("clip", "").split(".")[0] == h["clip"].split(".")[0]: h["clip"] = s["clip"]
    new = hook + rest
    json.dump({**C, "segments": new} if isinstance(C, dict) else new, open(cout, "w"), indent=1)
    print(f"{len(hook)} hook segments first, {len(rest)} after → {cout}")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "sentences":
        g = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
        for s in sentences(a[1], g("--clip", ""), g("--from", 0.0), g("--to", 1e9)): print(f"{s['id']} {s['clip']} {s['start']:8.2f}–{s['end']:8.2f}  {s['text']}")
    elif a[0] == "check": sys.exit(check(a[1]))
    elif a[0] == "edl": edl(a[1], a[2], a[3])
