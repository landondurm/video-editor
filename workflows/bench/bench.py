#!/usr/bin/env python3
"""bench.py [--label name] [--keep] — time every stage of the editor on one full, fixed job.

Runs the chat-only pipeline exactly as CLAUDE.md describes it, raw → exported, on a fresh copy of
founder-video/raw/C0129.MP4 (114 s 4K60 landscape) cut into a short-form explainer reel:
  1 intake      copy + SHA-256 verify + probe (orientation / HDR / VFR)
  2 transcribe  WhisperX large-v3 + alignment (fresh, no cached transcript)
  3 rough cut   splice.sh: refine → frame-snapped render → transcript export → audio-qa
  4 graphics    face-frame → 9:16 reframe → template comps → part renders → assemble (+ dup guard)
  5 captions    locked explainer preset build.py → HyperFrames render over the graphics cut
  7 export      finalize.sh --apply (export copy to a scratch dir, not ~/Downloads)
The judgment steps (cut choice, graphics plan) are fixed fixtures so every run does the same work.
Step 6 (music) is optional and off by default, so it isn't timed.

Results → workflows/bench/results/<label>.json (+ the final kept at results/<label>.final.mp4 for
output comparison: compare.py). Every run starts cold: job folder, /tmp scratch and the
HyperFrames frame cache are wiped first."""
import argparse, glob, hashlib, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
JOB = "bench-reel"; J = os.path.join(REPO, "projects", JOB); WORK = f"/tmp/video-editor/{JOB}"
SRC = os.path.join(REPO, "projects", "founder-video", "raw", "C0129.MP4")
FIX = os.path.join(HERE, "fixtures"); RES = os.path.join(HERE, "results")
RC = os.path.join(REPO, ".claude", "skills", "rough-cut", "scripts")
FACE = os.path.join(REPO, "workflows", "face-frame.py")
FPS = "60000/1001"
HF = ["npx", "hyperframes@0.7.92"]

timings, logs = [], {}
def run(stage, cmd, cwd=None, env=None, shell=False):
    t = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd or REPO, env={**os.environ, **(env or {})}, shell=shell,
                       capture_output=True, text=True)
    dt = time.perf_counter() - t
    timings.append({"stage": stage, "seconds": round(dt, 2)})
    logs[stage] = (p.stdout[-4000:] + "\n" + p.stderr[-4000:]).strip()
    print(f"  {stage:34} {dt:8.2f}s", flush=True)
    if p.returncode != 0:
        print(logs[stage][-3000:], file=sys.stderr); sys.exit(f"stage failed: {stage}")
    return p.stdout

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--label", default="run"); ap.add_argument("--keep", action="store_true")
    ap.add_argument("--flow", choices=["serial", "fast"], default="fast")
    ap.add_argument("--orig", action="store_true", help="use the pipeline scripts as committed at git HEAD (the before)")
    a = ap.parse_args(); os.makedirs(RES, exist_ok=True)
    global RC, FACE
    if a.orig:                         # the BEFORE: rough-cut scripts + face-frame exactly as committed
        o = tempfile.mkdtemp(prefix="bench-orig-")
        os.makedirs(os.path.join(o, "rc")); os.makedirs(os.path.join(o, "workflows"))
        for f in subprocess.run(["git", "ls-tree", "--name-only", "HEAD", ".claude/skills/rough-cut/scripts/"], cwd=REPO, capture_output=True, text=True).stdout.split():
            open(os.path.join(o, "rc", os.path.basename(f)), "w").write(subprocess.run(["git", "show", f"HEAD:{f}"], cwd=REPO, capture_output=True, text=True).stdout)
        open(os.path.join(o, "workflows", "face-frame.py"), "w").write(subprocess.run(["git", "show", "HEAD:workflows/face-frame.py"], cwd=REPO, capture_output=True, text=True).stdout)
        os.symlink(os.path.join(REPO, "assets"), os.path.join(o, "assets"))
        RC, FACE = os.path.join(o, "rc"), os.path.join(o, "workflows", "face-frame.py")
        print(f"  (orig scripts from git HEAD → {o})")
    # ---- cold start ----
    shutil.rmtree(J, ignore_errors=True); shutil.rmtree(WORK, ignore_errors=True)
    for d in glob.glob(os.path.join(tempfile.gettempdir(), "hyperframes-extract-cache-*")): shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(J, "raw")); exp = tempfile.mkdtemp(prefix="bench-export-")
    T0 = time.perf_counter()

    # ---- 1 intake ----
    dst = os.path.join(J, "raw", os.path.basename(SRC))
    def intake_copy():
        shutil.copy2(SRC, dst)
        assert os.path.getsize(dst) == os.path.getsize(SRC) and sha(dst) == sha(SRC), "copy mismatch"
    t = time.perf_counter(); intake_copy(); dt = time.perf_counter() - t
    timings.append({"stage": "1 intake: copy + sha256 verify", "seconds": round(dt, 2)}); print(f"  {'1 intake: copy + sha256 verify':34} {dt:8.2f}s")
    run("1 intake: probe (orient/HDR/VFR)",
        f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,color_transfer,color_primaries:stream_side_data=rotation -of json "{dst}" && '
        f'ffprobe -v error -select_streams v:0 -show_entries packet=pts_time -of csv=p=0 "{dst}" | python3 -c "'
        f'import sys;t=sorted(float(l.split(\',\')[0]) for l in sys.stdin if l.strip());d=[b-a for a,b in zip(t,t[1:])];'
        f'm=sorted(d)[len(d)//2];print(\'VFR\' if max(abs(x-m) for x in d)>m*0.25 else \'CFR\', len(t))"', shell=True)

    # ---- 2 transcribe ----
    run("2 transcribe (WhisperX)", ["bash", os.path.join(RC, "transcribe.sh"), J])

    if a.flow == "fast":
        os.makedirs(WORK, exist_ok=True); shutil.copy(os.path.join(FIX, "cuts.json"), os.path.join(WORK, "cuts.json"))
        fast_flow(exp)
        return finish(a, T0, exp)

    # ---- 3 rough cut ----
    os.makedirs(WORK, exist_ok=True); shutil.copy(os.path.join(FIX, "cuts.json"), os.path.join(WORK, "cuts.json"))
    run("3 rough cut: splice.sh", ["bash", os.path.join(RC, "splice.sh"), J])
    base = os.path.join(J, "outputs", f"{JOB}.mp4")

    # ---- 4 graphics ----
    hfd = os.path.join(J, "hf-graphics"); os.makedirs(os.path.join(hfd, "renders", "parts"), exist_ok=True)
    run("4a face-frame", ["uv", "run", FACE, base])
    ff = json.load(open(os.path.join(J, "face-frame.json")))
    crop = ff["reframe"]["ffmpeg"]
    base916 = os.path.join(hfd, "assets", "base916.mp4"); os.makedirs(os.path.dirname(base916), exist_ok=True)
    run("4b reframe 9:16", ["ffmpeg", "-y", "-v", "error", "-i", base, "-vf", crop, "-c:v", "h264_videotoolbox", "-b:v", "30M",
                            "-c:a", "copy", "-movflags", "+faststart", base916])
    plan = json.load(open(os.path.join(FIX, "graphics.json")))
    t = time.perf_counter()
    for p in plan["parts"]:
        sf = os.path.join(hfd, f"{p['id']}.slots.json"); json.dump(p["slots"], open(sf, "w"))
        subprocess.run([sys.executable, "presets/templates/render.py", "comp", p["template"], "--slots", sf, "--dur", str(round(p["end"] - p["start"], 3)),
                        "--canvas", plan["canvas"], "--name", p["id"], "--fps", FPS, "--out", hfd], cwd=REPO, check=True, capture_output=True)
    dt = time.perf_counter() - t; timings.append({"stage": "4c template comps", "seconds": round(dt, 2)}); print(f"  {'4c template comps':34} {dt:8.2f}s")
    for p in plan["parts"]:
        run(f"4d render part {p['id']}", HF + ["render", ".", "-c", f"compositions/{p['id']}.html", "-o", f"renders/parts/{p['id']}.mov",
                                              "--format", "mov", "--fps", FPS, "-q", "standard", "--quiet"], cwd=hfd)
    ins, chain, prev = ["-i", base916], [], "0:v"
    for i, p in enumerate(plan["parts"], 1):
        ins += ["-itsoffset", str(p["start"]), "-i", f"renders/parts/{p['id']}.mov"]
        out = "vout" if i == len(plan["parts"]) else f"v{i}"
        chain.append(f"[{prev}][{i}:v]overlay=enable='between(t,{p['start']},{p['end']})':eof_action=pass[{out}]"); prev = out
    run("4e assemble", ["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "0:a",
                        "-c:v", "h264_videotoolbox", "-b:v", "30M", "-c:a", "copy", "renders/final.mp4"], cwd=hfd)
    run("4f dup-frame guard (2 decodes)",
        'D=$(ffmpeg -i renders/final.mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YDIF:file=-" -f null - 2>/dev/null | grep -c "YDIF=0.000000" || true); '
        'T=$(ffmpeg -i renders/final.mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YDIF:file=-" -f null - 2>/dev/null | grep -c "YDIF=" || true); '
        'echo "$D/$T"; [ $(( T>0 ? D*100/T : 0 )) -lt 8 ]', cwd=hfd, shell=True)

    # ---- 5 captions ----
    cap = os.path.join(J, "hf-captions"); os.makedirs(os.path.join(cap, "assets", "fonts"), exist_ok=True)
    t = time.perf_counter()
    src = open(os.path.join(REPO, "presets", "captions", "build.py")).read()
    src = src.replace('JOB        = f"{REPO}/projects/CHANGE-ME"', f'JOB        = f"{{REPO}}/projects/{JOB}"')
    open(os.path.join(cap, "build.py"), "w").write(src)
    shutil.copy(os.path.join(REPO, "assets", "fonts", "Coolvetica-Rg.otf"), os.path.join(cap, "assets", "fonts"))
    shutil.copy(os.path.join(hfd, "renders", "final.mp4"), os.path.join(cap, "assets", "captions-bg.mp4"))
    subprocess.run([sys.executable, "build.py"], cwd=cap, check=True, capture_output=True, env={**os.environ, "VIDEO_EDITOR_REPO": REPO})
    dt = time.perf_counter() - t; timings.append({"stage": "5a captions build", "seconds": round(dt, 2)}); print(f"  {'5a captions build':34} {dt:8.2f}s")
    run("5b captions render (HyperFrames)", HF + ["render", ".", "-o", os.path.join(J, "outputs", f"{JOB}-captioned.mp4"),
                                                  "--fps", FPS, "-q", "standard", "--quiet"], cwd=cap)

    # ---- 7 export ----
    run("7 finalize --apply", ["bash", "finalize.sh", JOB, "--apply"], env={"VE_EXPORT_DIR": exp})
    finish(a, T0, exp)

def finish(a, T0, exp):
    base = os.path.join(J, "outputs", f"{JOB}.mp4")
    total = time.perf_counter() - T0
    final = os.path.join(J, "outputs", f"{JOB}.final.mp4")
    shutil.copy(final, os.path.join(RES, f"{a.label}.final.mp4"))
    shutil.copy(base, os.path.join(RES, f"{a.label}.base.mp4"))
    shutil.rmtree(exp, ignore_errors=True)
    print(f"  {'TOTAL':34} {total:8.2f}s")
    json.dump({"label": a.label, "total": round(total, 2), "stages": timings, "logs": logs}, open(os.path.join(RES, f"{a.label}.json"), "w"), indent=1)
    if not a.keep: shutil.rmtree(J, ignore_errors=True)

# ---------------------------------------------------------------------------------------------------
# FAST flow: same steps, same outputs, reordered so independent work overlaps.
#   3a  splice RENDER=0 → EDL + cut transcript in <1 s (all the graphics plan needs)
#   ┌ A: splice render (base cut) → face-frame → reframe 9:16          (media engine + a little CPU)
#   └ B: template comps → every part rendered at once                  (Chrome)
#   4e  assemble        ┌ dupcheck (one decode)
#                       └ captions build + render
#   7   finalize
def bg(stage, cmds):
    """Run a list of (name, cmd, kw) sequentially in a thread; record each step and the branch total."""
    import threading
    out = {"steps": []}
    def go():
        t0 = time.perf_counter()
        for name, cmd, kw in cmds:
            t = time.perf_counter()
            p = subprocess.run(cmd() if callable(cmd) else cmd, cwd=kw.get("cwd", REPO), env={**os.environ, **kw.get("env", {})}, shell=kw.get("shell", False), capture_output=True, text=True)
            out["steps"].append((name, round(time.perf_counter() - t, 2)))
            logs[name] = (p.stdout[-3000:] + "\n" + p.stderr[-3000:]).strip()
            if p.returncode: out["error"] = f"{name}: {logs[name][-2000:]}"; break
        out["total"] = round(time.perf_counter() - t0, 2)
    th = threading.Thread(target=go); th.start(); return th, out

def fast_flow(exp):
    run("3a splice RENDER=0 (EDL + transcript)", ["bash", os.path.join(RC, "splice.sh"), J], env={"RENDER": "0"})
    base = os.path.join(J, "outputs", f"{JOB}.mp4"); hfd = os.path.join(J, "hf-graphics")
    base916 = os.path.join(hfd, "assets", "base916.mp4"); os.makedirs(os.path.dirname(base916), exist_ok=True)
    plan = json.load(open(os.path.join(FIX, "graphics.json")))
    t = time.perf_counter()
    for p in plan["parts"]:
        sf = os.path.join(hfd, f"{p['id']}.slots.json"); json.dump(p["slots"], open(sf, "w"))
        subprocess.run([sys.executable, "presets/templates/render.py", "comp", p["template"], "--slots", sf, "--dur", str(round(p["end"] - p["start"], 3)),
                        "--canvas", plan["canvas"], "--name", p["id"], "--fps", FPS, "--out", hfd], cwd=REPO, check=True, capture_output=True)
    dt = time.perf_counter() - t; timings.append({"stage": "4c template comps", "seconds": round(dt, 2)}); print(f"  {'4c template comps':34} {dt:8.2f}s")
    def reframe_cmd():
        return ["ffmpeg", "-y", "-v", "error", "-i", base, "-vf", json.load(open(os.path.join(J, "face-frame.json")))["reframe"]["ffmpeg"],
                "-c:v", "h264_videotoolbox", "-b:v", "30M", "-c:a", "copy", "-movflags", "+faststart", base916]
    t = time.perf_counter()
    A_th, A = bg("A", [("3b splice render", ["bash", os.path.join(RC, "splice.sh"), J], {}),
                       ("4a face-frame", ["uv", "run", FACE, base], {}),
                       ("4b reframe 9:16", reframe_cmd, {})])          # crop known only after face-frame: built lazily
    B_th, B = bg("B", [("4d render all parts (parallel)", [sys.executable, "presets/templates/render.py", "render", hfd, "--fps", FPS], {})])
    A_th.join(); B_th.join()
    if "error" in B: sys.exit(B["error"])
    if "error" in A: sys.exit(A["error"])
    dt = time.perf_counter() - t
    timings.append({"stage": "3b–4d PARALLEL BLOCK (wall)", "seconds": round(dt, 2), "A": A["steps"], "B": B["steps"]})
    print(f"  {'3b–4d parallel block (wall)':34} {dt:8.2f}s")
    for n, v in A["steps"]: print(f"      A {n:30} {v:8.2f}s")
    for n, v in B["steps"]: print(f"      B {n:30} {v:8.2f}s")
    ins, chain, prev = ["-i", base916], [], "0:v"
    for i, p in enumerate(plan["parts"], 1):
        ins += ["-itsoffset", str(p["start"]), "-i", f"renders/parts/{p['id']}.mov"]
        out = "vout" if i == len(plan["parts"]) else f"v{i}"
        chain.append(f"[{prev}][{i}:v]overlay=enable='between(t,{p['start']},{p['end']})':eof_action=pass[{out}]"); prev = out
    run("4e assemble", ["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "0:a",
                        "-c:v", "h264_videotoolbox", "-b:v", "30M", "-c:a", "copy", "renders/final.mp4"], cwd=hfd)
    cap = os.path.join(J, "hf-captions"); os.makedirs(os.path.join(cap, "assets", "fonts"), exist_ok=True)
    src = open(os.path.join(REPO, "presets", "captions", "build.py")).read()
    src = src.replace('JOB        = f"{REPO}/projects/CHANGE-ME"', f'JOB        = f"{{REPO}}/projects/{JOB}"')
    open(os.path.join(cap, "build.py"), "w").write(src)
    shutil.copy(os.path.join(REPO, "assets", "fonts", "Coolvetica-Rg.otf"), os.path.join(cap, "assets", "fonts"))
    shutil.copy(os.path.join(hfd, "renders", "final.mp4"), os.path.join(cap, "assets", "captions-bg.mp4"))
    t = time.perf_counter()
    C_th, C = bg("C", [("5a captions build", [sys.executable, "build.py"], {"cwd": cap, "env": {"VIDEO_EDITOR_REPO": REPO}}),
                       ("5b captions render", HF + ["render", ".", "-o", os.path.join(J, "outputs", f"{JOB}-captioned.mp4"), "--fps", FPS, "-q", "standard", "--quiet"], {"cwd": cap})])
    D_th, D = bg("D", [("4f dupcheck (1 decode)", ["nice", "-n", "19", "bash", "workflows/dupcheck.sh", os.path.join(hfd, "renders", "final.mp4")], {})])
    C_th.join(); D_th.join()
    for X in (C, D):
        if "error" in X: sys.exit(X["error"])
    dt = time.perf_counter() - t
    timings.append({"stage": "5 + 4f PARALLEL BLOCK (wall)", "seconds": round(dt, 2), "C": C["steps"], "D": D["steps"]})
    print(f"  {'5 captions ∥ dupcheck (wall)':34} {dt:8.2f}s")
    for n, v in C["steps"] + D["steps"]: print(f"        {n:30} {v:8.2f}s")
    run("7 finalize --apply", ["bash", "finalize.sh", JOB, "--apply"], env={"VE_EXPORT_DIR": exp})

if __name__ == "__main__": main()
