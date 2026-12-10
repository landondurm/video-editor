#!/usr/bin/env python3
"""batch.py [--inbox projects/_batch/raw] [--dry-run] — batch mode (workflows/batch/README.md). NEVER started by Claude unless
the user says so. Runs every clip in the inbox back to back with no questions, makes 3 variations of each (different hook
arrangement, captions, music) and STOPS AT THE STORYBOARD (no export, no Auphonic, nothing posted). A failing clip is logged
and skipped. Every automatic choice is logged with its reason in projects/<job>/batch-log.json; a summary goes to
projects/_batch/summary-<time>.md. Rules (RULES.md) are read first and listed in the log."""
import datetime, difflib, glob, hashlib, json, os, re, shutil, subprocess, sys, traceback
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RC = os.path.join(REPO, ".claude/skills/rough-cut/scripts")
a = sys.argv[1:]; INBOX = os.path.join(REPO, a[a.index("--inbox") + 1] if "--inbox" in a else "projects/_batch/raw"); DRY = "--dry-run" in a
MUSIC = sorted(f for f in glob.glob(os.path.join(REPO, "music", "*")) if f.lower().endswith((".mp3", ".wav", ".m4a", ".aac")))
STOP = set("a an the and or but if to of in on at for with is it its it's that this you your i i'm we our they he she be are was were do so as by from not no just than then there here what which who how um uh like okay ok yeah".split())
FILLERS = {"um", "uh", "erm", "uhh", "umm", "hmm", "mm"}
def sh(cmd, **k): r = subprocess.run(cmd, capture_output=True, text=True, **k); (r.returncode == 0) or (_ for _ in ()).throw(RuntimeError(f"{cmd[0]} failed: {(r.stderr or r.stdout)[-600:]}")); return r.stdout
def probe(f):
    j = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate,avg_frame_rate,color_transfer:stream_side_data=rotation", "-of", "json", f]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video"); rot = next((abs(int(sd.get("rotation", 0))) for sd in v.get("side_data_list", []) if "rotation" in sd), 0)
    w, h = (v["height"], v["width"]) if rot in (90, 270) else (v["width"], v["height"]); fr = lambda s: (lambda n, d: n / d if d else 0)(*map(int, s.split("/")))
    return {"duration": float(j["format"]["duration"]), "w": w, "h": h, "rotation": rot, "hdr": v.get("color_transfer") in ("arib-std-b67", "smpte2084"),
            "vfr": abs(fr(v["r_frame_rate"]) - fr(v["avg_frame_rate"])) > 0.05, "fps": fr(v["avg_frame_rate"])}
def sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
import importlib.util as _ilu
_sp = _ilu.spec_from_file_location("export_transcript", os.path.join(RC, "export-transcript.py")); ET = _ilu.module_from_spec(_sp); _sp.loader.exec_module(ET)
BRAND = ET.load_brand_terms(None)                                     # presets/brand-terms.json (RULES.md: brand spelling)
def brand_text(t):
    """The brand-terms list over a plain line of text ("First gen builds" → "FirstGen builds")."""
    return " ".join(w["text"] for w in ET.apply_brand_terms([{"text": x, "end": 0} for x in t.split()], BRAND)[0])

def kebab(words): return "-".join(re.sub(r"[^a-z0-9]", "", w.lower()) for w in words if re.sub(r"[^a-z0-9]", "", w.lower()))[:48] or "clip"

def sentences(words):
    """Split at end punctuation, and also at a pause ≥ 0.7 s or a confident change of voice: a region read on its own
    can come back unpunctuated ("…see anything first-gen builds…"), which once glued a hook, the producer's feed and
    two earlier takes into one sentence (batch test 4)."""
    out, cur = [], []
    for w in words:
        if cur:
            p = cur[-1]
            voice = (w.get("spk") and p.get("spk") and w["spk"] != p["spk"] and min(w.get("margin") or 0, p.get("margin") or 0) >= 0.3)
            if w["start"] - p["end"] >= 0.7 or voice: out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!]$", w["w"]): out.append(cur); cur = []
    if cur: out.append(cur)
    return out
DIRECTION = re.compile(r"\b(nope|do it again|one more time|again|ready|hold on|wait|sorry|feed (it|me)|say it again|go again|let me (try|do)|try (that|it) again|from the top|cut|okay|ok|yeah|is that (good|it|right)|i think so)\b", re.I)
VENV_PY = os.path.expanduser("~/.cache/video-editor/whisperx-venv/bin/python")
norm = lambda t: " ".join(w for w in re.sub(r"[^a-z0-9$% ]", " ", t.lower()).split() if w not in FILLERS)
sim = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio()

def chunk_transcribe(job, media, clip):
    """Re-transcribe the clip region by region (speech between ≥ 0.45 s silences, padded 0.2 s) with verify.py: every
    region is read on its own, so nothing is skipped and every word's time is local. In the first batch test WhisperX's
    long-file pass skipped the clip's last 15 s (the final complete take) and mis-timed another; this replaces it as the
    job's words.json (the long-file one is kept as words.longfile.json)."""
    # silence threshold from the clip's own level (camera mics sit far above −38 dB); then any region > 15 s is read in
    # 12 s chunks with 1.5 s overlap (WhisperX skipped a whole take inside a 55 s read; a 15 s read of it was clean)
    vd = subprocess.run(["ffmpeg", "-hide_banner", "-i", media, "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    mean = float((re.findall(r"mean_volume: (-?[\d.]+) dB", vd) or ["-30"])[-1]); thr = mean - 6
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", media, "-vn", "-af", f"silencedetect=noise={thr:.1f}dB:d=0.45", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", e)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", e)]
    dur = probe(media)["duration"]; edges = [0.0]
    for a_, b_ in zip(st, en + [dur] * (len(st) - len(en))): edges += [a_, b_]
    edges.append(dur); regions = []
    for i in range(0, len(edges) - 1, 2):
        a_, b_ = edges[i], edges[i + 1]
        if b_ - a_ <= 0.15: continue
        while b_ - a_ > 15: regions.append((a_, a_ + 12)); a_ += 10.5
        regions.append((a_, b_))
    vin = [{"id": f"r{k}", "path": media, "t0": max(0, a_ - 0.2), "t1": min(dur, b_ + 0.2)} for k, (a_, b_) in enumerate(regions)]
    f_in, f_out = f"/tmp/video-editor/{os.path.basename(job)}-regions-in.json", f"/tmp/video-editor/{os.path.basename(job)}-regions-out.json"
    json.dump(vin, open(f_in, "w")); sh([VENV_PY, os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify.py"), f_in, f_out])
    words = []
    for w in sorted((w for r in json.load(open(f_out)) for w in r["words"]), key=lambda w: w["s"]):
        if words and w["s"] < words[-1]["e"] - 0.05: continue           # a chunk overlap read twice → keep the first
        words.append(w)
    tdir = os.path.join(job, "transcript"); shutil.copy2(os.path.join(tdir, "words.json"), os.path.join(tdir, "words.longfile.json"))
    json.dump({"clips": [{"clip": clip, "words": [{"w": w["w"], "start": w["s"], "end": w["e"]} for w in words]}], "source": "batch chunked re-transcription (verify.py per speech region)"},
              open(os.path.join(tdir, "words.json"), "w"), indent=1)
    return len(regions), len(words)

def auto_cut(job, media, clip, words):
    """Rough cut without asking (user rules, 2026-12-09): (1) only the main speaker — the off-camera voice is dropped
    (speakers.py voice fingerprints; low-confidence calls flagged, never guessed silently); (2) direction talk ("Ready?",
    "Do it again", "Nope", "hold on"…) dropped; (3) every reading of the same line — retakes, false starts, a producer's
    feed — is ONE line: the LAST COMPLETE take is kept whole, words are never mixed across takes; (4) each kept take is
    re-transcribed on its own audio (verify.py): its words are checked and its start/end come from that, not from the
    long-file stamps; (5) a pause > 0.3 s inside a take becomes a cut. Anything uncertain keeps the best pick + a flag."""
    log, checks = [], []
    lab = [w for w in words if w.get("spk") and (w.get("margin") or 0) >= 0.3]
    dur = {}
    for w in lab: dur[w["spk"]] = dur.get(w["spk"], 0) + w["end"] - w["start"]
    main = max(dur, key=dur.get) if dur else None; log.append(f"main speaker {main} ({', '.join(f'{k} {v:.0f}s' for k, v in dur.items())})")
    S0 = sentences(words); SS = []
    for sn in S0:                                                     # "Hey, cleaners." + "Most website companies…" = one line
        if SS and len(SS[-1]) <= 3 and sn[0]["start"] - SS[-1][-1]["end"] < 0.35: SS[-1] = SS[-1] + sn
        else: SS.append(sn)
    cands = []
    for k, sn in enumerate(SS):
        t = " ".join(w["w"] for w in sn); vote = {}
        for w in sn:
            if w.get("spk"): vote[w["spk"]] = vote.get(w["spk"], 0) + (w["end"] - w["start"]) * max(0.05, w.get("margin") or 0)
        spk = max(vote, key=vote.get) if vote else None; conf = sum(w.get("margin") or 0 for w in sn) / len(sn)
        if main and spk and spk != main:
            if conf >= 0.3: log.append(f"off-camera voice dropped ({spk}, conf {conf:.2f}) {sn[0]['start']:.1f}s: “{t[:70]}”"); continue
            checks.append(f"{sn[0]['start']:.1f}s “{t[:70]}” — dropped as the other voice, but the call is low-confidence ({conf:.2f})"); log.append(f"dropped (low-confidence other voice) “{t[:60]}”"); continue
        if len(norm(t).split()) <= 8 and DIRECTION.search(t) and not re.search(r"\d|\$", t):
            log.append(f"direction / chatter dropped {sn[0]['start']:.1f}s: “{t}”"); continue
        if not norm(t): continue
        nxt = next((w["start"] for w in words if w["start"] >= sn[-1]["end"] - 1e-3 and w is not sn[-1]), None)
        closed = bool(re.search(r"[.?!]\s*$", t)) or nxt is None or nxt - sn[-1]["end"] >= 0.7   # ended on punctuation or a real pause
        cands.append({"i": k, "t": t, "n": norm(t), "start": sn[0]["start"], "end": sn[-1]["end"], "conf": conf, "closed": closed})
    groups = []                                                       # takes of one line, in time order
    for c in cands:
        g = next((g for g in reversed(groups) if c["start"] - g[-1]["end"] < 120 and (sim(c["n"], max(g, key=lambda x: len(x["n"]))["n"]) >= 0.6
                  or any(len(c["n"].split()) >= 2 and (x["n"].startswith(c["n"]) or c["n"].startswith(x["n"])) for x in g))), None)
        (g.append(c) if g else groups.append([c]))
    pre = lambda x, y: len(x["n"].split()) >= 2 and y["n"].startswith(x["n"]) and y["n"] != x["n"]
    for g in list(groups):                                            # a false start read before its line's first full
        h = next((h for h in groups if h is not g and h[0]["start"] > g[0]["start"] and h[0]["start"] - g[-1]["end"] < 120
                  and any(pre(x, y) for x in g for y in h)), None)    # reading sat alone (test 5): merge it into that line
        if h: h[:0] = g; groups.remove(g); log.append(f"false start {g[0]['start']:.1f}s “{g[0]['t'][:50]}” → a take of the later line")
    for g in list(groups):                                            # a 1–2 word scrap nobody repeats, no confident main voice:
        if len(g) == 1 and len(g[0]["n"].split()) <= 2 and not (main and g[0]["conf"] >= 0.3):   # not a line; drop + list it
            groups.remove(g); checks.append(f"{g[0]['start']:.1f}s “{g[0]['t']}” — dropped as a stray fragment (unsure who said it), check it")
            log.append(f"stray fragment dropped {g[0]['start']:.1f}s: “{g[0]['t']}”")
    for g in groups: g.sort(key=lambda x: x["start"])
    BAD = re.compile(r"\b(nope|no no|again|wait|hold on|sorry)\b", re.I)
    def cover(c, ref):
        m = difflib.SequenceMatcher(None, c["n"].split(), ref.split()); return sum(b.size for b in m.get_matching_blocks()) / max(1, len(ref.split()))
    lines = []
    for gi, g in enumerate(groups, 1):
        clean = [x for x in g if not BAD.search(x["t"])] or g
        ref = max(clean, key=lambda x: (len(x["n"].split()), x["start"]))["n"]          # the fullest clean reading
        ok = lambda c: cover(c, ref) >= 0.9 and not BAD.search(c["t"]) and c["closed"]
        picked = next((c for c in sorted(g, key=lambda x: -x["start"]) if ok(c)), None); line_flags = []
        if not picked:
            picked = max(clean, key=lambda x: (cover(x, ref), x["start"])); line_flags.append(f"no take reads as complete — best pick kept ({picked['start']:.1f}s), check it")
        if picked["conf"] < 0.3 and main: line_flags.append(f"speaker call on this take is low-confidence ({picked['conf']:.2f})")
        if len(g) > 1:
            log.append(f"line {gi}: {len(g)} readings → kept the take at {picked['start']:.1f}s; dropped " + ", ".join(f"{x['start']:.1f}s" + ("" if ok(x) else " (incomplete)") for x in g if x is not picked))
            last = max(g, key=lambda x: x["start"])
            if picked is not last: line_flags.append(f"the last reading ({last['start']:.1f}s) was incomplete, so the take at {picked['start']:.1f}s was kept")
        sw = [dict(w) for w in words if picked["start"] - 1e-3 <= w["start"] <= picked["end"] + 1e-3]
        long = [w for w in sw if w["end"] - w["start"] > 1.0]               # one stamp over a repeat + pause ("First… First
        if long and media:                                                  # gen…", test 5): re-read it alone, keep the LAST
            f_in, f_out = f"/tmp/video-editor/{os.path.basename(job)}-long-in.json", f"/tmp/video-editor/{os.path.basename(job)}-long-out.json"
            json.dump([{"id": str(k), "path": media, "t0": max(0, w["start"] - 0.2), "t1": w["end"] + 0.2} for k, w in enumerate(long)], open(f_in, "w"))
            sh([VENV_PY, os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify.py"), f_in, f_out])
            for r in json.load(open(f_out)):
                w = long[int(r["id"])]; hits = [x for x in r["words"] if norm(x["w"]) and norm(x["w"]) == norm(w["w"])]
                if hits:
                    if len(hits) > 1: log.append(f"line {gi}: “{w['w']}” said {len(hits)}× at {w['start']:.1f}s → kept the last ({hits[-1]['s']:.1f}s)")
                    w["start"], w["end"] = hits[-1]["s"], hits[-1]["e"]
                else: line_flags.append(f"“{w['w']}” at {w['start']:.1f}s runs {w['end'] - w['start']:.1f}s and a re-read couldn't place it — check this cut")
            if sw and sw[0]["start"] > picked["start"]: picked = {**picked, "start": sw[0]["start"]}
        segs, cur = [], []
        for w in sw:
            if cur and w["start"] - cur[-1]["end"] > 0.3: segs.append(cur); cur = []
            cur.append(w)
        if cur: segs.append(cur)
        lines.append({"id": f"L{gi:02d}", "text": picked["t"], "take_start": picked["start"], "flags": line_flags,
                      "segments": [{"clip": clip, "start": round(x[0]["start"], 3), "end": round(x[-1]["end"], 3), "transcript": " ".join(w["w"] for w in x), "line": f"L{gi:02d}"} for x in segs]})
    lines.sort(key=lambda L: L["take_start"])
    return lines, log, checks
def splice(job, cuts, tag):
    """splice.sh renders outputs/<job>.mp4 from /tmp/video-editor/<job>/cuts.json; variations keep their own copies."""
    name = os.path.basename(job); work = f"/tmp/video-editor/{name}"; os.makedirs(work, exist_ok=True)
    json.dump({"segments": cuts}, open(os.path.join(work, "cuts.json"), "w"), indent=1)
    sh(["bash", os.path.join(RC, "splice.sh"), job])
    vd = os.path.join(job, "variations", tag, "outputs"); os.makedirs(vd, exist_ok=True)
    shutil.copy2(os.path.join(job, "outputs", f"{name}.mp4"), os.path.join(vd, f"{tag}.mp4"))
    shutil.copy2(os.path.join(job, "outputs", f"{name}.transcript.json"), os.path.join(vd, f"{tag}.transcript.json"))
    shutil.copy2(os.path.join(job, "transcript", "cuts.json"), os.path.join(job, "variations", tag, "cuts.json"))
    v = os.path.join(vd, f"{tag}.mp4"); p = probe(v)
    if p["h"] > p["w"] and (p["w"], p["h"]) != (1080, 1920):           # short-form delivers 1080×1920 and every caption
        tmp = v + ".1080.mp4"                                           # preset is laid out for it (test 7: 4K phone clip)
        sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", v, "-vf", "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,"
            "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "copy", "-movflags", "+faststart", tmp])
        os.replace(tmp, v)
    return os.path.join(job, "variations", tag)

def canon_words(tj):
    d = json.load(open(tj)); ws = d.get("words") or [w for s in d.get("segments", []) for w in s.get("words", [])]
    return [{"w": (w.get("w") or w.get("word") or w.get("text") or "").strip(), "s": w["start"], "e": w["end"]} for w in ws if w.get("start") is not None and w.get("type", "word") == "word"]

def hook_variants(lines):
    """Three openings from what was actually said (no new lines, whole takes only): V1 as shot; V2 = the strongest 'lean'
    line (a number, a money figure, a superlative or a 'most/never/every' claim) moved first; V3 = the first question moved
    first (else the second-strongest lean line). Always flagged 'auto-chosen' in the storyboard for the user to judge."""
    def score(t): return 3 * bool(re.search(r"\$|\d", t)) + 2 * bool(re.search(r"\b(most|never|every|nobody|always|only|biggest|worst|best|secret|mistake)\b", t, re.I)) + bool(t.strip().endswith("?"))
    first = lines[: max(2, (len(lines) + 1) // 2)]; ranked = sorted(range(len(first)), key=lambda i: -score(first[i]["text"]))
    mv = lambda i: [lines[i]] + lines[:i] + lines[i + 1:]
    out = {"v1": (lines, "as shot")}
    if ranked and ranked[0] != 0 and score(first[ranked[0]]["text"]) > 0: out["v2"] = (mv(ranked[0]), f"lean line first: “{lines[ranked[0]]['text'][:70]}” (number/claim)")
    q = next((i for i, L in enumerate(first) if L["text"].strip().endswith("?") and i != 0), None)
    if q is not None: out["v3"] = (mv(q), f"question first: “{lines[q]['text'][:70]}”")
    elif len(ranked) > 1 and ranked[1] != 0 and score(first[ranked[1]]["text"]) > 0: out["v3"] = (mv(ranked[1]), f"second lean line first: “{lines[ranked[1]]['text'][:70]}”")
    for k in ("v2", "v3"): out.setdefault(k, (lines, "as shot (no other line qualified to lead — this variation differs in captions/music only)"))
    return out

FUNC = set("a an the and or but so to of in on at for with from by as than that which who your our my their his her its "
           "is are was were be been you we they i it this these those very just even".split())
def hook_copy(text, limit=60):
    """Hook card copy = a short version of the opening line that reads as a complete thought (RULES.md 2026-12-10):
    drop a greeting lead-in ("Hey cleaners,"), then the whole line if it fits, else the first clause (cut at a comma or
    before and/but/so/because/before/when/until/if/which, ≥ 4 words, not ending on a function word), with a full stop.
    Nothing fits → "" (no hook card; the storyboard flags it). Never cut mid-phrase."""
    t = re.sub(r"^(hey|hi|hello|yo|okay|ok|so|alright|listen)\b[^,.!?]{0,25}[,!]\s*", "", text.strip(), flags=re.I)
    t = t[:1].upper() + t[1:]
    done = lambda x: x.rstrip(" ,;:") + ("" if re.search(r"[.?!]$", x.rstrip(" ,;:")) else ".")
    if len(done(t)) <= limit and re.search(r"[.?!]$", t): return done(t)
    for m in re.finditer(r",|\s(?=(and|but|so|because|before|when|until|if|which)\b)", t, re.I):
        head = t[:m.start()].strip(); ws = head.split()
        if len(ws) >= 4 and ws[-1].lower().strip(",.") not in FUNC and len(done(head)) <= limit: return done(head)
    ok_end = t.split() and t.split()[-1].lower().strip(",.?!") not in FUNC
    return done(t) if len(done(t)) <= limit and ok_end else ""

def captions(vdir, tag, vertical, P):
    """V1 = the locked preset for the format; V2/V3 = named reference styles that need no extra assets (hormozi, minolee);
    nick-saraev / graphic-heavy need panels or takeover graphics, so a batch only uses them when the job has assets/."""
    src = os.path.join(vdir, "outputs", f"{tag}.mp4"); out = os.path.join(vdir, f"{tag}.captioned.mp4")
    if not vertical: shutil.copy2(src, out); return out, "none — horizontal = long-form YouTube (CLAUDE.md: long-form gets no burned captions)"
    words = canon_words(os.path.join(vdir, "outputs", f"{tag}.transcript.json"))
    if tag == "v1":
        sh(["python3", os.path.join(REPO, "presets/tiktok-raw/build.py"), vdir, "--out", out, "--hook-text", P["hook_text"], "--hook-end", str(P["hook_end"])])
        return out, "locked TikTok/raw preset (presets/tiktok-raw-style.md): vertical talking head, casual delivery → the house default for raw short-form"
    style = {"v2": "hormozi", "v3": "minolee"}[tag]
    cuts = json.load(open(os.path.join(vdir, "cuts.json")))["segments"]; acc, ct = 0.0, []
    for c in cuts[:-1]: acc += c["end"] - c["start"]; ct.append(round(acc, 3))
    wj = os.path.join(vdir, "words.json"); json.dump({"duration": probe(src)["duration"], "cuts": ct, "words": words}, open(wj, "w"))
    sh(["uv", "run", "-q", os.path.join(REPO, "presets/styles/apply.py"), style, src, wj, out, "--title", P["hook_text"]] + (["--title-shadow", "2"] if style == "minolee" else []))   # top line over bright backgrounds (2026-12-10)     # complete-thought copy (RULES.md), never a cut-off topic fragment
    why = {"hormozi": "reference style 'hormozi' — punchy talking head: chest-height captions, one bold word, topic label from the opening line",
           "minolee": "reference style 'minolee' — native-app look for a casual to-camera clip: small TikTok Sans captions, top hook line"}[style]
    return out, why

def music(path, tag, log):
    if tag == "v1" or not MUSIC: return path, "none (" + ("V1 stays dry" if tag == "v1" else "music/ is empty") + ")"
    tr = MUSIC[(0 if tag == "v2" else 1) % len(MUSIC)]; out = path.replace(".mp4", ".music.mp4"); d = probe(path)["duration"]
    sh(["ffmpeg", "-v", "error", "-y", "-i", path, "-stream_loop", "-1", "-i", tr, "-filter_complex",
        f"[1:a]volume=-18dB,afade=t=out:st={max(0, d - 1.5):.2f}:d=1.5[m];[0:a][m]amix=inputs=2:normalize=0:duration=first[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", out])
    return out, f"flat bed −18 dB, tail fade 1.5 s: {os.path.basename(tr)}"

def storyboard(job, tag, video, words, vlines, hook_note, choices, checks):
    beats, t = [], 0.0                                                # beat windows from the REFINED cuts (the render's
    ref = os.path.join(job, "variations", tag, "cuts.json")           # timeline); the authored lengths ran short and
    rs = json.load(open(ref))["segments"] if os.path.exists(ref) else []   # dropped the last word ("hour.") from a beat
    for n, L in enumerate(vlines):
        d = sum(x["end"] - x["start"] for x in rs if x.get("line") == L["id"]) or sum(x["end"] - x["start"] for x in L.get("segments", []))
        t0, t1 = t, t + d; t = t1; last = n == len(vlines) - 1
        cap = [w["w"] for w in words if t0 <= (w["s"] + w["e"]) / 2 < (1e9 if last else t1)]
        beats.append({"id": f"{tag}-{L['id']}", "t0": round(t0, 3), "t1": round(t1, 3), "said": L["text"], "caption": [" ".join(cap)] if cap else [],
                      "graphic": [{"comp": "captions", "label": choices["captions"], "from": round(t0, 2), "to": round(t1, 2), "cues": {}}], "sound": [], "music": choices["music"], "flags": L["flags"]})
    bj = f"/tmp/video-editor/{os.path.basename(job)}-{tag}-beats.json"; json.dump({"beats": beats}, open(bj, "w"))
    hk = f"/tmp/video-editor/{os.path.basename(job)}-{tag}-hook.json"; json.dump({"flags": [], "note": hook_note, "checks": checks, "on_screen": {}}, open(hk, "w"))
    sh(["python3", os.path.join(REPO, "workflows/storyboard/build.py"), job, tag, video, bj, "--hook", hk])
    return os.path.join(job, "storyboard", tag, "index.html")

def run_clip(src, stamp):
    p = probe(src); vertical = p["h"] > p["w"]; tmp = os.path.join(REPO, "projects", f"_batch-intake-{stamp}-{os.path.splitext(os.path.basename(src))[0].lower()}")
    os.makedirs(os.path.join(tmp, "raw"), exist_ok=True); dst = os.path.join(tmp, "raw", os.path.basename(src)); shutil.copy2(src, dst)
    if sha(src) != sha(dst): raise RuntimeError("copy verification failed (SHA-256 mismatch)")
    L = {"source": src, "sha256": sha(dst), "probe": p, "format": "short-form (vertical)" if vertical else "long-form (horizontal)", "rules": open(os.path.join(REPO, "RULES.md")).read().count("\n- "), "choices": {}}
    clip = os.path.basename(dst)
    if p["hdr"] or p["vfr"]:
        sh(["uv", "run", "-q", os.path.join(REPO, "workflows/hdr-conform.py"), "conform", dst]); clip = "../conformed/" + os.path.splitext(clip)[0] + ".mov"
        L["conform"] = f"HDR {p['hdr']} / VFR {p['vfr']} → conformed/ (SDR Rec.709, CFR)"
    sh(["bash", os.path.join(RC, "transcribe.sh"), tmp])
    media = os.path.join(tmp, "raw", clip) if not clip.startswith("../") else os.path.normpath(os.path.join(tmp, "raw", clip))
    nreg, nw = chunk_transcribe(tmp, media, clip); L["transcript"] = f"chunked re-transcription: {nreg} speech regions, {nw} words (long-file kept as words.longfile.json)"
    sh(["uv", "run", "-q", "--python", "3.12", os.path.join(REPO, "workflows/speakers.py"), tmp])
    spk = {(round(w["start"], 3), w["w"]): w for c in json.load(open(os.path.join(tmp, "transcript", "speakers.json")))["clips"].values() for w in c}
    W = [{**w, "spk": spk.get((round(w["start"], 3), w["w"]), {}).get("spk"), "margin": spk.get((round(w["start"], 3), w["w"]), {}).get("margin")}
         for c in json.load(open(os.path.join(tmp, "transcript", "words.json")))["clips"] for w in c["words"] if w.get("start") is not None]
    lines, cutlog, checks = auto_cut(tmp, media, clip, W)
    for x in lines:                                                   # storyboard text + hook/title copy get the brand spelling
        x["text"] = brand_text(x["text"])
        for sg in x["segments"]: sg["transcript"] = brand_text(sg["transcript"])
    if not lines: raise RuntimeError("no usable line found after the cut rules")
    topic = [w for w in lines[0]["text"].split() if w.lower().strip(",.?!") not in STOP][:4]
    name = kebab(topic) or "clip"; job = os.path.join(REPO, "projects", name); n = 2
    while os.path.exists(job): job = os.path.join(REPO, "projects", f"{name}-{n}"); n += 1
    os.rename(tmp, job); L["job"] = os.path.basename(job); L["naming"] = f"named from the first kept line's content words: {' '.join(topic)}"
    L["cut"] = cutlog; L["checks"] = checks; L["lines"] = [{k: v for k, v in x.items() if k != "segments"} for x in lines]
    P = {"hook_text": lines[0]["text"][:80], "topic": " ".join(topic[:3]).strip(",.?!").title()}
    out = {}
    for tag, (vl, why) in hook_variants(lines).items():
        try:
            vc = [sg for x in vl for sg in x["segments"]]
            vdir = splice(job, vc, tag)
            segs = json.load(open(os.path.join(vdir, "cuts.json")))["segments"]; acc = 0.0   # hook card = this cut's opening
            for sg in segs:                                                             # line only (no full stop ended it
                acc += sg["end"] - sg["start"]                                          # in test 7, so it ran the whole clip)
                if sg.get("line") == vl[0]["id"] and sg is not segs[-1] and segs[segs.index(sg) + 1].get("line") != vl[0]["id"]: break
            ht = hook_copy(vl[0]["text"])
            P2 = {**P, "hook_text": ht, "hook_end": round(acc - 0.01, 3)}
            if vertical:                                                 # v1 hook card, v2/v3 style title: same copy
                what = "hook card" if tag == "v1" else "title"
                note = (f"{what} copy shortened from the opening line to “{ht}” — check it reads as a complete thought" if ht
                        else f"no {what}: no short version of the opening line reads as a complete thought — write one")
                vl = [{**vl[0], "flags": vl[0]["flags"] + [note]}] + vl[1:]
            cap, cwhy = captions(vdir, tag, vertical, P2); fin, mwhy = music(cap, tag, L)
            words = canon_words(os.path.join(vdir, "outputs", f"{tag}.transcript.json"))
            ch = {"hook": why, "captions": cwhy, "music": mwhy}
            sb = storyboard(job, tag, fin, words, vl, f"Hook arrangement (auto-chosen, check it): {why}", ch, checks)
            out[tag] = {**ch, "video": os.path.relpath(fin, REPO), "storyboard": os.path.relpath(sb, REPO), "duration": round(probe(fin)["duration"], 2)}
        except Exception as e:
            out[tag] = {"error": str(e)[-400:]}
    L["variations"] = out
    json.dump(L, open(os.path.join(job, "batch-log.json"), "w"), indent=1)
    return L

if __name__ == "__main__":
    clips = sorted(f for f in glob.glob(os.path.join(INBOX, "*")) if f.lower().endswith((".mp4", ".mov", ".m4v")))
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M"); os.makedirs(os.path.join(REPO, "projects/_batch"), exist_ok=True)
    print(f"batch {stamp}: {len(clips)} clip(s) in {INBOX}; music tracks: {len(MUSIC)}; rules in RULES.md read")
    if DRY: [print(" -", c) for c in clips]; sys.exit(0)
    res = []
    for c in clips:
        try: L = run_clip(c, stamp); res.append(L); print(f"✓ {os.path.basename(c)} → projects/{L['job']}", flush=True)
        except Exception: res.append({"source": c, "error": traceback.format_exc()[-1200:]}); print(f"✗ {os.path.basename(c)} — logged, continuing", flush=True)
    md = [f"# Batch {stamp}", f"{len(clips)} clip(s) from `{os.path.relpath(INBOX, REPO)}`. Stopped at the storyboard: nothing exported, no Auphonic, nothing posted.", ""]
    for L in res:
        if "error" in L and "job" not in L: md += [f"## ✗ {os.path.basename(L['source'])}", "```", L["error"], "```", ""]; continue
        md += [f"## {os.path.basename(L['source'])} → `projects/{L['job']}` ({L['format']}, {L['probe']['duration']:.0f} s)", f"- cut: {len(L['lines'])} lines kept, {len(L['cut'])} automatic decisions (batch-log.json)"]
        md += [f"- ⚑ {L2['id']} “{L2['text'][:60]}”: {f}" for L2 in L["lines"] for f in L2["flags"]] + [f"- ⚑ check: {c}" for c in L.get("checks", [])]
        for t, v in L["variations"].items():
            md += [f"- **{t}**: ✗ {v['error']}" if "error" in v else f"- **{t}** ({v['duration']} s): hook — {v['hook']}; captions — {v['captions']}; music — {v['music']}; storyboard `{v['storyboard']}`"]
        md.append("")
    sp = os.path.join(REPO, "projects/_batch", f"summary-{stamp}.md"); open(sp, "w").write("\n".join(md)); print("summary →", os.path.relpath(sp, REPO))
