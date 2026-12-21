#!/usr/bin/env python3
"""intake.py — pipeline step 1 as one command: copy the footage in, verify it, probe it, conform phone footage, and start
the job, writing its status from the first byte so every job is on the dashboard (workflows/status, user 2026-12-18).

  python3 workflows/intake.py <job> <file or folder> [more …] [--link] [--into raw|source] [--no-conform] [--no-transcribe]

  <job>        a short kebab-case title of the content (never the camera file name or a date): projects/<job>/
  sources      video files, or folders searched for them (a card's PRIVATE/M4ROOT/CLIP/ works; sidecar XML and ._ files skipped)
  --link       don't copy: symlink raw/<clip> to the source, read-only (edit from the card). Chosen AUTOMATICALLY when the
               copy wouldn't leave 30 GB free (DISK_FLOOR_GB): the user's rule is "edit from the card", never delete other jobs
  --into       raw (default) or source (the screen-plus-cam layout)
  --no-conform skip the HDR/VFR/rotation conform even if the probe asks for it
  --no-transcribe  don't start transcription (default: it runs while you pick a style)
  --no-shorts  a long-form with no shorts: pick only a long-form style
Then the job waits on "Pick a style" (Style Menu, http://127.0.0.1:8840/styles?job=<job>): nothing cuts until it's picked.

What it does, in order (CLAUDE.md step 1):
  1. copy each clip in chunks (the original is only ever opened read-only; nothing is written next to it, so a camera card
     is never touched), hashing the source as it reads, then re-reads the copy: SHA-256 and size must match, else stop.
     Already-copied clips with a matching size + recorded hash are skipped, so a re-run resumes.
  2. probe: orientation (incl. the rotation flag), HDR (HLG/PQ/Dolby Vision), VFR (frame-interval jitter over every frame's
     timestamp, plus r_frame_rate ≠ avg_frame_rate).
  3. any clip with HDR, VFR or a rotation flag → `hdr-conform.py conform` → conformed/ (SDR Rec.709, CFR, rotation applied).
  4. format, auto-detected: vertical → short-form, horizontal → long-form; mixed → the longest clips (the substance) vote.
  5. intake.json (sources, sizes, hashes, probes, conforms, format, mode), then transcription starts (step 2).
Every step reports to the dashboard; a missing card, a failed hash or a failed conform turns the job's card red."""
import hashlib, importlib.util, json, os, re, shutil, statistics, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status
VIDEO = (".mp4", ".mov", ".mxf", ".m4v", ".mts", ".avi", ".mkv")
FLOOR_GB = float(os.environ.get("DISK_FLOOR_GB", 30))
CHUNK = 8 << 20

def die(job, kind, msg):
    status.block(job, kind, msg); sys.exit(f"intake: ✗ {msg}")

def find_videos(paths, job):
    out = []
    for p in paths:
        p = os.path.abspath(os.path.expanduser(p))
        if not os.path.exists(p):
            vol = re.match(r"(/Volumes/[^/]+)", p)
            if vol and not os.path.isdir(vol.group(1)):
                status.block(job, "card", f"\"{os.path.basename(vol.group(1))}\" isn't mounted ({p})", volume=vol.group(1))
                sys.exit(f"intake: ✗ \"{os.path.basename(vol.group(1))}\" isn't mounted ({p}); plug it in and re-run (nothing is ever written to it)")
            die(job, "failed", f"source not found: {p}")
        if os.path.isfile(p): out.append(p); continue
        for d, _, fs in os.walk(p):
            out += [os.path.join(d, f) for f in sorted(fs) if f.lower().endswith(VIDEO) and not f.startswith("._")]
    seen, uniq = set(), []
    for f in out:
        if f not in seen: seen.add(f); uniq.append(f)
    if not uniq: die(job, "failed", "no video files in the given sources")
    names = [os.path.basename(f) for f in uniq]
    dup = {n for n in names if names.count(n) > 1}
    if dup: die(job, "failed", f"two sources share a file name ({', '.join(sorted(dup))}): intake them as separate jobs or rename the copies")
    return uniq

def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,color_transfer,color_primaries:stream_side_data=rotation,dv_profile",
        "-of", "json", f], capture_output=True, text=True, check=True).stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    sd = v.get("side_data_list", [])
    rot = next((int(float(x["rotation"])) for x in sd if "rotation" in x), 0)
    dv = any("dv_profile" in x for x in sd)
    w, h = (v["height"], v["width"]) if abs(rot) in (90, 270) else (v["width"], v["height"])
    fr = lambda s: (lambda n, d: n / d if d else 0)(*map(int, s.split("/")))
    # VFR: every frame's real interval, from the container index (fast: no decode). Phones stamp frames off the grid
    # mid-clip, not at the start: IMG_5641's first 10 s are perfectly regular, the whole clip spans 31.7–35.0 ms
    ts = [float(x) for x in subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
          "-show_entries", "packet=pts_time", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.split() if x not in ("", "N/A")]
    ts.sort(); d = [b - a for a, b in zip(ts, ts[1:]) if b > a]
    jitter_ms = (max(d) - min(d)) * 1000 if len(d) > 5 else 0.0
    return {"duration": round(float(j["format"]["duration"]), 3), "w": w, "h": h, "rotation": rot, "codec": v.get("codec_name"),
            "fps": round(fr(v["avg_frame_rate"]), 3), "transfer": v.get("color_transfer"),
            "hdr": v.get("color_transfer") in ("arib-std-b67", "smpte2084") or dv, "dolby_vision": dv,
            "vfr": abs(fr(v["r_frame_rate"]) - fr(v["avg_frame_rate"])) > 0.05 or jitter_ms > 1.0, "jitter_ms": round(jitter_ms, 2)}

def sha_of(path, job, step, done, total):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b); done += len(b); status.tick(job, step, done >> 20, total >> 20)
    return h.hexdigest(), done

def copy_verified(src, dst, job, step, done, total):
    """chunked copy, hashing the source as it is read; then the copy is re-read and must hash the same"""
    h = hashlib.sha256(); part = dst + ".part"
    with open(src, "rb") as fi, open(part, "wb") as fo:
        for b in iter(lambda: fi.read(CHUNK), b""):
            h.update(b); fo.write(b); done += len(b); status.tick(job, step, done >> 20, total >> 20, note=f"copying {os.path.basename(src)}")
    shutil.copystat(src, part)
    status.tick(job, step, done >> 20, total >> 20, note=f"verifying {os.path.basename(src)}", force=True)
    got, done = sha_of(part, job, step, done, total)
    if got != h.hexdigest() or os.path.getsize(part) != os.path.getsize(src):
        os.remove(part); die(job, "failed", f"copy of {os.path.basename(src)} doesn't match the source (SHA-256); the original is untouched, re-run intake")
    os.replace(part, dst)
    return h.hexdigest(), done

def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0].startswith("-"): sys.exit(__doc__)
    job = a[0]; flags = {"--link", "--no-conform", "--no-transcribe", "--no-shorts"}
    into = a[a.index("--into") + 1] if "--into" in a else "raw"
    srcs = [x for i, x in enumerate(a[1:], 1) if x not in flags and x != "--into" and a[i - 1] != "--into"]
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", job) or re.fullmatch(r"c\d{3,5}|\d{4}-\d{2}-\d{2}.*|img-?\d+", job):
        sys.exit(f"intake: ✗ job name {job!r}: use a short kebab-case title of the content (e.g. cold-dm-teardown), "
                 "never the camera file name or a date")
    if into not in ("raw", "source"): sys.exit("intake: ✗ --into is raw or source")
    J = os.path.join(REPO, "projects", job); dst_dir = os.path.join(J, into)
    for d in (dst_dir, os.path.join(J, "outputs"), os.path.join(J, "review")): os.makedirs(d, exist_ok=True)
    status.stage(J, "intake", note="Intake started")                    # the job's card appears now (and the dashboard opens)
    status.unblock(J)                                                   # a new run re-checks everything from scratch

    files = find_videos(srcs, J)
    log_path = os.path.join(J, "intake.json")
    try: L = json.load(open(log_path))
    except Exception: L = {"job": job, "clips": {}}
    L["clips"] = L.get("clips", {})
    sizes = {f: os.path.getsize(f) for f in files}
    todo = [f for f in files if not (os.path.exists(os.path.join(dst_dir, os.path.basename(f))) and
            L["clips"].get(os.path.basename(f), {}).get("size") == sizes[f] and L["clips"][os.path.basename(f)].get("sha256"))]
    import importlib.util as _u                                   # a card cardwatch already copied: hardlink the verified copy
    _s = _u.spec_from_file_location("cardwatch", os.path.join(REPO, "workflows", "cards", "cardwatch.py")); CW = _u.module_from_spec(_s); _s.loader.exec_module(CW)
    for f in list(todo):
        cp = CW.copy_of(f)
        if not cp: continue
        d = os.path.join(dst_dir, os.path.basename(f))
        if os.path.lexists(d): os.remove(d)
        os.link(cp, d); todo.remove(f)
        L["clips"][os.path.basename(f)] = {"source": f, "size": sizes[f], "mode": "card-copy", "sha256": CW.manifest(os.path.relpath(cp, CW.CARDS).split(os.sep)[0])["clips"][os.path.relpath(f, re.match(r"/Volumes/[^/]+", f).group(0))]["sha256"], "copy": os.path.relpath(cp, REPO)}
        print(f"intake: ✓ {os.path.basename(f)}  from the card's verified Mac copy ({os.path.relpath(cp, REPO)})")
    need = sum(sizes[f] for f in todo) / 1e9
    free = shutil.disk_usage(REPO).free / 1e9
    link = "--link" in a
    if not link and todo and free - need < FLOOR_GB:
        link = True
        print(f"intake: {need:.1f} GB of footage but only {free:.0f} GB free (renders need {FLOOR_GB:.0f} GB left): "
              "editing from the source instead (read-only links, nothing written to it)")

    # 1. copy (or link) + verify
    if todo:
        if link:
            with status.step(J, "intake", "intake-link", total=len(todo), label="Linking footage (read-only)") as st:
                for f in todo:
                    d = os.path.join(dst_dir, os.path.basename(f))
                    if os.path.lexists(d): os.remove(d)
                    os.symlink(f, d); st.tick(note=os.path.basename(f))
                    L["clips"][os.path.basename(f)] = {"source": f, "size": sizes[f], "mode": "link", "sha256": None}
        else:
            total = 2 * sum(sizes[f] for f in todo)                       # read + write, then re-read to verify
            with status.step(J, "intake", "intake-copy", total=total >> 20, media_s=round(sum(sizes[f] for f in todo) / 1e9, 2),
                             label="Copying + verifying footage (MB)"):
                done = 0
                for f in todo:
                    d = os.path.join(dst_dir, os.path.basename(f))
                    digest, done = copy_verified(f, d, J, "intake-copy", done, total)
                    L["clips"][os.path.basename(f)] = {"source": f, "size": sizes[f], "mode": "copy", "sha256": digest}
                    print(f"intake: ✓ {os.path.basename(f)}  {sizes[f] / 1e9:.2f} GB  sha256 {digest[:16]}…  (verified)")
        json.dump(L, open(log_path, "w"), indent=1)

    # 2. probe
    with status.step(J, "intake", "intake-probe", total=len(files), label="Probing (orientation, HDR, VFR)") as st:
        for f in files:
            c = L["clips"][os.path.basename(f)]; c["probe"] = probe(os.path.join(dst_dir, os.path.basename(f))); st.tick(note=os.path.basename(f))
            p = c["probe"]
            print(f"intake: {os.path.basename(f)}  {p['w']}×{p['h']}  {p['fps']} fps  {p['duration']:.1f} s"
                  f"{'  rotation ' + str(p['rotation']) if p['rotation'] else ''}{'  HDR' + (' (Dolby Vision)' if p['dolby_vision'] else '') if p['hdr'] else ''}"
                  f"{'  VFR (jitter ' + str(p['jitter_ms']) + ' ms)' if p['vfr'] else ''}")
    json.dump(L, open(log_path, "w"), indent=1)

    # 3. conform phone footage
    phone = [f for f in files if (lambda p: p["hdr"] or p["vfr"] or p["rotation"])(L["clips"][os.path.basename(f)]["probe"])]
    if phone and "--no-conform" not in a:
        for f in phone:
            name = os.path.basename(f); out = os.path.join(J, "conformed", os.path.splitext(name)[0] + ".mov")
            if os.path.exists(out) and L["clips"][name].get("conformed"): continue
            with status.step(J, "intake", "conform", media_s=L["clips"][name]["probe"]["duration"], label=f"Conforming {name} (SDR, CFR)"):
                r = subprocess.run(["uv", "run", "-q", os.path.join(REPO, "workflows", "hdr-conform.py"), "conform", os.path.join(dst_dir, name)], cwd=REPO)
                if r.returncode: die(J, "failed", f"conform of {name} failed (exit {r.returncode}); see the terminal")
            L["clips"][name]["conformed"] = os.path.relpath(out, J)
            json.dump(L, open(log_path, "w"), indent=1)

    # 4. format
    P = [L["clips"][os.path.basename(f)]["probe"] for f in files]
    longest = sorted(P, key=lambda p: -p["duration"])[:max(1, len(P) // 2)]
    vert = sum(p["duration"] for p in longest if p["h"] > p["w"]); hor = sum(p["duration"] for p in longest if p["w"] >= p["h"])
    L["format"] = "short-form (vertical)" if vert > hor else "long-form (horizontal)"
    L["mode"] = "link" if link else "copy"; L["intake_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    json.dump(L, open(log_path, "w"), indent=1)
    print(f"intake: ✓ {job}: {len(files)} clip(s), {sum(sizes.values()) / 1e9:.1f} GB, {'linked read-only' if link else 'copied + verified'}; "
          f"format {L['format']}{f'; {len(phone)} conformed' if phone and '--no-conform' not in a else ''} → {log_path}")

    # 5. pick a style (required, user 2026-12-20): the job waits on "Pick a style" and the Style Menu opens. A long-form
    #    picks a long-form style AND a shorts style (its pass 1 lists candidate shorts) unless --no-shorts; a vertical job
    #    picks a shorts style. Nothing cuts until every slot is picked; transcription runs meanwhile (it doesn't cut).
    slots = ["shorts"] if L["format"].startswith("short") else (["long"] if "--no-shorts" in a else ["long", "shorts"])
    _ms = importlib.util.spec_from_file_location("menu", os.path.join(REPO, "workflows", "styles", "menu.py")); MENU = importlib.util.module_from_spec(_ms); _ms.loader.exec_module(MENU)
    MENU.cmd_need(J, slots)
    print(f"intake: → Pick a style: http://127.0.0.1:{status.PORT}/styles?job={job}  ({' + '.join(slots)}; nothing cuts until picked)")
    if "--no-transcribe" in a or into != "raw": return
    # transcription meanwhile (the card stays on "Pick a style" until you pick)
    r = subprocess.run(["bash", os.path.join(REPO, ".claude", "skills", "rough-cut", "scripts", "transcribe.sh"), J], cwd=REPO)
    sys.exit(r.returncode)

if __name__ == "__main__":
    main()
