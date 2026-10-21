# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
script-takes.py — script → best takes → an importable timeline. Works with FREE DaVinci Resolve:
nothing is installed into Resolve and no scripting API is used; the output is a plain FCPXML
(preferred) plus a CMX3600 EDL fallback that File ▸ Import ▸ Timeline reads.

The scripted-shoot entry path: a folder of raw takes + the lines you want, in order. Each line is
matched against every take where it was said, the cleanest read wins (no stumbles, no restarts,
fewest fillers), and the picks are shown for review BEFORE anything is exported.

  1. Transcribe once (the shared WhisperX transcript, word-level):
       bash .claude/skills/rough-cut/scripts/transcribe.sh projects/<job>
  2. Put the script in projects/<job>/script.txt (one line per line, in order; blank lines and
     lines starting with # are ignored), then match:
       uv run workflows/script-takes.py match projects/<job>
     → projects/<job>/takes/takes-plan.{json,md}. Review the .md. Override a pick with
       uv run workflows/script-takes.py pick projects/<job> <line> <letter>     (e.g. 3 b)
  3. After the picks are approved:
       uv run workflows/script-takes.py build projects/<job> --approved
     → projects/<job>/takes/<job>.fcpxml, <job>.edl, <job>.markers.edl

Scoring (lower = cleaner): missing/wrong script words, restart phrases ("let me start over"),
repeated words (stutters / false starts), filler words, stray extra words, mid-line gaps
> 0.6 s (hesitations, often an "um" Whisper didn't write down), WhisperX long-span words
(a collapsed repeat), cut-off words, and low-confidence audio. Ties go to the LATER take, the
same "last take is the warmest" convention the rough cut uses.

Honest limit: Whisper tends to clean up speech (drops some ums, smooths stutters), so a
"clean" score means clean on paper. The gap check catches most of what it hides; still,
listen to the picks before building.
"""
import argparse, json, os, re, subprocess, sys, urllib.parse
from datetime import datetime
from difflib import SequenceMatcher
from fractions import Fraction
from xml.etree import ElementTree as ET

# Windows pipes default to cp1252, which can't encode the ✓/⚠/→ glyphs below; no-op elsewhere.
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

# ── tunables ─────────────────────────────────────────────────────────────────
MIN_COVERAGE = 0.7      # a candidate must say at least this share of the line's words
PRE_ROLL = 0.12         # s of air kept before the first word (clamped to the previous word)
POST_ROLL = 0.25        # s kept after the last word (clamped to the next word)
GAP_FLAG = 0.6          # s of silence between two words inside a line = a hesitation
LONG_SPAN = 1.0         # s — WhisperX collapses a repeated word into one long entry
LOW_PROB = 0.3          # alignment confidence below this = mumbled / unsure
TIGHT_EDGE = 0.12       # s — less air than this to the neighbouring word = a risky cut point
STUMBLE_EDGE = 0.4      # s — a stutter/filler this close outside the read still crowds the cut

WEIGHTS = {             # penalty per occurrence
    "missing": 4, "wrong": 2, "restart": 6, "repeat": 4, "partial": 3,
    "filler": 2, "extra": 1, "gap": 1.5, "long_span": 3, "low_conf": 0.5,
    "edge": 2, "tight": 0.5,
}

HARD_FILLERS = {"um", "uh", "umm", "uhh", "uhm", "erm", "er", "ah", "ahh", "hmm", "mm", "mhm", "eh"}
SOFT_FILLERS = {"like", "so", "basically", "actually", "literally", "right", "okay", "ok",
                "yeah", "well", "just", "anyway", "kinda"}
FILLER_PAIRS = {("you", "know"), ("i", "mean"), ("sort", "of"), ("kind", "of")}
RESTART_PHRASES = [
    ("let", "me", "start", "over"), ("start", "over"), ("let", "me", "try", "that", "again"),
    ("try", "that", "again"), ("one", "more", "time"), ("take", "two"), ("from", "the", "top"),
    ("hold", "on"), ("sorry",), ("wait",), ("scratch", "that"), ("do", "that", "again"),
]

CONTRACTIONS = {
    "don't": "do not", "doesn't": "does not", "didn't": "did not", "can't": "can not",
    "cannot": "can not", "won't": "will not", "wouldn't": "would not", "shouldn't": "should not",
    "couldn't": "could not", "isn't": "is not", "aren't": "are not", "wasn't": "was not",
    "weren't": "were not", "haven't": "have not", "hasn't": "has not", "i'm": "i am",
    "you're": "you are", "we're": "we are", "they're": "they are", "it's": "it is",
    "that's": "that is", "there's": "there is", "what's": "what is", "here's": "here is",
    "let's": "let us", "i've": "i have", "you've": "you have", "we've": "we have",
    "they've": "they have", "i'll": "i will", "you'll": "you will", "we'll": "we will",
    "they'll": "they will", "it'll": "it will", "i'd": "i would", "you'd": "you would",
    "gonna": "going to", "wanna": "want to", "gotta": "got to",
}
NUMBERS = {str(i): w for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen twenty".split())}

STANDARD_FORMATS = {  # (w, h, fps) → FCP format name; anything else is RateUndefined
    (1920, 1080): "1080p", (3840, 2160): "2160p", (1280, 720): "720p", (4096, 2160): "4096x2160p",
}
FPS_NAMES = {Fraction(24000, 1001): "2398", Fraction(24): "24", Fraction(25): "25",
             Fraction(30000, 1001): "2997", Fraction(30): "30", Fraction(50): "50",
             Fraction(60000, 1001): "5994", Fraction(60): "60"}


# ── text normalisation ───────────────────────────────────────────────────────
def tokens_of(raw):
    """One transcript/script word → normalised tokens (+ whether it was cut off, e.g. 'th-')."""
    raw = raw.replace("’", "'").replace("‘", "'").strip()
    partial = bool(re.search(r"[A-Za-z]-$|[A-Za-z]—$|[A-Za-z]–$", raw))
    out = []
    for piece in re.split(r"[\s\-–—/]+", raw.lower()):
        piece = re.sub(r"^[^\w']+|[^\w']+$", "", piece).strip("'")
        piece = re.sub(r"[^\w']", "", piece)
        if not piece:
            continue
        piece = NUMBERS.get(piece, piece)
        out.extend(CONTRACTIONS.get(piece, piece).split())
    return out, partial


def same_word(a, b):
    if a == b:
        return True
    if len(a) >= 5 and len(b) >= 5 and SequenceMatcher(None, a, b).ratio() >= 0.85:
        return True  # colour/color, realise/realize
    return False


def clip_tokens(clip):
    """Flatten a clip's words into tokens that remember which word (and time) they came from."""
    toks = []
    for wi, w in enumerate(clip["words"]):
        parts, partial = tokens_of(w["w"])
        for p in parts:
            toks.append({"t": p, "wi": wi, "partial": partial})
    return toks


# ── alignment ────────────────────────────────────────────────────────────────
MATCH, SUB, DEL, INS = 2.0, -1.0, -2.0, -1.0


def fit_align(line, win):
    """Fitting alignment: the whole script line against any stretch of `win` (clip tokens).
    Returns (scores_at_end[j], traceback) where traceback(j) → list of ops."""
    n, m = len(line), len(win)
    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    P = [[0] * (m + 1) for _ in range(n + 1)]  # 0 start, 1 diag, 2 up (script word missing), 3 left (extra)
    for i in range(1, n + 1):
        D[i][0], P[i][0] = D[i - 1][0] + DEL, 2
    for i in range(1, n + 1):
        si = line[i - 1]
        Di, Dp, Pi = D[i], D[i - 1], P[i]
        for j in range(1, m + 1):
            diag = Dp[j - 1] + (MATCH if same_word(si, win[j - 1]["t"]) else SUB)
            up = Dp[j] + DEL
            left = Di[j - 1] + INS
            if diag >= up and diag >= left:
                Di[j], Pi[j] = diag, 1
            elif up >= left:
                Di[j], Pi[j] = up, 2
            else:
                Di[j], Pi[j] = left, 3

    def trace(j):
        ops, i = [], n
        while i > 0:
            p = P[i][j]
            if p == 1:
                kind = "match" if same_word(line[i - 1], win[j - 1]["t"]) else "wrong"
                ops.append((kind, i - 1, j - 1)); i -= 1; j -= 1
            elif p == 2:
                ops.append(("missing", i - 1, None)); i -= 1
            else:
                ops.append(("extra", None, j - 1)); j -= 1
        ops.reverse()
        return ops

    return D[n], trace


def windows_for(line, toks):
    """Only align around places where the line's words actually occur (fast on hour-long clips)."""
    vocab = set(line)
    hits = [k for k, t in enumerate(toks) if t["t"] in vocab]
    if not hits:
        return []
    reach = 2 * len(line) + 8
    spans, (a, b) = [], (max(0, hits[0] - reach), hits[0] + reach)
    for h in hits[1:]:
        lo, hi = max(0, h - reach), h + reach
        if lo <= b:
            b = max(b, hi)
        else:
            spans.append((a, b)); a, b = lo, hi
    spans.append((a, b))
    return [(a, min(b, len(toks))) for a, b in spans]


def find_candidates(line, clip, ci, toks, min_cov):
    found = []
    for a, b in windows_for(line, toks):
        win = toks[a:b]
        ends, trace = fit_align(line, win)
        for j in range(1, len(win) + 1):
            # local maxima of the end score only; neighbours are the same read
            if ends[j] <= 0 or (j > 1 and ends[j - 1] > ends[j]) or (j < len(win) and ends[j + 1] >= ends[j]):
                continue
            ops = trace(j)
            matched = sum(1 for o in ops if o[0] == "match")
            if matched / len(line) < min_cov:
                continue
            used = [a + o[2] for o in ops if o[2] is not None]
            # trim leading/trailing extras (the free ends never need them)
            while ops and ops[0][0] == "extra":
                ops.pop(0)
            while ops and ops[-1][0] == "extra":
                ops.pop()
            used = [a + o[2] for o in ops if o[2] is not None]
            if not used:
                continue
            found.append({"score": ends[j], "ops": [(k, si, None if wj is None else a + wj) for k, si, wj in ops],
                          "t0": used[0], "t1": used[-1]})
    # one candidate per read: overlapping spans collapse to the best score (ties → shorter = later start)
    found.sort(key=lambda c: (-c["score"], -(c["t0"])))
    keep = []
    for c in found:
        if all(c["t1"] < k["t0"] or c["t0"] > k["t1"] for k in keep):
            keep.append(c)
    return [describe(line, clip, ci, toks, c) for c in keep]


# ── judging a read ───────────────────────────────────────────────────────────
def describe(line, clip, ci, toks, c):
    words = clip["words"]
    ops = c["ops"]
    issues, counts = [], {k: 0 for k in WEIGHTS}

    def add(kind, text, n=1):
        counts[kind] += n
        issues.append(text)

    # an "um" sitting where a script word should be is a filler + a dropped word, not a misread
    ops = [("missing", si, None) if k == "wrong" and toks[wj]["t"] in HARD_FILLERS else (k, si, wj)
           for k, si, wj in ops] + [("extra", None, wj) for k, si, wj in ops
                                     if k == "wrong" and toks[wj]["t"] in HARD_FILLERS]
    ops.sort(key=lambda o: (o[2] if o[2] is not None else -1, o[1] if o[1] is not None else -1))
    missing = [line[si] for k, si, _ in ops if k == "missing"]
    if missing:
        add("missing", f"{len(missing)} script word(s) not said: {', '.join(repr(w) for w in missing)}", len(missing))
    wrong = [(line[si], toks[wj]["t"]) for k, si, wj in ops if k == "wrong"]
    if wrong:
        add("wrong", f"{len(wrong)} word(s) differ: " + ", ".join(f"{s!r}→{t!r}" for s, t in wrong), len(wrong))

    # classify the extra (unscripted) tokens inside the read
    extras = [(idx, wj) for idx, (k, _, wj) in enumerate(ops) if k == "extra"]
    extra_tok = [toks[wj]["t"] for _, wj in extras]
    seq = [toks[wj]["t"] for k, _, wj in ops if wj is not None]
    seq_pos = [wj for k, _, wj in ops if wj is not None]
    claimed = set()
    for phrase in RESTART_PHRASES:  # longest phrases first in the list
        L = len(phrase)
        for s in range(len(seq) - L + 1):
            span = set(seq_pos[s:s + L])
            if tuple(seq[s:s + L]) == phrase and not span & claimed and all(
                    wj in {e[1] for e in extras} for wj in seq_pos[s:s + L]):
                claimed |= span
                add("restart", f"restart ({' '.join(phrase)!r})")
    extra_set = [wj for _, wj in extras if wj not in claimed]
    k = 0
    while k < len(extra_set):
        wj = extra_set[k]
        t = toks[wj]["t"]
        nxt = toks[extra_set[k + 1]]["t"] if k + 1 < len(extra_set) and extra_set[k + 1] == wj + 1 else None
        if nxt and (t, nxt) in FILLER_PAIRS:
            add("filler", f"filler ({t} {nxt!s})"); k += 2; continue
        if t in HARD_FILLERS or t in SOFT_FILLERS:
            add("filler", f"filler ({t!r})")
        elif _is_repeat(wj, toks, ops):
            add("repeat", f"repeated word ({t!r}) — stumble / false start")
        else:
            add("extra", f"unscripted word ({t!r})")
        k += 1

    wi0, wi1 = toks[c["t0"]]["wi"], toks[c["t1"]]["wi"]
    span_words = words[wi0:wi1 + 1]
    for w in span_words:
        if w["end"] - w["start"] > LONG_SPAN:
            add("long_span", f"{w['w']!r} stretches {w['end'] - w['start']:.1f}s (likely a repeated/drawn-out word)")
    for a, b in zip(span_words, span_words[1:]):
        if b["start"] - a["end"] > GAP_FLAG:
            add("gap", f"{b['start'] - a['end']:.1f}s pause before {b['w']!r} (hesitation, or an 'um' Whisper dropped)")
    partials = sorted({toks[wj]["wi"] for wj in range(c["t0"], c["t1"] + 1) if toks[wj]["partial"]})
    for wi in partials:
        add("partial", f"cut-off word {words[wi]['w']!r}")
    # the read itself can be clean while the cut point sits right against a stumble
    for side, nb_i, edge_w in (("before", wi0 - 1, span_words[0]), ("after", wi1 + 1, span_words[-1])):
        if not 0 <= nb_i < len(words):
            continue
        nb = words[nb_i]
        gap = edge_w["start"] - nb["end"] if side == "before" else nb["start"] - edge_w["end"]
        nb_toks, nb_partial = tokens_of(nb["w"])
        edge_toks, _ = tokens_of(edge_w["w"])
        touching = edge_toks[0] if side == "before" else edge_toks[-1] if edge_toks else None
        if gap < STUMBLE_EDGE and nb_toks and touching and (
                nb_toks[-1 if side == "before" else 0] == touching
                or (nb_partial and touching.startswith(nb_toks[-1]))):
            add("edge", f"stutter right {side} the line ({nb['w']!r}, {gap:.2f}s away) — cut point is tight")
        elif gap < STUMBLE_EDGE and nb_toks and (nb_toks[0] in HARD_FILLERS or nb_partial):
            add("edge", f"{nb['w']!r} right {side} the line ({gap:.2f}s away) — cut point is tight")
        elif gap < TIGHT_EDGE:
            add("tight", f"no air {side} the line ({gap:.2f}s to {nb['w']!r}) — may need a manual trim")
    low = [w["w"] for w in span_words if w.get("prob", 1.0) < LOW_PROB]
    if low:
        add("low_conf", f"{len(low)} low-confidence word(s) (mumbled?): {', '.join(low[:4])}", len(low))

    penalty = round(sum(WEIGHTS[k] * v for k, v in counts.items()), 2)
    # in/out: a little air, never reaching into the neighbouring words
    prev_end = words[wi0 - 1]["end"] if wi0 > 0 else 0.0
    next_start = words[wi1 + 1]["start"] if wi1 + 1 < len(words) else clip.get("duration", words[wi1]["end"] + POST_ROLL)
    t_in = max(span_words[0]["start"] - PRE_ROLL, (prev_end + span_words[0]["start"]) / 2, 0.0)
    t_out = min(span_words[-1]["end"] + POST_ROLL, (span_words[-1]["end"] + next_start) / 2,
                clip.get("duration") or 1e9)
    return {
        "clip": clip["clip"], "path": clip.get("path"), "clip_index": ci,
        "said": " ".join(w["w"] for w in span_words),
        "first_word": round(span_words[0]["start"], 3), "last_word": round(span_words[-1]["end"], 3),
        "in": round(t_in, 3), "out": round(t_out, 3),
        "coverage": round(sum(1 for o in ops if o[0] == "match") / len(line), 3),
        "penalty": penalty, "counts": {k: v for k, v in counts.items() if v},
        "issues": issues,
    }


def _is_repeat(wj, toks, ops):
    """An unscripted token that echoes an adjacent word (or its start): 'the the', 'I- I', 'wh- what'."""
    t = toks[wj]["t"]
    for d in (1, 2, 3):
        for nb in (wj - d, wj + d):
            if 0 <= nb < len(toks):
                o = toks[nb]["t"]
                if o == t or (len(t) >= 1 and o.startswith(t) and toks[wj]["partial"]):
                    return True
    return False


# ── match / pick / report ────────────────────────────────────────────────────
def read_script(path):
    lines = []
    with open(path, encoding="utf-8") as f:
        for raw in f:
            s = raw.strip()
            if s and not s.startswith("#"):
                lines.append(s)
    return lines


def choose(cands):
    """Cleanest wins; ties → the later take (later clip, then later in the clip)."""
    if not cands:
        return None, "NOT FOUND in any take — re-check the wording, or it was never said"
    order = sorted(range(len(cands)), key=lambda k: (cands[k]["penalty"], -cands[k]["clip_index"], -cands[k]["first_word"]))
    best = order[0]
    b = cands[best]
    clean = [k for k in order if cands[k]["penalty"] == b["penalty"]]
    if b["penalty"] == 0:
        why = "clean read"
    else:
        why = "least-flawed read (" + "; ".join(b["issues"]) + ")"
    others = len(cands) - 1
    if len(clean) > 1:
        why += f"; tied with {len(clean) - 1} other equally clean read(s) — took the latest"
    elif others:
        runner = cands[order[1]]
        why += f"; beats {others} other read(s) (next best: {runner['clip']} @ {mmss(runner['first_word'])}, " \
               f"{'; '.join(runner['issues']) or 'clean'})"
    else:
        why += "; only read found"
    return best, why


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def letter(k):
    return chr(ord("a") + k) if k < 26 else f"#{k + 1}"


def write_report(job_dir, plan):
    out = []
    out.append(f"# Take picks — {plan['job']}\n")
    out.append(f"Script: `{os.path.relpath(plan['script'], job_dir)}` · {len(plan['lines'])} lines · "
               f"{plan['clip_count']} takes · generated {plan['created']}\n")
    status = "✅ approved" if plan.get("approved") else "⏳ awaiting review — nothing is exported until approved"
    out.append(f"**Status:** {status}\n")
    out.append("| # | Line | Pick | Why |\n|---|---|---|---|")
    for L in plan["lines"]:
        if L["pick"] is None:
            out.append(f"| {L['n']} | {L['text']} | — | ⚠ {L['why']} |")
            continue
        c = L["candidates"][L["pick"]]
        out.append(f"| {L['n']} | {L['text']} | **{letter(L['pick'])}** `{c['clip']}` "
                   f"{mmss(c['in'])}–{mmss(c['out'])} | {L['why']} |")
    out.append("\n## Every read found\n")
    out.append("Penalty 0 = clean on paper. Override with "
               "`uv run workflows/script-takes.py pick projects/<job> <line> <letter>`.\n")
    for L in plan["lines"]:
        out.append(f"### {L['n']}. {L['text']}\n")
        if not L["candidates"]:
            out.append("_No read found._\n")
            continue
        for k, c in enumerate(L["candidates"]):
            mark = "→" if k == L["pick"] else " "
            iss = "; ".join(c["issues"]) or "clean"
            out.append(f"- {mark} **{letter(k)}** `{c['clip']}` {mmss(c['first_word'])}–{mmss(c['last_word'])} "
                       f"· penalty {c['penalty']} · {iss}  \n  _“{c['said']}”_")
        out.append("")
    out.append("> Whisper tends to tidy speech (drops some ums, smooths stutters). Mid-line pauses are flagged "
               "because they often hide one — listen to the picks before approving.\n")
    path = os.path.join(job_dir, "takes", "takes-plan.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    return path


def load_plan(job_dir):
    path = os.path.join(job_dir, "takes", "takes-plan.json")
    if not os.path.exists(path):
        sys.exit(f"no plan at {path} — run `match` first")
    with open(path, encoding="utf-8") as f:
        return json.load(f), path


def save_plan(plan, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(plan, f, indent=2, ensure_ascii=False)


def cmd_match(args):
    job_dir = os.path.abspath(args.job)
    script = os.path.abspath(args.script or os.path.join(job_dir, "script.txt"))
    words_path = os.path.join(job_dir, "transcript", "words.json")
    if not os.path.exists(script):
        sys.exit(f"no script at {script} — one line per line, in order")
    if not os.path.exists(words_path):
        sys.exit(f"no transcript at {words_path} — run "
                 f"`bash .claude/skills/rough-cut/scripts/transcribe.sh {args.job}` first")
    with open(words_path, encoding="utf-8") as f:
        clips = sorted(json.load(f)["clips"], key=lambda c: c["clip"].lower())
    tok_cache = [clip_tokens(c) for c in clips]
    lines = []
    for n, text in enumerate(read_script(script), 1):
        line, _ = tokens_of(text)
        if not line:
            continue
        cands = []
        for ci, (clip, toks) in enumerate(zip(clips, tok_cache)):
            cands += find_candidates(line, clip, ci, toks, args.min_coverage)
        cands.sort(key=lambda c: (c["clip_index"], c["first_word"]))
        pick, why = choose(cands)
        lines.append({"n": n, "text": text, "pick": pick, "why": why, "overridden": False, "candidates": cands})
    plan = {"job": os.path.basename(job_dir), "script": script, "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "approved": False, "clip_count": len(clips), "lines": lines}
    os.makedirs(os.path.join(job_dir, "takes"), exist_ok=True)
    save_plan(plan, os.path.join(job_dir, "takes", "takes-plan.json"))
    md = write_report(job_dir, plan)
    print_summary(plan)
    print(f"\n→ {md}")


def print_summary(plan):
    for L in plan["lines"]:
        if L["pick"] is None:
            print(f"⚠ {L['n']:>2}. {L['text'][:60]!r}: {L['why']}")
            continue
        c = L["candidates"][L["pick"]]
        flag = "✓" if c["penalty"] == 0 else "~"
        print(f"{flag} {L['n']:>2}. {L['text'][:60]!r} → {letter(L['pick'])} {c['clip']} "
              f"{mmss(c['in'])}–{mmss(c['out'])}  [{len(L['candidates'])} read(s)] {L['why']}")


def cmd_pick(args):
    job_dir = os.path.abspath(args.job)
    plan, path = load_plan(job_dir)
    L = next((l for l in plan["lines"] if l["n"] == args.line), None)
    if L is None:
        sys.exit(f"no line {args.line}")
    k = ord(args.choice.lower()) - ord("a")
    if not 0 <= k < len(L["candidates"]):
        sys.exit(f"line {args.line} has reads a–{letter(len(L['candidates']) - 1)}")
    L["pick"], L["overridden"] = k, True
    c = L["candidates"][k]
    L["why"] = "your pick" + (f" ({'; '.join(c['issues'])})" if c["issues"] else " (clean read)")
    plan["approved"] = False  # a changed plan needs a fresh look
    save_plan(plan, path)
    write_report(job_dir, plan)
    print(f"line {args.line} → {letter(k)} {c['clip']} {mmss(c['in'])}–{mmss(c['out'])}")


# ── media probing ────────────────────────────────────────────────────────────
def probe(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                             capture_output=True, text=True, check=True, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit(f"ffprobe failed on {path}: {e}")
    d = json.loads(out)
    v = next((s for s in d["streams"] if s.get("codec_type") == "video"), None)
    a = next((s for s in d["streams"] if s.get("codec_type") == "audio"), None)
    if v is None:
        sys.exit(f"{path}: no video stream")
    rate = Fraction(v.get("r_frame_rate", "0/1"))
    avg = Fraction(v.get("avg_frame_rate", "0/1") or "0/1")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    rot = rot or int((v.get("tags") or {}).get("rotate", 0) or 0)
    if abs(rot) % 180 == 90:
        w, h = h, w
    tc = (v.get("tags") or {}).get("timecode") or (d["format"].get("tags") or {}).get("timecode")
    if tc is None:
        tc = next(((s.get("tags") or {}).get("timecode") for s in d["streams"] if (s.get("tags") or {}).get("timecode")), None)
    return {
        "fps": rate, "vfr": bool(avg) and abs(float(avg) - float(rate)) > 0.01, "width": w, "height": h,
        "duration": float(d["format"].get("duration") or v.get("duration") or 0),
        "timecode": tc, "audio_rate": int(a["sample_rate"]) if a else None,
        "audio_channels": int(a.get("channels", 2)) if a else 0,
    }


def tc_to_frames(tc, fps):
    """Source timecode → frame count (drop-frame aware) at the clip's own rate."""
    if not tc:
        return 0
    drop = ";" in tc or "." in tc
    h, m, s, f = (int(x) for x in re.split(r"[:;.]", tc))
    base = round(fps)
    frames = ((h * 60 + m) * 60 + s) * base + f
    if drop and base in (30, 60):
        d = 2 if base == 30 else 4
        total_min = h * 60 + m
        frames -= d * (total_min - total_min // 10)
    return frames


def frames_to_tc(frames, fps):
    base = round(fps)
    f = frames % base; s = frames // base
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}"


def rt(fr):
    """Fraction seconds → FCPXML rational time."""
    fr = Fraction(fr)
    return f"{fr.numerator}s" if fr.denominator == 1 else f"{fr.numerator}/{fr.denominator}s"


# ── build ────────────────────────────────────────────────────────────────────
def cmd_build(args):
    job_dir = os.path.abspath(args.job)
    plan, path = load_plan(job_dir)
    if args.approved and not plan.get("approved"):
        plan["approved"] = True
        save_plan(plan, path)
        write_report(job_dir, plan)
    if not plan.get("approved"):
        sys.exit("plan not approved — review takes/takes-plan.md, then re-run with --approved")
    missing = [L for L in plan["lines"] if L["pick"] is None]
    if missing and not args.skip_missing:
        sys.exit("lines with no read: " + ", ".join(str(L["n"]) for L in missing) +
                 " — fix the script/takes or pass --skip-missing")

    picks = [(L, L["candidates"][L["pick"]]) for L in plan["lines"] if L["pick"] is not None]
    media = {}
    for _, c in picks:
        p = c["path"]
        if not p or not os.path.exists(p):
            alt = os.path.join(job_dir, "raw", c["clip"])
            if os.path.exists(alt):
                p = c["path"] = alt
            else:
                sys.exit(f"media for {c['clip']} not found ({c['path']})")
        if p not in media:
            media[p] = probe(p)

    warnings = []
    rates = [media[c["path"]]["fps"] for _, c in picks]
    fps = Fraction(args.fps).limit_denominator(1001) if args.fps else max(set(rates), key=rates.count)
    first = media[picks[0][1]["path"]]
    width, height = (args.width or first["width"]), (args.height or first["height"])
    if len(set(rates)) > 1:
        warnings.append(f"takes have mixed frame rates ({', '.join(sorted({str(float(r)) for r in rates}))}); "
                        f"timeline is {float(fps):.3f}. The FCPXML conforms by time; the EDL will be off — use the FCPXML.")
    for p, m in media.items():
        if m["vfr"]:
            warnings.append(f"{os.path.basename(p)} looks variable-frame-rate (phone footage). If clips land a "
                            f"few frames early/late in Resolve, rebuild with --fps set to the rate Resolve shows "
                            f"for the clip (Clip Attributes / Media Pool 'FPS' column).")
    fd = 1 / fps  # timeline frame duration

    name = args.name or f"{plan['job']} — script assembly"
    out_dir = os.path.join(job_dir, "takes")
    base = os.path.join(out_dir, plan["job"])

    # timeline layout: every pick butt-joined, in script order, on the timeline frame grid
    events, rec = [], 0
    for L, c in picks:
        m = media[c["path"]]
        cfps = m["fps"]
        src_in = int(c["in"] * cfps)                       # floor → keep the pre-roll
        src_out = -int(-c["out"] * cfps)                   # ceil  → keep the tail
        src_out = min(src_out, int(m["duration"] * cfps))
        dur_tl = max(1, round((src_out - src_in) / cfps * fps))
        events.append({"L": L, "c": c, "m": m, "src_in": src_in, "src_out": src_out, "rec": rec, "dur": dur_tl})
        rec += dur_tl

    write_fcpxml(f"{base}.fcpxml", name, plan["job"], events, fps, width, height, media)
    write_edl(f"{base}.edl", name, events, fps)
    write_marker_edl(f"{base}.markers.edl", name, events, fps)

    total = rec / fps
    print(f"✓ {len(events)} lines · {int(total // 60)}:{float(total) % 60:04.1f} · "
          f"{float(fps):.3f} fps · {width}×{height}")
    for e in events:
        print(f"  {e['L']['n']:>2}. {frames_to_tc(e['rec'] + 3600 * round(fps), fps)}  {e['c']['clip']} "
              f"{mmss(e['src_in'] / e['m']['fps'])}–{mmss(e['src_out'] / e['m']['fps'])}  {e['L']['text'][:50]}")
    for w in warnings:
        print(f"⚠ {w}")
    print(f"\n→ {base}.fcpxml   (import this: File ▸ Import ▸ Timeline…)")
    print(f"→ {base}.edl      (fallback; then Timeline ▸ Import ▸ Timeline Markers from EDL ▸ {plan['job']}.markers.edl)")


def fcp_format_name(w, h, fps):
    key = STANDARD_FORMATS.get((w, h))
    r = FPS_NAMES.get(Fraction(fps))
    return f"FFVideoFormat{key}{r}" if key and r else "FFVideoFormatRateUndefined"


def write_fcpxml(path, name, job, events, fps, width, height, media):
    root = ET.Element("fcpxml", version="1.9")
    res = ET.SubElement(root, "resources")
    formats, assets, nid = {}, {}, [1]

    def new_id():
        i = f"r{nid[0]}"; nid[0] += 1; return i

    def fmt(fr, w, h):
        key = (fr, w, h)
        if key not in formats:
            formats[key] = new_id()
            ET.SubElement(res, "format", id=formats[key], name=fcp_format_name(w, h, fr),
                          frameDuration=rt(1 / fr), width=str(w), height=str(h))
        return formats[key]

    seq_fmt = fmt(fps, width, height)
    for p, m in media.items():
        aid = new_id()
        start = tc_to_frames(m["timecode"], m["fps"]) / m["fps"]
        dur = int(m["duration"] * m["fps"]) / m["fps"]
        attrs = {"id": aid, "name": os.path.splitext(os.path.basename(p))[0], "start": rt(start),
                 "duration": rt(dur), "hasVideo": "1", "format": fmt(m["fps"], m["width"], m["height"])}
        if m["audio_rate"]:
            attrs.update(hasAudio="1", audioSources="1", audioChannels=str(m["audio_channels"]),
                         audioRate=str(m["audio_rate"]))
        a = ET.SubElement(res, "asset", **attrs)
        ET.SubElement(a, "media-rep", kind="original-media",
                      src="file://" + urllib.parse.quote(os.path.abspath(p)))
        assets[p] = (aid, start)

    lib = ET.SubElement(root, "library")
    ev = ET.SubElement(lib, "event", name=job)
    proj = ET.SubElement(ev, "project", name=name)
    total = sum(e["dur"] for e in events)
    seq = ET.SubElement(proj, "sequence", format=seq_fmt, duration=rt(total / fps), tcStart="0s",
                        tcFormat="NDF", audioLayout="stereo", audioRate="48k")
    spine = ET.SubElement(seq, "spine")
    for e in events:
        aid, a_start = assets[e["c"]["path"]]
        cfps = e["m"]["fps"]
        clip_start = a_start + Fraction(e["src_in"]) / cfps
        ac = ET.SubElement(spine, "asset-clip", ref=aid, name=f"{e['L']['n']:02d} {e['c']['clip']}",
                           offset=rt(Fraction(e["rec"]) / fps), start=rt(clip_start),
                           duration=rt(Fraction(e["dur"]) / fps), format=fmt(cfps, e["m"]["width"], e["m"]["height"]),
                           tcFormat="NDF")
        # marker time is in the clip's own (source) time: first frame of the line
        ET.SubElement(ac, "marker", start=rt(clip_start), duration=rt(1 / fps),
                      value=f"{e['L']['n']:02d}. {e['L']['text']}",
                      note=f"{e['c']['clip']} @ {mmss(e['c']['first_word'])} · {e['L']['why']}")
    ET.indent(root)
    body = ET.tostring(root, encoding="unicode")
    with open(path, "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n\n' + body + "\n")


def _reel(clip):
    return re.sub(r"[^A-Za-z0-9_]", "_", os.path.splitext(clip)[0])[:32] or "AX"


def write_edl(path, name, events, fps):
    base = round(fps)
    rec0 = 3600 * base  # 01:00:00:00
    lines = [f"TITLE: {name}", "FCM: NON-DROP FRAME", ""]
    for k, e in enumerate(events, 1):
        m = e["m"]
        s0 = tc_to_frames(m["timecode"], m["fps"])
        # EDL is single-rate: source TC is counted at the timeline rate
        si = s0 + round(e["src_in"] / m["fps"] * fps)
        so = si + e["dur"]
        lines.append(f"{k:03d}  {_reel(e['c']['clip']):<8} AA/V  C        "
                     f"{frames_to_tc(si, fps)} {frames_to_tc(so, fps)} "
                     f"{frames_to_tc(rec0 + e['rec'], fps)} {frames_to_tc(rec0 + e['rec'] + e['dur'], fps)}")
        lines.append(f"* FROM CLIP NAME: {e['c']['clip']}")
        lines.append(f"* LINE {e['L']['n']:02d}: {e['L']['text']}")
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_marker_edl(path, name, events, fps):
    """Resolve's own marker-EDL shape (what it exports from Timeline ▸ Export ▸ Timeline Markers to EDL)."""
    base = round(fps)
    rec0 = 3600 * base
    lines = [f"TITLE: {name} markers", "FCM: NON-DROP FRAME", ""]
    for k, e in enumerate(events, 1):
        t = rec0 + e["rec"]
        label = f"{e['L']['n']:02d}. {e['L']['text']}".replace("|", "/")
        lines.append(f"{k:03d}  001      V     C        {frames_to_tc(t, fps)} {frames_to_tc(t + 1, fps)} "
                     f"{frames_to_tc(t, fps)} {frames_to_tc(t + 1, fps)}  ")
        lines.append(f" |C:ResolveColorBlue |M:{label} |D:1")
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


# ── cli ──────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("match", help="match script lines to takes, write takes/takes-plan.{json,md}")
    m.add_argument("job"); m.add_argument("--script", help="default: <job>/script.txt")
    m.add_argument("--min-coverage", type=float, default=MIN_COVERAGE)
    p = sub.add_parser("pick", help="override the pick for one line: pick <job> <line> <letter>")
    p.add_argument("job"); p.add_argument("line", type=int); p.add_argument("choice")
    b = sub.add_parser("build", help="export FCPXML + EDL from the approved plan")
    b.add_argument("job"); b.add_argument("--approved", action="store_true", help="mark the reviewed plan approved")
    b.add_argument("--fps", help="timeline rate, e.g. 30, 29.97, 24 (default: the takes' rate)")
    b.add_argument("--width", type=int); b.add_argument("--height", type=int)
    b.add_argument("--name", help="timeline name in Resolve")
    b.add_argument("--skip-missing", action="store_true", help="build without lines that were never said")
    s = sub.add_parser("show", help="reprint the current picks")
    s.add_argument("job")
    a = ap.parse_args()
    if a.cmd == "match":
        cmd_match(a)
    elif a.cmd == "pick":
        cmd_pick(a)
    elif a.cmd == "build":
        cmd_build(a)
    else:
        plan, _ = load_plan(os.path.abspath(a.job))
        print_summary(plan)


if __name__ == "__main__":
    main()
