# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""engine.py — Brent's long-form YouTube style (projects/brent-firstgen-youtube v2: face-locked talking head, panels beside
him, full-screen beats on a black grid, chapter cards with a riser + impact, captions the whole way, an end card), for any
job that has v2/pieces.json (rendered by workflows/prerender.py) and a v2/layers.py with  def layers(E) -> [layer, …].

  uv run workflows/longform/engine.py <job> plan             → the layer list + full-screen beats (no render)
  uv run workflows/longform/engine.py <job> sfx              → v2/audio/sfx.wav (+ sfx.log)
  uv run workflows/longform/engine.py <job> final [--h 1440] → v2/final/<job>_upload_<h>p.mp4

Disk-light (2026-12-17, 19 GB free): pieces may be HEVC; the transparent graphics stack is rendered and composited in
CHUNKS of whole pieces (~60 s), each ProRes 4444 chunk deleted as soon as its H.264 chunk is written; chunks are joined
with a stream copy and the audio (piece audio + SFX, −1 dBTP limiter) is muxed once.

layers.py gets an Ctx `E` with: T[pid]/D[pid] (timeline start/len), occ(utt, k) (k-th piece cut from an utterance),
w(pid, word, n) (timeline time of the n-th word starting with `word` inside a piece), S(pid)/END(pid), L(...)/V(...)
(full-screen layer / side panel, same as Brent's build.py), CUT, TAIL, words() and pages() for captions."""
import importlib.util, json, os, re, shutil, subprocess, sys
from fractions import Fraction
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status   # the job dashboard
APP = os.path.join(REPO, "workflows", "remotion-overlays"); SFXD = os.path.join(REPO, "workflows", "longform", "sfx")
TAG = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
COLOR = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]


class Ctx:
    JCUT = 0.25

    def __init__(self, job):
        self.JOB = os.path.abspath(job); self.V2 = os.path.join(self.JOB, "v2"); self.NAME = os.path.basename(self.JOB)
        spec = json.load(open(os.path.join(self.V2, "pieces.json")))
        self.PL = spec["pieces"]; self.P = {p["id"]: p for p in self.PL}; self.ORDER = [p["id"] for p in self.PL]
        self.FPS = Fraction(spec["render"]["fps"]); self.fps = float(self.FPS); self.TAIL = spec.get("tail", 5.0)
        self.T, self.D = {}, {}; acc = 0
        for pid in self.ORDER:
            n = round((self.P[pid]["out"] - self.P[pid]["in"]) * self.fps)
            self.T[pid] = acc / self.fps; self.D[pid] = n / self.fps; self.P[pid]["_n"] = n; acc += n
        self.TOTAL_F = acc; self.CUT = acc / self.fps
        self.W = {}
        for c in json.load(open(os.path.join(self.JOB, "transcript", "words.vad.json")))["clips"]:
            self.W[c["clip"].replace(".MP4", "")] = [w for w in c["words"] if "start" in w]
        self.FULLS = []

    # ── anchors ──
    def occ(self, utt, k=0):
        ids = [i for i in self.ORDER if self.P[i]["utt"] == utt]
        if len(ids) <= k: sys.exit(f"no piece #{k} from {utt}")
        return ids[k]

    def S(self, pid): return self.T[pid]
    def END(self, pid): return self.T[pid] + self.D[pid]

    def w(self, pid, text, n=1):
        p = self.P[pid]; k = 0; key = re.sub(r"[^a-z0-9%]", "", text.lower())
        for x in self.W[p["clip"]]:
            if p["in"] - 0.15 <= x["start"] < p["out"] and re.sub(r"[^a-z0-9%]", "", x["w"].lower()).startswith(key):
                k += 1
                if k == n: return round(max(self.T[pid], self.T[pid] + x["start"] - p["in"]), 3)
        sys.exit(f"{pid} ({p['text'][:50]}…): no word {text!r} #{n}")

    def uw(self, utt, text, n=1, k=0): return self.w(self.occ(utt, k), text, n)
    def US(self, utt, k=0): return self.S(self.occ(utt, k))
    def UE(self, utt, k=0): return self.END(self.occ(utt, k))

    def jcut(self, t0):
        if t0 < 0.1: return t0                                     # frame 1 (the hook's context card) never waits
        return t0 + self.JCUT if any(abs(t0 - self.T[i]) < 0.12 for i in self.ORDER) else t0

    def L(self, comp, t0, t1, full=False, card=False, **props):
        if full: t0 = self.jcut(t0)
        t0, t1 = round(t0, 3), round(t1, 3)
        if full and comp == "GWords": props["full"] = True
        d = {"comp": comp, "from": t0, "dur": round(t1 - t0, 3), "props": props}
        if full: d["_full"] = True; d["_kind"] = "title" if card else "full"
        return d

    def V(self, comp, t0, t1, **props):
        """a pop-up beside him; every timing field (`at`, `*At`), at any depth, is given on the TIMELINE and made relative"""
        t0 = round(t0, 3)
        def r(k, v):
            if isinstance(v, dict): return {kk: r(kk, vv) for kk, vv in v.items()}
            if isinstance(v, list): return [r(k, x) for x in v]
            if (k == "at" or k.endswith("At")) and isinstance(v, (int, float)): return round(v - t0, 3)
            return v
        return {"comp": comp, "from": t0, "dur": round(t1 - t0, 3), "props": {k: r(k, v) for k, v in props.items()}}

    def rel(self, t, t0): return round(t - t0, 3)

    def finish(self, X):
        full = sorted([l for l in X if l.get("_full")], key=lambda l: l["from"])
        for a, b in zip(full, full[1:]):
            if b["from"] - (a["from"] + a["dur"]) < 0.6: a["dur"] = round(b["from"] - a["from"], 3); a["noOut"] = True; b["noIn"] = True
        for l in full: l["noIn"] = True; l["noOut"] = True
        self.FULLS = [(l["from"], round(l["from"] + l["dur"], 3), l["_kind"]) for l in full]
        for l in X: l.pop("_full", None); l.pop("_kind", None)
        return X

    # ── captions ──
    def words(self):
        out = []
        for pid in self.ORDER:
            p = self.P[pid]
            for x in self.W[p["clip"]]:
                mid = (x["start"] + x["end"]) / 2
                if p["in"] <= mid < p["out"]:
                    out.append({"w": x["w"], "s": round(self.T[pid] + max(x["start"], p["in"]) - p["in"], 3),
                                "e": round(self.T[pid] + min(x["end"], p["out"]) - p["in"], 3), "pid": pid})
        i = 1                                                     # MLX splits "18 -year -olds", "15 ,000", "100 %": join them back
        while i < len(out):
            if out[i]["w"][:1] in "-,%" or out[i]["w"] in ("'s",):
                out[i - 1] = {**out[i - 1], "w": out[i - 1]["w"] + out[i]["w"], "e": out[i]["e"]}; del out[i]
            else: i += 1
        i = 0
        while i < len(out) - 1:                                   # brand spelling (presets/brand-terms.json: FirstGen)
            a, b = out[i]["w"].lower().strip(",.?!"), out[i + 1]["w"].lower()
            if a in ("first", "first-gen", "first -gen") and b.startswith("gen"): out[i] = {**out[i], "w": "FirstGen" + out[i + 1]["w"][3:], "e": out[i + 1]["e"]}; del out[i + 1]
            elif a in ("first-gen", "first -gen", "firstgen"): out[i]["w"] = "FirstGen" + out[i]["w"][len(a):]
            i += 1
        fix = {"i": "I", "ai": "AI", "google": "Google", "minnesota": "Minnesota", "utah": "Utah", "dodge": "Dodge", "ach": "ACH", "ipad": "iPad"}
        for k, x in enumerate(out):
            x["w"] = x["w"].replace(" -", "-").replace(" ,", ",")
            core = x["w"].strip(",.?!").lower()
            if core in fix: x["w"] = x["w"].lower().replace(core, fix[core])
            if k == 0 or out[k - 1]["w"][-1:] in ".?!": x["w"] = x["w"][:1].upper() + x["w"][1:]
        return out

    def pages(self, ws, maxc=40):
        pg, cur = [], []
        for x in ws:
            if cur and (len(" ".join(y["w"] for y in cur + [x])) > maxc or x["s"] - cur[-1]["e"] > 0.7):
                pg.append(cur); cur = []
            cur.append(x)
            if x["w"][-1:] in ".?!" and len(" ".join(y["w"] for y in cur)) >= 10: pg.append(cur); cur = []
        if cur: pg.append(cur)
        out = []
        for k, c in enumerate(pg):
            nxt = pg[k + 1][0]["s"] if k + 1 < len(pg) else None
            e = nxt if nxt is not None and nxt - c[-1]["e"] < 0.6 else c[-1]["e"] + 0.3
            out.append({"s": c[0]["s"], "e": round(e, 3), "words": [{k2: v for k2, v in y.items() if k2 != "pid"} for y in c]})
        return out


def load_layers(E):
    spec = importlib.util.spec_from_file_location("layers", os.path.join(E.V2, "layers.py")); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); X = E.finish(m.layers(E))
    hide = [[a, b] for a, b, _ in E.FULLS]                        # captions step aside under full-screen beats
    X.append({"comp": "FgCaptions", "from": 0, "dur": round(E.CUT, 3), "props": {"pages": E.pages(E.words()), "y": 0.865, "hide": hide}})
    for l in X:
        if l["dur"] <= 0: sys.exit(f"✗ layer {l['comp']} at {l['from']} has duration {l['dur']}")
    return X


def cmd_plan(E):
    X = load_layers(E)
    for l in X[:-1]: print(f"{l['from']:8.2f} {l['from'] + l['dur']:8.2f}  {l['comp']:9} {json.dumps(l['props'])[:120]}")
    print(f"cut {E.CUT:.2f}s + tail {E.TAIL}s · {len(X) - 1} layers · {len(E.FULLS)} full-screen beats, {sum(b - a for a, b, _ in E.FULLS):.1f}s")


def load_sfx(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(SFXD, f"{name}.wav"), "-ac", "2", "-ar", "48000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)


def cmd_sfx(E):
    X = load_layers(E); sr = 48000; n = round((E.CUT + E.TAIL) * sr); y = np.zeros((n, 2), np.float32); log = []
    riser, impact, whoosh, wshort, click, typing = (load_sfx(k) for k in ("riser", "impact", "whoosh", "whoosh-short", "click", "typing"))

    def put(x, t, db, what):
        i = round(t * sr); g = 10 ** (db / 20)
        if i < 0: x = x[-i:]; i = 0
        m = min(len(x), n - i)
        if m > 0: y[i:i + m] += x[:m] * g; log.append(f"{t:8.3f}  {what}  {db:+.0f} dB")
    prev_end = -9
    for t0, t1, kind in E.FULLS:
        if kind == "title": put(riser[-int(2.2 * sr):], t0 - 2.2, -17, "riser → title"); put(impact, t0, -13, "impact (title)")
        elif t0 - prev_end > 0.3: put(whoosh, t0 - 0.12, -21, "whoosh in")
        prev_end = t1
    for t0, t1, kind in E.FULLS:
        if not any(abs(a - t1) < 0.1 for a, _, _ in E.FULLS): put(wshort, t1 - 0.08, -25, "whoosh out")
    for l in X:
        pr = l["props"]
        if l["comp"] == "GComment": [put(click, l["from"] + c["at"], -20, "click chip") for c in pr["chips"]]
        if l["comp"] == "GFlow": [put(click, l["from"] + s["at"], -19, "click step") for s in pr["steps"]]
        if l["comp"] == "GSheet": [put(typing[:int(0.45 * sr)], l["from"] + c["at"], -26, "typing col") for c in pr["cols"]]
        if l["comp"] == "GNodes": [put(click, l["from"] + nd["at"], -24, "click node") for nd in pr["nodes"] if nd["at"] > 0.3]
        if l["comp"] == "GFacts": [put(click, l["from"] + f["at"], -22, "click fact") for f in pr["facts"] if f["at"] > 0.3]
    ad = os.path.join(E.V2, "audio"); os.makedirs(ad, exist_ok=True); out = os.path.join(ad, "sfx.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", out], input=y.tobytes(), check=True)
    open(os.path.join(ad, "sfx.log"), "w").write("\n".join(log) + "\n"); print("→", out, f"{len(log)} cues")


def pieces_dir(E, h):
    d = os.path.join(E.V2, "processed" if h in (1440,) and not os.path.isdir(os.path.join(E.V2, f"processed-{h}p")) else f"processed-{h}p")
    return d


def cmd_final(E, h=1440):
    if subprocess.run(["python3", os.path.join(REPO, "workflows", "diskguard.py"), "--quiet"]).returncode: sys.exit("✗ not enough disk space (diskguard)")   # ≥ 30 GB free before rendering
    W, H = (2560, 1440) if h == 1440 else (1280, 720)
    X = load_layers(E); pdir = pieces_dir(E, h); od = os.path.join(E.V2, "final"); wd = os.path.join(od, "chunks"); os.makedirs(wd, exist_ok=True)
    gj = os.path.join(E.JOB, "grade.json")                         # the grade picked in pass 1 (workflows/grade/pick.py): on the
    g = json.load(open(gj)) if os.path.exists(gj) else None        # footage only, under the overlays
    GRADE = (f",scale=in_color_matrix=bt709:in_range=tv:out_range=full,format={g.get('rgb', 'rgb24')},{g['grade_vf']},"
             "scale=out_color_matrix=bt709:out_range=tv" if g and g.get("grade_vf") not in (None, "null") else "")
    if GRADE: print(f"grade: {g.get('key')} ({g.get('grade')}) from grade.json")
    files = {pid: os.path.join(pdir, f"{k + 1:02d}-{pid}.mov") for k, pid in enumerate(E.ORDER)}
    miss = [f for f in files.values() if not os.path.exists(f)]
    if miss: sys.exit(f"✗ {len(miss)} pieces not rendered (first: {miss[0]})")
    tail_f = round(E.TAIL * E.fps); total_f = E.TOTAL_F + tail_f
    pf = os.path.join(wd, "stack.props.json")
    json.dump({"layers": X, "width": W, "height": H, "fps": E.fps, "durationInFrames": total_f}, open(pf, "w"))
    # chunks of whole pieces, ~60 s; the last chunk carries the end-card tail
    chunks, cur, f0 = [], [], 0
    for pid in E.ORDER:
        cur.append(pid)
        if sum(E.P[i]["_n"] for i in cur) >= 60 * E.fps: chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    outs = []
    for k, ids in enumerate(chunks):
        status.tick(E.JOB, "engine-final", k, total=len(chunks), note=f"chunk {k + 1} of {len(chunks)}")
        a = round(E.T[ids[0]] * E.fps); b = a + sum(E.P[i]["_n"] for i in ids) + (tail_f if k == len(chunks) - 1 else 0)
        part = os.path.join(wd, f"chunk-{k:02d}.mp4"); outs.append(part)
        if os.path.exists(part) and os.path.getsize(part) > 1000: continue
        ov = os.path.join(wd, f"ov-{k:02d}.mov")
        subprocess.run(["npx", "remotion", "render", "src/firstgen/index.ts", "FgStack", ov, f"--props={pf}", f"--frames={a}-{b - 1}",
                        "--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png", "--log=error",
                        "--concurrency=8"], cwd=APP, check=True)
        lst = os.path.join(wd, f"chunk-{k:02d}.txt"); open(lst, "w").write("".join(f"file '{files[i]}'\n" for i in ids))
        pad = f"tpad=stop_mode=add:color=black:stop={tail_f}," if k == len(chunks) - 1 else ""
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", ov, "-filter_complex",
                        f"[0:v]{pad}setpts=PTS-STARTPTS{GRADE}[b];[b][1:v]overlay=eof_action=pass:format=auto,trim=end_frame={b - a},format=yuv420p,{TAG}[v]",
                        "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-x264-params", "aq-mode=3",
                        "-b:v", "35M", "-maxrate", "40M", "-bufsize", "80M", "-r", str(E.FPS), *COLOR, part], check=True)
        os.remove(ov); n = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                                               "stream=nb_read_packets", "-of", "csv=p=0", part], capture_output=True, text=True).stdout)
        print(f"chunk {k + 1}/{len(chunks)}: {n} frames (expected {b - a})", flush=True)
        if n != b - a: sys.exit(f"✗ chunk {k} has {n} frames, expected {b - a}")
    # audio: every piece's own (−16 LUFS, faded) audio end to end + the end-card silence, + SFX, −1 dBTP
    lst = os.path.join(wd, "all.txt"); open(lst, "w").write("".join(f"file '{files[i]}'\n" for i in E.ORDER))
    ns = round(total_f * 48000 / E.fps); voice = os.path.join(wd, "voice.wav"); mix = os.path.join(wd, "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-map", "0:a", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", voice], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice, "-i", os.path.join(E.V2, "audio", "sfx.wav"), "-filter_complex",
                    f"[0:a]apad=whole_len={ns},atrim=end_sample={ns}[v];[1:a]apad=whole_len={ns},atrim=end_sample={ns}[s];"
                    "[v][s]amix=inputs=2:normalize=0:duration=first,aresample=192000,alimiter=limit=0.8414:level=disabled:attack=5:release=50:asc=1:latency=1,aresample=48000[a]",
                    "-map", "[a]", "-c:a", "pcm_s24le", mix], check=True)
    cl = os.path.join(wd, "chunks.txt"); open(cl, "w").write("".join(f"file '{p}'\n" for p in outs))
    up = os.path.join(od, f"{E.NAME}_upload_{h}p.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", cl, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", up], check=True)
    print("→", up, f"{total_f} frames = {total_f / E.fps:.2f}s")


def cmd_stills(E, ts):
    """graphics at the given timeline times, composited over the real frame (rendered piece if present, else black) → sheet"""
    X = load_layers(E); od = os.path.join(E.V2, "stills-check"); os.makedirs(od, exist_ok=True)
    pf = os.path.join(od, "props.json"); tail_f = round(E.TAIL * E.fps)
    json.dump({"layers": X, "width": 1280, "height": 720, "fps": E.fps, "durationInFrames": E.TOTAL_F + tail_f}, open(pf, "w"))
    pdir = pieces_dir(E, 1440); outs = []
    for t in ts:
        f = min(round(t * E.fps), E.TOTAL_F + tail_f - 1); ov = os.path.join(od, f"ov-{f}.png"); out = os.path.join(od, f"still-{t:07.2f}.jpg")
        subprocess.run(["npx", "remotion", "still", "src/firstgen/index.ts", "FgStack", ov, f"--props={pf}", f"--frame={f}", "--log=error"], cwd=APP, check=True)
        pid = next((i for i in E.ORDER if E.T[i] <= t < E.T[i] + E.D[i]), None)
        src = os.path.join(pdir, f"{E.ORDER.index(pid) + 1:02d}-{pid}.mov") if pid else None
        if src and os.path.exists(src):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t - E.T[pid]:.3f}", "-i", src, "-i", ov, "-frames:v", "1", "-filter_complex",
                            "[0:v]scale=1280:720[b];[b][1:v]overlay", out], check=True)
        else:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x303030:s=1280x720", "-i", ov, "-frames:v", "1",
                            "-filter_complex", "[0:v][1:v]overlay", out], check=True)
        os.remove(ov); outs.append(out)
    print("\n".join(outs))


if __name__ == "__main__":
    E = Ctx(sys.argv[1]); c = sys.argv[2]
    if c == "plan": cmd_plan(E)
    elif c == "sfx": cmd_sfx(E)
    elif c == "stills": cmd_stills(E, [float(x) for x in sys.argv[3].split(",")])
    elif c == "final":
        with status.step(E.JOB, "render", "engine-final", media_s=sum(E.D.values()), label="Final render (graphics over the cut)"):
            cmd_final(E, int(sys.argv[sys.argv.index("--h") + 1]) if "--h" in sys.argv else 1440)
    else: sys.exit(__doc__)
