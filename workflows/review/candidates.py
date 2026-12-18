# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""candidates.py — pass 1's candidate shorts, pinned to the pass-1 cut's own clock so the review player can show them next
to the cut and the user approves both in one review (user, 2026-12-18).

  uv run workflows/review/candidates.py <job> <picks.json>      → projects/<job>/review/shorts-candidates.json
  then:  review.py ship <job> <pass-1 render> --label "v1: pass 1 …" --shorts projects/<job>/review/shorts-candidates.json

picks.json (written by Claude from the pass-1 transcript, clipper-style: self-contained hook → payoff moments, 15–75 s):
  {"candidates": [{"title": "Leads aren't the problem", "start": "most owners think", "end": "that's the real leak",
                   "why": "clear claim + payoff, no setup needed"}, …]}
"start"/"end" are the exact first/last words of the short as said. They're found in the CUT's words (the long-form engine's
timeline for v2 jobs, else outputs/<job>.transcript.json), searched in order, so a phrase said twice resolves to the next
occurrence after the previous candidate's start. Every candidate gets from/to in pass-1 seconds (−0.10 s / +0.25 s around
the words), its duration, and its first line as the hook. Out-of-range lengths are warned about, not dropped."""
import json, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

def words(J):
    if os.path.exists(os.path.join(J, "v2", "pieces.json")):                  # long-form engine job: its render clock
        sys.path.insert(0, os.path.join(REPO, "workflows", "longform")); argv = sys.argv; sys.argv = ["x"]
        import engine; sys.argv = argv
        return [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in engine.Ctx(J).words()]
    tj = [f for f in os.listdir(os.path.join(J, "outputs")) if f.endswith(".transcript.json")] if os.path.isdir(os.path.join(J, "outputs")) else []
    if not tj: sys.exit(f"candidates: no cut transcript in {J} (outputs/*.transcript.json or v2/pieces.json)")
    return [{"w": w["text"], "s": w["start"], "e": w["end"]} for w in json.load(open(os.path.join(J, "outputs", tj[0])))["words"]]

def find(W, phrase, after, last=False):
    p = [norm(x) for x in phrase.split() if norm(x)]
    T = [norm(w["w"]) for w in W]
    for i in range(after, len(W) - len(p) + 1):
        if T[i:i + len(p)] == p: return (i + len(p) - 1) if last else i
    return None

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    J = sys.argv[1] if os.path.isdir(sys.argv[1]) else os.path.join(REPO, "projects", sys.argv[1])
    W = [w for w in words(J) if norm(w["w"])]
    picks = json.load(open(sys.argv[2]))["candidates"]; out, bad, cursor = [], [], 0
    for k, c in enumerate(picks, 1):
        i = find(W, c["start"], cursor)
        j = find(W, c["end"], i, last=True) if i is not None else None
        if i is None or j is None:
            bad.append(f"  ✗ {c.get('title')}: {'start' if i is None else 'end'} words not found in the cut: {c['start'] if i is None else c['end']!r}"); continue
        a, b = max(0.0, W[i]["s"] - 0.10), W[j]["e"] + 0.25
        hook = " ".join(w["w"] for w in W[i:j + 1])
        hook = re.split(r"(?<=[.?!])\s", hook)[0]; hook = " ".join(hook.split()[:16])
        out.append({"id": f"s{k}", "title": c["title"], "from": round(a, 2), "to": round(b, 2), "dur": round(b - a, 1),
                    "hook": hook, "why": c.get("why", ""), "start": c["start"], "end": c["end"]})
        cursor = i + 1
        warn = "  ⚠ under 15 s" if b - a < 15 else "  ⚠ over 75 s" if b - a > 75 else ""
        print(f"  s{k}  {int(a // 60)}:{a % 60:04.1f}–{int(b // 60)}:{b % 60:04.1f}  {b - a:5.1f}s  {c['title']}{warn}")
    if bad: print("\n".join(bad)); sys.exit("candidates: fix the words above (they must match the cut exactly) and re-run")
    os.makedirs(os.path.join(J, "review"), exist_ok=True)
    dst = os.path.join(J, "review", "shorts-candidates.json"); json.dump({"candidates": out}, open(dst, "w"), indent=1)
    print(f"→ {dst}: {len(out)} candidate shorts")
