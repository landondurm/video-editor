#!/usr/bin/env python3
"""overlay.py — Manim and Shotcraft (Remotion) graphics as TRANSPARENT overlay parts for the graphics step, timed to the
music by librosa. Optional: the HyperFrames path stays the default; a graphics-plan beat opts in with "engine".

  python3 tools/overlay.py beats <audio> --out projects/<job>/audio/beats.json [--bpm-prior 120]
  python3 tools/overlay.py render <manim|shotcraft> <Scene> --props props.json --t0 <s> --dur <s>
          --out projects/<job>/hf-graphics/renders/parts/<id>.mov [--beats beats.json] [--fps 30000/1001] [--size 1080x1920]

render: hands the scene its props + the beats/downbeats that fall inside [t0, t0+dur] (seconds from the part start),
renders it with alpha, then normalizes to the part contract every overlay in this repo uses: ProRes 4444
yuva444p10le, exactly the base's fps (rational) and size, exactly round(dur × fps) frames, alpha verified non-trivial.
The .mov drops into the job's assemble like any HyperFrames overlay part (place it at t0 with
overlay=…:enable='between(t,t0,t0+dur)':eof_action=pass). A <id>.overlay.json sidecar records engine/scene/t0/dur/beats.

Scenes: manim BeatFlow (tools/manim/overlay_scenes.py) · shotcraft BeatPump (tools/shotcraft/comp/BeatPump.tsx).
Each tool keeps its own env (tools/manim/.venv, tools/shotcraft/node_modules); nothing global."""
import argparse, glob, json, os, shutil, subprocess, sys, tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode: sys.exit(f"✗ {' '.join(cmd[:4])}…\n{r.stdout[-2000:]}\n{r.stderr[-3000:]}")
    return r

def beats_cmd(a):
    run(["uv", "run", "-q", "--project", os.path.join(HERE, "librosa"), "python", os.path.join(HERE, "librosa", "beats.py"),
         os.path.abspath(a.audio), "--out", os.path.abspath(a.out), "--bpm-prior", str(a.bpm_prior)])
    print(open(os.path.abspath(a.out)).read()[:300])

def window(beats_file, t0, dur):
    if not beats_file: return [], [], None
    B = json.load(open(beats_file)); inw = lambda xs: [round(x - t0, 4) for x in xs if t0 <= x < t0 + dur]
    return inw(B["beats"]), inw(B.get("downbeats", [])), B.get("tempo")

def chrome_shell():
    c = sorted(glob.glob(os.path.expanduser("~/.cache/hyperframes/chrome/chrome-headless-shell/*/chrome-headless-shell-*/chrome-headless-shell")))
    return c[-1] if c else None

def render_cmd(a):
    fps = Fraction(a.fps); w, h = map(int, a.size.split("x")); nfr = round(a.dur * fps)
    props = json.load(open(a.props)) if a.props else {}
    beats, downs, tempo = window(a.beats, a.t0, a.dur)
    props.update({"dur": a.dur, "fps": float(fps), "w": w, "h": h, "beats": beats, "downbeats": downs})
    tmp = tempfile.mkdtemp(prefix="overlay-", dir=os.path.join(HERE, a.engine)); raw = None
    try:
        if a.engine == "manim":
            cfg = os.path.join(tmp, "manim.cfg")
            open(cfg, "w").write(f"[CLI]\npixel_width = {w}\npixel_height = {h}\nframe_rate = {float(fps)}\nframe_height = 16.0\n"
                                 f"frame_width = {16.0 * w / h}\nmedia_dir = {tmp}\nnotify_outdated_version = False\ndisable_caching = True\n")
            run(["uv", "run", "-q", "--project", os.path.join(HERE, "manim"), "manim", "render", "--config_file", cfg, "--transparent",
                 "--format", "mov", "-o", "part", os.path.join(HERE, "manim", "overlay_scenes.py"), a.scene],
                env={**os.environ, "OVERLAY_PROPS": json.dumps(props)}, cwd=os.path.join(HERE, "manim"))
            raw = next(iter(glob.glob(os.path.join(tmp, "**", "part.mov"), recursive=True)), None)
        else:
            pf = os.path.join(tmp, "props.json"); json.dump(props, open(pf, "w")); raw = os.path.join(tmp, "part.mov")
            cmd = ["npx", "remotion", "render", "comp/index.ts", a.scene, raw, f"--props={pf}", "--codec=prores", "--prores-profile=4444",
                   "--pixel-format=yuva444p10le", "--image-format=png", "--log=error"]
            if chrome_shell(): cmd.append(f"--browser-executable={chrome_shell()}")
            run(cmd, cwd=os.path.join(HERE, "shotcraft"))
            shutil.rmtree(os.path.join(HERE, "shotcraft", "node_modules", ".cache"), ignore_errors=True)
        if not raw or not os.path.exists(raw): sys.exit("✗ the tool rendered nothing")
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        # the part contract: exact rational fps (no frame dropped/doubled: re-stamp, don't resample), size, length, alpha
        run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf", f"setpts=N/({fps.numerator}/{fps.denominator}*TB),scale={w}:{h}:flags=lanczos,format=yuva444p10le,tpad=stop_mode=clone:stop=3",
             "-r", f"{fps.numerator}/{fps.denominator}", "-frames:v", str(nfr), "-c:v", "prores_ks", "-profile:v", "4444",
             "-pix_fmt", "yuva444p10le", "-alpha_bits", "16", "-an", a.out])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n = int(run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", a.out]).stdout.strip())
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.out, "-vf", "alphaextract,format=gray,scale=270:-2", "-f", "rawvideo", "-"],
                         capture_output=True).stdout                     # share of pixels the graphic actually covers
    cov = raw.translate(bytes(1 if v > 8 else 0 for v in range(256))).count(1) / max(1, len(raw)) * 100
    ok = n == nfr and 0.2 < cov < 60                                       # an overlay, not a full-frame plate
    json.dump({"engine": a.engine, "scene": a.scene, "t0": a.t0, "dur": a.dur, "fps": str(fps), "frames": n, "tempo": tempo,
               "beats": beats, "downbeats": downs, "alpha_cover_pct": round(cov, 2), "props": props},
              open(os.path.splitext(a.out)[0] + ".overlay.json", "w"), indent=1)
    print(f"{'✓' if ok else '✗'} {a.out}: {n}/{nfr} frames @ {fps} · {w}x{h} · the graphic covers {cov:.1f}% of the frame on average · "
          f"{len(beats)} beats in the window{f' ({tempo} bpm)' if tempo else ''}")
    if not ok: sys.exit(1)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
b = sp.add_parser("beats"); b.add_argument("audio"); b.add_argument("--out", required=True); b.add_argument("--bpm-prior", type=float, default=120)
b.set_defaults(fn=beats_cmd)
r = sp.add_parser("render"); r.add_argument("engine", choices=["manim", "shotcraft"]); r.add_argument("scene")
r.add_argument("--props"); r.add_argument("--t0", type=float, default=0.0); r.add_argument("--dur", type=float, required=True)
r.add_argument("--out", required=True); r.add_argument("--beats"); r.add_argument("--fps", default="30000/1001"); r.add_argument("--size", default="1080x1920")
r.set_defaults(fn=render_cmd)
a = ap.parse_args(); a.fn(a)
