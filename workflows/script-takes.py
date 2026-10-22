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
        nb_start, nb_end = nb["start"], nb["end"]
        if nb_end - nb_start > LONG_SPAN:  # long-span neighbour: its edge is fake (see pad_span)
            nb_start, nb_end = nb_end - 0.5, nb_start + 0.5
        gap = edge_w["start"] - nb_end if side == "before" else nb_start - edge_w["end"]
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
    t_in, t_out = pad_span(words, wi0, wi1, clip.get("duration"))
    return {
        "clip": clip["clip"], "path": clip.get("path"), "clip_index": ci,
        "said": " ".join(w["w"] for w in span_words),
        "first_word": round(span_words[0]["start"], 3), "last_word": round(span_words[-1]["end"], 3),
        "in": round(t_in, 3), "out": round(t_out, 3),
        "coverage": round(sum(1 for o in ops if o[0] == "match") / len(line), 3),
        "penalty": penalty, "counts": {k: v for k, v in counts.items() if v},
        "issues": issues,
    }


def pad_span(words, wi0, wi1, duration=None):
    """In/out for words[wi0..wi1]: a little air, never reaching into the neighbouring words."""
    first, last = words[wi0], words[wi1]
    prev_end = words[wi0 - 1]["end"] if wi0 > 0 else 0.0
    next_start = words[wi1 + 1]["start"] if wi1 + 1 < len(words) else (duration or last["end"] + POST_ROLL)
    # A WhisperX long-span neighbour ("That's" 2.2 s) has a fake edge: the real word sits near its
    # far end (measured on this job: the producer's "That's good" started 2 s after Whisper said).
    # Trusting it clamps the cut onto our own word's decay, so only trust its last half-second.
    if wi0 > 0 and prev_end - words[wi0 - 1]["start"] > LONG_SPAN:
        prev_end = words[wi0 - 1]["start"] + 0.5
    if wi1 + 1 < len(words) and words[wi1 + 1]["end"] - next_start > LONG_SPAN:
        next_start = words[wi1 + 1]["end"] - 0.5
    t_in = max(first["start"] - PRE_ROLL, (prev_end + first["start"]) / 2, 0.0)
    t_out = min(last["end"] + POST_ROLL, (last["end"] + next_start) / 2, duration or 1e9)
    return t_in, t_out


def inspect_span(words, wi0, wi1):
    """Listen-for flags inside a hand-timed take (no script to align against)."""
    issues = []
    span = words[wi0:wi1 + 1]
    for w in span:
        t, partial = tokens_of(w["w"])
        if t and t[0] in HARD_FILLERS:
            issues.append(f"filler {w['w']!r} @ {mmss(w['start'])}")
        if partial:
            issues.append(f"cut-off word {w['w']!r} @ {mmss(w['start'])}")
        if w["end"] - w["start"] > LONG_SPAN:
            issues.append(f"{w['w']!r} stretches {w['end'] - w['start']:.1f}s @ {mmss(w['start'])} (possible hidden repeat/restart)")
    for a, b in zip(span, span[1:]):
        ta, tb = tokens_of(a["w"])[0], tokens_of(b["w"])[0]
        if ta and tb and ta[-1] == tb[0] and ta[-1] not in {"that", "had"}:
            issues.append(f"repeated word {a['w']!r} {b['w']!r} @ {mmss(a['start'])}")
        if b["start"] - a["end"] > GAP_FLAG:
            issues.append(f"{b['start'] - a['end']:.1f}s pause before {b['w']!r} @ {mmss(b['start'])}")
    return issues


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
def parse_t(v):
    """'m:ss.s' or seconds → seconds."""
    if isinstance(v, (int, float)):
        return float(v)
    parts = [float(x) for x in str(v).split(":")]
    t = 0.0
    for x in parts:
        t = t * 60 + x
    return t


def load_words(job_dir):
    with open(os.path.join(job_dir, "transcript", "words.json"), encoding="utf-8") as f:
        return {c["clip"]: c for c in json.load(f)["clips"]}


def resolve_items(job_dir, plan, spec):
    """Spec items → uniform {label, clip, path, in, out, first_word, marker, note, issues}."""
    clips = load_words(job_dir)
    lines = {L["n"]: L for L in plan["lines"]} if plan else {}
    out = []
    for it in spec["items"]:
        if "line" in it:
            L = lines.get(it["line"])
            if L is None or L["pick"] is None:
                sys.exit(f"spec item line {it['line']}: no such line, or it has no pick")
            c = L["candidates"][L["pick"]]
            label = it.get("label", f"{L['n']:02d}. {L['text']}")
            c_in = parse_t(it["in_at"]) if "in_at" in it else c["in"]
            c_out = parse_t(it["out_at"]) if "out_at" in it else c["out"]
            out.append({"label": label, "clip": c["clip"], "path": c["path"], "in": c_in, "out": c_out,
                        "first_word": c["first_word"], "said": c["said"], "issues": c["issues"],
                        "marker": it.get("marker", label), "note": f"{c['clip']} @ {mmss(c['first_word'])} · {L['why']}"})
            continue
        clip = it["clip"] if it["clip"].lower().endswith((".mp4", ".mov", ".mxf", ".mkv", ".m4v")) else it["clip"] + ".MP4"
        if clip not in clips:
            sys.exit(f"spec item {it.get('label')!r}: {clip} is not in the transcript")
        ws = clips[clip]["words"]
        t0, t1 = parse_t(it["from"]), parse_t(it["to"])
        if it.get("exact"):
            # measured cut points used verbatim (e.g. a restart Whisper merged into one word)
            label = it.get("label") or f"{clip} {it['from']}"
            out.append({"label": label, "clip": clip, "path": clips[clip].get("path"), "in": t0, "out": t1,
                        "first_word": t0, "said": it.get("said", ""), "issues": [],
                        "marker": it.get("marker", label), "note": it.get("note", f"{clip} {mmss(t0)} (exact cut)")})
            continue
        # hand-picked times land mid-word: keep every word that STARTS inside the range, so a
        # sentence's last word is never clipped just because it ends a few frames after "to"
        idx = [k for k, w in enumerate(ws) if t0 - 0.15 <= w["start"] <= t1]
        if not idx:
            sys.exit(f"spec item {it.get('label')!r}: no words between {it['from']} and {it['to']} in {clip}")
        wi0, wi1 = idx[0], idx[-1]
        t_in, t_out = pad_span(ws, wi0, wi1, clips[clip].get("duration"))
        t_in = parse_t(it["in_at"]) if "in_at" in it else t_in      # measured overrides
        t_out = parse_t(it["out_at"]) if "out_at" in it else t_out
        label = it.get("label") or f"{clip} {it['from']}"
        out.append({"label": label, "clip": clip, "path": clips[clip].get("path"), "in": round(t_in, 3),
                    "out": round(t_out, 3), "first_word": ws[wi0]["start"],
                    "said": " ".join(w["w"] for w in ws[wi0:wi1 + 1]), "issues": inspect_span(ws, wi0, wi1),
                    "marker": it.get("marker", label), "note": it.get("note", f"{clip} {mmss(ws[wi0]['start'])}")})
    return out


def find_media(job_dir, item):
    p = item["path"]
    if not p or not os.path.exists(p):
        alt = os.path.join(job_dir, "raw", item["clip"])
        if not os.path.exists(alt):
            sys.exit(f"media for {item['clip']} not found ({item['path']})")
        p = alt
    return os.path.abspath(p)


def speech_db(path, t0, t1):
    """Speech loudness (louder half of 20 ms frames) between t0 and t1 — for join level checks."""
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(t0, 0):.3f}", "-t", f"{max(t1 - t0, 0.05):.3f}",
                              "-i", path, "-map", "0:a:0", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                             capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    import array, math
    a = array.array("h"); a.frombytes(raw[: len(raw) // 2 * 2])
    fr = sorted(sum(x * x for x in a[k:k + 320]) / 320 for k in range(0, len(a) - 320, 320))
    if not fr:
        return None
    top = fr[len(fr) // 2:]
    return 10 * math.log10(sum(top) / len(top) / 32768 ** 2 + 1e-12)


def cmd_build(args):
    job_dir = os.path.abspath(args.job)
    plan, path = load_plan(job_dir)
    spec, spec_path = None, None
    if args.edit:
        spec_path = os.path.abspath(args.edit)
        with open(spec_path, encoding="utf-8") as f:
            spec = json.load(f)

    if not args.dry_run:
        if args.approved:
            if not plan.get("approved"):
                plan["approved"] = True
                save_plan(plan, path)
                write_report(job_dir, plan)
            if spec is not None and not spec.get("approved"):
                spec["approved"] = True
                with open(spec_path, "w", encoding="utf-8") as f:
                    json.dump(spec, f, indent=2, ensure_ascii=False)
        if not plan.get("approved") or (spec is not None and not spec.get("approved")):
            sys.exit("not approved — review the picks (build --dry-run shows them), then re-run with --approved")

    if spec is None:
        missing = [L for L in plan["lines"] if L["pick"] is None]
        if missing and not args.skip_missing:
            sys.exit("lines with no read: " + ", ".join(str(L["n"]) for L in missing) +
                     " — fix the script/takes or pass --skip-missing")
        spec = {"items": [{"line": L["n"]} for L in plan["lines"] if L["pick"] is not None]}
    items = resolve_items(job_dir, plan, spec)

    media = {}
    for it in items:
        it["path"] = find_media(job_dir, it)
        if it["path"] not in media:
            media[it["path"]] = probe(it["path"])

    warnings = []
    rates = [media[it["path"]]["fps"] for it in items]
    fps = Fraction(args.fps).limit_denominator(1001) if args.fps else max(set(rates), key=rates.count)
    first = media[items[0]["path"]]
    width, height = (args.width or first["width"]), (args.height or first["height"])
    if len(set(rates)) > 1:
        warnings.append(f"takes have mixed frame rates ({', '.join(sorted({str(float(r)) for r in rates}))}); "
                        f"timeline is {float(fps):.3f}. The FCPXML conforms by time; the EDL will be off — use the FCPXML.")
    for p, m in media.items():
        if m["vfr"]:
            warnings.append(f"{os.path.basename(p)} looks variable-frame-rate (phone footage). If clips land a "
                            f"few frames early/late in Resolve, rebuild with --fps set to the rate Resolve shows "
                            f"for the clip (Clip Attributes / Media Pool 'FPS' column).")

    name = args.name or spec.get("name") or f"{plan['job']} — script assembly"
    stem = spec.get("output") or plan["job"]
    base = os.path.join(job_dir, "takes", stem)
    gap = round(float(spec.get("gap", 0)) * fps)

    # timeline layout on the timeline frame grid; optional gaps between items (selects reels)
    events, rec = [], 0
    for k, it in enumerate(items):
        if k and gap:
            events.append({"gap": True, "rec": rec, "dur": gap}); rec += gap
        m = media[it["path"]]
        cfps = m["fps"]
        src_in = int(it["in"] * cfps)                      # floor → keep the pre-roll
        src_out = min(-int(-it["out"] * cfps), int(m["duration"] * cfps))  # ceil → keep the tail
        dur_tl = max(1, round((src_out - src_in) / cfps * fps))
        events.append({"it": it, "m": m, "src_in": src_in, "src_out": src_out, "rec": rec, "dur": dur_tl, "extra": []})
        rec += dur_tl

    # extra markers (on-screen text, end card): anchored to a source time inside an item, or the end
    clips_ev = [e for e in events if not e.get("gap")]
    for mk in spec.get("markers", []):
        if mk.get("at_end"):
            e = clips_ev[-1]
            d = float(mk.get("duration", 1))
            t_src = max(e["src_in"] / e["m"]["fps"], e["src_out"] / e["m"]["fps"] - d)
        else:
            e = next((x for x in clips_ev if x["it"]["label"] == mk["item"]), None)
            if e is None:
                sys.exit(f"marker {mk['text']!r}: no item labelled {mk['item']!r}")
            t_src = parse_t(mk["at"]) if "at" in mk else e["src_in"] / e["m"]["fps"] + float(mk.get("offset", 0))
            lo, hi = float(e["src_in"] / e["m"]["fps"]), float(e["src_out"] / e["m"]["fps"])
            t_src = min(max(t_src, lo), hi) if lo - 1e-6 <= t_src <= hi + 1e-6 else t_src
            if not lo <= t_src <= hi:
                sys.exit(f"marker {mk['text']!r} at {mmss(t_src)} is outside item {mk['item']!r} ({mmss(lo)}–{mmss(hi)})")
        e["extra"].append({"t_src": t_src, "text": mk["text"], "dur": float(mk.get("duration", 1)),
                           "color": mk.get("color", "Red"), "note": mk.get("note", "")})

    jm = spec.get("join_markers")
    if jm:
        add_join_markers(clips_ev, jm, fps, width, height, warnings)
    # Resolve keeps ONE marker per timeline frame (a second one on the same frame is lost on
    # import), so nudge any collision forward a frame at a time, staying inside the clip.
    for e in clips_ev:
        cf = e["m"]["fps"]
        taken = {0} if e["it"].get("marker") else set()
        for x in sorted(e["extra"], key=lambda x: x["t_src"]):
            f = round((x["t_src"] - e["src_in"] / cf) * fps)
            while f in taken and f < e["dur"] - 1:
                f += 1
            taken.add(f)
            x["t_src"] = e["src_in"] / cf + f / float(fps)

    report_layout(events, fps, width, height, name, warnings, args.dry_run)
    if args.dry_run:
        print("\n(dry run: nothing written)")
        return
    write_fcpxml(f"{base}.fcpxml", name, plan["job"], events, fps, width, height, media)
    write_edl(f"{base}.edl", name, events, fps)
    write_marker_edl(f"{base}.markers.edl", name, events, fps)
    print(f"\n→ {base}.fcpxml   (import this: File ▸ Import ▸ Timeline…)")
    print(f"→ {base}.edl      (fallback; then Timeline ▸ Import ▸ Timeline Markers from EDL ▸ {stem}.markers.edl)")


def face_center(path, t, width, height):
    """Face centre (x, y) in source pixels at time t, or None. Needs OpenCV (uv run --with opencv-python-headless)."""
    try:
        import cv2, numpy as np
    except ImportError:
        return None
    model = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "assets", "models", "face_detection_yunet_2023mar.onnx")
    w = 1920; h = round(height * w / width)
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", path, "-frames:v", "1",
                              "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                             capture_output=True, check=True, stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    img = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    det = cv2.FaceDetectorYN_create(model, "", (w, h), score_threshold=0.6)
    _, faces = det.detect(img)
    if faces is None or not len(faces):
        return None
    x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])[:4]
    k = width / w
    return (x + fw / 2) * k, (y + fh / 2) * k


def add_join_markers(clips_ev, jm, fps, width, height, warnings):
    """A marker on the first frame of every clip after the first. Alternate clips get a punch-in note
    with Resolve Inspector values that centre the face (clamped so no frame edge shows)."""
    zoom = float(jm.get("punch_in", 1.18))
    no_face = 0
    for k, e in enumerate(clips_ev[1:], 2):
        cf = e["m"]["fps"]
        t0 = e["src_in"] / cf
        if k % 2 == 0:
            fc = face_center(e["it"]["path"], (e["src_in"] + e["src_out"]) / 2 / cf, e["m"]["width"], e["m"]["height"])
            if fc:
                dx = max(-(zoom - 1) * width / 2, min((zoom - 1) * width / 2, (width / 2 - fc[0]) * zoom))
                dy = max(-(zoom - 1) * height / 2, min((zoom - 1) * height / 2, (fc[1] - height / 2) * zoom))
                how = f"Zoom {zoom:.2f}, Position X {dx:+.0f} Y {dy:+.0f} (face at {fc[0]:.0f},{fc[1]:.0f})"
            else:
                no_face += 1
                how = f"Zoom {zoom:.2f}, centre on Brent's face (face not measured)"
            text, note = f"JOIN {k - 1} · PUNCH IN {zoom * 100:.0f}%", f"{how}. Every other clip is punched in so joins read as cuts."
        else:
            text, note = f"JOIN {k - 1} · 100% (wide)", "Wide clip between punch-ins."
        e["extra"].append({"t_src": t0, "text": text, "dur": 1 / float(fps), "color": jm.get("color", "Green"), "note": note})
    if no_face:
        warnings.append(f"{no_face} punch-in marker(s) without a measured face position "
                        f"(run with: uv run --with opencv-python-headless workflows/script-takes.py …)")


def rec_tc(frames, fps):
    return frames_to_tc(frames + 3600 * round(fps), fps)


def report_layout(events, fps, width, height, name, warnings, joins):
    total = events[-1]["rec"] + events[-1]["dur"]
    secs = float(total / fps)
    clips_ev = [e for e in events if not e.get("gap")]
    print(f"{name}: {len(clips_ev)} clips · {int(secs // 60)}:{secs % 60:04.1f} · {float(fps):.3f} fps · {width}×{height}")
    for k, e in enumerate(events):
        if e.get("gap"):
            print(f"      {rec_tc(e['rec'], fps)}  — gap {float(e['dur'] / fps):.1f}s —")
            continue
        it, cf = e["it"], e["m"]["fps"]
        print(f"  {rec_tc(e['rec'], fps)}  {it['clip']} {mmss(e['src_in'] / cf)}–{mmss(e['src_out'] / cf)} "
              f"({float(e['dur'] / fps):.1f}s)  {it['label'][:70]}")
        for x in e["extra"]:
            at = e["rec"] + round((x["t_src"] - e["src_in"] / cf) * fps)
            print(f"        ◆ marker {rec_tc(at, fps)} ({x['dur']:.0f}s): {x['text']}"
                  + (f"  — {x['note']}" if x["text"].startswith("JOIN") and "PUNCH" in x["text"] else ""))
        for i in it["issues"]:
            print(f"        ⏸ {i}")
    if joins:
        print("\nJoins (listen to each):")
        prev = None
        for e in events:
            if e.get("gap"):
                prev = None
                continue
            if prev is not None:
                a, b = prev, e
                af, bf = a["m"]["fps"], b["m"]["fps"]
                a_out, b_in = a["src_out"] / af, b["src_in"] / bf
                cont = a["it"]["clip"] == b["it"]["clip"] and abs(a_out - b_in) < 0.05
                la = speech_db(a["it"]["path"], max(a["src_in"] / af, a_out - 1.5), a_out)
                lb = speech_db(b["it"]["path"], b_in, min(b["src_out"] / bf, b_in + 1.5))
                lvl = f"level {la:.1f} → {lb:.1f} dB" if la is not None and lb is not None else "level n/a"
                diff = f"  ⚠ {abs(la - lb):.1f} dB jump" if la is not None and lb is not None and abs(la - lb) >= 2 else ""
                kind = "continuous (same take)" if cont else (
                    f"same clip, {b_in - a_out:+.1f}s jump" if a["it"]["clip"] == b["it"]["clip"] else "different take")
                tail = " ".join(a["it"]["said"].split()[-3:])
                head = " ".join(b["it"]["said"].split()[:3])
                print(f"  {rec_tc(b['rec'], fps)}  “…{tail}” → “{head}…”  [{a['it']['clip']}→{b['it']['clip']}, {kind}; {lvl}{diff}]")
            prev = e
    for w in warnings:
        print(f"⚠ {w}")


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
    total = events[-1]["rec"] + events[-1]["dur"]
    seq = ET.SubElement(proj, "sequence", format=seq_fmt, duration=rt(Fraction(total) / fps), tcStart="0s",
                        tcFormat="NDF", audioLayout="stereo", audioRate="48k")
    spine = ET.SubElement(seq, "spine")
    for e in events:
        if e.get("gap"):
            ET.SubElement(spine, "gap", name="Gap", offset=rt(Fraction(e["rec"]) / fps),
                          duration=rt(Fraction(e["dur"]) / fps), start="3600s")
            continue
        it = e["it"]
        aid, a_start = assets[it["path"]]
        cfps = e["m"]["fps"]
        clip_start = a_start + Fraction(e["src_in"]) / cfps
        ac = ET.SubElement(spine, "asset-clip", ref=aid, name=f"{it['label'][:60]}",
                           offset=rt(Fraction(e["rec"]) / fps), start=rt(clip_start),
                           duration=rt(Fraction(e["dur"]) / fps), format=fmt(cfps, e["m"]["width"], e["m"]["height"]),
                           tcFormat="NDF")
        # marker times are in the clip's own (source) time
        if it.get("marker"):
            ET.SubElement(ac, "marker", start=rt(clip_start), duration=rt(1 / fps), value=it["marker"], note=it["note"])
        for x in e["extra"]:
            t = a_start + Fraction(round(x["t_src"] * cfps)) / cfps
            ET.SubElement(ac, "marker", start=rt(t), duration=rt(Fraction(round(x["dur"] * fps)) / fps),
                          value=x["text"], note=x["note"] or "on-screen text")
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
    k = 0
    for e in events:
        if e.get("gap"):
            continue
        k += 1
        m, it = e["m"], e["it"]
        s0 = tc_to_frames(m["timecode"], m["fps"])
        # EDL is single-rate: source TC is counted at the timeline rate
        si = s0 + round(e["src_in"] / m["fps"] * fps)
        so = si + e["dur"]
        lines.append(f"{k:03d}  {_reel(it['clip']):<8} AA/V  C        "
                     f"{frames_to_tc(si, fps)} {frames_to_tc(so, fps)} "
                     f"{frames_to_tc(rec0 + e['rec'], fps)} {frames_to_tc(rec0 + e['rec'] + e['dur'], fps)}")
        lines.append(f"* FROM CLIP NAME: {it['clip']}")
        lines.append(f"* {it['label']}")
        lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def write_marker_edl(path, name, events, fps):
    """Resolve's own marker-EDL shape (what it exports from Timeline ▸ Export ▸ Timeline Markers to EDL)."""
    base = round(fps)
    rec0 = 3600 * base
    rows = []
    for e in events:
        if e.get("gap"):
            continue
        cf = e["m"]["fps"]
        if e["it"].get("marker"):
            rows.append((rec0 + e["rec"], "Blue", e["it"]["marker"], 1))
        for x in e["extra"]:
            at = rec0 + e["rec"] + round((x["t_src"] - e["src_in"] / cf) * fps)
            rows.append((at, x["color"], x["text"], max(1, round(x["dur"] * fps))))
    lines = [f"TITLE: {name} markers", "FCM: NON-DROP FRAME", ""]
    for k, (t, color, text, d) in enumerate(sorted(rows), 1):
        label = text.replace("|", "/")
        lines.append(f"{k:03d}  001      V     C        {frames_to_tc(t, fps)} {frames_to_tc(t + 1, fps)} "
                     f"{frames_to_tc(t, fps)} {frames_to_tc(t + 1, fps)}  ")
        lines.append(f" |C:ResolveColor{color} |M:{label} |D:{d}")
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
    b.add_argument("--edit", help="edit spec JSON: script lines + hand-timed takes + extra markers (see script-takes.md)")
    b.add_argument("--dry-run", action="store_true", help="print layout, runtime and joins; write nothing, no approval needed")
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
