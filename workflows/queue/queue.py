#!/usr/bin/env python3
"""queue.py — the night queue: "render now or tonight?" (user, 2026-12-18). Tonight = every pass-2 render command of the
job is queued and starts at 11 pm, jobs one after another in the order they were queued; the dashboard shows the queue.

  python3 workflows/queue/queue.py add <job> [--label "pass 2"] [--at 23:00] -- <command …>   (repeat: commands run in order)
  python3 workflows/queue/queue.py list
  python3 workflows/queue/queue.py remove <job>
  python3 workflows/queue/queue.py run [--due]       run the queue now (--due: only if it's past the --at time; what launchd calls)
  python3 workflows/queue/queue.py install | uninstall   the 11 pm launchd agent (~/Library/LaunchAgents/com.video-editor.night-queue)

Only RENDERS go in the queue: pass 2's authoring (the list-back, the confirmed build plan, the graphics source) is finished
before queueing, so nothing unattended needs a decision. Each command runs from the repo root through the shell with the
PATH it was queued with; every pipeline script reports its own progress to the dashboard. A failing command stops that
job (its card turns red) and the queue moves on to the next job. The Mac has to be awake at 11 pm (launchd runs a missed
11 pm the moment it wakes, and a job runs once its first 11 pm after queueing has passed). Log: workflows/queue/run.log."""
import datetime, fcntl, json, os, plistlib, shlex, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
Q = os.path.join(HERE, "queue.json"); LOG = os.path.join(HERE, "run.log")
sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status
LABEL = "com.video-editor.night-queue"
PLIST = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")

def load():
    try: return json.load(open(Q))
    except Exception: return {"jobs": []}

def save(D):
    tmp = Q + ".tmp"; json.dump(D, open(tmp, "w"), indent=1); os.replace(tmp, Q); publish(D)

def publish(D):
    """the dashboard reads each job's place in line from its own status file"""
    for k, e in enumerate(D["jobs"], 1):
        if e["state"] == "queued": status.queued(e["job"], {"at": e["at"], "position": k, "label": e["label"], "commands": len(e["commands"])})

def ahead(at):
    h, m = map(int, at.split(":")); now = datetime.datetime.now()
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return t if t > now else t + datetime.timedelta(days=1)

def cmd_add(job, cmd, label, at):
    D = load(); key = status.job_of(job) or job
    e = next((x for x in D["jobs"] if x["job"] == key and x["state"] == "queued"), None)
    if not e:
        e = {"job": key, "label": label, "at": at, "added": time.time(), "due_at": ahead(at).timestamp(), "state": "queued", "commands": [], "path": os.environ.get("PATH", "")}
        D["jobs"].append(e)
    e["commands"].append(cmd); save(D)
    if not os.path.exists(PLIST): install()
    print(f"queue: {key} · {label} · command {len(e['commands'])} queued for {at} "
          f"(starts {ahead(at):%a %H:%M}) · #{[x for x in D['jobs'] if x['state'] == 'queued'].index(e) + 1} in line")

def cmd_list():
    D = load(); q = [e for e in D["jobs"] if e["state"] in ("queued", "running")]
    if not q: print("queue: empty"); return
    for k, e in enumerate(q, 1):
        print(f"  {k}. {e['job']} · {e['label']} · {e['state']} · {e['at']} · {len(e['commands'])} command(s)")
        for c in e["commands"]: print(f"       $ {c}")

def cmd_remove(job):
    D = load(); key = status.job_of(job) or job; n = len(D["jobs"])
    D["jobs"] = [e for e in D["jobs"] if not (e["job"] == key and e["state"] == "queued")]; save(D)
    status.queued(key, None); print(f"queue: removed {n - len(D['jobs'])} entry for {key}")

def cmd_run(due=False):
    lk = open(Q + ".lock", "a")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: print("queue: already running"); return
    log = open(LOG, "a")
    def say(m):
        line = f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {m}"; log.write(line + "\n"); log.flush()
        if sys.stdout.isatty(): print(line)                  # under launchd stdout IS the log: write it once
    while True:
        D = load()
        e = next((x for x in D["jobs"] if x["state"] == "queued" and (not due or time.time() >= x.get("due_at", 0) - 60)), None)
        if not e: break
        e["state"] = "running"; e["started"] = time.time(); save(D); status.queued(e["job"], None)
        say(f"▶ {e['job']} · {e['label']} · {len(e['commands'])} command(s)")
        ok = True
        for c in e["commands"]:
            say(f"  $ {c}")
            r = subprocess.run(c, shell=True, cwd=REPO, env=dict(os.environ, PATH=e.get("path") or os.environ.get("PATH", ""), VE_STATUS_OPEN="0"),
                               stdout=log, stderr=log)
            if r.returncode:
                ok = False; say(f"  ✗ exit {r.returncode}: stopping {e['job']}, moving on")
                status.block(e["job"], "failed", f"night queue: '{c[:80]}' failed (exit {r.returncode}); log: workflows/queue/run.log"); break
        D = load(); x = next(y for y in D["jobs"] if y["job"] == e["job"] and y["state"] == "running")
        x["state"] = "done" if ok else "failed"; x["finished"] = time.time(); save(D)
        say(f"{'✓' if ok else '✗'} {e['job']}")
    D = load(); D["jobs"] = [x for x in D["jobs"] if x["state"] in ("queued", "running") or time.time() - x.get("finished", 0) < 7 * 86400]; save(D)

def install():
    py = sys.executable
    pl = {"Label": LABEL, "ProgramArguments": [py, os.path.abspath(__file__), "run", "--due"],
          "StartCalendarInterval": {"Hour": 23, "Minute": 0}, "WorkingDirectory": REPO,
          "EnvironmentVariables": {"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
          "StandardOutPath": LOG, "StandardErrorPath": LOG}
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    with open(PLIST, "wb") as f: plistlib.dump(pl, f)
    subprocess.run(["launchctl", "unload", PLIST], capture_output=True)
    r = subprocess.run(["launchctl", "load", PLIST], capture_output=True, text=True)
    print(f"queue: 11 pm agent installed → {PLIST}" + (f" (launchctl: {r.stderr.strip()})" if r.returncode else ""))

def uninstall():
    subprocess.run(["launchctl", "unload", PLIST], capture_output=True)
    if os.path.exists(PLIST): os.remove(PLIST)
    print("queue: 11 pm agent removed")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["add"] and len(a) >= 2 and "--" in a:
        i = a.index("--"); opts = a[2:i]
        g = lambda k, d: opts[opts.index(k) + 1] if k in opts else d
        cmd_add(a[1], shlex.join(a[i + 1:]) if len(a[i + 1:]) > 1 else a[i + 1], g("--label", "pass 2"), g("--at", "23:00"))
    elif a[:1] == ["list"]: cmd_list()
    elif a[:1] == ["remove"] and len(a) == 2: cmd_remove(a[1])
    elif a[:1] == ["run"]: cmd_run("--due" in a)
    elif a[:1] == ["install"]: install()
    elif a[:1] == ["uninstall"]: uninstall()
    else: sys.exit(__doc__)
