#!/usr/bin/env python3
"""review.py — the render review page: every finished render becomes a VERSION of the job's review, the user comments
at exact frames in a local page, and open comments are the change list for the next render.

  review.py add     <job> <render.mp4> [--label "v3: new hook"] [--force]
  review.py serve   <job> [--port 8790] [--no-open]
  review.py ship    <job> <render.mp4> [--label ...] [--port 8790] [--no-open] [--accept-checks]   pre-ship checks
                    (workflows/qc/preship.py; HIGH blocks), add, make sure a server runs, open it, then prune other jobs' caches
  review.py open    <job> [--json]          the OPEN comments across versions (exit 1 if any are open, 0 if none)
  review.py resolve <job> <comment-id...> --in vN --note "what changed"
  review.py stop    <job>                   stop the background server `ship` started

<job> is a folder name under projects/ (or a path to a job folder). Everything lives in projects/<job>/review/:
  review.json (+ review.json.bak), versions/vN.<ext> (APFS clone / hardlink of the render, never a move),
  versions/vN.sprite.jpg + vN.sprite.json (timeline thumbnails), server.pid + server.log (background server).
python3 stdlib + ffmpeg/ffprobe only."""
import argparse, contextlib, datetime, fcntl, getpass, hashlib, html, http.server, json, math, os, re, shutil, signal
import socket, subprocess, sys, tempfile, time, urllib.request
from fractions import Fraction

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "status")); import status   # the job dashboard
DEFAULT_PORT = 8790
THUMB_W = 160
MAX_THUMBS = 1800


# ── job / file helpers ───────────────────────────────────────────────────────────────────────────────────────────────
def job_dir(job):
    p = os.path.join(REPO, "projects", job)
    if os.path.isdir(p): return os.path.realpath(p)
    if os.path.isdir(job): return os.path.realpath(job)
    sys.exit(f"review: no job folder projects/{job}")

def rdir(jd): return os.path.join(jd, "review")
def now(): return datetime.datetime.now().isoformat(timespec="seconds")

@contextlib.contextmanager
def locked(jd):
    os.makedirs(rdir(jd), exist_ok=True)
    with open(os.path.join(rdir(jd), ".lock"), "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        try: yield
        finally: fcntl.flock(lf, fcntl.LOCK_UN)

def load(jd):
    p = os.path.join(rdir(jd), "review.json")
    if not os.path.exists(p): return {"job": os.path.basename(jd), "next_comment": 1, "versions": []}
    with open(p) as f: return json.load(f)

def save(jd, R):
    """Atomic: write a temp file in the same folder, fsync, keep the previous file as review.json.bak, then rename."""
    d = rdir(jd); p = os.path.join(d, "review.json")
    R["updated"] = now()
    fd, tmp = tempfile.mkstemp(prefix=".review.", suffix=".json", dir=d)
    with os.fdopen(fd, "w") as f:
        json.dump(R, f, indent=1); f.write("\n"); f.flush(); os.fsync(f.fileno())
    if os.path.exists(p): shutil.copy2(p, p + ".bak")
    os.replace(tmp, p)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

def find_comment(R, cid):
    for v in R["versions"]:
        for c in v["comments"]:
            if c["id"] == cid: return v, c
    return None, None

def timecode(frame, num, den):
    """HH:MM:SS:FF, non-drop-frame, counted at the nominal rate (29.97 → 30)."""
    nom = max(1, round(num / den)); ff = frame % nom; s = frame // nom
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{ff:02d}"


# ── probing + sprite ─────────────────────────────────────────────────────────────────────────────────────────────────
def probe(path):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=r_frame_rate,avg_frame_rate,nb_frames,duration,start_time,width,height,codec_name:format=duration",
        "-of", "json", path], capture_output=True, text=True, check=True).stdout)
    if not j.get("streams"): sys.exit(f"review: no video stream in {path}")
    s = j["streams"][0]
    fr = Fraction(s.get("r_frame_rate") or "0/1")
    if fr <= 0 or fr > 240: fr = Fraction(s.get("avg_frame_rate") or "0/1")
    if fr <= 0: sys.exit(f"review: can't read a frame rate from {path}")
    avg = Fraction(s.get("avg_frame_rate") or "0/1")
    if avg > 0 and abs(float(avg) / float(fr) - 1) > 0.005:
        print(f"review: ⚠ avg_frame_rate {avg} ≠ r_frame_rate {fr}: variable frame rate? frame numbers assume CFR {fr}",
              file=sys.stderr)
    dur = float(s.get("duration") or j.get("format", {}).get("duration") or 0)
    n = int(s["nb_frames"]) if str(s.get("nb_frames", "")).isdigit() else 0
    if n <= 0:                                                       # containers without nb_frames (mkv, some movs)
        c = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets",
            "-show_entries", "stream=nb_read_packets", "-of", "json", path], capture_output=True, text=True).stdout)
        n = int(c["streams"][0]["nb_read_packets"])
    return {"fps": f"{fr.numerator}/{fr.denominator}", "fps_num": fr.numerator, "fps_den": fr.denominator,
            "duration": round(dur, 6), "frames": n, "start_time": float(s.get("start_time") or 0),
            "width": s.get("width"), "height": s.get("height"), "codec": s.get("codec_name")}

def make_sprite(src, out_jpg, out_json, duration):
    """One thumbnail every `interval` s (1 s; longer when the video would need more than MAX_THUMBS), THUMB_W px wide,
    tiled into one JPG; the JSON index says where each tile is and which time it shows."""
    interval = max(1, math.ceil(duration / MAX_THUMBS))
    with tempfile.TemporaryDirectory() as td:
        # the first frame of each interval (frame 0, the first frame at/after 1 s, ...): tile i shows time i*interval
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-an", "-vf",
                        f"select='eq(n\\,0)+gt(floor(t/{interval})\\,floor(prev_t/{interval}))',"
                        f"scale={THUMB_W}:-2:flags=bicubic", "-fps_mode", "passthrough", "-q:v", "4",
                        os.path.join(td, "t%05d.jpg")], check=True)
        n = len([f for f in os.listdir(td) if f.endswith(".jpg")])
        if n == 0: raise RuntimeError("no thumbnails produced")
        p = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "json",
                                       os.path.join(td, "t00001.jpg")], capture_output=True, text=True).stdout)["streams"][0]
        tw, th = p["width"], p["height"]; cols = min(n, 10); rows = math.ceil(n / cols)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", os.path.join(td, "t%05d.jpg"), "-vf",
                        f"tile={cols}x{rows}", "-frames:v", "1", "-q:v", "4", out_jpg], check=True)
    idx = {"interval": interval, "count": n, "cols": cols, "rows": rows, "tile_w": tw, "tile_h": th,
           "tiles": [{"i": i, "t": i * interval, "x": (i % cols) * tw, "y": (i // cols) * th} for i in range(n)]}
    with open(out_json, "w") as f: json.dump(idx, f)
    return idx

def place(src, dst):
    """APFS clone first (copy-on-write: no extra space, and a later in-place overwrite of the source, e.g. `ffmpeg -y` to
    the same name, can't change the stored version); hardlink as the fallback; a real copy only if both fail."""
    if sys.platform == "darwin" and subprocess.run(["cp", "-c", src, dst], capture_output=True).returncode == 0:
        return "clone"
    if sys.platform.startswith("linux") and subprocess.run(["cp", "--reflink=always", src, dst],
                                                          capture_output=True).returncode == 0:
        return "clone"
    try: os.link(src, dst); return "hardlink"
    except OSError: shutil.copy2(src, dst); return "copy"


# ── commands ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_add(job, render, label=None, force=False, shorts=None, pass_n=None):
    jd = job_dir(job); src = os.path.realpath(render)
    if not os.path.isfile(src): sys.exit(f"review: no file {render}")
    meta = probe(src); digest = sha256(src)
    vdir = os.path.join(rdir(jd), "versions"); os.makedirs(vdir, exist_ok=True)
    with locked(jd):
        R = load(jd)
        dup = next((v for v in R["versions"] if v["sha256"] == digest), None)
        if dup and not force:
            sys.exit(f"review: this exact file is already v{dup['version']} ({dup['label']}); --force to add it again")
        n = max([v["version"] for v in R["versions"]], default=0) + 1
        ext = os.path.splitext(src)[1].lower() or ".mp4"
        dst = os.path.join(vdir, f"v{n}{ext}")
        if os.path.exists(dst): os.remove(dst)
        how = place(src, dst)
        idx = make_sprite(dst, os.path.join(vdir, f"v{n}.sprite.jpg"), os.path.join(vdir, f"v{n}.sprite.json"),
                          meta["duration"])
        v = {"version": n, "label": label or f"v{n}", "source": src, "file": f"versions/v{n}{ext}", "placed": how,
             "created": now(), "sha256": digest, "size": os.path.getsize(dst), **meta,
             "sprite": {"image": f"versions/v{n}.sprite.jpg", "index": f"versions/v{n}.sprite.json",
                        "interval": idx["interval"], "count": idx["count"]},
             "comments": [], "pass": pass_n or (status._read(status.job_of(jd)) or {}).get("pass", 1),
             "shorts": [{**c, "id": c.get("id") or f"s{k + 1}", "decision": None} for k, c in enumerate(shorts or [])], "approved": None}
        R["versions"].append(v); save(jd, R)
    print(f"review: v{n} \"{v['label']}\" ← {src} ({how}) · {meta['fps']} fps · {meta['frames']} frames · "
          f"{meta['duration']:.3f}s · sha256 {digest[:12]}")
    return n

def cmd_open(job, as_json=False):
    jd = job_dir(job); R = load(jd); out = []
    for v in sorted(R["versions"], key=lambda v: v["version"]):
        for c in sorted(v["comments"], key=lambda c: (c["time"], c["frame"])):
            if c["status"] == "open":
                out.append({**c, "timecode": timecode(c["frame"], v["fps_num"], v["fps_den"]), "fps": v["fps"],
                            "version_label": v["label"], "version_file": os.path.join(rdir(jd), v["file"])})
    latest = max([v["version"] for v in R["versions"]], default=0)
    L = next((v for v in R["versions"] if v["version"] == latest), {})
    appr = {"version": latest, "pass": L.get("pass", 1), "approved": L.get("approved"),
            "shorts": [{k: c.get(k) for k in ("id", "title", "from", "to", "decision")} for c in L.get("shorts", [])]}
    if out and (status._read(status.job_of(jd)) or {}).get("stage") in ("review", "shipped"):   # comments read → pass 2 starts
        status.stage(jd, "pass2", note=f"{len(out)} comment(s) to build")
    if as_json:
        print(json.dumps({"job": R["job"], "latest_version": latest, "open": out, "latest": appr}, indent=1))
        return 1 if out else 0
    if appr["shorts"]:
        print(f"review {R['job']}: v{latest} candidate shorts:")
        for c in appr["shorts"]: print(f"  {c['id']:<4} {c['decision'] or 'undecided':<9} {c['from']:8.2f}–{c['to']:8.2f}s  {c['title']}")
    if appr["approved"]:
        print(f"review {R['job']}: v{latest} APPROVED by {appr['approved']['by']} at {appr['approved']['at']} · " +
              ("pass 1 → ASK THE USER: \"Render now or tonight?\" (tonight = workflows/queue/queue.py add … --at 23:00)" if appr["pass"] < 2
               else "final → list the copied footage to delete: python3 workflows/cards/cleanup.py " + R["job"] + "  (dry run; ask before --apply)"))
    if not out:
        print(f"review {R['job']}: no open comments (latest v{latest})")
    else:
        print(f"review {R['job']}: {len(out)} open comment(s), latest v{latest}. Change list:")
        for c in out:
            print(f"  v{c['version']}  {c['id']:<5} {c['timecode']}  frame {c['frame']:<6} {c['time']:8.3f}s  {c['text']}")
        print(f"after the fix: review.py ship {job} <render> --label ... ; then "
              f"review.py resolve {job} <ids> --in v{latest + 1} --note \"what changed\"")
    return 1 if out else 0

def cmd_resolve(job, ids, in_v, note):
    jd = job_dir(job); m = re.fullmatch(r"v?(\d+)", in_v.strip())
    if not m: sys.exit(f"review: --in must look like v3, got {in_v}")
    vn = int(m.group(1))
    with locked(jd):
        R = load(jd)
        if not any(v["version"] == vn for v in R["versions"]): sys.exit(f"review: no version v{vn} yet (add/ship it first)")
        bad = [i for i in ids if find_comment(R, i)[1] is None]
        if bad: sys.exit(f"review: unknown comment id(s): {', '.join(bad)}")
        done = []
        for i in ids:
            v, c = find_comment(R, i)
            if vn < v["version"]: sys.exit(f"review: {i} was made on v{v['version']}; it can't be fixed in older v{vn}")
            if c["status"] == "resolved":
                print(f"  {i}: already resolved in v{c['resolved_in_version']}, left as is"); continue
            c.update(status="resolved", resolved_in_version=vn, resolution_note=note, resolved_at=now()); done.append(i)
        if done: save(jd, R)
    for i in done: print(f"  {i}: resolved in v{vn} ({note})")
    return 0


# ── server ───────────────────────────────────────────────────────────────────────────────────────────────────────────
def pidfile(jd): return os.path.join(rdir(jd), "server.pid")

def ping(port, job_name, timeout=0.6):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/ping", timeout=timeout) as r:
            return json.load(r).get("job") == job_name
    except Exception: return False

def running(jd):
    """(pid, port) of a live server for this job, else None (stale pidfiles are removed)."""
    p = pidfile(jd)
    if not os.path.exists(p): return None
    try:
        info = json.load(open(p)); os.kill(info["pid"], 0)
        if ping(info["port"], os.path.basename(jd)): return info["pid"], info["port"]
    except Exception: pass
    with contextlib.suppress(OSError): os.remove(p)
    return None

def port_free(port):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: s.bind(("127.0.0.1", port)); return True
        except OSError: return False

def browse(url):
    if sys.platform == "darwin": subprocess.run(["open", url])
    else:
        import webbrowser; webbrowser.open(url)

class Handler(http.server.BaseHTTPRequestHandler):
    jd = None; me = None
    protocol_version = "HTTP/1.1"

    def log_message(self, *a): pass

    def _send(self, code, body, ctype, extra=None, cache=False):
        self.send_response(code); self.send_header("content-type", ctype); self.send_header("content-length", str(len(body)))
        self.send_header("cache-control", "max-age=3600" if cache else "no-store")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(body)

    def _json(self, code, obj): self._send(code, json.dumps(obj).encode(), "application/json")

    def _body(self):
        n = int(self.headers.get("content-length") or 0)
        return json.loads(self.rfile.read(n) or b"{}") if n else {}

    def _file(self, rel):
        """Static file from review/versions with HTTP Range support (the video element needs 206s to seek)."""
        base = os.path.realpath(os.path.join(rdir(self.jd), "versions"))
        path = os.path.realpath(os.path.join(rdir(self.jd), rel))
        if not path.startswith(base + os.sep) or not os.path.isfile(path): return self._json(404, {"error": "not found"})
        size = os.path.getsize(path)
        ctype = {".mp4": "video/mp4", ".m4v": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm",
                 ".jpg": "image/jpeg", ".json": "application/json"}.get(os.path.splitext(path)[1].lower(),
                                                                         "application/octet-stream")
        start, end, code = 0, size - 1, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", (self.headers.get("range") or "").strip())
        if m and (m.group(1) or m.group(2)):
            if m.group(1): start = int(m.group(1)); end = int(m.group(2)) if m.group(2) else size - 1
            else: start = max(0, size - int(m.group(2)))
            end = min(end, size - 1)
            if start > end or start >= size:
                self.send_response(416); self.send_header("content-range", f"bytes */{size}")
                self.send_header("content-length", "0"); self.end_headers(); return
            code = 206
        self.send_response(code); self.send_header("content-type", ctype); self.send_header("accept-ranges", "bytes")
        self.send_header("content-length", str(end - start + 1)); self.send_header("cache-control", "max-age=3600")
        if code == 206: self.send_header("content-range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        if self.command == "HEAD": return
        with open(path, "rb") as f:
            f.seek(start); left = end - start + 1
            try:
                while left > 0:
                    ch = f.read(min(1 << 20, left))
                    if not ch: break
                    self.wfile.write(ch); left -= len(ch)
            except (BrokenPipeError, ConnectionResetError): pass

    def do_HEAD(self): self.do_GET()

    def do_GET(self):
        path = self.path.split("?")[0].split("#")[0]
        if path in ("/", "/index.html"): return self._send(200, page(os.path.basename(self.jd)).encode(), "text/html; charset=utf-8")
        if path == "/favicon.ico": return self._send(204, b"", "image/x-icon", cache=True)
        if path == "/api/ping": return self._json(200, {"job": os.path.basename(self.jd), "pid": os.getpid()})
        if path == "/api/review": return self._json(200, {**load(self.jd), "me": self.me})
        if path.startswith("/versions/"): return self._file(path.lstrip("/"))
        self._json(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            b = self._body()
            if path == "/api/comments":
                text = str(b.get("text", "")).strip()
                if not text: return self._json(400, {"error": "empty comment"})
                with locked(self.jd):
                    R = load(self.jd); v = next((x for x in R["versions"] if x["version"] == int(b["version"])), None)
                    if not v: return self._json(404, {"error": "no such version"})
                    fr = max(0, min(int(b["frame"]), v["frames"] - 1))
                    c = {"id": f"c{R['next_comment']}", "version": v["version"], "frame": fr,
                         "time": round(fr * v["fps_den"] / v["fps_num"], 6),
                         "timecode": timecode(fr, v["fps_num"], v["fps_den"]), "text": text, "status": "open",
                         "author": self.me, "created": now(), "updated": None, "resolved_in_version": None,
                         "resolution_note": None, "resolved_at": None}
                    R["next_comment"] += 1; v["comments"].append(c); save(self.jd, R)
                return self._json(200, {"comment": c, "review": {**R, "me": self.me}})
            m = re.fullmatch(r"/api/shorts/(s\d+)", path)                 # a candidate short: yes / no / undecided
            if m:
                with locked(self.jd):
                    R = load(self.jd); v = next((x for x in R["versions"] if x["version"] == int(b["version"])), None)
                    c = next((x for x in (v or {}).get("shorts", []) if x["id"] == m.group(1)), None)
                    if not c: return self._json(404, {"error": "no such short"})
                    if v.get("approved"): return self._json(409, {"error": "this version is approved; un-approve to change the shorts"})
                    c["decision"] = b.get("decision") if b.get("decision") in ("yes", "no") else None; save(self.jd, R)
                return self._json(200, {"review": {**R, "me": self.me}})
            if path == "/api/approve":                                    # approve (or un-approve) a whole version
                with locked(self.jd):
                    R = load(self.jd); v = next((x for x in R["versions"] if x["version"] == int(b["version"])), None)
                    if not v: return self._json(404, {"error": "no such version"})
                    if b.get("approve") and any(c.get("decision") is None for c in v.get("shorts", [])):
                        return self._json(409, {"error": "say yes or no to every candidate short first"})
                    v["approved"] = {"by": self.me, "at": now()} if b.get("approve") else None; save(self.jd, R)
                on_approval(self.jd, v)
                return self._json(200, {"review": {**R, "me": self.me}})
            m = re.fullmatch(r"/api/comments/(c\d+)(/delete)?", path)
            if m:
                with locked(self.jd):
                    R = load(self.jd); v, c = find_comment(R, m.group(1))
                    if not c: return self._json(404, {"error": "no such comment"})
                    if c["status"] != "open": return self._json(409, {"error": "resolved comments are locked"})
                    if c.get("author") != self.me: return self._json(403, {"error": "not your comment"})
                    if m.group(2): v["comments"].remove(c)
                    else:
                        text = str(b.get("text", "")).strip()
                        if not text: return self._json(400, {"error": "empty comment"})
                        c["text"] = text; c["updated"] = now()
                    save(self.jd, R)
                return self._json(200, {"review": {**R, "me": self.me}})
            self._json(404, {"error": "not found"})
        except Exception as e: self._json(500, {"error": str(e)})

def cmd_serve(job, port=DEFAULT_PORT, no_open=False, version=None):
    jd = job_dir(job); os.makedirs(rdir(jd), exist_ok=True)
    live = running(jd)
    if live:
        url = f"http://127.0.0.1:{live[1]}/" + (f"#v{version}" if version else "")
        print(f"review: already serving {os.path.basename(jd)} at {url} (pid {live[0]})")
        if not no_open: browse(url)
        return 0
    Handler.jd = jd; Handler.me = getpass.getuser()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler)
    with open(pidfile(jd), "w") as f: json.dump({"pid": os.getpid(), "port": port, "started": now()}, f)
    def bye(*_):
        with contextlib.suppress(Exception):
            if json.load(open(pidfile(jd))).get("pid") == os.getpid(): os.remove(pidfile(jd))
        os._exit(0)
    signal.signal(signal.SIGTERM, bye); signal.signal(signal.SIGINT, bye)
    url = f"http://127.0.0.1:{port}/" + (f"#v{version}" if version else "")
    print(f"review: serving {os.path.basename(jd)} at {url}  (Ctrl-C to stop)", flush=True)
    if not no_open: browse(url)
    try: srv.serve_forever()
    finally: bye()

def preship(job, render, accept=False):
    """workflows/qc/preship.py before every ship (clipped/dropped words at edits, left-in flubs, un-Auphonic'd voice,
    long-form cut edges). HIGH findings stop the ship unless --accept-checks; the report stays in review/."""
    if os.environ.get("REVIEW_SKIP_CHECKS") == "1": print("review: pre-ship checks SKIPPED (REVIEW_SKIP_CHECKS=1)"); return
    J = job_dir(job); status.begin(J, "checks", "preship", label="Pre-ship checks (heard words, flubs, raw audio, edges)")
    r = subprocess.run(["uv", "run", os.path.join(REPO, "workflows", "qc", "preship.py"), job, render], cwd=REPO)
    status.end(J, "preship", ok=r.returncode != 1 or accept, msg="HIGH findings")
    if r.returncode == 1 and not accept:
        status.block(J, "check", f"pre-ship checks found HIGH issues: review/preship-{os.path.splitext(os.path.basename(render))[0]}.md")
        sys.exit("review: ✗ not shipped: the pre-ship checks found HIGH issues (report above). Fix them, or ship anyway with --accept-checks.")
    if r.returncode not in (0, 1): print(f"review: ⚠ pre-ship checks could not run (exit {r.returncode}); shipping without them")

def on_approval(jd, v):
    """the job dashboard follows an approval: pass 1 → waits for "render now or tonight"; a pass-2 version → final approved"""
    if not v.get("approved"):
        status.stage(jd, "review" if v.get("pass", 1) < 2 else "shipped", note=f"v{v['version']} approval withdrawn"); return
    if v.get("pass", 1) < 2:
        yes = sum(c.get("decision") == "yes" for c in v.get("shorts", []))
        status.stage(jd, "review", note=f"Pass 1 approved ({yes} short(s) approved): Claude asks render now or tonight")
    else:
        status.stage(jd, "shipped", note="Final approved: Claude lists the copied footage to delete, for your OK")

def postship_prune(job):
    """after a ship: reclaim regenerable caches everywhere EXCEPT the job just shipped (its next tweak stays incremental)"""
    out = subprocess.run([os.path.join(REPO, "prune.sh"), "--apply"], env=dict(os.environ, PRUNE_KEEP=job.split("/clips/")[0]),
                         capture_output=True, text=True, cwd=REPO).stdout.strip().splitlines()
    if out: print(f"review: post-ship prune → {out[-1]}")

def cmd_ship(job, render, label=None, port=DEFAULT_PORT, no_open=False, force=False, accept_checks=False, shorts=None):
    preship(job, render, accept_checks)
    cands = json.load(open(shorts))["candidates"] if shorts else None    # pass 1: candidate shorts, approved in the same review
    jd = job_dir(job); n = cmd_add(job, render, label, force, cands)
    S = status._read(status.job_of(jd)) or {}                            # the job dashboard: pass 1 → waiting on review
    if S.get("pass", 1) >= 2:
        status.stage(jd, "shipped", note=f"v{n} shipped for Lance's review")
        subprocess.run([sys.executable, os.path.join(REPO, "workflows", "styles", "menu.py"), "autopreview", jd, render])   # Style Menu preview
    else: status.stage(jd, "review", note=f"v{n} (pass 1) in the review player: leave frame comments")
    live = running(jd)
    if live: pid, p = live; how = "reused"
    else:
        p = next((q for q in range(port, port + 20) if port_free(q)), None)
        if p is None: sys.exit(f"review: no free port in {port}–{port + 19}")
        log = open(os.path.join(rdir(jd), "server.log"), "a")
        proc = subprocess.Popen([sys.executable, os.path.abspath(__file__), "serve", job, "--port", str(p), "--no-open"],
                                stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True, cwd=REPO)
        for _ in range(100):
            if ping(p, os.path.basename(jd), 0.3): break
            if proc.poll() is not None: sys.exit(f"review: server failed to start, see {rdir(jd)}/server.log")
            time.sleep(0.1)
        pid, how = proc.pid, "started"
    url = f"http://127.0.0.1:{p}/#v{n}"
    print(f"review: server {how} (pid {pid}) → {url}")
    if not no_open: browse(url)
    postship_prune(job)
    return 0

def cmd_stop(job):
    jd = job_dir(job); live = running(jd)
    if not live: print("review: no server running for this job"); return 0
    os.kill(live[0], signal.SIGTERM)
    for _ in range(30):
        try: os.kill(live[0], 0); time.sleep(0.1)
        except OSError: break
    print(f"review: stopped server pid {live[0]} (port {live[1]})"); return 0


# ── the page (everything inline, no CDNs) ────────────────────────────────────────────────────────────────────────────
PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review · __JOB__</title>
<style>
:root { --bg:#0f1012; --panel:#17181b; --panel2:#1e2024; --line:#2b2d32; --ink:#ececee; --mute:#9a9ca3; --acc:#7c8cff;
  --open:#f2b84b; --ok:#4cc38a; --bad:#ff6b6b; color-scheme: dark; }
* { box-sizing: border-box; } html, body { height: 100%; }
body { display: flex; flex-direction: column; overflow: hidden; margin: 0; background: var(--bg); color: var(--ink); font: 14px/1.45 -apple-system, BlinkMacSystemFont, "Inter", system-ui, sans-serif; }
button, select, textarea { font: inherit; color: inherit; }
button { background: var(--panel2); border: 1px solid var(--line); border-radius: 8px; padding: 7px 12px; cursor: pointer; }
button:hover { border-color: #44474e; } button.primary { background: var(--acc); border-color: var(--acc); color: #0c0d10; font-weight: 600; }
button.ghost { background: transparent; border-color: transparent; color: var(--mute); padding: 3px 6px; } button.ghost:hover { color: var(--ink); }
.top { display: flex; align-items: center; gap: 14px; padding: 10px 18px; border-bottom: 1px solid var(--line); flex-wrap: wrap; }
.top h1 { font-size: 15px; margin: 0; font-weight: 600; } .top .mute { color: var(--mute); }
select { background: var(--panel2); border: 1px solid var(--line); border-radius: 8px; padding: 6px 10px; }
.sp { flex: 1; } #banner { display: none; background: #24284a; border: 1px solid var(--acc); border-radius: 8px; padding: 4px 10px; cursor: pointer; }
.wrap { display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 0; flex: 1; min-height: 0; }
.stage { display: flex; flex-direction: column; min-width: 0; min-height: 0; padding: 14px 18px; gap: 10px; }
.player { flex: 1 1 0; min-height: 200px; position: relative; background: #000; border-radius: 10px; overflow: hidden; }
video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; display: block; }
.bar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.readout { font-variant-numeric: tabular-nums; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; }
.readout b { color: #fff; font-weight: 600; } .readout .mute { color: var(--mute); }
#tl { position: relative; height: 78px; user-select: none; cursor: pointer; touch-action: none; }
#strip { position: absolute; left: 0; right: 0; top: 18px; height: 56px; width: 100%; border-radius: 6px; background: var(--panel2); }
#marks { position: absolute; left: 0; right: 0; top: 0; height: 18px; }
.mk { position: absolute; top: 2px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50% 50% 50% 0; transform: rotate(-45deg);
  background: var(--open); border: 2px solid var(--bg); cursor: pointer; }
.mk.resolved { background: var(--ok); } .mk.hot { outline: 2px solid #fff; }
#head { position: absolute; top: 14px; bottom: 0; width: 2px; margin-left: -1px; background: #fff; box-shadow: 0 0 0 1px #000a; pointer-events: none; }
#head::before { content: ""; position: absolute; top: -2px; left: -5px; border: 6px solid transparent; border-top-color: #fff; }
#tip { position: absolute; bottom: 82px; display: none; background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 4px;
  pointer-events: none; font-size: 12px; text-align: center; font-variant-numeric: tabular-nums; z-index: 3; }
#tip canvas { display: block; border-radius: 4px; margin-bottom: 3px; }
.side { border-left: 1px solid var(--line); background: var(--panel); display: flex; flex-direction: column; min-height: 0; }
.side h2 { font-size: 13px; text-transform: uppercase; letter-spacing: .06em; color: var(--mute); margin: 0; padding: 14px 16px 8px; display: flex; gap: 8px; align-items: center; }
.side h2 label { margin-left: auto; text-transform: none; letter-spacing: 0; font-weight: 400; display: flex; gap: 5px; align-items: center; }
#composer { margin: 0 12px 10px; padding: 10px; background: var(--panel2); border: 1px solid var(--acc); border-radius: 10px; display: none; }
#composer .at { font-size: 12px; color: var(--mute); margin-bottom: 6px; font-variant-numeric: tabular-nums; }
textarea { width: 100%; min-height: 70px; resize: vertical; background: var(--bg); border: 1px solid var(--line); border-radius: 8px; padding: 8px; }
.row { display: flex; gap: 8px; justify-content: flex-end; margin-top: 8px; align-items: center; }
#list { overflow: auto; padding: 0 12px 14px; display: flex; flex-direction: column; gap: 8px; flex: 1; }
.c { background: var(--panel2); border: 1px solid var(--line); border-radius: 10px; padding: 9px 11px; cursor: pointer; }
.c:hover { border-color: #44474e; } .c.hot { border-color: var(--acc); }
.c .h { display: flex; gap: 8px; align-items: center; font-size: 12px; color: var(--mute); font-variant-numeric: tabular-nums; }
.badge { font-size: 11px; font-weight: 600; border-radius: 99px; padding: 1px 8px; }
.badge.open { background: #3a2f17; color: var(--open); } .badge.resolved { background: #163225; color: var(--ok); }
.c .t { margin: 5px 0 0; white-space: pre-wrap; word-break: break-word; } .c .note { margin-top: 6px; font-size: 12px; color: var(--ok); }
.c .acts { margin-left: auto; display: flex; gap: 2px; } .c textarea { margin-top: 6px; min-height: 54px; }
.empty { color: var(--mute); padding: 6px 4px; } .sub { font-size: 12px; color: var(--mute); padding: 2px 4px; text-transform: uppercase; letter-spacing: .06em; margin-top: 6px; }
kbd { font: 11px ui-monospace, Menlo, monospace; background: var(--panel2); border: 1px solid var(--line); border-bottom-width: 2px; border-radius: 4px; padding: 0 4px; }
.keys { color: var(--mute); font-size: 12px; } #err { color: var(--bad); font-size: 12px; }
#decide { padding: 12px 12px 0; display: flex; flex-direction: column; gap: 8px; }
.ap { display: flex; gap: 8px; align-items: center; background: var(--panel2); border: 1px solid var(--line); border-radius: 10px; padding: 9px 11px; font-size: 13px; }
.ap.done { border-color: var(--ok); color: var(--ok); } .ap .sp { flex: 1; } .ap .why { color: var(--mute); font-size: 12px; }
.sh { background: var(--panel2); border: 1px solid var(--line); border-radius: 10px; padding: 8px 11px; font-size: 13px; }
.sh.yes { border-color: var(--ok); } .sh.no { opacity: .55; }
.sh .h { display: flex; gap: 8px; align-items: baseline; } .sh .tt { font-weight: 600; flex: 1; }
.sh .tm { color: var(--mute); font-size: 12px; font-variant-numeric: tabular-nums; cursor: pointer; text-decoration: underline dotted; }
.sh .hk { color: var(--mute); font-size: 12px; margin-top: 3px; } .sh .yn { display: flex; gap: 6px; margin-top: 6px; }
.sh .yn button.on.y { background: var(--ok); color: #000; } .sh .yn button.on.n { background: var(--bad); color: #000; }
@media (max-width: 900px) { body { display: block; overflow: auto; } .wrap { grid-template-columns: 1fr; } .side { border-left: 0; border-top: 1px solid var(--line); }
  .player { flex: none; height: 60vh; } }
</style></head><body>
<div class="top"><h1>Review · __JOB__</h1><select id="ver" aria-label="Version"></select><span class="mute" id="vmeta"></span>
  <span class="sp"></span><span id="banner"></span><span id="err"></span></div>
<div class="wrap">
  <section class="stage">
    <div class="player"><video id="video" preload="auto" playsinline></video></div>
    <div class="bar">
      <button id="back" title="Previous frame (← or ,)">◀ 1f</button>
      <button id="play" title="Play / pause (space)" style="min-width:70px">Play</button>
      <button id="fwd" title="Next frame (→ or .)">1f ▶</button>
      <span class="readout" id="readout"></span><span class="sp"></span>
      <button id="mute" class="ghost" title="Mute">Sound on</button>
      <button id="comment" class="primary" title="Comment at this frame (c)">Comment at this frame</button>
    </div>
    <div id="tl"><div id="marks"></div><canvas id="strip"></canvas><div id="head"></div><div id="tip"><canvas width="160" height="90"></canvas><span></span></div></div>
    <div class="keys"><kbd>←</kbd><kbd>→</kbd> or <kbd>,</kbd><kbd>.</kbd> one frame · <kbd>⇧</kbd> ten frames · <kbd>space</kbd> play · <kbd>c</kbd> comment · drag the timeline to scrub</div>
  </section>
  <aside class="side">
    <div id="decide"></div>
    <h2><span id="ctitle">Comments</span><label><input type="checkbox" id="showres" checked> resolved</label></h2>
    <div id="composer"><div class="at" id="at"></div><textarea id="ctext" placeholder="What should change at this frame?"></textarea>
      <div class="row"><span class="keys">⌘↵ save · esc cancel</span><button id="ccancel">Cancel</button><button id="csave" class="primary">Save comment</button></div></div>
    <div id="list"></div>
  </aside>
</div>
<script>
"use strict";
const $ = s => document.querySelector(s), video = $("#video");
let R = null, V = null, num = 30, den = 1, fps = 30, cur = 0, pendingT = null, sprite = null, spriteIdx = null, hot = null, editing = null, dragging = false;
let knownVersions = 0, lastJSON = "";
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const clampF = n => Math.max(0, Math.min(V ? V.frames - 1 : 0, n));
const frameOf = t => clampF(Math.floor(t * num / den + 1e-6));            // the frame whose interval contains t
const centre = n => (n + 0.5) * den / num;                                   // seek target: the middle of frame n
function tc(n) { const nom = Math.max(1, Math.round(num / den)), ff = n % nom, s = Math.floor(n / nom);
  const p = x => String(x).padStart(2, "0"); return `${p(Math.floor(s / 3600))}:${p(Math.floor(s / 60) % 60)}:${p(s % 60)}:${p(ff)}`; }
async function api(path, body) { const r = await fetch(path, body === undefined ? {cache: "no-store"} : {method: "POST", headers: {"content-type": "application/json"}, body: JSON.stringify(body)});
  const j = await r.json(); if (!r.ok) throw new Error(j.error || r.status); return j; }
function err(m) { $("#err").textContent = m || ""; }

function hashState() { const m = location.hash.match(/^#v(\d+)(?:@f(\d+))?/); return m ? {v: +m[1], f: m[2] != null ? +m[2] : null} : {}; }
function writeHash() { if (V) history.replaceState(null, "", `#v${V.version}@f${cur}`); }

function fillVersions() {
  const sel = $("#ver"); sel.innerHTML = "";
  [...R.versions].sort((a, b) => b.version - a.version).forEach(v => {
    const o = v.comments.filter(c => c.status === "open").length;
    const op = document.createElement("option"); op.value = v.version;
    op.textContent = `v${v.version} · ${v.label === "v" + v.version ? v.created.slice(0, 16).replace("T", " ") : v.label}${o ? ` · ${o} open` : ""}`;
    sel.appendChild(op); });
  if (V) sel.value = V.version;
}
function pick(vn, frame) {
  const v = R.versions.find(x => x.version === vn) || R.versions[R.versions.length - 1]; if (!v) return;
  const same = V && V.version === v.version; V = v; num = v.fps_num; den = v.fps_den; fps = num / den; $("#ver").value = v.version;
  $("#vmeta").textContent = `${v.width}×${v.height} · ${(+fps.toFixed(3))} fps (${v.fps}) · ${v.frames} frames · ${v.duration.toFixed(2)}s · ${v.sha256.slice(0, 10)}`;
  if (!same) {
    cur = frame != null ? clampF(frame) : 0; video.src = v.file;
    video.addEventListener("loadedmetadata", () => seekFrame(cur), {once: true});
    sprite = new Image(); sprite.onload = drawStrip; sprite.src = v.sprite.image; spriteIdx = null;
    fetch(v.sprite.index).then(r => r.json()).then(j => { spriteIdx = j; drawStrip(); });
  }
  renderComments(); paint(); writeHash();
}

// ── seeking: always to the frame centre; queue while a seek is in flight so drags don't pile up ──
function seekFrame(n) { if (!V) return; cur = clampF(n); const t = centre(cur);
  if (video.seeking) pendingT = t; else { pendingT = null; video.currentTime = t; } paint(); }
video.addEventListener("seeked", () => { if (pendingT != null) { const t = pendingT; pendingT = null; video.currentTime = t; return; }
  if (video.paused) { cur = frameOf(video.currentTime); paint(); writeHash(); } });
function step(d) { if (!video.paused) video.pause(); seekFrame(cur + d); }
// the frame actually on screen while playing (mediaTime = that frame's presentation time)
let shown = null;
function onFrame(_, md) { shown = clampF(Math.round(md.mediaTime * num / den)); if (!video.paused && !dragging) { cur = shown; paint(); }
  video.requestVideoFrameCallback(onFrame); }
if ("requestVideoFrameCallback" in HTMLVideoElement.prototype) video.requestVideoFrameCallback(onFrame);
video.addEventListener("timeupdate", () => { if (!video.paused && !("requestVideoFrameCallback" in HTMLVideoElement.prototype)) { cur = frameOf(video.currentTime); paint(); } });
video.addEventListener("pause", () => { $("#play").textContent = "Play"; seekFrame(shown != null ? shown : frameOf(video.currentTime)); });   // snap to the frame on screen
video.addEventListener("play", () => { $("#play").textContent = "Pause"; });
video.addEventListener("ended", () => { $("#play").textContent = "Play"; });
$("#play").onclick = () => video.paused ? video.play() : video.pause();
$("#back").onclick = () => step(-1); $("#fwd").onclick = () => step(1);
$("#mute").onclick = () => { video.muted = !video.muted; $("#mute").textContent = video.muted ? "Muted" : "Sound on"; };

function paint() {
  if (!V) return;
  $("#readout").innerHTML = `Frame <b id="fnum">${cur}</b><span class="mute"> / ${V.frames - 1}</span> · <b id="tc">${tc(cur)}</b> · <span class="mute">${(cur * den / num).toFixed(3)}s</span>`;
  const w = $("#tl").clientWidth; $("#head").style.left = ((cur + 0.5) / V.frames * w) + "px";
}

// ── timeline: thumbnail strip, markers, scrub ──
function tileAt(t) { if (!spriteIdx) return null; return spriteIdx.tiles[Math.max(0, Math.min(spriteIdx.count - 1, Math.floor(t / spriteIdx.interval)))]; }
function drawStrip() {
  const cv = $("#strip"), dpr = devicePixelRatio || 1, w = cv.clientWidth, h = cv.clientHeight; cv.width = w * dpr; cv.height = h * dpr;
  const g = cv.getContext("2d"); g.scale(dpr, dpr); g.fillStyle = "#1e2024"; g.fillRect(0, 0, w, h);
  if (!V || !spriteIdx || !sprite.complete || !sprite.naturalWidth) return;
  const tw = spriteIdx.tile_w, th = spriteIdx.tile_h, dw = h * tw / th, slots = Math.max(1, Math.ceil(w / dw));
  for (let i = 0; i < slots; i++) { const x = i * w / slots, t = (x + w / slots / 2) / w * V.duration, s = tileAt(t);
    const cw = w / slots, sw = Math.min(tw, cw / h * th);     // crop the tile's centre to the slot's aspect
    g.drawImage(sprite, s.x + (tw - sw) / 2, s.y, sw, th, x, 0, cw, h); }
  g.fillStyle = "#0006"; for (let i = 1; i < slots; i++) g.fillRect(Math.round(i * w / slots), 0, 1, h);
}
function frameAtX(clientX) { const r = $("#tl").getBoundingClientRect(); return clampF(Math.floor((clientX - r.left) / r.width * V.frames)); }
const tl = $("#tl");
tl.addEventListener("pointerdown", e => { if (!V || e.target.classList.contains("mk")) return; dragging = true; tl.setPointerCapture(e.pointerId);
  if (!video.paused) video.pause(); seekFrame(frameAtX(e.clientX)); });
tl.addEventListener("pointermove", e => { if (!V) return; const f = frameAtX(e.clientX); if (dragging) seekFrame(f); showTip(e.clientX, f); });
tl.addEventListener("pointerup", e => { dragging = false; tl.releasePointerCapture(e.pointerId); });
tl.addEventListener("pointerleave", () => { $("#tip").style.display = "none"; });
function showTip(clientX, f) {
  const tip = $("#tip"), r = tl.getBoundingClientRect(), s = tileAt(f * den / num); tip.style.display = "block";
  tip.querySelector("span").textContent = `${f} · ${tc(f)}`;
  const cv = tip.querySelector("canvas");
  if (s && sprite.complete && spriteIdx) { const w = 120, h = Math.round(w * spriteIdx.tile_h / spriteIdx.tile_w); cv.width = w; cv.height = h; cv.style.display = "block";
    cv.getContext("2d").drawImage(sprite, s.x, s.y, spriteIdx.tile_w, spriteIdx.tile_h, 0, 0, w, h); } else cv.style.display = "none";
  const x = Math.max(0, Math.min(r.width - tip.offsetWidth, clientX - r.left - tip.offsetWidth / 2)); tip.style.left = x + "px";
}
addEventListener("resize", () => { drawStrip(); paint(); renderMarks(); });

// ── comments ──
function renderMarks() {
  const m = $("#marks"); m.innerHTML = ""; if (!V) return; const w = tl.clientWidth, showRes = $("#showres").checked;
  V.comments.filter(c => showRes || c.status === "open").forEach(c => { const d = document.createElement("div");
    d.className = `mk ${c.status}${hot === c.id ? " hot" : ""}`; d.style.left = ((c.frame + 0.5) / V.frames * w) + "px";
    d.title = `${c.id} · frame ${c.frame} · ${c.text}`; d.onclick = () => focusComment(c.id); m.appendChild(d); });
}
function focusComment(id) { const c = V.comments.find(x => x.id === id); hot = id; if (c) { if (!video.paused) video.pause(); seekFrame(c.frame); } renderComments();
  const el = document.querySelector(`.c[data-id="${id}"]`); if (el) el.scrollIntoView({block: "nearest"}); }
function card(c, v, opts = {}) {
  const mine = c.author === R.me && c.status === "open" && !opts.foreign;
  const isEditing = editing === c.id;
  return `<div class="c${hot === c.id ? " hot" : ""}" data-id="${c.id}" data-v="${v.version}" data-frame="${c.frame}">
    <div class="h"><span class="badge ${c.status}">${c.status}</span><span>${opts.foreign ? `v${v.version} · ` : ""}${esc(c.timecode || tc(c.frame))} · f${c.frame}</span><span>${esc(c.id)}</span>
      ${mine && !isEditing ? `<span class="acts"><button class="ghost" data-act="edit">Edit</button><button class="ghost" data-act="del">Delete</button></span>` : ""}</div>
    ${isEditing ? `<textarea class="etext">${esc(c.text)}</textarea><div class="row"><button data-act="ecancel">Cancel</button><button class="primary" data-act="esave">Save</button></div>`
                : `<p class="t">${esc(c.text)}</p>`}
    ${c.status === "resolved" ? `<div class="note">✓ Resolved in v${c.resolved_in_version}${c.resolution_note ? ": " + esc(c.resolution_note) : ""}</div>` : ""}</div>`;
}
function renderComments() {
  if (!V) return; const showRes = $("#showres").checked;
  const mine = [...V.comments].filter(c => showRes || c.status === "open").sort((a, b) => a.frame - b.frame);
  const nOpen = V.comments.filter(c => c.status === "open").length;
  $("#ctitle").textContent = `v${V.version} comments · ${nOpen} open`;
  let h = mine.length ? mine.map(c => card(c, V)).join("") : `<div class="empty">No comments on v${V.version}${showRes ? "" : " (open)"}. Pause on a frame and press <kbd>c</kbd>.</div>`;
  const fixed = R.versions.filter(v => v.version !== V.version).flatMap(v => v.comments.filter(c => c.resolved_in_version === V.version).map(c => [c, v]));
  if (fixed.length && showRes) h += `<div class="sub">Fixed in v${V.version}</div>` + fixed.map(([c, v]) => card(c, v, {foreign: true})).join("");
  const elsewhere = R.versions.filter(v => v.version !== V.version).flatMap(v => v.comments.filter(c => c.status === "open").map(c => [c, v]));
  if (elsewhere.length) h += `<div class="sub">Still open on other versions</div>` + elsewhere.map(([c, v]) => card(c, v, {foreign: true})).join("");
  $("#list").innerHTML = h; renderMarks(); fillVersions(); renderDecide();
}
// ── approval + candidate shorts (pass 1: the cut and the shorts list are approved together) ──
const mmss = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, "0")}`;
function renderDecide() {
  if (!V) return; const S = V.shorts || [], open = S.filter(c => !c.decision).length, A = V.approved;
  const what = (V.pass || 1) < 2 ? (S.length ? "Approve cut + shorts" : "Approve cut") : "Approve final";
  let h = A ? `<div class="ap done">✓ v${V.version} approved by ${esc(A.by)} · ${esc(A.at.replace("T", " "))}<span class="sp"></span><button data-ap="0">Undo</button></div>`
            : `<div class="ap"><span>${S.length ? `${S.length - open} of ${S.length} shorts decided` : `Pass ${V.pass || 1}`}</span><span class="sp"></span>
               ${open ? `<span class="why">decide every short first</span>` : ""}<button class="primary" data-ap="1" ${open ? "disabled" : ""}>${what}</button></div>`;
  if (S.length) h += `<div class="sub">Candidate shorts · ${S.filter(c => c.decision === "yes").length} yes</div>` + S.map(c => `
    <div class="sh ${c.decision || ""}" data-sid="${c.id}"><div class="h"><span class="tt">${esc(c.title || c.id)}</span>
      <span class="tm" data-seek="${c.from}">${mmss(c.from)}–${mmss(c.to)} · ${Math.round(c.to - c.from)}s</span></div>
      ${c.hook ? `<div class="hk">“${esc(c.hook)}”</div>` : ""}${c.why ? `<div class="hk">${esc(c.why)}</div>` : ""}
      <div class="yn"><button class="y ${c.decision === "yes" ? "on" : ""}" data-d="yes" ${A ? "disabled" : ""}>Yes</button>
      <button class="n ${c.decision === "no" ? "on" : ""}" data-d="no" ${A ? "disabled" : ""}>No</button></div></div>`).join("");
  $("#decide").innerHTML = h;
}
$("#decide").addEventListener("click", async e => {
  const t = e.target; try {
    if (t.dataset.seek != null) { if (!video.paused) video.pause(); seekFrame(frameOf(+t.dataset.seek)); return; }
    if (t.dataset.ap != null) { const r = await api("api/approve", {version: V.version, approve: t.dataset.ap === "1"}); setR(r.review); renderComments(); err(""); return; }
    const sh = t.closest(".sh"); if (sh && t.dataset.d) { const c = V.shorts.find(x => x.id === sh.dataset.sid);
      const r = await api(`api/shorts/${sh.dataset.sid}`, {version: V.version, decision: c.decision === t.dataset.d ? null : t.dataset.d}); setR(r.review); renderComments(); err(""); }
  } catch (x) { err(String(x.message || x)); }
});
$("#list").addEventListener("click", async e => {
  const el = e.target.closest(".c"); if (!el) return; const id = el.dataset.id, act = e.target.dataset && e.target.dataset.act;
  try {
    if (act === "edit") { editing = id; renderComments(); const t = document.querySelector(`.c[data-id="${id}"] .etext`); t.focus(); return; }
    if (act === "ecancel") { editing = null; renderComments(); return; }
    if (act === "esave") { const t = el.querySelector(".etext").value.trim(); if (!t) return;
      setR((await api(`api/comments/${id}`, {text: t})).review); editing = null; renderComments(); return; }
    if (act === "del") { if (!confirm(`Delete comment ${id}?`)) return; setR((await api(`api/comments/${id}/delete`, {})).review); renderComments(); return; }
    if (e.target.tagName === "TEXTAREA" || e.target.tagName === "BUTTON") return;
    const vn = +el.dataset.v; if (vn !== V.version) { pick(vn, +el.dataset.frame); hot = id; renderComments(); } else focusComment(id);
    err();
  } catch (x) { err(String(x.message || x)); }
});
$("#showres").onchange = renderComments;
function openComposer() { if (!V) return; if (!video.paused) video.pause(); seekFrame(cur);
  $("#composer").style.display = "block"; $("#at").textContent = `v${V.version} · frame ${cur} · ${tc(cur)} · ${(cur * den / num).toFixed(3)}s`;
  $("#composer").dataset.frame = cur; $("#ctext").focus(); }
function closeComposer() { $("#composer").style.display = "none"; $("#ctext").value = ""; }
$("#comment").onclick = openComposer; $("#ccancel").onclick = closeComposer;
$("#csave").onclick = async () => { const text = $("#ctext").value.trim(); if (!text) return;
  try { const j = await api("api/comments", {version: V.version, frame: +$("#composer").dataset.frame, text}); setR(j.review); hot = j.comment.id; closeComposer(); renderComments(); err(); }
  catch (x) { err("Save failed: " + (x.message || x)); } };
$("#ctext").addEventListener("keydown", e => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) $("#csave").click(); if (e.key === "Escape") closeComposer(); });

document.addEventListener("keydown", e => {
  if (/^(TEXTAREA|INPUT|SELECT)$/.test(e.target.tagName) || e.metaKey || e.ctrlKey || e.altKey) return;
  const n = e.shiftKey ? 10 : 1;
  if (e.key === "ArrowLeft" || e.key === "," || e.key === "<") { e.preventDefault(); step(-n); }
  else if (e.key === "ArrowRight" || e.key === "." || e.key === ">") { e.preventDefault(); step(n); }
  else if (e.key === " ") { e.preventDefault(); $("#play").click(); }
  else if (e.key === "c" || e.key === "C") { e.preventDefault(); openComposer(); }
});
$("#ver").onchange = () => { hot = null; editing = null; closeComposer(); pick(+$("#ver").value, 0); };

// ── state from the server; poll so a new `ship` or a `resolve` shows up without a reload ──
function setR(r) { R = r; lastJSON = JSON.stringify(r); const v = V && R.versions.find(x => x.version === V.version); if (v) V = v; }
async function poll() {
  try { const r = await api("api/review"); const s = JSON.stringify(r); if (s === lastJSON) return;
    const before = knownVersions; setR(r); knownVersions = r.versions.length;
    if (r.versions.length > before && before) { const nv = Math.max(...r.versions.map(v => v.version)); const b = $("#banner");
      b.textContent = `v${nv} is ready · switch`; b.style.display = "inline-block"; b.onclick = () => { b.style.display = "none"; pick(nv, 0); }; }
    if (!editing && $("#composer").style.display !== "block") renderComments(); else fillVersions();
  } catch (x) { err("Server not reachable"); }
}
(async () => {
  R = await api("api/review"); lastJSON = JSON.stringify(R); knownVersions = R.versions.length;
  if (!R.versions.length) { $("#readout").textContent = "No versions yet: review.py add <job> <render>"; return; }
  fillVersions(); const h = hashState(); pick(h.v || Math.max(...R.versions.map(v => v.version)), h.f);
  addEventListener("hashchange", () => { const h = hashState(); if (h.v && (!V || h.v !== V.version)) pick(h.v, h.f); });
  setInterval(poll, 4000);
})();
</script></body></html>"""

def page(job): return PAGE.replace("__JOB__", html.escape(job))


# ── CLI ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(prog="review.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("job"); a.add_argument("render"); a.add_argument("--label"); a.add_argument("--force", action="store_true")
    s = sub.add_parser("serve"); s.add_argument("job"); s.add_argument("--port", type=int, default=DEFAULT_PORT); s.add_argument("--no-open", action="store_true")
    sh = sub.add_parser("ship"); sh.add_argument("job"); sh.add_argument("render"); sh.add_argument("--label")
    sh.add_argument("--accept-checks", action="store_true", help="ship even if the pre-ship checks found HIGH issues")
    sh.add_argument("--shorts", help="candidate shorts (review/shorts-candidates.json from candidates.py) to approve with this cut")
    sh.add_argument("--port", type=int, default=DEFAULT_PORT); sh.add_argument("--no-open", action="store_true"); sh.add_argument("--force", action="store_true")
    o = sub.add_parser("open"); o.add_argument("job"); o.add_argument("--json", action="store_true")
    r = sub.add_parser("resolve"); r.add_argument("job"); r.add_argument("ids", nargs="+"); r.add_argument("--in", dest="in_v", required=True)
    r.add_argument("--note", required=True)
    st = sub.add_parser("stop"); st.add_argument("job")
    x = ap.parse_args()
    if x.cmd == "add": cmd_add(x.job, x.render, x.label, x.force); return 0
    if x.cmd == "serve": return cmd_serve(x.job, x.port, x.no_open)
    if x.cmd == "ship": return cmd_ship(x.job, x.render, x.label, x.port, x.no_open, x.force, x.accept_checks, x.shorts)
    if x.cmd == "open": return cmd_open(x.job, x.json)
    if x.cmd == "resolve": return cmd_resolve(x.job, x.ids, x.in_v, x.note)
    if x.cmd == "stop": return cmd_stop(x.job)

if __name__ == "__main__":
    sys.exit(main())
