# /// script
# requires-python = ">=3.10"
# dependencies = ["mlx-whisper", "numpy", "soundfile"]
# ///
"""preship.py — the audio/cut QC every render gets before review.py ship (user, 2026-12-18: catch clipped words, left-in
flubs and un-Auphonic'd audio BEFORE the user hears them; 14 of the first ~35 review notes were exactly these).

  uv run workflows/qc/preship.py <job> <render>        (job = projects/ path, e.g. sales-call-four-steps or …/clips/two-rooms)
  exit 0 = clean (or MEDIUM only), 1 = HIGH findings; report → projects/<job>/review/preship-<render>.md

Checks (it trusts neither the word timings nor speech detection: those are what the cutter used):
  HEARD    MLX Whisper on the RENDER's audio vs the planned words (the short's transcript.json, or the long-form's
           engine words). A planned word not heard, or an extra word heard, within 0.6 s of an edit point → HIGH (cuts
           clip and drop words exactly there); elsewhere → INFO (Whisper wording noise: "gonna", "et cetera").
           Same letters = same words ("18-year-olds" / "18 year olds").
  FLUBS    restart cues in the kept words ("scratch that", "let me redo", "start over", "one more time", "sorry"…) and a
           3+-word phrase repeated within 8 s → HIGH (a bad take left in).
  RAW      the voice's source log (voice_hybrid.py: v2/audio/<job>_voice-sources.json): raw camera audio ≥ 30 ms → HIGH
           ("not put through Auphonic": it echoes).
  EDGES    long-form only: workflows edge_scan.py (piece edges in speech, soft first/last words outside, speech in
           short removed gaps) → MEDIUM.
Fix what it finds, or ship anyway with review.py ship --accept-checks (the report is kept next to the review)."""
import difflib, hashlib, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
job, render = sys.argv[1], os.path.abspath(sys.argv[2])
JD = os.path.join(REPO, "projects", job) if not os.path.isdir(job) else os.path.abspath(job)
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("%", "percent"))
CUES = ["scratch that", "let me redo", "let's redo", "redo that", "let me do that again", "start over", "one more time",
        "let me try that again", "hold on", "wait wait", "sorry", "cut that", "take two", "from the top", "say that again"]
findings = []   # (severity, time, kind, text)
FUNC = set("a an and the to of in on at is was are were be been it its it's i i'm i've i'd we we'll we're you you're you've they they're "
           "he she that this those these there their then than so but or if can could will would should do does did have has had "
           "just not no yes yeah oh um uh like well gonna going got get".replace("'", "").split())

def heard(path):
    """MLX Whisper on the render's audio, cached by the file's content"""
    h = hashlib.sha256(open(path, "rb").read(1 << 24)).hexdigest()[:16]; cache = os.path.join(JD, "review", f".heard-{h}.json")
    if os.path.exists(cache): return json.load(open(cache))
    import mlx_whisper
    wav = cache.replace(".json", ".wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-map", "0:a", "-ac", "1", "-ar", "16000", wav], check=True)
    r = mlx_whisper.transcribe(wav, path_or_hf_repo="mlx-community/whisper-large-v3-mlx", word_timestamps=True, language="en",
                               condition_on_previous_text=False)
    os.remove(wav); out = [{"w": w["word"].strip(), "s": w["start"], "e": w["end"]} for s in r["segments"] for w in s["words"]]
    os.makedirs(os.path.dirname(cache), exist_ok=True); json.dump(out, open(cache, "w")); return out

# ---- the plan: words on the render's clock + every edit point
short_tj = [f for f in (os.listdir(os.path.join(JD, "outputs")) if os.path.isdir(os.path.join(JD, "outputs")) else [])
            if f.endswith(".transcript.json")]
if os.path.exists(os.path.join(JD, "v2", "pieces.json")):                     # long-form (engine job)
    sys.path.insert(0, os.path.join(REPO, "workflows", "longform")); argv = sys.argv; sys.argv = ["x"]
    import engine; sys.argv = argv
    E = engine.Ctx(JD); P = [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in E.words()]
    joins = [E.S(p) for p in E.ORDER[1:]]; kind = "long-form"
elif short_tj:                                                                 # a short (workflows/longform/shorts.py)
    d = json.load(open(os.path.join(JD, "outputs", short_tj[0])))
    P = [{"w": w["text"], "s": w["start"], "e": w["end"]} for w in d["words"]]
    rng = d.get("source", {}).get("ranges", []); joins, t = [], 0.0
    for a, b in rng[:-1]: t += b - a; joins.append(t)
    kind = "short"
else:
    sys.exit(f"preship: no plan found for {job} (no v2/pieces.json, no outputs/*.transcript.json)")
P = [w for w in P if norm(w["w"])]
near_join = lambda t: any(abs(t - j) <= 0.6 for j in joins) or t < 0.6 or (P and t > P[-1]["e"] - 0.6)

# ---- HEARD
H = [w for w in heard(render) if norm(w["w"])]
a, b = [norm(w["w"]) for w in P], [norm(w["w"]) for w in H]
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if op == "equal" or "".join(a[i1:i2]) == "".join(b[j1:j2]): continue
    t = P[i1]["s"] if i1 < len(P) else (H[j1]["s"] if j1 < len(H) else 0)
    planned, got = " ".join(w["w"] for w in P[i1:i2]), " ".join(w["w"] for w in H[j1:j2])
    sev = "HIGH" if near_join(t) else "INFO"
    pw = [norm(x) for x in planned.split() if norm(x)]
    if sev == "HIGH" and not pw: sev = "MEDIUM"           # an extra word heard at an edit: a leaked fragment, or speech the plan lacks
    elif sev == "HIGH" and all(x in FUNC for x in pw): sev = "INFO"   # can/could, we'll/will, is/was: transcription noise
    findings.append((sev, t, "heard", f"planned {planned!r} → heard {got!r}" + ("  (at an edit point)" if near_join(t) else "")))
# confirm every HIGH "heard" finding with an isolated listen (Whisper elides words across a join: "quickly / Either" →
# "quick either"): transcribe just the lead-in to that edit point, silence after it; heard in isolation → INFO
def isolated_ok(t, planned):
    import mlx_whisper
    j = min(joins + [P[-1]["e"] if P else t], key=lambda x: abs(x - t)) if (joins or P) else t
    end = j if j >= t else t + 0.6
    wav = os.path.join(JD, "review", ".iso.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{max(0, end - 3.0):.3f}", "-to", f"{end:.3f}", "-i", render,
                    "-map", "0:a", "-af", "apad=pad_dur=0.6", "-ac", "1", "-ar", "16000", wav], check=True)
    txt = mlx_whisper.transcribe(wav, path_or_hf_repo="mlx-community/whisper-large-v3-mlx", language="en", condition_on_previous_text=False)["text"]
    os.remove(wav); got = norm(txt)
    return all(norm(w) in got for w in planned.split() if norm(w))
for k, f in enumerate(findings):
    if f[0] == "HIGH" and f[2] == "heard":
        planned = re.search(r"planned '(.*?)' →", f[3]) or re.search(r'planned "(.*?)" →', f[3])
        if planned and planned.group(1).strip() and isolated_ok(f[1], planned.group(1)):
            findings[k] = ("INFO", f[1], "heard", f[3] + "  — confirmed complete by an isolated listen (Whisper merged it across the join)")
# ---- FLUBS
text = [norm(w["w"]) for w in P]
for i in range(len(P)):
    for c in CUES:
        cw = [norm(x) for x in c.split()]
        if text[i:i + len(cw)] == cw: findings.append(("HIGH", P[i]["s"], "flub", f"restart cue {c!r} kept: …{' '.join(w['w'] for w in P[max(0, i - 6):i + 6])}…"))
    for n in (5, 4, 3):
        g = text[i:i + n]
        if len(g) < n or sum(len(x) for x in g) < 10: continue
        for k in range(i + n, len(P) - n + 1):
            if P[k]["s"] - P[i]["s"] > 8: break
            if text[k:k + n] == g:
                findings.append(("MEDIUM", P[i]["s"], "flub", f"repeated phrase {' '.join(w['w'] for w in P[i:i + n])!r} at {P[i]['s']:.1f}s and {P[k]['s']:.1f}s: a retake left in, or emphasis? listen"))
                break
        else: continue
        break
# ---- RAW (un-Auphonic'd voice)
parent = JD.split("/clips/")[0]
src = os.path.join(parent, "v2", "audio", f"{os.path.basename(parent)}_voice-sources.json")
if os.path.exists(src):
    for r in json.load(open(src)).get("raw", []):
        if r["ms"] >= 30: findings.append(("HIGH", r.get("t", 0), "raw", f"{r['ms']:.0f} ms of raw camera audio in the voice ({r.get('piece', '')}): not through Auphonic, it echoes"))
# ---- EDGES (long-form)
if kind == "long-form":
    out = subprocess.run(["uv", "run", os.path.join(REPO, "presets", "styles", "nick-saraev-longform", "screen-share", "edge_scan.py"), JD],
                         capture_output=True, text=True, cwd=REPO).stdout
    for line in out.splitlines():
        m = re.match(r"\s+(\d+):(\d+\.\d+)\s+(\S.*)", line)
        if m: findings.append(("MEDIUM", int(m.group(1)) * 60 + float(m.group(2)), "edge", m.group(3).strip()))

# dedupe repeated-phrase hits that overlap
seen, F = set(), []
for f in sorted(findings, key=lambda x: (x[1], x[0])):
    k = (f[2], round(f[1]))
    if k in seen: continue
    seen.add(k); F.append(f)
fmt = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
hi = [f for f in F if f[0] == "HIGH"]; med = [f for f in F if f[0] == "MEDIUM"]; info = [f for f in F if f[0] == "INFO"]
rep = [f"# preship · {job} · {os.path.basename(render)}", "", f"{kind}: {len(P)} planned words, {len(H)} heard, {len(joins)} edit points",
       f"**{len(hi)} HIGH · {len(med)} MEDIUM · {len(info)} info**", ""]
for sev in ("HIGH", "MEDIUM", "INFO"):
    for f in [x for x in F if x[0] == sev]: rep.append(f"- **{sev}** {fmt(f[1])} [{f[2]}] {f[3]}")
os.makedirs(os.path.join(JD, "review"), exist_ok=True)
rp = os.path.join(JD, "review", f"preship-{os.path.splitext(os.path.basename(render))[0]}.md"); open(rp, "w").write("\n".join(rep) + "\n")
print("\n".join(rep[:4] + [r for r in rep[5:] if not r.startswith("- **INFO")][:40]))
print(f"report: {rp}")
sys.exit(1 if hi else 0)
