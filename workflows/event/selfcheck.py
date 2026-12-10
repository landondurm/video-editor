# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "soundfile", "pillow", "matplotlib"]
# ///
"""
event/selfcheck.py — self-check an EVENT-mode render before it goes to the user.

  uv run workflows/event/selfcheck.py projects/<job> <render.mp4> [--out <dir>]

Writes (default projects/<job>/event/check-<render-stem>/):
  logo-transition.jpg   4 stills across the 5.0–6.2 s logo move + the hand-off to the static watermark
  ducking.png           bed / dialogue envelopes (dBFS) around the first bite, with duck-down/up windows
  beat-cuts.jpg         stills either side of three music-only cuts + the cut-vs-beat error table
  silent-panelist.jpg   mid-frame of every muted talking shot (role=shot, AM source)
  end-screen.jpg        end screen +3 s (watermark must be gone)
  all-shots.jpg         2 stills (25 % / 75 %) of EVERY shot: warping, stabilization edges, colour mismatch
  stretches.txt         each music-only stretch with its shot types in order + adjacency check
  finish.txt            per-shot stabilization zoom / shake in→out (from event/cache/finish-report.json)
  before-after.jpg      raw source frame vs graded+stabilized render for the shots in --ba ref,ref,...
  report.txt            numbers: beat-cut errors, duck depth, runtime, section starts, file QC
"""
import json, os, subprocess, sys

import numpy as np, soundfile as sf
from PIL import Image, ImageDraw

job = os.path.abspath(sys.argv[1]); render = os.path.abspath(sys.argv[2])
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else \
    os.path.join(job, "event", f"check-{os.path.splitext(os.path.basename(render))[0]}")
os.makedirs(out, exist_ok=True)
tl = json.load(open(os.path.join(job, "event", "timeline.json")))
cut = json.load(open(os.path.join(job, "event", "cut.json")))
fps = cut["fps"][0] / cut["fps"][1]; P = cut["grid"]["period"]
rep = []


def still(t, w=640):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.4f}", "-i", render, "-frames:v", "1", "-vf",
                        f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    import io
    return Image.open(io.BytesIO(p)).convert("RGB")


def sheet(items, name, cols=2, w=640):
    ims = [(lab, still(t, w)) for lab, t in items]
    h = ims[0][1].height
    rows = (len(ims) + cols - 1) // cols
    s = Image.new("RGB", (cols * w, rows * (h + 26)), (16, 16, 16)); d = ImageDraw.Draw(s)
    for i, (lab, im) in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * (h + 26)
        s.paste(im, (x, y + 26)); d.text((x + 6, y + 6), lab, fill=(255, 210, 0))
    s.save(os.path.join(out, name), quality=90)


# 1 logo transition
sheet([(f"{t:.2f}s", t) for t in (4.8, 5.15, 5.45, 6.3)], "logo-transition.jpg")

# 2 ducking around the first bite (stems)
mixd = os.path.join(job, "event", "mix")
bed, sr = sf.read(os.path.join(mixd, "bed.wav")); dlg, _ = sf.read(os.path.join(mixd, "dialogue.wav"))
b0 = tl["bites"][0]; a, z = b0["words_tl"]
t0, t1 = a - 3, a + 4
win = int(0.05 * sr)
def env(x):
    seg = x[int(t0 * sr):int(t1 * sr)].mean(1)
    n = len(seg) // win
    return 20 * np.log10(np.sqrt((seg[:n * win].reshape(n, win) ** 2).mean(1)) + 1e-9)
eb, ed = env(bed), env(dlg); tt = t0 + np.arange(len(eb)) * 0.05
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(10, 3.6))
ax.plot(tt, eb, label="music bed (dBFS RMS, 50 ms)"); ax.plot(tt, ed, label="dialogue", alpha=0.8)
ax.axvspan(a - cut["mix"]["duck_down"], a, color="orange", alpha=0.2, label="duck down 0.5 s")
ax.axvline(a, color="k", lw=0.8); ax.set_ylim(-70, 0); ax.set_xlabel("timeline s"); ax.legend(loc="lower right", fontsize=8)
ax.set_title(f"Ducking at bite {b0['id']} (words start {a:.2f}s)"); fig.tight_layout(); fig.savefig(os.path.join(out, "ducking.png"), dpi=110)
pre = eb[(tt > a - 2.5) & (tt < a - 0.7)].mean(); dur = eb[(tt > a + 0.5) & (tt < min(z, t1) - 0.2)].mean()
rep.append(f"ducking @ {b0['id']}: bed {pre:.1f} dB before → {dur:.1f} dB under speech = {dur - pre:+.1f} dB (target {cut['mix']['duck_db']})")
# also the up-ramp after a mid-video bite
bm = tl["bites"][len(tl["bites"]) // 2]; zz = bm["words_tl"][1]
seg = lambda s, e: 20 * np.log10(np.sqrt((bed[int(s * sr):int(e * sr)] ** 2).mean()) + 1e-9)
rep.append(f"duck release @ {bm['id']}: under {seg(zz - 1.0, zz - 0.1):.1f} dB → +0.8 s {seg(zz + 0.9, zz + 1.6):.1f} dB")

# 3 beat cuts: every cut that starts a music-only shot following another music-only shot
music = [s for s in tl["shots"] if s["role"] == "shot"]
errs, cand = [], []
for s in music:
    t = s["start_f"] / fps
    prev = [x for x in tl["shots"] if x["start_f"] + x["frames"] == s["start_f"]]
    if prev and prev[0]["role"] == "shot":
        e = (t / P - round(t / P)) * P * 1000
        errs.append(abs(e)); cand.append(t)
rep.append(f"beat cuts: {len(errs)} music-to-music cuts, |error| max {max(errs):.1f} ms, mean {np.mean(errs):.1f} ms "
           f"(half a frame = {500 / fps:.1f} ms)")
pick = [cand[1], cand[len(cand) // 2], cand[-2]]
sheet([(f"cut {t:.3f}s  -1f", t - 1.5 / fps) for t in pick for _ in [0]] +
      [(f"cut {t:.3f}s  +1f", t + 1.5 / fps) for t in pick], "beat-cuts.jpg", cols=3, w=480)

# 4 silent panelist shots (AM source, muted, music-only)
sil = [s for s in tl["shots"] if s["role"] == "shot" and s["src"].startswith("AM/")]
sheet([(f"{s['src']} {s['start_f'] / fps:.2f}s ({s['frames'] / fps:.1f}s)", (s["start_f"] + s["frames"] / 2) / fps)
       for s in sil], "silent-panelist.jpg", cols=3, w=480)
rep.append("silent talking shots: " + ", ".join(f"{s['src']} {s['frames'] / fps:.1f}s" for s in sil))

# 5 end screen
sheet([("end screen +0.4s", tl["end_screen_start"] + 0.4), ("end screen +3s", tl["end_screen_start"] + 3.0)],
      "end-screen.jpg")

# 6 every shot, twice
shots = tl["shots"]
W2, H2 = 320, 180
cols = 8; rows = (len(shots) + cols - 1) // cols
canvas = Image.new("RGB", (cols * W2, rows * (2 * H2 + 30)), (12, 12, 12)); dr = ImageDraw.Draw(canvas)
for i, sh in enumerate(shots):
    x, y = (i % cols) * W2, (i // cols) * (2 * H2 + 30)
    for k, f in enumerate((0.25, 0.75)):
        canvas.paste(still((sh["start_f"] + sh["frames"] * f) / fps, W2).resize((W2, H2)), (x, y + 30 + k * H2))
    dr.text((x + 3, y + 2), f"{i} {sh['start_f'] / fps:.1f}s {sh['src'].split('/')[1][:8]} {sh.get('type', '')}", fill=(255, 210, 0))
    dr.text((x + 3, y + 15), sh["role"][:38], fill=(160, 200, 255))
canvas.save(os.path.join(out, "all-shots.jpg"), quality=85)

# 7 music-only stretches: types in order + adjacency rule (never the same type back to back)
lines, bad, cur_s = [], [], None
secs = [(s_["start"], s_["name"]) for s_ in tl["sections"]]
def sec_at(t):
    return [n for st, n in secs if st <= t + 0.02][-1]
run_, prev = [], None
def flush(r):
    if len(r) >= 2:
        lines.append(f"{sec_at(r[0]['start_f'] / fps)} @ {r[0]['start_f'] / fps:.2f}s: " +
                     " → ".join(f"{x.get('type', '?')}({x['frames'] / fps:.1f}s {x.get('subj', x['src'])})" for x in r))
for sh in shots:
    if run_ and sec_at(sh["start_f"] / fps) != sec_at(run_[0]["start_f"] / fps):
        flush(run_); run_ = []
    if sh["role"] == "shot" and not sh["src"].startswith("HF/"):
        if run_ and run_[-1].get("type") and run_[-1].get("type") == sh.get("type"):
            bad.append(f"{run_[-1]['src']} → {sh['src']} both {sh.get('type')}")
        run_.append(sh)
    else:
        flush(run_); run_ = []
flush(run_)
open(os.path.join(out, "stretches.txt"), "w").write("\n".join(lines) + "\n\nsame-type adjacencies: " +
                                                     (", ".join(bad) or "none") + "\n")
rep.append(f"music-only stretches: {len(lines)}, same-type adjacencies: {len(bad)}")

# 8 finishing report
fr = os.path.join(job, "event", "cache", "finish-report.json")
if os.path.exists(fr):
    F = json.load(open(fr))
    zs = [r["zoom"] for r in F if "zoom" in r]
    open(os.path.join(out, "finish.txt"), "w").write("\n".join(
        f"{r.get('start', 0):7.2f}s {r['src']:16s} in {r['in']:7.2f} strength {r.get('strength', 1):.2f} "
        f"{'(steady: not stabilized) ' if r.get('strength', 1) == 0 else ''}zoom {r.get('zoom', 1):.3f} "
        f"shake p75 {r.get('shake_p75', 0):5.1f}px  path-jitter {r.get('jitter_in', 0):6.2f}px → "
        f"{r.get('jitter_out', 0):.2f}  {'TOO SHAKY' if r.get('too_shaky') else ''}  p50 {r['stats'].get('p50', 0):.2f} "
        f"p98 {r['stats'].get('p98', 0):.2f}  {r['role']}" for r in F) + "\n")
    rep.append(f"stabilization: {len(F)} shots, zoom median {np.median(zs):.3f}, max {max(zs):.3f}, "
               f"too shaky: {sum(1 for r in F if r.get('too_shaky'))}")

# 9 before / after grade
if "--ba" in sys.argv:
    refs = sys.argv[sys.argv.index("--ba") + 1].split(",")
    pairs = []
    for ref in refs:
        sh = next(x for x in shots if x["src"].startswith(ref) or ref in x["src"])
        tm = sh["frames"] * 0.5 / fps
        root, clip = sh["src"].split("/", 1)
        d = cut["roots"][root]; d = d if os.path.isabs(d) else os.path.join(job, d)
        srcp = next(os.path.join(d, f) for f in os.listdir(d) if os.path.splitext(f)[0] == os.path.splitext(clip)[0])
        import io
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{sh['in'] + tm:.4f}", "-i", srcp, "-frames:v", "1", "-vf",
                            "scale=640:360:in_color_matrix=bt709", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True).stdout
        pairs.append((sh["src"], Image.open(io.BytesIO(b)).convert("RGB"), still(sh["start_f"] / fps + tm, 640)))
    cv = Image.new("RGB", (1280, len(pairs) * 386), (12, 12, 12)); dr = ImageDraw.Draw(cv)
    for i, (n, a_, b_) in enumerate(pairs):
        cv.paste(a_.resize((640, 360)), (0, i * 386 + 26)); cv.paste(b_.resize((640, 360)), (640, i * 386 + 26))
        dr.text((6, i * 386 + 6), f"{n}  BEFORE (raw)", fill=(255, 210, 0)); dr.text((646, i * 386 + 6), "AFTER (match + look + stab)", fill=(255, 210, 0))
    cv.save(os.path.join(out, "before-after.jpg"), quality=90)

# 10 cutaways vs. what's being said: every non-own picture inside a bite + the first shot after each bite
def words_of(src):
    root, clip = src.split("/", 1)
    tj = {"AM": "transcript/words.json", "BR": "broll-check/transcript/words.json", "TM": "testimonials/transcript/words.json"}[root]
    return next(c["words"] for c in json.load(open(os.path.join(job, tj)))["clips"]
                if os.path.splitext(c["clip"])[0] == os.path.splitext(clip)[0])
tags = {}
tp = os.path.join(job, "event", "shot-tags.json")
if os.path.exists(tp):
    tags = json.load(open(tp))
cl = []
for b in tl["bites"]:
    ws = words_of(b["src"]); off = b["words_tl"][0] - b["in"]          # timeline = source + off
    b0, b1 = b["start_f"], b["start_f"] + b["frames"]
    for sh in shots:
        if b0 <= sh["start_f"] < b1 and not sh["role"].endswith(":own"):
            a_, z_ = sh["start_f"] / fps, (sh["start_f"] + sh["frames"]) / fps
            under = " ".join(w["w"] for w in ws if a_ - 0.05 <= w["start"] + off < z_)
            cl.append(f"[{b['id']}] {a_:6.2f}–{z_:6.2f}s  {sh['src']:12s} ({tags.get(sh['src'], {}).get('subj', sh.get('subj', ''))})"
                      f"  under: \"{under}\"")
    nxt = next((x for x in shots if x["start_f"] == b1), None)
    if nxt is not None and nxt["role"] == "shot":
        last = " ".join(w["w"] for w in ws if w["end"] <= b["out"] + 0.01)[-70:]
        cl.append(f"[after {b['id']}] {b1 / fps:6.2f}s  {nxt['src']:12s} ({nxt.get('subj', tags.get(nxt['src'], {}).get('subj', ''))})"
                  f"  right after: \"…{last}\"")
open(os.path.join(out, "cutaways.txt"), "w").write("\n".join(cl) + "\n")
zl = [f"{sh['start_f'] / fps:7.2f}s {sh['src']:16s} pan p75 {sh.get('pan_p75', '?'):>6}  "
      f"{'push-in ' + str(sh['ramp'][1]) if sh.get('ramp') and sh['ramp'][1] > 1 else 'pull-out ' + str(sh['ramp'][0]) if sh.get('ramp') else 'none (moving camera)'}"
      for sh in shots if sh["src"].split("/")[0] in ("AM", "BR", "TM")]
open(os.path.join(out, "slow-zoom.txt"), "w").write("\n".join(zl) + "\n")
ramps = [sh["ramp"] for sh in shots if sh.get("ramp")]
same = sum(1 for a_, b_ in zip(ramps, ramps[1:]) if (a_[1] > 1) == (b_[1] > 1))
rep.append(f"slow zoom: consecutive same-direction pairs: {same}")
rep.append(f"slow zoom: {sum(1 for sh in shots if sh.get('ramp'))} static shots eased, "
           f"{sum(1 for sh in shots if sh.get('ramp') and sh['ramp'][0] > 1)} of them pull-outs")

# 11 file QC
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                "format=duration:stream=codec_type,width,height,r_frame_rate,color_primaries,color_transfer,nb_frames,duration",
                                "-of", "json", render], capture_output=True, text=True).stdout)
rep.append("file: " + json.dumps(pr["format"]) + " " + json.dumps(pr["streams"]))
bd = subprocess.run(["ffmpeg", "-v", "info", "-i", render, "-vf", "blackdetect=d=0.25:pix_th=0.06", "-an", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
rep.append("black frames: " + ("; ".join(l.split("]")[-1].strip() for l in bd.splitlines() if "black_start" in l) or "none"))
lu = subprocess.run(["ffmpeg", "-v", "info", "-i", render, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                    capture_output=True, text=True).stderr
summ = lu[lu.rfind("Summary:"):]
rep.append("loudness (preview file, not normalized): " + " ".join(l.strip() for l in summ.splitlines()
                                                                  if l.strip().startswith(("I:", "Peak:"))))
rep.append(f"runtime {tl['duration']:.2f}s")
rep += [f"  {int(s['start'] // 60)}:{s['start'] % 60:05.2f}  {s['name']}" for s in tl["sections"]]
open(os.path.join(out, "report.txt"), "w").write("\n".join(rep) + "\n")
print("\n".join(rep)); print(out)
