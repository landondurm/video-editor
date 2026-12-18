#!/usr/bin/env python3
"""serve.py — the job dashboard: http://127.0.0.1:8840 (started automatically by status.py; run by hand to reopen).

  python3 workflows/status/serve.py [--port 8840]

Read-only: every 2 s the page asks for /api/jobs, which reads the small projects/**/.status.json files and the step
history (workflows/status/history.jsonl, re-read only when it changes). It never touches a render, a video or a process
beyond a liveness check of the pids the status files name. ETAs: the median of how long that step took on past jobs
(per second of video when the history knows the length), blended with the step's own progress as it moves."""
import glob, http.server, json, os, shutil, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
PROJECTS = os.path.join(REPO, "projects"); HISTORY = os.path.join(HERE, "history.jsonl")
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else int(os.environ.get("VE_STATUS_PORT", 8840))
STAGES = ["intake", "cutting", "auphonic", "pass1", "review", "pass2", "checks", "shipped"]
LABEL = {"intake": "Intake", "cutting": "Cutting", "auphonic": "Auphonic", "pass1": "Pass 1 render", "review": "Waiting on your review",
         "pass2": "Pass 2", "checks": "Checks", "shipped": "Shipped"}
WAITING = {"review": "Waiting on you: leave frame comments in the review player",
           "auphonic": None}
last_poll = [0.0]
_hist = {"mtime": None, "steps": {}, "stages": {}}

def history():
    try: m = os.path.getmtime(HISTORY)
    except OSError: return _hist
    if m == _hist["mtime"]: return _hist
    steps, stages = {}, {}
    for line in open(HISTORY):
        try: r = json.loads(line)
        except Exception: continue
        if r.get("kind") == "stage": stages.setdefault(r["stage"], []).append(r["secs"])
        elif r.get("secs", 0) > 1: steps.setdefault(r["step"], []).append(r)
    _hist.update(mtime=m, steps=steps, stages=stages); return _hist

def typical(step, media_s):
    """(seconds, how many past runs, basis) for a step from its history"""
    rs = history()["steps"].get(step, [])
    if not rs: return None, 0, None
    rated = [r["secs"] / r["media_s"] for r in rs if r.get("media_s")]
    if media_s and len(rated) >= 3: return statistics.median(rated) * media_s, len(rated), "per second of video"
    return statistics.median(r["secs"] for r in rs[-25:]), min(len(rs), 25), "median"

def alive(pid):
    try: os.kill(int(pid), 0); return True
    except Exception: return False

def view(S, path):
    now = time.time(); out = {"job": S.get("job"), "stage": S.get("stage"), "stage_label": LABEL.get(S.get("stage"), S.get("stage")),
                             "stage_index": STAGES.index(S["stage"]) if S.get("stage") in STAGES else 0, "pass": S.get("pass", 1),
                             "note": S.get("note"), "stage_secs": now - (S.get("stage_since") or now), "updated_ago": now - S.get("updated", now),
                             "short": "/clips/" in (S.get("job") or ""), "card": (S.get("job") or "").startswith("_cards/"), "blocker": S.get("blocker"), "steps": [], "recent": S.get("done_steps", [])[-4:]}
    b = out["blocker"]
    if b and b.get("kind") == "card" and b.get("volume") and os.path.isdir(b["volume"]):
        b = dict(b, msg=b["msg"] + ": mounted now, re-run the step", mounted=True); out["blocker"] = b
    remaining = 0; any_eta = False
    for key, a in (S.get("active") or {}).items():
        el = now - a["started"]; tot, done = a.get("total"), a.get("done") or 0
        f = (done / tot) if tot else None
        hist, n, basis = typical(a["step"], a.get("media_s"))
        if f is not None and f >= 0.03 and el > 5:
            prog = el * (1 - f) / f
            eta = prog if hist is None else f * prog + (1 - f) * max(hist - el, 0)
        elif hist is not None: eta = max(hist - el, 0)
        else: eta = None
        est_f = f if f is not None else (min(el / hist, 0.97) if hist else None)
        s = {"label": a.get("label") or a["step"], "step": a["step"], "elapsed": el, "done": done, "total": tot, "frac": est_f,
             "frac_estimated": f is None, "eta": eta, "runs": n, "basis": basis, "note": a.get("note"), "alive": alive(a.get("pid"))}
        if not s["alive"]:
            s["eta"] = None
            if not out["blocker"]: out["blocker"] = {"kind": "stopped", "msg": f"{s['label']} stopped without finishing (its process is gone)"}
        out["steps"].append(s)
        if s["eta"] is not None: remaining = max(remaining, s["eta"]); any_eta = True
    out["eta"] = remaining if any_eta else None
    out["queued"] = S.get("queued")
    out["running"] = any(s["alive"] for s in out["steps"])
    if out["stage"] in WAITING and not out["running"] and WAITING[out["stage"]]: out["waiting"] = WAITING[out["stage"]]
    if out["stage"] == "auphonic" and not out["running"]: out["waiting"] = out["note"] or "Waiting on the cleaned Auphonic file"
    return out

def jobs():
    files = glob.glob(os.path.join(PROJECTS, "*", ".status.json")) + glob.glob(os.path.join(PROJECTS, "*", "clips", "*", ".status.json")) + \
            glob.glob(os.path.join(PROJECTS, "_cards", "*", ".status.json"))
    out, now = [], time.time()
    for f in files:
        try: S = json.load(open(f))
        except Exception: continue
        if S.get("stage") == "shipped" and now - S.get("shipped_at", S.get("updated", 0)) > 2 * 86400: continue   # shipped 2+ days ago
        out.append(view(S, f))
    rank = lambda j: (0 if j["blocker"] else 1 if j["running"] else 2 if j["queued"] else 3 if j["stage"] != "shipped" else 4,
                      (j["queued"] or {}).get("position", 0), -j["stage_index"], j["job"])
    out.sort(key=rank)
    du = shutil.disk_usage(REPO)
    return {"jobs": out, "free_gb": du.free / 1e9, "floor_gb": float(os.environ.get("DISK_FLOOR_GB", 30)), "now": now,
            "stages": [LABEL[s] for s in STAGES], "queued": sum(1 for j in out if j["queued"])}

class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, ctype):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith("/api/jobs"): last_poll[0] = time.time(); self.send(json.dumps(jobs()), "application/json")
        elif self.path.startswith("/api/ping"): self.send(json.dumps({"ok": True, "since_poll": time.time() - last_poll[0]}), "application/json")
        elif self.path in ("/", "/index.html"): self.send(open(os.path.join(HERE, "index.html"), encoding="utf-8").read(), "text/html; charset=utf-8")
        else: self.send_response(404); self.end_headers()

if __name__ == "__main__":
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"status dashboard → http://127.0.0.1:{PORT}/", flush=True)
    srv.serve_forever()
