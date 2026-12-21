#!/usr/bin/env python3
"""status.py — every pipeline stage writes its state to ONE small file per job; the dashboard only reads those files
(user, 2026-12-18: a live board of every running job, without slowing a render down).

  projects/<job>/.status.json          (a short: projects/<parent>/clips/<name>/.status.json)
  workflows/status/history.jsonl       every finished step: how long it took (the dashboard's ETAs come from this)

Stages, in order: intake · cutting · auphonic · pass1 (pass 1 render) · review (waiting on your review) · pass2 ·
checks · shipped. A render step asks for stage "render": it lands on pass1 or pass2 by the job's pass.

From Python (stdlib only; nothing here can raise into a render, every call swallows its own errors):
  import sys; sys.path.insert(0, "<repo>/workflows/status"); import status
  with status.step(job, "render", "prerender", total=len(ids), media_s=dur) as st:
      for ...: ...; st.tick()                       # progress, throttled to one write a second
  status.block(job, "disk", "only 12 GB free")      # blockers: card · disk · check · failed
  status.stage(job, "review", note="v1 shipped")    # waiting states (no running process)
From a shell / by hand:
  python3 workflows/status/status.py stage <job> intake [--note "copying C0359"]
  python3 workflows/status/status.py begin <job> <stage> <step> [--total N] [--media S] --pid $$  /  tick … <done> --pid $$  /  end <job> <step> [--fail msg] --pid $$
  python3 workflows/status/status.py run <job> <stage> <step> -- <command …>        times any command as a step
  python3 workflows/status/status.py block <job> <kind> <message>   /   unblock <job>
  python3 workflows/status/status.py gate <job>       exit 1 with a message while the job's style isn't picked
The first status of a job starts the dashboard (workflows/status/serve.py, http://127.0.0.1:8840) and opens it unless a
dashboard tab is already open. VE_STATUS=0 turns all of this off; VE_STATUS_OPEN=0 never opens a browser."""
import contextlib, fcntl, json, os, re, socket, subprocess, sys, time, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECTS = os.path.join(REPO, "projects")
HERE = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(HERE, "history.jsonl")
PORT = int(os.environ.get("VE_STATUS_PORT", 8840))
STAGES = ["intake", "style", "cutting", "auphonic", "pass1", "review", "pass2", "checks", "shipped"]
OFF = os.environ.get("VE_STATUS") == "0"

def job_of(x):
    """'sales-call-four-steps', '…/clips/two-rooms', or any path inside a job folder → the job key (None if not a job)"""
    if not x: return None
    x = str(x)
    p = os.path.abspath(x) if (os.path.isabs(x) or os.path.exists(x)) else os.path.join(PROJECTS, x)   # "job", "job/clips/x", "_cards/x" or a path
    rel = os.path.relpath(p, PROJECTS)
    if rel.startswith(".."): return None
    parts = rel.split(os.sep)
    if parts[0] in ("", "."): return None
    if parts[0] == "_cards" and len(parts) >= 2: return "/".join(parts[:2])     # a camera card being copied
    return "/".join(parts[:3]) if len(parts) >= 3 and parts[1] == "clips" else parts[0]

def path_of(job): return os.path.join(PROJECTS, *job.split("/"), ".status.json")

def _read(job):
    try:
        with open(path_of(job)) as f: return json.load(f)
    except Exception: return None

@contextlib.contextmanager
def _edit(job):
    """read-modify-write under a lock (parallel renders of one job share the file); atomic rename"""
    p = path_of(job); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try: S = json.load(open(p))
        except Exception: S = {"job": job, "pass": 1, "stage": "intake", "stage_since": time.time(), "active": {}, "done_steps": [], "blocker": None}
        yield S
        S["updated"] = time.time()
        tmp = f"{p}.{os.getpid()}.tmp"
        with open(tmp, "w") as f: json.dump(S, f, indent=1)
        os.replace(tmp, p)

def _safe(fn):
    def w(*a, **k):
        if OFF or not a or not a[0]: return None
        try: return fn(*a, **k)
        except Exception as e:
            try: print(f"status: ⚠ {e}", file=sys.stderr)
            except Exception: pass
    return w

def style_missing(job):
    """the style slots still unpicked for a job ([] = free to cut). Jobs from before the Style Menu have no style.json: not
    gated. A short cut from a long-form (…/clips/<name>) uses its parent's "shorts" pick."""
    job = job_of(job)
    if not job or job.startswith("_cards/"): return []
    def read(j):
        try: return json.load(open(os.path.join(PROJECTS, *j.split("/"), "style.json"))).get("slots", {})
        except Exception: return None
    own = read(job)
    if own is not None: return [k for k, v in own.items() if not v]
    if "/clips/" in job:
        par = read(job.split("/clips/")[0])
        if par is not None and "shorts" in par and not par["shorts"]: return ["shorts"]
    return []

GATED = ("cutting", "render", "pass1", "pass2", "checks", "auphonic")
def require_style(job, step_name=""):
    """nothing cuts until the style is picked (user, 2026-12-20): exits the calling script, card stays on 'Pick a style'"""
    if OFF or step_name == "transcribe": return
    miss = style_missing(job)
    if miss:
        raise SystemExit(f"✗ {job_of(job)}: pick a style first ({' and '.join(miss)}) on the Style Menu: "
                         f"http://127.0.0.1:{PORT}/styles?job={job_of(job)}  (nothing cuts until you pick)")

def _set_stage(S, st, note=None):
    st = ("pass2" if S.get("pass", 1) >= 2 else "pass1") if st == "render" else st
    if st in GATED and style_missing(S["job"]): st = "style"            # transcription may run while you choose; nothing else
    if st == "pass2": S["pass"] = 2
    if S.get("stage") != st:
        prev, since = S.get("stage"), S.get("stage_since") or time.time()
        if prev: _history({"kind": "stage", "stage": prev, "secs": round(time.time() - since, 1), "job": S["job"]})
        S["stage"], S["stage_since"] = st, time.time(); S.pop("note", None)      # a note belongs to the stage it was written in
        if st != "shipped": S.pop("shipped_at", None)
    if note is not None: S["note"] = note
    return st

def _history(rec):
    rec = {**rec, "at": time.time(), "src": "live"}
    with open(HISTORY, "a") as f: f.write(json.dumps(rec) + "\n")

def _card_check(S, job):
    """raw/ (and source/) links into a card that isn't mounted → a 'card' blocker naming the volume"""
    root = os.path.join(PROJECTS, job.split("/")[0])
    for d in ("raw", "source"):
        dd = os.path.join(root, d)
        if not os.path.isdir(dd): continue
        for f in os.listdir(dd):
            fp = os.path.join(dd, f)
            if os.path.islink(fp) and not os.path.exists(fp):
                t = os.readlink(fp); m = re.match(r"(/Volumes/[^/]+)", t)
                if m and not os.path.isdir(m.group(1)):
                    S["blocker"] = {"kind": "card", "msg": f"\"{os.path.basename(m.group(1))}\" ({d}/{f} lives on it)",
                                    "volume": m.group(1), "at": time.time()}
                    return True
    return False

# ------------------------------------------------------------------------------------------------------------- API
@_safe
def stage(job, st, note=None):
    job = job_of(job); new = _read(job) is None or (_read(job) or {}).get("stage") == "shipped"
    with _edit(job) as S:
        _set_stage(S, st, note)
        if st in ("review", "shipped", "intake"): S["active"] = {}
        if st == "shipped": S["shipped_at"] = time.time()
        if st in ("review", "shipped"): S["blocker"] = None          # nothing is blocked while it waits on a person
    if st not in ("review", "shipped"): _dashboard(new)

def begin(job, st, step_name, total=None, media_s=None, label=None):
    if job and st in GATED: require_style(job, step_name)              # SystemExit: deliberately NOT swallowed
    return _begin(job, st, step_name, total, media_s, label)

@_safe
def _begin(job, st, step_name, total=None, media_s=None, label=None):
    job = job_of(job); os.environ["VE_JOB"] = job
    prev = _read(job); new = prev is None or prev.get("stage") == "shipped"
    with _edit(job) as S:
        real = _set_stage(S, st)
        key = f"{step_name}:{_owner()}"
        S["active"] = {k: v for k, v in S.get("active", {}).items() if _alive(v.get("pid"))}
        S["active"][key] = {"step": step_name, "label": label or step_name, "stage": real, "pid": _owner(),
                            "started": time.time(), "done": 0, "total": total, "media_s": media_s}
        if S.get("blocker") and S["blocker"].get("kind") in ("failed", "check", "disk", "stopped"): S["blocker"] = None
        if S.get("blocker") and S["blocker"].get("kind") == "card" and (not S["blocker"].get("volume") or os.path.isdir(S["blocker"]["volume"])):
            S["blocker"] = None                                       # card back (or unknown): re-checked just below
        _card_check(S, job)
    _dashboard(new)
    return key

_last_tick = {}
@_safe
def tick(job, step_name, done=None, total=None, note=None, force=False):
    job = job_of(job); key = f"{step_name}:{_owner()}"
    now = time.time()
    if not force and now - _last_tick.get(key, 0) < 1.0 and not (total and done == total): return
    _last_tick[key] = now
    with _edit(job) as S:
        a = S.setdefault("active", {}).get(key)
        if not a: return
        a["done"] = done if done is not None else a.get("done", 0) + 1
        if total is not None: a["total"] = total
        if note is not None: a["note"] = note

@_safe
def end(job, step_name, ok=True, msg=None):
    job = job_of(job); key = f"{step_name}:{_owner()}"
    with _edit(job) as S:
        a = S.get("active", {}).pop(key, None)
        if a and ok:
            secs = round(time.time() - a["started"], 1)
            if secs >= 3: _history({"kind": "step", "step": step_name, "stage": a["stage"], "secs": secs, "media_s": a.get("media_s"), "job": job})
            S.setdefault("done_steps", []).append({"step": step_name, "label": a.get("label"), "stage": a["stage"], "secs": secs, "at": time.time()})
            S["done_steps"] = S["done_steps"][-40:]
        if not ok and not (S.get("blocker") and S["blocker"].get("at", 0) >= (a or {}).get("started", 0)):
            S["blocker"] = {"kind": "failed", "msg": f"{(a or {}).get('label', step_name)} failed: {msg or 'see the terminal'}", "at": time.time()}

@_safe
def block(job, kind, msg, **extra):
    job = job_of(job)
    with _edit(job) as S: S["blocker"] = {"kind": kind, "msg": msg, "at": time.time(), **extra}

@_safe
def queued(job, q):
    """the night queue's place in line for a job ({at, position, label, commands}), or None once it starts / is removed"""
    job = job_of(job)
    with _edit(job) as S:
        if q: S["queued"] = q; _set_stage(S, "pass2", f"Queued for tonight ({q['at']})")
        else:
            S.pop("queued", None)
            if str(S.get("note", "")).startswith("Queued"): S.pop("note", None)

@_safe
def unblock(job):
    job = job_of(job)
    with _edit(job) as S: S["blocker"] = None

class _Step:
    def __init__(self, job, step_name): self.job, self.step = job, step_name; self.n = 0
    def tick(self, done=None, total=None, note=None):
        self.n = done if done is not None else self.n + 1
        tick(self.job, self.step, self.n, total, note)

@contextlib.contextmanager
def step(job, st, step_name, total=None, media_s=None, label=None):
    """a timed step; an exception or a non-zero sys.exit inside it marks the job blocked ('failed', with the message)"""
    begin(job, st, step_name, total, media_s, label); s = _Step(job_of(job) if job else None, step_name)
    try:
        yield s
    except SystemExit as e:
        bad = e.code not in (0, None); end(job, step_name, ok=not bad, msg=str(e.code) if bad else None); raise
    except BaseException as e:
        end(job, step_name, ok=False, msg=f"{type(e).__name__}: {e}"[:300]); raise
    else:
        end(job, step_name, ok=True)

def _owner():
    """the process a step belongs to: this one, or the calling shell for the CLI (--pid $$ / VE_STATUS_PID)"""
    return int(os.environ.get("VE_STATUS_PID") or os.getpid())

def _alive(pid):
    try: os.kill(int(pid), 0); return True
    except Exception: return False

# --------------------------------------------------------------------------------------------- dashboard auto-start
def _ping(timeout=0.3):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/ping", timeout=timeout) as r: return json.load(r)
    except Exception: return None

def _dashboard(new_job):
    """start the dashboard if it isn't running; open it when a job starts and no dashboard tab has polled lately"""
    p = _ping(); started = False
    if not p:
        log = open(os.path.join(HERE, "server.log"), "a")
        subprocess.Popen([sys.executable, os.path.join(HERE, "serve.py")], stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                         start_new_session=True, cwd=REPO)
        for _ in range(30):
            time.sleep(0.1); p = _ping()
            if p: break
        started = True
    if os.environ.get("VE_STATUS_OPEN") == "0" or not p: return
    if (started or new_job) and p.get("since_poll", 1e9) > 75:     # a hidden tab polls at least once a minute
        subprocess.run(["open", f"http://127.0.0.1:{PORT}/"] if sys.platform == "darwin" else
                       ["python3", "-m", "webbrowser", f"http://127.0.0.1:{PORT}/"], capture_output=True)

# --------------------------------------------------------------------------------------------------------------- CLI
if __name__ == "__main__":
    a = sys.argv[1:]
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if opt("--pid"): os.environ["VE_STATUS_PID"] = opt("--pid")
    if len(a) >= 3 and a[0] == "stage": stage(a[1], a[2], opt("--note"))
    elif len(a) >= 4 and a[0] == "begin":
        begin(a[1], a[2], a[3], int(opt("--total")) if opt("--total") else None, float(opt("--media")) if opt("--media") else None, opt("--label"))
    elif len(a) >= 4 and a[0] == "tick": tick(a[1], a[2], int(a[3]), int(opt("--total")) if opt("--total") else None, force=True)
    elif len(a) >= 3 and a[0] == "end": end(a[1], a[2], ok="--fail" not in a, msg=opt("--fail"))
    elif len(a) >= 4 and a[0] == "block": block(a[1], a[2], " ".join(a[3:]))
    elif len(a) >= 2 and a[0] == "unblock": unblock(a[1])
    elif len(a) >= 2 and a[0] == "gate": require_style(a[1], a[2] if len(a) > 2 else "")
    elif len(a) >= 5 and a[0] == "run" and "--" in a:
        i = a.index("--"); job, st, nm = a[1], a[2], a[3]
        begin(job, st, nm)
        rc = subprocess.run(a[i + 1:]).returncode
        end(job, nm, ok=rc == 0, msg=f"exit {rc}")
        sys.exit(rc)
    else: sys.exit(__doc__)
