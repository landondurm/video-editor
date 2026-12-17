# /// script
# dependencies = ["numpy", "opencv-python-headless", "pillow"]
# ///
"""cut-on-action.py <job> [--apply] — CUT ON ACTION, vlog projects only (RULES.md).

At every cut between two DIFFERENT shots, measure motion around the cut (dense optical flow, ±0.5 s in each source) and
move the PICTURE cut to about a third into the nearest movement, so the motion carries across the cut instead of the
cut landing after the action has finished. No movement within ~0.5 s of the cut → that cut is left alone.

Audio stays exactly where the editor cut it: the move is written as a split edit ("vshift" on the incoming segment of
transcript/cuts.json, applied by splice.sh). Each piece's picture still comes from its own source at its own time, so
lip sync holds and the timeline length is unchanged. A shift never shows a speaker's lips moving under the other
piece's audio (it stops before any word that would be seen but not heard).

  uv run workflows/cut-on-action.py <job>            dry run: report + before/after strips in projects/<job>/cut-on-action/
  uv run workflows/cut-on-action.py <job> --apply    write the vshifts (backup cuts.pre-coa.json), then: REFINE=0 splice.sh <job>

Refuses to run unless `workflows/project-type.py <job> --require vlog` passes (never talking-head, FirstGen or the
faceless Remotion videos). Same-shot cuts (one clip, one framing) are the jump-cut rule's job, not this one's.
Flat-render path (splice.sh) only: the Premiere/CapCut/Resolve replays and render-chunks.py don't apply vshifts."""
import importlib.util, json, os, shutil, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("pt", os.path.join(REPO, "workflows", "project-type.py")); pt = importlib.util.module_from_spec(spec); spec.loader.exec_module(pt)
J = pt.job_dir(sys.argv[1]); APPLY = "--apply" in sys.argv; NAME = os.path.basename(J)
ok, why = pt.require(J, "vlog")
if not ok: sys.exit(f"✗ cut on action is for vlog projects only: {why}")
WIN, MAXSHIFT, THIRD, MIN_PIC = 0.5, 0.5, 1 / 3, 0.5      # search window, largest move, where in the action, shortest picture
ABS, REL, MIN_RUN = 0.55, 2.2, 3                          # flow px/frame at 192 px wide; × the shot's own floor; frames
MEDIA = os.path.join(J, "raw") if os.path.isdir(os.path.join(J, "raw")) else J
EDLP = os.path.join(J, "transcript", "cuts.json"); EDL = json.load(open(EDLP)); S = EDL["segments"]

def words_by_clip():
    p = os.path.join(J, "transcript", "words.json")
    if not os.path.exists(p): return {}
    d = json.load(open(p)); out = {}
    if isinstance(d, dict) and "clips" in d:
        for c in d["clips"]: out[os.path.basename(c["clip"])] = [(w["start"], w["end"]) for w in c["words"] if "start" in w]
    else:
        ws = d["words"] if isinstance(d, dict) else d; clips = {os.path.basename(s["clip"]) for s in S}
        for w in ws:
            if "start" not in w: continue
            out.setdefault(os.path.basename(w.get("clip", next(iter(clips)) if len(clips) == 1 else "?")), []).append((w["start"], w["end"]))
    return out
WORDS = words_by_clip()

def fps(clip):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate", "-of", "csv=p=0",
                        os.path.join(MEDIA, clip)], capture_output=True, text=True).stdout.split(",")[0].strip()
    n, d = r.split("/"); return int(n) / int(d)

def frames(clip, t0, t1, w=192):
    """grey frames + their source times, decoded at the clip's own rate (no frame dropped or doubled)"""
    t0 = max(0.0, t0); f = fps(clip); src = os.path.join(MEDIA, clip)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout.split("\n")[0].split(",")
    W0, H0 = int(probe[0]), int(probe[1]); h = int(round(w * H0 / W0 / 2) * 2)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.4f}", "-i", src, "-t", f"{t1 - t0:.4f}", "-vf", f"scale={w}:{h}",
                          "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // (w * h); a = np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w)
    return a, t0 + np.arange(n) / f, f

def motion(clip, t):
    """per-frame flow magnitude around source time t (±1.5 s for the floor), and the threshold for 'movement'"""
    a, ts, f = frames(clip, t - 1.5, t + 1.5)
    m = np.array([np.linalg.norm(cv2.calcOpticalFlowFarneback(a[k], a[k + 1], None, .5, 3, 15, 3, 5, 1.2, 0), axis=2).mean()
                  for k in range(len(a) - 1)])
    return m, (ts[:-1] + ts[1:]) / 2, max(ABS, REL * float(np.percentile(m, 30)) if len(m) else ABS), f

def actions(m, tm, thr, f):
    """runs of movement (≥ MIN_RUN frames; gaps of ≤ 2 frames bridged): [(start, end, energy)]"""
    on = m > thr
    for k in range(1, len(on) - 2):                                 # bridge 1–2 frame dips inside one movement
        if not on[k] and on[k - 1] and (on[k + 1] or on[k + 2]): on[k] = True
    runs, k = [], 0
    while k < len(on):
        if not on[k]: k += 1; continue
        j = k
        while j + 1 < len(on) and on[j + 1]: j += 1
        if j - k + 1 >= MIN_RUN: runs.append((tm[k] - .5 / f, tm[j] + .5 / f, float(m[k:j + 1].sum() / f)))
        k = j + 1
    return runs

def spoken(clip, a, b):
    return [w for w in WORDS.get(os.path.basename(clip), []) if w[1] > a and w[0] < b]

def still(clip, t, w=480):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.4f}", "-i", os.path.join(MEDIA, clip), "-frames:v", "1",
                          "-vf", f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
    from io import BytesIO
    return Image.open(BytesIO(raw)).convert("RGB")

out = os.path.join(J, "cut-on-action"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
rows, moved, tl = [], 0, 0.0
for i in range(1, len(S)):
    A, B = S[i - 1], S[i]; tl += A["end"] - A["start"]; tA, tB = A["end"], B["start"]
    if os.path.basename(A["clip"]) == os.path.basename(B["clip"]):
        continue                                                       # same shot: the jump-cut rule, not this one
    best = None
    for side, seg, t in (("out", A, tA), ("in", B, tB)):
        m, tm, thr, f = motion(seg["clip"], t)
        for s, e, en in actions(m, tm, thr, f):
            if e < t - WIN or s > t + WIN: continue                    # no movement within ~0.5 s of the cut
            d = (s + THIRD * (e - s)) - t
            if best is None or en > best[3]: best = (side, s, e, en, d, f)
    if best is None:
        rows.append((tl, A["clip"], B["clip"], "—", "no movement within 0.5 s: left alone")); continue
    side, s, e, en, d, f = best
    fB = fps(B["clip"]); d = max(-MAXSHIFT, min(MAXSHIFT, round(d * fB) / fB))
    # lip sync: never show lips moving under the other piece's audio
    if d > 0 and spoken(A["clip"], tA, tA + d): d = max(0.0, min(w[0] for w in spoken(A["clip"], tA, tA + d)) - tA - 1 / fB)
    if d < 0 and spoken(B["clip"], tB + d, tB): d = min(0.0, max(w[1] for w in spoken(B["clip"], tB + d, tB)) - tB + 1 / fB)
    d = round(d * fB) / fB
    picA = (A["end"] + d) - (A["start"] + float(A.get("vshift", 0))); picB = (B["end"]) - (B["start"] + d)
    if abs(d) < 2 / fB or picA < MIN_PIC or picB < MIN_PIC or B["start"] + d < 0:
        rows.append((tl, A["clip"], B["clip"], f"{side} {s:.2f}–{e:.2f}", "movement found, but the move is < 2 frames or blocked (speech / short piece): left alone"))
        B.pop("vshift", None); continue
    B["vshift"] = round(d, 4); moved += 1
    rows.append((tl, A["clip"], B["clip"], f"{side} {s:.2f}–{e:.2f}s", f"picture cut {'+' if d > 0 else '−'}{abs(d) * fB:.0f} frames ({d:+.3f}s), audio unchanged"))
    # before | after strip: the last outgoing frame and first incoming frame, at the old cut and at the new one
    pr = [still(A["clip"], tA - 1 / fB), still(B["clip"], tB), still(A["clip"], tA + d - 1 / fB), still(B["clip"], tB + d)]
    w, h = pr[0].size; sh = Image.new("RGB", (w * 2 + 10, h * 2 + 70), (22, 22, 26)); dr = ImageDraw.Draw(sh)
    for k, im in enumerate(pr): sh.paste(im.resize((w, h)), ((k % 2) * (w + 10), 30 + (k // 2) * (h + 40)))
    dr.text((8, 8), f"BEFORE {int(tl // 60)}:{tl % 60:04.1f}  last out | first in", fill=(255, 255, 255))
    dr.text((8, h + 48), f"AFTER  cut moved {d:+.3f}s into the {'outgoing' if side == 'out' else 'incoming'} movement", fill=(190, 140, 255))
    sh.save(os.path.join(out, f"cut-{i:03d}.jpg"), quality=88)
with open(os.path.join(out, "report.md"), "w") as fo:
    fo.write(f"# Cut on action: {NAME} ({'applied' if APPLY else 'dry run'})\n\n{moved} of {sum(1 for r in rows)} shot changes moved.\n\n"
             "| at | out → in | movement | result |\n|---|---|---|---|\n")
    for t, a, b, mv, r in rows: fo.write(f"| {int(t // 60)}:{t % 60:04.1f} | {os.path.basename(a)} → {os.path.basename(b)} | {mv} | {r} |\n")
print(open(os.path.join(out, "report.md")).read())
if APPLY:
    shutil.copy(EDLP, os.path.join(J, "transcript", "cuts.pre-coa.json")); json.dump(EDL, open(EDLP, "w"), indent=1)
    work = os.path.join("/tmp/video-editor", NAME); os.makedirs(work, exist_ok=True); json.dump(EDL, open(os.path.join(work, "cuts.json"), "w"), indent=1)
    print(f"✓ wrote {moved} vshifts → transcript/cuts.json (backup cuts.pre-coa.json). Next: REFINE=0 .claude/skills/rough-cut/scripts/splice.sh projects/{NAME}")
