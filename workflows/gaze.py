# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["mediapipe==0.10.35", "opencv-python-headless", "numpy"]
# ///
"""
gaze.py — per-frame eye-line tracking for talking-head footage: is the talent looking into the
lens on THIS frame? Used to place every cut point (first and last frame of every piece must be
on-lens) and to find glances down/away at notes.

  uv run workflows/gaze.py projects/<job>            (every clip in conformed/, else raw/)
      → projects/<job>/transcript/gaze.json   per clip: fps, calibration, and per frame
         {t, face, h, v, pitch, yaw, open, score, blink, on_lens}
  uv run workflows/gaze.py projects/<job> --report  mid-piece glances for v2/pieces.json

How: MediaPipe Face Mesh with iris landmarks, every frame at 960 px wide. Features per frame:
  h, v   iris centre inside the eye opening (horizontal: corner to corner; vertical: lid to lid),
         normalised by eye width, both eyes averaged. Looking down at notes drops v; looking to
         the side moves h.
  pitch, yaw   head pose proxies: nose tip relative to the mid-eye point, over the eye distance.
  open   lid gap / eye width (blink when < 55 % of the clip's median).
Calibration: the talent's own "on lens" is the median of each feature over mid-sentence frames
(inside transcribed words, away from phrase edges), robust spread = 1.4826·MAD. score = the
largest of: the iris position's residual after the fitted head-pose compensation (h vs yaw,
v vs pitch; holding eye contact while tilting the head moves the iris in the socket, which is NOT
looking away), and a very large head turn/tilt on its own (÷ HEAD_RATIO). on_lens = face found AND
not a blink AND score ≤ THRESH. (First version scored raw head pose and flagged expressive head
tilts with eyes still on the lens; checked on frames, 2026-10-22.)

Caveat: this measures deviation from his usual eye line, which is right for a speaker who reads
notes off-camera between lines. Iris landmarks are noisy at ~1 px; scores are lightly smoothed
(3-frame median) and a glance is reported only when it lasts ≥ 6 frames.
"""
import json, os, subprocess, sys

import numpy as np

THRESH = 3.5          # |z| above the talent's mid-sentence spread = off the usual eye line
HEAD_RATIO = 2.5      # a head turn/tilt alone counts only when it's this much bigger (≈ 9σ: near-profile, head down to the notes)
BLINK = 0.55          # lid gap below this fraction of median = eyes closed
BLINK_PAD = 2         # frames either side of a blink that are also unusable (landmark lag)
DROOP = 0.80          # lid gap below this fraction of median = half-closed (not usable at a cut)
SW = 960

# Face Mesh landmark ids (refine_landmarks=True adds the irises, 468–477)
R_OUT, R_IN, R_UP, R_LO, R_IRIS = 33, 133, 159, 145, 468
L_OUT, L_IN, L_UP, L_LO, L_IRIS = 263, 362, 386, 374, 473
NOSE = 1


def clip_files(job):
    for d in ("conformed", "raw"):
        p = os.path.join(job, d)
        if os.path.isdir(p):
            fs = sorted(f for f in os.listdir(p) if f.lower().endswith((".mov", ".mp4")) and not f.startswith("."))
            if fs:
                return [os.path.join(p, f) for f in fs]
    sys.exit("no clips in conformed/ or raw/")


def features(path):
    import cv2, mediapipe as mp
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height,r_frame_rate:stream_side_data=rotation", "-of", "json", path], capture_output=True, text=True).stdout)["streams"][0]
    w, h = pr["width"], pr["height"]; num, den = map(int, pr["r_frame_rate"].split("/")); fps = num / den
    rot = next((int(float(sd.get("rotation", 0))) for sd in pr.get("side_data_list", []) if "rotation" in sd), 0)
    if abs(rot) % 180 == 90:       # rotation flag: ffmpeg auto-rotates on decode, so frames come out h×w
        w, h = h, w
    sh = round(SW * h / w / 2) * 2
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={SW}:{sh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    # 2026-12-07: mediapipe 0.10.14 (the legacy mp.solutions.face_mesh API) is gone from PyPI and no installable mac
    # wheel still has `solutions`, so this uses the Tasks FaceLandmarker: the same 478-point topology as Face Mesh with
    # refine_landmarks=True (irises 468–477), same landmark ids, so every feature below is unchanged.
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision as mpv
    model = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "models", "face_landmarker.task")
    fm = mpv.FaceLandmarker.create_from_options(mpv.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=model),
        running_mode=mpv.RunningMode.VIDEO, num_faces=1, min_face_detection_confidence=0.5, min_face_presence_confidence=0.5,
        min_tracking_confidence=0.5))
    rows = []; n = 0; size = SW * sh * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        img = np.frombuffer(buf, np.uint8).reshape(sh, SW, 3)
        res = fm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)), int(n * 1000 / fps))
        if not res.face_landmarks:
            rows.append(None)
        else:
            L = np.array([(q.x * SW, q.y * sh) for q in res.face_landmarks[0]])
            def eye(o, i, u, lo, ir):
                c0, c1 = L[o], L[i]; wdt = np.linalg.norm(c1 - c0) + 1e-6
                ax = (c1 - c0) / wdt                                 # along the eye
                hh = np.dot(L[ir] - c0, ax) / wdt                    # 0 = outer corner, 1 = inner
                lid = (L[u] + L[lo]) / 2
                vv = (L[ir][1] - lid[1]) / wdt
                op = abs(L[lo][1] - L[u][1]) / wdt
                return hh, vv, op, wdt
            r = eye(R_OUT, R_IN, R_UP, R_LO, R_IRIS); l = eye(L_OUT, L_IN, L_UP, L_LO, L_IRIS)
            mid = (L[R_OUT] + L[R_IN] + L[L_OUT] + L[L_IN]) / 4; iod = np.linalg.norm(L[R_OUT] - L[L_OUT]) + 1e-6
            rows.append({"h": (r[0] - l[0]) / 2,                     # mirrored eyes: same gaze → opposite ratios
                         "v": (r[1] + l[1]) / 2, "open": (r[2] + l[2]) / 2,
                         "pitch": (L[NOSE][1] - mid[1]) / iod, "yaw": (L[NOSE][0] - mid[0]) / iod})
        n += 1
    p.wait(); fm.close()
    return fps, rows


def analyse(fps, rows, words):
    keys = ("h", "v", "pitch", "yaw")
    t = np.arange(len(rows)) / fps
    F = {k: np.array([r[k] if r else np.nan for r in rows]) for k in keys + ("open",)}
    # calibration: mid-sentence frames (inside words, ≥ 0.3 s from a pause on either side)
    spans = []; cur = None
    for w in words:
        if "start" not in w:
            continue
        if cur and w["start"] - cur[1] <= 0.35:
            cur[1] = w["end"]
        else:
            if cur: spans.append(cur)
            cur = [w["start"], w["end"]]
    if cur: spans.append(cur)
    cal = np.zeros(len(rows), bool)
    for a, b in spans:
        cal |= (t >= a + 0.3) & (t <= b - 0.3)
    cal &= ~np.isnan(F["h"])
    C = {k: (float(np.nanmedian(F[k][cal])), float(1.4826 * np.nanmedian(np.abs(F[k][cal] - np.nanmedian(F[k][cal])))) + 1e-6) for k in keys + ("open",)}
    # Gaze = head pose + eye-in-head. Holding eye contact while the head tilts or turns, the iris
    # moves in the socket to compensate, so neither alone is the eye line. Fit (on calibration
    # frames, robustly) how his iris position compensates for head pose, then score the RESIDUAL:
    # the eyes pointing somewhere the head pose doesn't explain = off the lens.
    def fit(y, x):
        m = cal & ~np.isnan(y) & ~np.isnan(x); X = np.c_[x[m], np.ones(m.sum())]; Y = y[m]
        for _ in range(3):                                         # trim outliers, refit
            c, *_ = np.linalg.lstsq(X, Y, rcond=None); r = Y - X @ c
            keep = np.abs(r) < 2.5 * 1.4826 * np.median(np.abs(r - np.median(r))) + 1e-9
            X, Y = X[keep], Y[keep]
        return c
    res = {}
    for eye_k, head_k in (("h", "yaw"), ("v", "pitch")):
        c = fit(F[eye_k], F[head_k]); r = F[eye_k] - (c[0] * F[head_k] + c[1])
        sp = 1.4826 * np.nanmedian(np.abs(r[cal] - np.nanmedian(r[cal]))) + 1e-6
        res[eye_k] = np.abs(r - np.nanmedian(r[cal])) / sp
        C[eye_k + "_fit"] = (float(c[0]), float(c[1]))
    head = np.vstack([np.abs(F[k] - C[k][0]) / C[k][1] for k in ("yaw", "pitch")])
    score = np.nanmax(np.vstack([res["h"], res["v"], np.nanmax(head, 0) / HEAD_RATIO]), axis=0)
    sm = score.copy()                                            # 3-frame median against landmark jitter
    for i in range(1, len(sm) - 1):
        sm[i] = np.nanmedian(score[i - 1:i + 2])
    blink = F["open"] < BLINK * C["open"][0]
    # MediaPipe's tracking smooths landmarks across frames, so lids read ~1 frame late: the frame
    # before a blink already shows the lids closing (checked on frames, 2026-10-22). Any frame within
    # BLINK_PAD frames of a blink is unusable, and half-closed lids (droop, glance down) count as off.
    near = blink.copy()
    for d in range(1, BLINK_PAD + 1):
        near[d:] |= blink[:-d]; near[:-d] |= blink[d:]
    droop = F["open"] < DROOP * C["open"][0]
    face = ~np.isnan(F["h"])
    on = face & ~near & ~droop & (sm <= THRESH)
    frames = [{"t": round(float(t[i]), 4), "face": bool(face[i]),
               **({k: round(float(F[k][i]), 4) for k in keys + ("open",)} if face[i] else {}),
               "score": round(float(sm[i]), 2) if face[i] else None, "blink": bool(blink[i]), "on_lens": bool(on[i])}
              for i in range(len(rows))]
    return {"fps": fps, "threshold": THRESH, "calibration": {k: {"a": C[k][0], "b": C[k][1]} for k in C},
            "calibration_frames": int(cal.sum()), "frames": frames}


def runs(flags, t, min_len):
    out = []; s = None
    for i, f in enumerate(list(flags) + [False]):
        if f and s is None: s = i
        if not f and s is not None:
            if i - s >= min_len: out.append((t[s], t[i - 1], i - s))
            s = None
    return out


def report(job):
    G = json.load(open(os.path.join(job, "transcript", "gaze.json")))
    spec = json.load(open(os.path.join(job, "v2", "pieces.json")))
    for p in spec["pieces"]:
        g = G[p["clip"]]; fr = g["frames"]; fps = g["fps"]
        i0, i1 = round(p["in"] * fps), round(p["out"] * fps)
        off = [not f["on_lens"] for f in fr[i0:i1]]; t = [f["t"] for f in fr[i0:i1]]
        for a, b, n in runs(off, t, 6):
            kind = "blink" if all(fr[round(x * fps)]["blink"] for x in np.arange(a, b + 1e-6, 1 / fps)) else "glance"
            print(f"  {p['id']}: {kind} {a:.2f}–{b + 1 / fps:.2f} s ({n} frames)")


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    job = a[0].rstrip("/")
    if "--report" in a:
        return report(job)
    W = json.load(open(os.path.join(job, "transcript", "words.json")))
    words = {os.path.splitext(c["clip"])[0]: c["words"] for c in W["clips"]}
    out = {}
    for path in clip_files(job):
        name = os.path.splitext(os.path.basename(path))[0]
        print(f"[gaze] {name}", file=sys.stderr)
        fps, rows = features(path)
        out[name] = analyse(fps, rows, words.get(name, []))
        on = np.mean([f["on_lens"] for f in out[name]["frames"]]) * 100
        print(f"  {len(rows)} frames, calibrated on {out[name]['calibration_frames']}, on-lens {on:.0f}%", file=sys.stderr)
    with open(os.path.join(job, "transcript", "gaze.json"), "w") as f:
        json.dump(out, f)
    print(f"→ {os.path.join(job, 'transcript', 'gaze.json')}")


if __name__ == "__main__":
    main()
