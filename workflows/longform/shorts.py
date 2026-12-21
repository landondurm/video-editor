# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile", "opencv-python-headless"]
# ///
"""shorts.py — cut 9:16 shorts out of a finished long-form (engine.py job) without reprocessing the voice.

  uv run workflows/longform/shorts.py <job> <shorts.json> [name …]

shorts.json: {"lut": "workflows/luts/faded-kodak-40.cube",                         (optional grade on every short)
              "shorts": [{"name": "proof-not-gut",
                          "segments": [[[pid, word|null, n], [pid, word|null|{"raw": t}, n]], …],
                          "fix": {"clothes": "close"},                                (caption-only word swaps)
                          "raw_patch": [["C0359", a, b], …]}, …]}                     (raw secs: camera audio replaces
  A segment runs from a word (or a piece's first word when null) to a word (null: the     Auphonic where it gated a word)
  piece's last word; {"raw": t}: that raw-clip second). Segments are joined in order.

Per short → <job>/clips/<name>/ (a normal job folder, so presets/styles/* work on it):
  outputs/<name>.mov             1080×1920 base. Picture: the job's TRUE 9:16 pieces (v2/processed-1920p, rendered from the
                                 raw by prerender.py --size 1080x1920 from v2/pieces-9x16.json: wider than cropping the
                                 16:9 pieces) when present, else a face-centred crop of v2/processed; + the LUT.
                                 Voice: the Auphonic-synced long-form audio, sliced sample-exact (raw_patch aside).
  outputs/<name>.transcript.json the long-form's caption words on the short's clock
  face-frame.json                the base's median face (1080 coords) for the paid-social plan
Edges are MEASURED on the raw camera audio (2026-12-17 review: word timings run early; Auphonic gates soft tails, so
"scales"/"problem" got clipped): the in-edge walks back from the first word to the last 40 ms of real quiet, the out-edge
walks forward from the last word to the first 60 ms of quiet (+30 ms), never past a neighbouring word or the piece.
Pauses: any quiet stretch ≥ 0.45 s inside a short is cut down to 0.12 s after speech + 0.10 s before it ("remove the
massive pause"). Every edge's level is printed."""
import json, os, re, subprocess, sys

import cv2, numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import engine

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "workflows", "status")); import status
REPO = os.path.dirname(os.path.dirname(HERE)); SR = 48000; RS = 16000
PAUSE, KEEP_AFTER, KEEP_BEFORE = 0.45, 0.15, 0.18          # 0.10 before clipped the "Cl" of "Claims"
def style_pacing(job_dir):
    """pass 1 pacing from the job's Style Menu pick (style.json "shorts" slot), else the defaults above"""
    try: pk = json.load(open(os.path.join(job_dir, "style.json")))["slots"].get("shorts") or {}
    except Exception: return
    pc = (pk.get("pass1") or {}).get("pacing") or {}
    global PAUSE, KEEP_AFTER, KEEP_BEFORE
    PAUSE = pc.get("pause_cut_s", PAUSE); KEEP_AFTER = pc.get("keep_after_s", KEEP_AFTER); KEEP_BEFORE = pc.get("keep_before_s", KEEP_BEFORE)
    print(f"style: shorts pacing from '{pk.get('name')}': pauses over {PAUSE} s cut, keep {KEEP_BEFORE}/{KEEP_AFTER} s around words")
job, spec_path = sys.argv[1], sys.argv[2]; only = set(sys.argv[3:])
E = engine.Ctx(job); WD = E.words(); SPEC = json.load(open(spec_path))
style_pacing(E.JOB)                                                 # the job's Style Menu pick (pass 1 pacing)
FPS = E.FPS; fr = 1 / float(FPS)
VOICE, vsr = sf.read(os.path.join(E.V2, "audio", f"{E.NAME}_auphonic-synced.wav"), dtype="float32", always_2d=True)
assert vsr == SR
LUT = SPEC.get("lut"); LUT = os.path.join(REPO, LUT) if LUT and not os.path.isabs(LUT) else LUT
GVF = SPEC.get("grade_vf")                                      # an RGB filter chain (e.g. the HVAC-ads grade), replaces "lut"
if not GVF and not LUT and os.path.exists(os.path.join(E.JOB, "grade.json")):    # the grade picked in pass 1 (workflows/grade/pick.py)
    GVF = json.load(open(os.path.join(E.JOB, "grade.json")))["grade_vf"]
DET = cv2.FaceDetectorYN.create(os.path.join(REPO, "assets", "models", "face_detection_yunet_2023mar.onnx"), "", (640, 360), 0.7)
norm = lambda s: re.sub(r"[^a-z0-9%]", "", s.lower())
V916 = os.path.join(E.V2, "processed-1920p")

def snap(t, up): k = t / fr; return (np.ceil(k - 1e-6) if up else np.floor(k + 1e-6)) * fr
def piece_of(t):
    for pid in E.ORDER:
        if E.S(pid) - 1e-6 <= t < E.END(pid) - 1e-6: return pid
    return E.ORDER[-1]
def to_raw(t): p = piece_of(t); return E.P[p]["clip"], E.P[p]["in"] + (t - E.S(p))
_raw = {}
def raw16(clip):
    if clip not in _raw:
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(E.JOB, "raw", clip + ".MP4"), "-map", "0:a:0",
                            "-af", "pan=mono|c0=c0", "-ar", str(RS), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(b, np.float32); n = len(x) // 160
        e = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-9)
        m = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(e, 2, mode="edge"), 5), axis=1)   # 50 ms median: room
        _raw[clip] = (m, float(np.percentile(e, 10)) + 12)          # tone flickers ±5 dB; quiet = room + 12 dB (speech −22..−30)
    return _raw[clip]
def quiet_at(t, extra=0.0):
    """is the RAW camera audio under this cut-time moment quiet? (the cut timeline maps to raw piece by piece)"""
    c, r = to_raw(t); e, thr = raw16(c); k = int(r * 100)
    return 0 <= k < len(e) and e[k] < thr + extra
def rms_db(a, b):
    x = VOICE[int(a * SR):int(b * SR), 0]; return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9) if len(x) else -120

def widx(pid, word, n, last):
    ids = [i for i, x in enumerate(WD) if x["pid"] == pid]
    if not ids: sys.exit(f"{pid}: no words")
    if word is None: return ids[-1] if last else ids[0]
    if isinstance(word, dict):                                       # {"raw": t}: as an end, the last word starting before it;
        t = E.S(pid) + word["raw"] - E.P[pid]["in"]                  # as a start, the first word whose middle is after it
        if not last: return min([i for i in ids if (WD[i]["s"] + WD[i]["e"]) / 2 >= t] or [ids[-1]])
        return max([i for i in ids if WD[i]["s"] < t] or [ids[0]])
    hits = [i for i in ids if norm(WD[i]["w"]).startswith(norm(word))]
    if len(hits) < n: sys.exit(f"{pid}: no word {word!r} #{n}")
    return hits[n - 1]

def edge_in(i):
    """walk back from the first word to the latest 40 ms of raw quiet, never before the previous word / the piece"""
    pid = WD[i]["pid"]; lo = max(E.S(pid), (WD[i - 1]["e"] if i > 0 and WD[i - 1]["pid"] == pid else E.S(pid)) + 0.01)
    t = WD[i]["s"] + 0.03
    while t - 0.04 >= lo:
        if all(quiet_at(t - k * 0.01, 2) for k in range(1, 5)): return max(lo, snap(t - 0.01, False))
        t -= 0.01
    return quietest(lo, WD[i]["s"] + 0.03)                          # no clean gap (words run together): the softest point
def edge_out(j, explicit=None):
    """walk forward from the last word to the first 60 ms of raw quiet (+30 ms), never into the next word / past the piece"""
    pid = WD[j]["pid"]; hi = E.END(pid)
    if j + 1 < len(WD) and WD[j + 1]["pid"] == pid: hi = min(hi, WD[j + 1]["s"] + 0.25)   # transcript starts run early
    if explicit is not None: return snap(min(hi, explicit), True)
    t = max(WD[j]["e"] - 0.05, WD[j]["s"] + 0.05)
    while t + 0.06 <= hi:
        if all(quiet_at(t + k * 0.01, 2) for k in range(6)): return min(snap(hi, False), snap(t + 0.03, True))
        t += 0.01
    return quietest(WD[j]["e"] - 0.05, hi - 0.04)                    # no clean gap: the softest point before the next word
def quietest(lo, hi):
    """the frame-grid point with the lowest raw level in [lo, hi] (cut time)"""
    g = np.arange(np.ceil(lo / fr), np.floor(hi / fr) + 1) * fr
    if not len(g): return snap((lo + hi) / 2, False)
    def lev(t): c, r = to_raw(t); e, _ = raw16(c); k = int(r * 100); return e[k] if 0 <= k < len(e) else 0
    return float(min(g, key=lev))
def pauses(a, b):
    """keep-ranges inside [a, b]: every quiet stretch ≥ PAUSE (raw audio) shortened to KEEP_AFTER + KEEP_BEFORE"""
    keep, cur, t, run0 = [], a, a, None
    while t < b:
        q = quiet_at(t)
        if q and run0 is None: run0 = t
        if (not q or t + 0.01 >= b) and run0 is not None:
            if t - run0 >= PAUSE and run0 > a + 0.05 and t < b - 0.05:
                keep.append((cur, snap(run0 + KEEP_AFTER, True))); cur = snap(t - KEEP_BEFORE, False)
            run0 = None
        t += 0.01
    keep.append((cur, b)); return [(x, y) for x, y in keep if y - x > fr]

def face(path, t, portrait):
    cap = cv2.VideoCapture(path); out = []
    for dt in (-0.3, 0, 0.3):
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t + dt) * 1000); ok, img = cap.read()
        if not ok: continue
        size = (360, 640) if portrait else (640, 360); DET.setInputSize(size)
        _, f = DET.detect(cv2.resize(img, size))
        if f is not None and len(f):
            b = max(f, key=lambda r: r[2] * r[3]); s = img.shape[1] / size[0]
            out.append(((b[0] + b[2] / 2) * s, (b[1] + b[3] / 2) * s, b[3] * s))
    cap.release()
    return tuple(float(np.median([o[k] for o in out])) for k in range(3)) if out else None

GRADE = (f"scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24,{GVF.replace('{REPO}', REPO)},scale=out_color_matrix=bt709:out_range=tv," if GVF else
         f"scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=gbrp16le,lut3d=file='{LUT}':interp=trilinear,"
         "scale=out_color_matrix=bt709:out_range=tv," if LUT else "")
TAG = "format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
if subprocess.run(["python3", os.path.join(REPO, "workflows", "diskguard.py"), "--quiet"]).returncode: sys.exit("✗ not enough disk space (diskguard)")
for sh in SPEC["shorts"]:
    name = sh["name"]
    if only and name not in only: continue
    out = os.path.join(E.JOB, "clips", name); os.makedirs(os.path.join(out, "outputs"), exist_ok=True)
    tmp = os.path.join(out, "work"); os.makedirs(tmp, exist_ok=True)
    status.begin(out, "render", "shorts-render", label="Cutting + rendering the short")     # the job dashboard
    words, audio, parts, faces, ranges, t_out = [], [], [], [], [], 0.0
    print(f"== {name}")
    for k, (fa, fb) in enumerate(sh["segments"]):
        i, j = widx(*fa, last=False), widx(*fb, last=True)
        ex = (E.S(fb[0]) + fb[1]["raw"] - E.P[fb[0]]["in"]) if isinstance(fb[1], dict) else None
        # a segment that runs to a piece's own start/end uses that edge (the long-form's, verified by edge_scan + ear);
        # only an edge set by a word INSIDE a piece is walked on the raw audio
        a = (snap(E.S(fa[0]), True) if fa[1] is None else
             snap(E.S(fa[0]) + fa[1]["raw"] - E.P[fa[0]]["in"], True) if isinstance(fa[1], dict) else edge_in(i))
        b = snap(E.END(fb[0]), False) if fb[1] is None else edge_out(j, ex)
        lead = (sh.get("lead") or {}).get(str(k + 1), 0)              # a breath before this segment, from its own silence
        while lead > 0 and a - fr >= E.S(WD[i]["pid"]) and quiet_at(a - fr) and quiet_at(a - fr / 2): a -= fr; lead -= fr
        print(f"  seg {k + 1}: {a:8.3f} → {b:8.3f} ({b - a:5.2f} s)  \"{WD[i]['w']} … {WD[j]['w']}\"  "
              f"edge level in {rms_db(a - .005, a + .005):6.1f} / out {rms_db(b - .005, b + .005):6.1f} dBFS (voice)")
        kept = pauses(a, b)
        if len(kept) > 1: print(f"         pauses cut: " + ", ".join(f"{y:.2f}–{x2:.2f}" for (_, y), (x2, _) in zip(kept, kept[1:])))
        ranges += kept
    for a, b in ranges:
        for x in WD:
            m = (x["s"] + x["e"]) / 2
            if a <= m < b:
                fx = next((v for k_, v in sh.get("fix", {}).items() if norm(x["w"]) == norm(k_)), None)   # mishears: "To"→"Two"
                words.append({"text": re.sub(r"[A-Za-z']+", fx, x["w"], count=1) if fx else x["w"],
                              "start": round(t_out + max(x["s"], a) - a, 3), "end": round(t_out + min(x["e"], b) - a, 3), "type": "word"})
        seg = VOICE[int(round(a * SR)):int(round(b * SR))].copy()
        for c, ra, rb in sh.get("raw_patch", []):                    # camera audio where Auphonic gated a word: mapped PIECE
            for pid in E.ORDER:                                      # by piece (a range can span pieces from far-apart raw)
                p0, p1 = max(a, E.S(pid)), min(b, E.END(pid))
                if p1 <= p0 or E.P[pid]["clip"] != c: continue
                r0 = E.P[pid]["in"] + (p0 - E.S(pid)); r1 = r0 + (p1 - p0)
                o0, o1 = max(ra, r0), min(rb, r1)
                if o1 <= o0: continue
                q0 = int(round((p0 - a + (o0 - r0)) * SR)); n_ = int(round((o1 - o0) * SR))
                rw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{o0 - 0.5:.5f}", "-t", f"{o1 - o0 + 1.0:.5f}", "-i", os.path.join(E.JOB, "raw", c + ".MP4"),
                                     "-map", "0:a:0", "-af", "pan=mono|c0=c0", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
                rw = np.frombuffer(rw, np.float32); ctx = rw.copy(); rw = rw[int(0.5 * SR):int(0.5 * SR) + n_]
                ref = seg[max(0, q0 - int(0.5 * SR)):q0 + n_ + int(0.5 * SR), 0]       # gain: Auphonic vs raw around the patch
                fr_ = 480; g = [20 * np.log10((np.sqrt(np.mean(ref[q:q + fr_] ** 2)) + 1e-9) / (np.sqrt(np.mean(ctx[q:q + fr_] ** 2)) + 1e-9))
                                for q in range(0, min(len(ref), len(ctx)) - fr_, fr_) if 20 * np.log10(np.sqrt(np.mean(ctx[q:q + fr_] ** 2)) + 1e-9) > -36]
                gain = 10 ** (float(np.median(g)) / 20) if g else 3.0
                w = np.zeros(len(seg)); w[q0:q0 + len(rw)] = 1; w = np.convolve(w, np.ones(240) / 240, "same")
                full = np.zeros(len(seg)); full[q0:q0 + len(rw)] = rw[:max(0, len(seg) - q0)]
                seg[:, 0] = seg[:, 0] * (1 - w) + full * gain * w
                print(f"         raw patch {c} {o0:.2f}–{o1:.2f} in {pid} (gain {20 * np.log10(gain):+.1f} dB)")
        f6 = int(0.006 * SR); ramp = np.linspace(0, 1, f6)[:, None]; seg[:f6] *= ramp; seg[-f6:] *= ramp[::-1]; audio.append(seg)
        for pid in E.ORDER:
            p0, p1 = E.S(pid), E.END(pid)
            if p1 <= a + 1e-6 or p0 >= b - 1e-6: continue
            l0, l1 = max(a, p0) - p0, min(b, p1) - p0; nf = int(round((l1 - l0) / fr)); f0 = int(round(l0 / fr))
            v916 = os.path.join(V916, f"{E.ORDER.index(pid) + 1:02d}-{pid}.mov"); portrait = os.path.exists(v916)
            src = v916 if portrait else os.path.join(E.V2, "processed", f"{E.ORDER.index(pid) + 1:02d}-{pid}.mov")
            fc = face(src, (l0 + l1) / 2, portrait) or (faces[-1][1] if faces else (540.0, 700.0, 500.0))
            if portrait: geo = ""; faces.append((True, fc))
            else:
                cx = min(2560 - 405, max(405, fc[0])); x0 = int(round(cx - 405)) // 2 * 2
                geo = f"crop=810:1440:{x0}:0,scale=1080:1920:flags=lanczos,"; faces.append((False, (fc[0] - x0) * 1080 / 810, fc[1] * 1080 / 810, fc[2] * 1080 / 810))
            part = os.path.join(tmp, f"p{len(parts):03d}.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf",
                            f"trim=start_frame={f0}:end_frame={f0 + nf},setpts=PTS-STARTPTS,{geo}{GRADE}{TAG}",
                            "-r", str(FPS), "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-an", part], check=True)
            parts.append(part)
        t_out += b - a
    lst = os.path.join(tmp, "parts.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    wav = os.path.join(tmp, "voice.wav"); sf.write(wav, np.concatenate(audio), SR, subtype="PCM_24")
    base = os.path.join(out, "outputs", f"{name}.mov")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "pcm_s24le", base], check=True)
    json.dump({"words": words, "source": {"job": E.NAME, "ranges": [[round(a, 3), round(b, 3)] for a, b in ranges],
                                          "audio": f"{E.NAME}_auphonic-synced.wav", "grade": GVF or LUT}},
              open(os.path.join(out, "outputs", f"{name}.transcript.json"), "w"), indent=1)
    pts = [f[1] if f[0] else f[1:] for f in faces]
    fj = {"cx": round(float(np.median([p[0] for p in pts]))), "cy": round(float(np.median([p[1] for p in pts]))), "h": round(float(np.median([p[2] for p in pts])))}
    json.dump(fj, open(os.path.join(out, "face-frame.json"), "w"))
    nfr = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames",
                              "-of", "csv=p=0", base], capture_output=True, text=True).stdout.strip())
    print(f"  → {base}: {t_out:.3f} s, {nfr} frames (expect {sum(round((b - a) / fr) for a, b in ranges)}), "
          f"audio {sum(len(x) for x in audio) / SR:.3f} s, face {fj}")
    for p in parts: os.remove(p)
    status.end(out, "shorts-render")
