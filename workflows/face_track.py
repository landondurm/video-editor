# /// script
# requires-python = ">=3.10"
# dependencies = ["opencv-python-headless", "numpy"]
# ///
"""
face_track.py — raw face track of a whole clip (YuNet, same model as prerender.py), for jobs that
frame the face per segment (screen-plus-cam composites: full-frame face + PiP crop).

  uv run workflows/face_track.py <clip> <out.npz> [--hz 5]

Saves t, x (face-box centre), ye (eye height), fw (face-box width), score — source pixels, NaN
where no face. Smoothing/locking is the consumer's job (see screen_cam.py).
"""
import argparse, json, os, subprocess
import numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--hz", type=float, default=5)
a = ap.parse_args()
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.path.join(REPO, "assets", "models", "face_detection_yunet_2023mar.onnx")
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                "-of", "json", a.src], capture_output=True, text=True).stdout)["streams"][0]
W, H = pr["width"], pr["height"]; sw = 960; sh = round(H * sw / W); k = W / sw
det = cv2.FaceDetectorYN_create(MODEL, "", (sw, sh), score_threshold=0.6)
p = subprocess.Popen(["ffmpeg", "-v", "error", "-hwaccel", "videotoolbox", "-i", a.src, "-vf", f"fps={a.hz},scale={sw}:{sh}",
                      "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
R = []; prev = None; n = 0
while True:
    buf = p.stdout.read(sw * sh * 3)
    if len(buf) < sw * sh * 3: break
    img = np.frombuffer(buf, np.uint8).reshape(sh, sw, 3)
    _, f = det.detect(img)
    if f is not None and len(f):
        if prev is not None:
            f = min(f, key=lambda r: abs(r[0] + r[2] / 2 - prev[0] - prev[2] / 2) + abs(r[1] - prev[1]))
        else:
            f = max(f, key=lambda r: r[2] * r[3])
        prev = f
        R.append([(n + 0.5) / a.hz, (f[0] + f[2] / 2) * k, (f[5] + f[7]) / 2 * k, f[2] * k, f[-1]])
    else:
        R.append([(n + 0.5) / a.hz, np.nan, np.nan, np.nan, 0])
    n += 1
p.wait(); A = np.array(R)
np.savez(a.out, t=A[:, 0], x=A[:, 1], ye=A[:, 2], fw=A[:, 3], score=A[:, 4], w=W, h=H, hz=a.hz)
print(f"{n} samples, face in {np.isfinite(A[:, 1]).mean() * 100:.1f}% → {a.out}")
