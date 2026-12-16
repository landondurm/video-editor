# /// script
# requires-python = ">=3.10,<3.13"
# dependencies = ["mediapipe==0.10.35", "numpy"]
# ///
"""headpose.py — per-frame HEAD ANGLE for every raw clip (the look-down trigger for the screen-share window).

Lance reads a script below the lens, so "looking down" here is the head tilting down, not the eye line (gaze.py
scores the eye line and can pass a head-down read: see memory gaze-misses-head-down-reading). MediaPipe
FaceLandmarker with the facial transformation matrix → pitch / yaw / roll in degrees, at FPS frames per second,
960 px wide. Also keeps the eyelid gap (eyes dropping to the page narrow the lids) as a second signal.

  uv run cut/headpose.py <job_dir>   → <job_dir>/transcript/headpose.json  {clip: {fps, t[], pitch[], yaw[], roll[], lid[]}}
Pitch sign: positive = chin DOWN (checked on frames in lookdowns.py's contact sheet before trusting it)."""
import json, math, os, subprocess, sys
import numpy as np

FPS, SW = 10, 960
J = os.path.abspath(sys.argv[1]); REPO = os.path.dirname(os.path.dirname(J))
MODEL = os.path.join(REPO, "assets", "models", "face_landmarker.task")


def angles(M):
    R = np.array(M)[:3, :3]
    pitch = math.degrees(math.atan2(-R[2, 1], R[2, 2]))       # rotation about x (nod)
    yaw = math.degrees(math.asin(max(-1, min(1, R[2, 0]))))   # about y (turn)
    roll = math.degrees(math.atan2(-R[1, 0], R[0, 0]))        # about z (tilt)
    return pitch, yaw, roll


def clip(path):
    from mediapipe.tasks import python as mpt
    from mediapipe.tasks.python import vision as mpv
    import mediapipe as mp
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "json", path], capture_output=True, text=True).stdout)["streams"][0]
    sh = round(SW * pr["height"] / pr["width"] / 2) * 2
    fm = mpv.FaceLandmarker.create_from_options(mpv.FaceLandmarkerOptions(
        base_options=mpt.BaseOptions(model_asset_path=MODEL), running_mode=mpv.RunningMode.VIDEO, num_faces=1,
        output_facial_transformation_matrixes=True))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-i", path, "-vf", f"fps={FPS},scale={SW}:{sh}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    out = {"fps": FPS, "t": [], "pitch": [], "yaw": [], "roll": [], "lid": []}; n = 0; size = SW * sh * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size: break
        img = np.frombuffer(buf, np.uint8).reshape(sh, SW, 3)
        r = fm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img)), int(n * 1000 / FPS))
        out["t"].append(round(n / FPS, 3))
        if r.face_landmarks and r.facial_transformation_matrixes:
            pt, yw, rl = angles(r.facial_transformation_matrixes[0])
            L = r.face_landmarks[0]
            lid = (abs(L[145].y - L[159].y) + abs(L[374].y - L[386].y)) / 2 / (abs(L[33].x - L[263].x) + 1e-6)
            for k, v in (("pitch", pt), ("yaw", yw), ("roll", rl), ("lid", lid)): out[k].append(round(v, 4))
        else:
            for k in ("pitch", "yaw", "roll", "lid"): out[k].append(None)
        n += 1
        if n % 3000 == 0: print(f"  {os.path.basename(path)} {n / FPS / 60:.1f} min", file=sys.stderr, flush=True)
    p.wait(); fm.close()
    return out


res = {}
for f in sorted(os.listdir(os.path.join(J, "raw"))):
    if f.lower().endswith(".mp4"):
        print(f"[headpose] {f}", file=sys.stderr, flush=True)
        res[os.path.splitext(f)[0]] = clip(os.path.join(J, "raw", f))
json.dump(res, open(os.path.join(J, "transcript", "headpose.json"), "w"))
print("→ transcript/headpose.json")
