# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile", "pyloudnorm", "opencv-python-headless"]
# ///
"""
event/build.py — EVENT-mode timeline engine (music-led recap edits). Separate from the talking-head
pipeline: it never touches splice.sh / cuts.json. It reuses the WhisperX transcript (for bite
timing), HyperFrames parts (graphics) and ffmpeg (render/export).

  uv run workflows/event/build.py projects/<job> [--plan] [--tag v1] [--jobs 4]
  uv run workflows/event/build.py projects/<job> --final-audio <mix.wav> --out <final.mp4>
      final export: delivered mix untouched, H.264 High 4.2 CRF 12 (slow, ≤45 Mbps), AAC 320k

Reads  projects/<job>/event/cut.json   (authored edit: sections, beat-cut shots, bites, cutaways)
Writes projects/<job>/event/timeline.json  (resolved: every shot/bite/label with timeline times)
       projects/<job>/event/mix/{mix,dialogue,bed,ambience}.wav  (48 kHz float32 stems; NO loudness
         normalize: Auphonic owns final loudness)
       projects/<job>/outputs/<job>.preview-<tag>.mp4
--plan stops after timeline.json (no media work) so runtime/section times can be checked first.

cut.json items (in order):
  {"section": "S1 Intro"}                         marker: records the section start time
  {"shot": "BR/C0143", "in": 0.5, "beats": 9}     beat-cut shot: ends on the Nth grid beat after it starts
  {"shot": "HF/endscreen.mp4", "secs": 7.0}       fixed-length shot
cut.json "graphics": {"logo_at": 8.4} starts the logo intro (and the watermark after it) later than 0 s.
  {"bite": "D1", "src": "AM/C0242", "in": 3.60, "out": 11.91,
   "vpre": 0.3, "vpost": 0.4,                     picture handles around the words (seconds)
   "apre": 0.10, "apost": 0.15,                   audio handles around the words
   "cut":  [{"at": 2.0, "dur": 2.4, "src": "BR/C0262", "in": 1.0}],   picture cutaways (bite audio runs on)
   "over": [["BR/C0161", 0.5, 2.5], ...]}         OR replace the whole bite picture (last shot fills)
Shot audio: BR (b-roll) → ambience at mix.amb_rms_db; AM/TM/HF → muted ("audio": "mute"|"amb" overrides).
Picture finishing (cut.json "finish"): every camera shot (AM/BR/TM) is stabilized (stabilize.py, two-pass,
fixed per-shot zoom into the 4K headroom) and graded in the same pass: grade.py matches it to the hero reference
(finish.hero) then applies the one shared look. Per-shot zoom/shake numbers → event/cache/finish-report.json.
"stab": false on a shot skips stabilization (grade still applies).
Music bed: track beat grid (period, phase) → "blocks" of track beats [from, to) concatenated on beats with
short equal-power crossfades; ducked by mix.duck_db under every bite (duck_down before / duck_up after).
"""
import concurrent.futures as cf, hashlib, json, math, os, subprocess, sys

import numpy as np, pyloudnorm as pyln, soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade, pick, stabilize  # noqa: E402

SR = 48000


def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode:
        sys.exit(f"command failed: {' '.join(cmd)[:300]}\n{p.stderr[-1500:]}")
    return p.stdout


def probe_dur(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def load_audio(path, ss, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(ss, 0):.6f}", "-t", f"{dur:.6f}", "-i", path,
                          "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    n = int(round(dur * SR))
    if len(x) < n:
        x = np.vstack([x, np.zeros((n - len(x), 2), np.float32)])
    return x[:n]


def fade(x, fin, fout):
    n = len(x)
    a, b = min(int(fin * SR), n), min(int(fout * SR), n)
    if a:
        x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None]
    if b:
        x[n - b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None]
    return x


class Job:
    def __init__(self, job_dir):
        self.dir = os.path.abspath(job_dir)
        self.name = os.path.basename(self.dir)
        self.cut = json.load(open(os.path.join(self.dir, "event", "cut.json")))
        num, den = self.cut.get("fps", [60000, 1001])
        self.fps = num / den
        self.roots = {k: (v if os.path.isabs(v) else os.path.join(self.dir, v)) for k, v in self.cut["roots"].items()}
        self.period = self.cut["grid"]["period"]
        self._dur = {}

    def path(self, ref):
        root, rest = ref.split("/", 1)
        p = os.path.join(self.roots[root], rest)
        if not os.path.exists(p):
            for ext in (".MP4", ".mp4", ".mov", ".MOV"):
                if os.path.exists(p + ext):
                    return p + ext
            sys.exit(f"missing source {ref} → {p}")
        return p

    def dur(self, ref):
        if ref not in self._dur:
            self._dur[ref] = probe_dur(self.path(ref))
        return self._dur[ref]

    def f(self, secs):              # seconds → frames
        return int(round(secs * self.fps))

    def t(self, frames):            # frames → seconds
        return frames / self.fps

    # ---------- resolve the edit into an absolute timeline ----------
    def resolve(self):
        cur = 0                     # timeline cursor (frames)
        shots, bites, sections, ids, warn = [], [], [], {}, []

        def add_shot(ref, src_in, nfr, audio=None, sid=None, role="shot", stab=True):
            nonlocal cur
            root = ref.split("/", 1)[0]
            audio = audio or ("amb" if root == "BR" and self.cut["mix"].get("ambience", True) else "mute")
            avail = self.dur(ref) - src_in
            if self.t(nfr) > avail + 0.02:
                warn.append(f"{ref} in={src_in:.2f} needs {self.t(nfr):.2f}s, only {avail:.2f}s available (last frame held)")
            s = {"src": ref, "in": round(src_in, 4), "start_f": cur, "frames": nfr, "audio": audio, "role": role,
                 "stab": (stab if root != "HF" else False)}
            if sid:
                s["id"] = sid
                ids[sid] = s
            shots.append(s)
            cur += nfr
            return s

        def beat_end(start_f, beats):
            t0 = self.t(start_f)
            k = math.ceil((t0 + 0.25 * self.period) / self.period) + beats - 1
            return self.f(k * self.period)

        for it in self.cut["items"]:
            if "section" in it:
                sections.append({"name": it["section"], "start": round(self.t(cur), 3)})
            elif "shot" in it:
                if "beats" in it:
                    nfr = beat_end(cur, it["beats"]) - cur
                else:
                    nfr = self.f(it["secs"])
                t_in, pk = it.get("in", 0.0), None
                if t_in == "auto":       # best moment inside the clip at the exact on-beat length (pick.py)
                    pk = pick.best_window(self.dir, it["shot"], round(self.t(nfr), 3), it.get("lo"), it.get("hi"))
                    t_in = pk["in"]
                sh = add_shot(it["shot"], t_in, nfr, it.get("audio"), it.get("id"), stab=it.get("stab", True))
                for k in ("type", "subj"):
                    if k in it:
                        sh[k] = it[k]
                if pk:
                    sh["pick"] = {k: pk[k] for k in ("score", "shake", "pan", "act", "grade")}
                    if pk["grade"] == "D":
                        warn.append(f"{it['shot']} best window is grade D (shake {pk['shake']} px, pan {pk['pan']})")
            elif "bite" in it:
                vpre, vpost = it.get("vpre", 0.3), it.get("vpost", 0.4)
                apre, apost = it.get("apre", 0.10), it.get("apost", 0.15)
                v_in = it["in"] - vpre
                nfr = self.f(it["out"] + vpost - v_in)
                start = cur
                bite = {"id": it["bite"], "src": it["src"], "in": it["in"], "out": it["out"], "apre": apre, "apost": apost,
                        "iso": it.get("iso"), "fade_in": it.get("fade_in", self.cut["mix"].get("bite_fade_in", 0.042)),
                        "fade_out": it.get("fade_out", self.cut["mix"].get("bite_fade_out", 0.05)),
                        "audio_tl": round(self.t(start) + vpre - apre, 4),
                        "words_tl": [round(self.t(start) + vpre, 4), round(self.t(start) + vpre + it["out"] - it["in"], 4)],
                        "start_f": start, "frames": nfr}
                bites.append(bite)
                ids[it["bite"]] = bite
                # picture: own clip, with cutaways, or fully replaced ("over")
                if "over" in it:
                    left = nfr
                    for i, (ref, sin, secs) in enumerate(it["over"]):
                        n = left if i == len(it["over"]) - 1 else min(self.f(secs), left)
                        add_shot(ref, sin, n, "mute", role=f"bite:{it['bite']}:over")
                        left -= n
                else:
                    pieces, pos = [], 0
                    for c in sorted(it.get("cut", []), key=lambda c: c["at"]):
                        a = self.f(c["at"]); n = min(self.f(c["dur"]), nfr - a)   # a cutaway never outruns its bite
                        if a > pos:
                            pieces.append((it["src"], v_in + self.t(pos), a - pos, "own", it.get("stab", True)))
                        pieces.append((c["src"], c.get("in", 0.0), n, "cutaway", c.get("stab", True)))
                        pos = a + n
                    if pos < nfr:
                        pieces.append((it["src"], v_in + self.t(pos), nfr - pos, "own", it.get("stab", True)))
                    for ref, sin, n, kind, stb in pieces:
                        add_shot(ref, sin, n, "mute", role=f"bite:{it['bite']}:{kind}", stab=stb)
                assert cur == start + nfr
        self.total_f = cur
        # slow push-in / pull-out on STATIC shots only (camera path speed after smoothing below the threshold)
        sz = self.cut.get("finish", {}).get("slow_zoom")
        if sz:
            k = 0
            for sh in shots:
                root = sh["src"].split("/", 1)[0]
                if root not in ("AM", "BR", "TM") or (isinstance(sh.get("stab"), dict) and sh["stab"].get("punch")):
                    continue                    # a punch-in is already a framing move: no slow zoom on top
                try:
                    d = pick.load(self.dir, sh["src"])
                except FileNotFoundError:
                    continue
                f2 = d["fps"]; i0 = int(sh["in"] * f2); i1 = max(i0 + 1, int((sh["in"] + self.t(sh["frames"])) * f2))
                pan = float(np.percentile(d["pan"][i0:i1], 75)) if i1 <= len(d["pan"]) else 1e9
                sh["pan_p75"] = round(pan, 1)
                if pan < sz["static_pan_px_s"]:
                    amt = sz["amount"][k % len(sz["amount"])]
                    sh["ramp"] = [1.0, amt] if k % 2 == 0 else [amt, 1.0]     # alternate: never two the same way
                    k += 1
        labels = []
        pj = os.path.join(self.dir, "hf-graphics", "parts.json")
        pdur = {k: v["dur"] for k, v in json.load(open(pj))["parts"].items()} if os.path.exists(pj) else {}
        for lab in self.cut.get("graphics", {}).get("labels", []):
            tgt = ids[lab["at"]]
            t0 = self.t(tgt["start_f"]) + lab.get("offset", 0.0)
            labels.append({"part": lab["part"], "start": round(t0, 4)})
            # a name label lives only on its speaker's own picture: it must start and end inside ONE shot of that
            # person (never bleed into a cutaway or the next shot, which would name the wrong face)
            if lab["part"] in pdur:
                t1 = t0 + pdur[lab["part"]]
                host = [x for x in shots if self.t(x["start_f"]) <= t0 + 1e-6 < self.t(x["start_f"] + x["frames"])]
                h = host[0] if host else None
                if h is None or t1 > self.t(h["start_f"] + h["frames"]) + 1e-3 or \
                        ("bite" in lab["at"] or lab["at"] in [b["id"] for b in bites]) and not h["role"].endswith(":own"):
                    warn.append(f"label {lab['part']} {t0:.2f}–{t1:.2f}s is not inside one own-picture shot of its speaker")
        end_start = self.t(ids["END"]["start_f"]) if "END" in ids else self.t(cur)
        tl = {"job": self.name, "fps": self.cut.get("fps"), "duration": round(self.t(cur), 4), "frames": cur,
              "sections": sections, "shots": shots, "bites": bites, "labels": labels,
              "end_screen_start": round(end_start, 4), "warnings": warn,
              "beat_cuts": [round(self.t(s["start_f"]), 4) for s in shots]}
        self.tl = tl
        json.dump(tl, open(os.path.join(self.dir, "event", "timeline.json"), "w"), indent=1)
        return tl

    # ---------- picture ----------
    def frames_rgb(self, src, times, w=640, h=360, punch=None):
        out = []
        crop = ""
        if punch:                       # measure the punch-in's own pixels, not the full frame's windows
            cw = int(3840 / punch[2]); ch = int(cw * 9 / 16)
            crop = f"crop={cw}:{ch}:{int(min(max(punch[0] - cw / 2, 0), 3840 - cw))}:{int(min(max(punch[1] - ch / 2, 0), 2160 - ch))},"
        for t in times:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", src, "-frames:v", "1", "-vf",
                                  f"{crop}scale={w}:{h}:in_color_matrix=bt709:in_range=tv,format=rgb24", "-f", "rawvideo", "-"],
                                 capture_output=True).stdout
            if len(raw) == w * h * 3:
                out.append(np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32) / 255)
        return out

    def hero(self):
        if not hasattr(self, "_hero"):
            fin = self.cut.get("finish", {})
            h = fin["hero"]
            st = grade.stats(self.frames_rgb(self.path(h["src"]), h["times"]))
            st.update({k: v for k, v in h.get("override", {}).items()})
            self._hero = st
        return self._hero

    def render_shot(self, s, cache):
        src = self.path(s["src"])
        if self.cut.get("finish") and s["src"].split("/", 1)[0] in ("AM", "BR", "TM"):
            return self.finish_shot(s, src, cache)
        key = hashlib.sha1(f"{src}|{s['in']}|{s['frames']}|v2".encode()).hexdigest()[:16]
        out = os.path.join(cache, f"{key}.mov")
        if os.path.exists(out):
            return out
        ss = max(s["in"] - 0.25 / self.fps, 0)
        hw = ["-hwaccel", "videotoolbox"] if src.upper().endswith(".MP4") and sys.platform == "darwin" else []
        vf = (f"scale=1920:1080:flags=lanczos,fps={self.cut['fps'][0]}/{self.cut['fps'][1]},"
              f"tpad=stop_mode=clone:stop={s['frames']},format=yuv422p10le,"
              "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
        run(["ffmpeg", "-v", "error", "-y", *hw, "-ss", f"{ss:.6f}", "-i", src, "-frames:v", str(s["frames"]),
             "-vf", vf, "-an", "-c:v", "prores_ks", "-profile:v", "1", "-vendor", "apl0",
             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
             out + ".tmp.mov"])
        os.replace(out + ".tmp.mov", out)
        return out

    def stab_strength(self, s):
        """v8: partial, translation-only stabilization scaled to the measured shake of THIS window (p75, 1080p px).
        Reasonably steady shots (< 8 px) are left alone. A cut.json stab dict may pin "strength"."""
        o = s["stab"] if isinstance(s.get("stab"), dict) else {}
        try:
            d = pick.load(self.dir, s["src"]); f2 = d["fps"]
            i0 = int(s["in"] * f2); i1 = max(i0 + 1, int((s["in"] + self.t(s["frames"])) * f2))
            sh = float(np.percentile(d["jitter"][i0:i1], 75))
        except Exception:
            sh = 0.0
        if "strength" in o:
            return o["strength"], round(sh, 1)
        st = 0.0 if sh < 8 else 0.5 if sh < 15 else 0.65 if sh < 25 else 0.8
        return st, round(sh, 1)

    # ---------- GROUP grade mode (finish.mode = "group", grade.group_transform) ----------
    def group_of(self, ref, src_in=None):
        """members are "ROOT/CLIP" or "ROOT/CLIP@a-b" (source-time range, for one file holding two angles);
        a range match wins over a whole-file match."""
        gs = self.cut["finish"].get("groups", {})
        if src_in is not None:
            for g, v in gs.items():
                for m in v["members"]:
                    if "@" in m and m.split("@")[0] == ref:
                        a, b = (float(x) for x in m.split("@")[1].split("-"))
                        if a <= src_in < b:
                            return g
        for g, v in gs.items():
            if ref in v["members"]:
                return g
        sys.exit(f"finish.mode=group: {ref} is in no lighting group")

    def group_stats(self, g):
        if not hasattr(self, "_gst"):
            self._gst = {}
        if g not in self._gst and self.cut["finish"]["groups"][g].get("stats"):
            self._gst[g] = self.cut["finish"]["groups"][g]["stats"]      # frozen (approved) group match
        if g not in self._gst:
            frames = []
            for sh in self.tl["shots"]:
                if sh["src"].split("/", 1)[0] in ("AM", "BR", "TM") and self.group_of(sh["src"], sh["in"]) == g:
                    d = self.t(sh["frames"]); pun = sh["stab"].get("punch") if isinstance(sh.get("stab"), dict) else None
                    frames += self.frames_rgb(self.path(sh["src"]), [sh["in"] + d * f for f in (0.15, 0.5, 0.85)], punch=pun)
            self._gst[g] = grade.stats(frames)
        return self._gst[g]

    def shot_cube(self, s, src, path, trim=None):
        fin = self.cut["finish"]
        d = self.t(s["frames"])
        pun = s["stab"].get("punch") if isinstance(s.get("stab"), dict) else None
        st = grade.stats(self.frames_rgb(src, [s["in"] + d * f for f in (0.15, 0.5, 0.85)], punch=pun))
        if fin.get("mode") == "group":
            g = self.group_of(s["src"], s["in"])
            return st, grade.write_cube_group(path, self.group_stats(g), self.hero(), shot=st,
                                              trim=[fin.get("group_trims", {}).get(g),
                                                    fin.get("shot_trims", {}).get(f"{s['src']}@{s['in']}")])
        return st, grade.write_cube(path, st, self.hero(), trim=trim)

    def finish_shot(self, s, src, cache):
        fin = self.cut["finish"]
        trim = None if fin.get("mode") == "group" else fin.get("trims", {}).get(f"{s['src']}@{s['in']}")
        strength, shake = self.stab_strength(s)
        ver = json.dumps({"look": grade.LOOK, "fin": {k: v for k, v in fin.items() if k not in ("slow_zoom", "trims")},
                          "stab": s.get("stab", True), "ramp": s.get("ramp"), "trim": trim, "str": strength, "v": 4},
                         sort_keys=True)
        key = hashlib.sha1(f"{src}|{s['in']}|{s['frames']}|{ver}".encode()).hexdigest()[:16]
        out = os.path.join(cache, f"{key}.mov"); rep = out + ".json"
        if os.path.exists(out) and os.path.exists(rep):
            return out
        st, cube = self.shot_cube(s, src, os.path.join(cache, f"{key}.cube"), trim)
        if s.get("stab", True) is not False:
            o = s["stab"] if isinstance(s.get("stab"), dict) else {}
            r = stabilize.render(src, s["in"], s["frames"], out + ".tmp.mov", self.fps, cube=cube,
                                 smooth_s=o.get("smooth_s", fin.get("smooth_s", 0.5)),
                                 max_zoom=o.get("max_zoom", fin.get("max_zoom", 1.25)),
                                 clip_dur=self.dur(s["src"]), ramp=s.get("ramp"),
                                 strength=strength, rotate=o.get("rotate", False), punch=o.get("punch"))
            r["shake_p75"] = shake
        else:
            esc = cube.replace(":", "\\:").replace("'", "\\'")
            ss = max(s["in"] - 0.25 / self.fps, 0)
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.6f}", "-i", src, "-frames:v", str(s["frames"]), "-vf",
                 f"scale=1920:1080:flags=lanczos:in_color_matrix=bt709:in_range=tv,format=rgb24,"
                 f"lut3d=file='{esc}':interp=tetrahedral,scale=out_color_matrix=bt709:out_range=tv,"
                 f"fps={self.cut['fps'][0]}/{self.cut['fps'][1]},tpad=stop_mode=clone:stop={s['frames']},format=yuv422p10le,"
                 "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
                 "-an", "-c:v", "prores_ks", "-profile:v", "1", "-vendor", "apl0", "-color_primaries", "bt709",
                 "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv", out + ".tmp.mov"])
            r = {"zoom": 1.0, "stab": False}
        r.update({"src": s["src"], "in": s["in"], "frames": s["frames"], "role": s["role"], "ramp": s.get("ramp"), "trim": trim,
                  "start": round(self.t(s["start_f"]), 3),
                  "stats": {k: round(v, 3) for k, v in st.items() if isinstance(v, float)}})
        os.replace(out + ".tmp.mov", out)
        json.dump(r, open(rep, "w"))
        return out

    def picture(self, jobs):
        cache = os.path.join(self.dir, "event", "cache", "shots"); os.makedirs(cache, exist_ok=True)
        with cf.ThreadPoolExecutor(jobs) as ex:
            files = list(ex.map(lambda s: self.render_shot(s, cache), self.tl["shots"]))
        lst = os.path.join(self.dir, "event", "cache", "concat.txt")
        with open(lst, "w") as fh:
            for p in files:
                fh.write(f"file '{p}'\n")
        out = os.path.join(self.dir, "event", "cache", "picture.mov")
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
        reps = [json.load(open(p + ".json")) for p in files if os.path.exists(p + ".json")]
        json.dump(reps, open(os.path.join(self.dir, "event", "cache", "finish-report.json"), "w"), indent=1)
        for r in reps:
            if r.get("too_shaky"):
                print(f"⚠ too shaky to save: {r['src']} @ {r['in']} (needs zoom {r['need']})")
        n = int(run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                     "stream=nb_read_packets", "-of", "csv=p=0", out]).strip())
        if n != self.total_f:
            sys.exit(f"picture has {n} frames, timeline expects {self.total_f}")
        return out

    # ---------- sound ----------
    def bed(self, n):
        b = self.cut["bed"]
        track = os.path.join(self.dir, b["track"])
        y = load_audio(track, 0, probe_dur(track))
        pos = lambda beat: int(round((b["phase"] + beat * b["period"]) * SR))
        xf = int(0.012 * SR)
        out = []
        for i, (b0, b1) in enumerate(b["blocks"]):
            a, z = pos(b0), min(pos(b1) if b1 is not None else len(y), len(y))
            seg = y[a:z].copy()
            if out and xf:
                pre = y[a - xf:a].copy() * np.sin(np.linspace(0, np.pi / 2, xf))[:, None]
                out[-1][-xf:] = out[-1][-xf:] * np.cos(np.linspace(0, np.pi / 2, xf))[:, None] + pre
            out.append(seg)
        bed = np.vstack(out)
        if len(bed) < n:
            print(f"⚠ bed is {len(bed)/SR:.1f}s, timeline {n/SR:.1f}s: padding with silence")
            bed = np.vstack([bed, np.zeros((n - len(bed), 2), np.float32)])
        bed = bed[:n] * 10 ** (b.get("gain_db", 0) / 20)
        fade(bed, b.get("fade_in", 1.5), 0)
        fo = b.get("fade_out", 5.0)
        k = int(fo * SR)
        bed[n - k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None] ** 2
        return bed

    def duck_env(self, n):
        m = self.cut["mix"]
        t = np.arange(n) / SR
        db = np.zeros(n)
        for bt in self.tl["bites"]:
            a, z = bt["words_tl"]
            d = np.zeros(n)
            down0 = a - m["duck_down"]
            d = np.where((t >= down0) & (t < a), m["duck_db"] * (t - down0) / m["duck_down"], d)
            d = np.where((t >= a) & (t <= z), m["duck_db"], d)
            d = np.where((t > z) & (t < z + m["duck_up"]), m["duck_db"] * (1 - (t - z) / m["duck_up"]), d)
            db = np.minimum(db, d)
        return 10 ** (db / 20)

    def sound(self):
        m = self.cut["mix"]
        n = int(round(self.tl["duration"] * SR))
        meter = pyln.Meter(SR)
        dlg, amb = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)
        report = []
        for bt in self.tl["bites"]:
            ss = bt["in"] - bt["apre"]; d = bt["out"] + bt["apost"] - ss
            if bt.get("iso"):                   # venue/DJ music under this bite → Demucs-isolated voice (isolate.py)
                y, _sr = sf.read(os.path.join(self.dir, bt["iso"]["path"]), dtype="float32")
                a0 = int(round((ss - bt["iso"]["t0"]) * SR)); x = y[a0:a0 + int(round(d * SR))].copy()
                if len(x) < int(round(d * SR)):
                    x = np.vstack([x, np.zeros((int(round(d * SR)) - len(x), 2), np.float32)])
            else:
                x = load_audio(self.path(bt["src"]), ss, d)
            lufs = meter.integrated_loudness(x)
            g = m["dialogue_lufs"] - lufs
            x = fade(x * 10 ** (g / 20), bt.get("fade_in", m.get("bite_fade_in", 0.042)),
                     bt.get("fade_out", m.get("bite_fade_out", 0.05)))   # 2–3 frames: no clicks
            a = int(round(bt["audio_tl"] * SR))
            dlg[a:a + len(x)] += x[:max(0, min(len(x), n - a))]
            report.append(f"{bt['id']}: {lufs:.1f} LUFS → gain {g:+.1f} dB")
        for s in self.tl["shots"]:
            if s["audio"] != "amb":
                continue
            d = self.t(s["frames"])
            x = load_audio(self.path(s["src"]), s["in"], d)
            rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
            g = min(m["amb_rms_db"] - rms, 12.0)
            x = fade(x * 10 ** (g / 20), m.get("amb_fade", 0.08), m.get("amb_fade", 0.08))
            a = int(round(self.t(s["start_f"]) * SR))
            amb[a:a + len(x)] += x[:max(0, min(len(x), n - a))]
        # audio overlays (e.g. the ovation's real applause covering a recording that ends on a word): start `lead` s
        # before the named bite's audio ends, synced to the picture of the same source, run to the end of that
        # source's contiguous shots
        for ov in m.get("overlays", []):
            bt = next(b for b in self.tl["bites"] if b["id"] == ov["bite"])
            a_end = bt["audio_tl"] + (bt["out"] + bt["apost"]) - (bt["in"] - bt["apre"])
            t_s = a_end - ov["lead"]
            fr = self.f(t_s)
            run_ = [x for x in self.tl["shots"] if x["src"] == ov["src"]]
            host = next(x for x in run_ if x["start_f"] <= fr < x["start_f"] + x["frames"])
            src_t = host["in"] + t_s - self.t(host["start_f"])
            end_f = host["start_f"] + host["frames"]
            for x in run_:
                if x["start_f"] == end_f:
                    end_f += x["frames"]
            dur = self.t(end_f) - t_s
            y, _ = sf.read(os.path.join(self.dir, ov["wav"]), dtype="float32")
            a0 = int(round(src_t * SR)); x = y[a0:a0 + int(round(dur * SR))].copy()
            rms = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
            x = fade(x * 10 ** ((ov["rms_db"] - rms) / 20), ov.get("fade_in", 0.1), ov.get("fade_out", 0.6))
            a = int(round(t_s * SR)); amb[a:a + len(x)] += x[:max(0, min(len(x), n - a))]
            print(f"overlay {ov['wav']}: {t_s:.2f}–{t_s + dur:.2f}s (src {src_t:.2f}), {ov['lead']} s before {ov['bite']} ends")
        bed = (self.bed(n) * self.duck_env(n)[:, None]).astype(np.float32)
        mix = dlg + amb + bed
        d = os.path.join(self.dir, "event", "mix"); os.makedirs(d, exist_ok=True)
        for name, x in (("mix", mix), ("dialogue", dlg), ("ambience", amb), ("bed", bed)):
            sf.write(os.path.join(d, f"{name}.wav"), x, SR, subtype="FLOAT")
        peak = 20 * np.log10(np.abs(mix).max() + 1e-9)
        print("\n".join(report))
        print(f"mix: {meter.integrated_loudness(mix):.1f} LUFS integrated, peak {peak:.1f} dBFS (not normalized)")
        return os.path.join(d, "mix.wav"), peak

    # ---------- composite + export ----------
    def export(self, picture, mix, peak, tag, final=False, out=None):
        parts = json.load(open(os.path.join(self.dir, "hf-graphics", "parts.json")))
        hf = os.path.join(self.dir, "hf-graphics")
        wm = parts["watermark"]
        T = self.tl["duration"]
        inputs = ["-i", picture]
        chain, last, k = [], "0:v", 1
        logo_at = self.cut.get("graphics", {}).get("logo_at", 0.0)   # > 0 when the video opens cold (e.g. testimonials)
        overlays = [("logo-intro", logo_at)] + [(l["part"], l["start"]) for l in self.tl["labels"]]
        for pid, t0 in overlays:
            p = parts["parts"][pid]
            inputs += ["-i", os.path.join(hf, p["clip"])]
            chain.append(f"[{k}:v]setpts=PTS-STARTPTS+{t0:.4f}/TB[o{k}]")
            chain.append(f"[{last}][o{k}]overlay=eof_action=pass:enable='between(t,{t0:.4f},{t0 + p['dur']:.4f})'[v{k}]")
            last, k = f"v{k}", k + 1
        inputs += ["-loop", "1", "-i", os.path.join(hf, wm["png"])]
        chain.append(f"[{k}:v]scale={wm['w']}:{wm['h']}:flags=lanczos,format=rgba,colorchannelmixer=aa={wm['opacity']}[wm]")
        chain.append(f"[{last}][wm]overlay={wm['x']}:{wm['y']}:enable='between(t,{wm['from'] + logo_at},{self.tl['end_screen_start'] - 0.0005:.4f})'[v{k}]")
        last, k = f"v{k}", k + 1
        cap = self.cut.get("graphics", {}).get("captions")      # one full-length alpha track from captions.py
        if cap:
            inputs += ["-i", os.path.join(self.dir, cap)]
            chain.append(f"[{last}][{k}:v]overlay=eof_action=pass[v{k}]")
            last, k = f"v{k}", k + 1
        chain.append(f"[{last}]format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout]")
        trim = min(0.0, -1.0 - peak)   # static safety trim only if the float mix would clip the AAC
        inputs += ["-i", mix]
        out = out or os.path.join(self.dir, "outputs", f"{self.name}.preview-{tag}.mp4")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(chain),
             "-map", "[vout]", "-map", f"{k}:a", "-af", f"volume={trim:.2f}dB",
             *(["-c:v", "libx264", "-preset", "slow", "-crf", "12", "-maxrate", "45M", "-bufsize", "90M",
                "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-x264-params", "keyint=120:min-keyint=60"]
               if final else ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high"]),
             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
             "-c:a", "aac", "-b:a", "320k" if final else "256k", "-ar", "48000", "-t", f"{T:.4f}", "-movflags", "+faststart", out])
        if trim < 0:
            print(f"preview audio trimmed {trim:.1f} dB (static) to keep peaks under -1 dBFS")
        return out


def main():
    a = sys.argv[1:]
    job = Job(a[0])
    tag = a[a.index("--tag") + 1] if "--tag" in a else "v1"
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 4
    tl = job.resolve()
    print(f"timeline {tl['duration']:.2f}s ({int(tl['duration'] // 60)}:{tl['duration'] % 60:05.2f}), "
          f"{len(tl['shots'])} shots, {len(tl['bites'])} bites")
    for s in tl["sections"]:
        print(f"  {int(s['start'] // 60)}:{s['start'] % 60:05.2f}  {s['name']}")
    for w in tl["warnings"]:
        print("⚠", w)
    if "--plan" in a:
        return
    if "--grade-sheet" in a:           # write each camera shot's cube (no render) for a graded contact sheet
        d = os.path.join(job.dir, "event", "regrade", "cubes"); os.makedirs(d, exist_ok=True)
        cams = [s for s in tl["shots"] if not s["src"].startswith("HF")]
        for i, s in enumerate(cams):
            job.shot_cube(s, job.path(s["src"]), os.path.join(d, f"{i:02d}.cube"),
                          job.cut["finish"].get("trims", {}).get(f"{s['src']}@{s['in']}"))
        if job.cut["finish"].get("mode") == "group":
            for g in job.cut["finish"]["groups"]:
                st = job.group_stats(g)
                print(f"group {g:12s} p2 {st['p2']:.3f} p25 {st['p25']:.3f} p50 {st['p50']:.3f} p75 {st['p75']:.3f} sat {st['sat']:.3f} neutral {[round(v, 3) for v in st['neutral']]}")
            h = job.hero(); print(f"hero  p2 {h['p2']:.3f} p25 {h['p25']:.3f} p50 {h['p50']:.3f} p75 {h['p75']:.3f} sat {h['sat']:.3f} neutral {[round(v, 3) for v in h['neutral']]}")
        print(f"{len(cams)} cubes → {d}")
        return
    pic = job.picture(jobs)
    if "--final-audio" in a:
        # FINAL: the delivered mix (e.g. the Auphonic remix, already at −14 LUFS / true-peak limited) goes on
        # untouched — no stems rebuilt, no safety trim — with the high-bitrate H.264 settings
        fa = os.path.abspath(a[a.index("--final-audio") + 1])
        out = os.path.abspath(a[a.index("--out") + 1])
        print(job.export(pic, fa, -99.0, tag, final=True, out=out))
        return
    mix, peak = job.sound()
    print(job.export(pic, mix, peak, tag))


if __name__ == "__main__":
    main()
