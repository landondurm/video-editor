#!/usr/bin/env python3
"""cardwatch.py — when a camera card mounts, copy its footage to the Mac and work from the copy (user, 2026-12-18).

  python3 workflows/cards/cardwatch.py scan [--dry]     copy every new clip from every mounted camera card (launchd runs this on mount)
  python3 workflows/cards/cardwatch.py relink           point jobs' card links (raw/ → /Volumes/…) at the verified copies
  python3 workflows/cards/cardwatch.py install | uninstall    the on-mount launchd agent (~/Library/LaunchAgents/com.video-editor.cardwatch)

A camera card = an external volume carrying DCIM/, PRIVATE/M4ROOT/, PRIVATE/AVCHD/, CLIP/ or XDROOT/. Its clips are copied to
projects/_cards/<card>-<uuid6>/<same path as on the card>, each one SHA-256-verified (the card is read, never written: the
copy opens it read-only and nothing is created on it). manifest.json there records size, hash and source of every clip;
clips already copied are skipped. Then every job whose raw/ or source/ links into that card is relinked to the copy (a
hardlink: no extra space), so the job no longer needs the card. intake.py does the same for new jobs.
Copying would leave under 30 GB free (DISK_FLOOR_GB) → nothing is copied and jobs keep editing from the card, read-only
(the user's rule: never delete other jobs to make room). Each card shows on the job dashboard while it copies.
Deleting the copies of a finished job: workflows/cards/cleanup.py (lists first, deletes only with --apply)."""
import fcntl, importlib.util, json, os, plistlib, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
CARDS = os.path.join(REPO, "projects", "_cards"); LOG = os.path.join(HERE, "cardwatch.log")
sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status
_sp = importlib.util.spec_from_file_location("intake", os.path.join(REPO, "workflows", "intake.py")); intake = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(intake)
MARKS = ("DCIM", "PRIVATE/M4ROOT", "PRIVATE/AVCHD", "CLIP", "XDROOT")
FLOOR_GB = float(os.environ.get("DISK_FLOOR_GB", 30))
LABEL = "com.video-editor.cardwatch"; PLIST = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")

def say(m):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {m}"
    if sys.stdout.isatty(): print(line)                      # under launchd stdout IS the log: write it once
    with open(LOG, "a") as f: f.write(line + "\n")

def volinfo(v):
    try: return plistlib.loads(subprocess.run(["diskutil", "info", "-plist", v], capture_output=True, check=True).stdout)
    except Exception: return {}

def cards():
    out = []
    for name in sorted(os.listdir("/Volumes")):
        v = os.path.join("/Volumes", name)
        if os.path.islink(v) or not os.path.isdir(v) or not any(os.path.isdir(os.path.join(v, m)) for m in MARKS): continue
        i = volinfo(v)
        if i.get("Internal") is True and not i.get("Ejectable", i.get("Removable", False)): continue   # the Mac's own disks
        uuid = (i.get("VolumeUUID") or i.get("DiskUUID") or i.get("DeviceIdentifier") or "x").replace("-", "").lower()[:6]
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") + "-" + uuid
        out.append((v, name, slug))
    return out

def clips(v):
    for d, _, fs in os.walk(v):
        if "/." in d or "THMBNL" in d: continue
        for f in sorted(fs):
            if f.lower().endswith(intake.VIDEO) and not f.startswith("._"): yield os.path.join(d, f)

def manifest(slug):
    try: return json.load(open(os.path.join(CARDS, slug, "manifest.json")))
    except Exception: return {"clips": {}}

def save_manifest(slug, M):
    p = os.path.join(CARDS, slug, "manifest.json"); tmp = p + ".tmp"; json.dump(M, open(tmp, "w"), indent=1); os.replace(tmp, p)

def copy_of(src):
    """the verified Mac copy of a card file, or None"""
    m = re.match(r"(/Volumes/[^/]+)/(.+)", os.path.abspath(src))
    if not m or not os.path.isdir(CARDS): return None
    for slug in os.listdir(CARDS):
        M = manifest(slug); c = M.get("clips", {}).get(m.group(2))
        if M.get("volume") == m.group(1) and c and c.get("sha256") and not c.get("deleted"):
            p = os.path.join(CARDS, slug, m.group(2))
            if os.path.isfile(p) and os.path.getsize(p) == c["size"]: return p
    return None

def scan(dry=False):
    os.makedirs(CARDS, exist_ok=True)
    lk = open(os.path.join(CARDS, ".scan.lock"), "a")
    try: fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: say("scan already running"); return
    for v, name, slug in cards():
        M = manifest(slug); M.update(volume=v, name=name); key = f"_cards/{slug}"
        new = [f for f in clips(v) if not (M["clips"].get(os.path.relpath(f, v), {}).get("sha256")
                                          and M["clips"][os.path.relpath(f, v)]["size"] == os.path.getsize(f))]
        if not new: say(f"{name}: nothing new"); relink(); continue
        size = sum(os.path.getsize(f) for f in new); free = shutil.disk_usage(REPO).free
        say(f"{name}: {len(new)} new clip(s), {size / 1e9:.1f} GB; {free / 1e9:.0f} GB free")
        if dry: continue
        os.makedirs(os.path.join(CARDS, slug), exist_ok=True)
        if (free - size) / 1e9 < FLOOR_GB:
            status.stage(key, "intake")
            status.block(key, "disk", f"\"{name}\" not copied: {size / 1e9:.0f} GB would leave under {FLOOR_GB:.0f} GB free; jobs keep editing from the card (read-only)")
            say(f"{name}: ✗ not copied (disk floor); editing from the card"); continue
        status.stage(key, "intake", note=f"Copying \"{name}\"")
        total = 2 * size; done = 0
        with status.step(key, "intake", "card-copy", total=total >> 20, media_s=round(size / 1e9, 2), label=f"Copying \"{name}\" + verifying (MB)"):
            for f in new:
                rel = os.path.relpath(f, v); dst = os.path.join(CARDS, slug, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
                digest, done = intake.copy_verified(f, dst, key, "card-copy", done, total)
                M["clips"][rel] = {"size": os.path.getsize(f), "sha256": digest, "mtime": os.path.getmtime(f), "copied_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
                save_manifest(slug, M); say(f"  ✓ {rel}  {os.path.getsize(f) / 1e9:.2f} GB  sha256 {digest[:12]}…")
        status.stage(key, "shipped", note=f"\"{name}\": {len(M['clips'])} clip(s) on the Mac, verified. Safe to eject.")
        relink()

def relink():
    """a job's raw/ or source/ symlink into a card → hardlink to the verified copy (same bytes, no card needed)"""
    P = os.path.join(REPO, "projects"); n = 0
    for job in os.listdir(P):
        if job.startswith("_cards"): continue
        for sub in ("raw", "source"):
            d = os.path.join(P, job, sub)
            if not os.path.isdir(d): continue
            for f in os.listdir(d):
                fp = os.path.join(d, f)
                if not os.path.islink(fp): continue
                cp = copy_of(os.readlink(fp))
                if not cp: continue
                tmp = fp + ".relink"; os.link(cp, tmp); os.replace(tmp, fp); n += 1
                say(f"  relinked {job}/{sub}/{f} → {os.path.relpath(cp, REPO)}")
                S = status._read(job) or {}
                if (S.get("blocker") or {}).get("kind") == "card": status.unblock(job)
    if n: say(f"relink: {n} job file(s) now use the Mac copy")

def install():
    pl = {"Label": LABEL, "ProgramArguments": [sys.executable, os.path.abspath(__file__), "scan"], "StartOnMount": True,
          "WorkingDirectory": REPO, "EnvironmentVariables": {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "VE_STATUS_OPEN": "1"},
          "StandardOutPath": LOG, "StandardErrorPath": LOG}
    os.makedirs(os.path.dirname(PLIST), exist_ok=True)
    with open(PLIST, "wb") as f: plistlib.dump(pl, f)
    subprocess.run(["launchctl", "unload", PLIST], capture_output=True)
    r = subprocess.run(["launchctl", "load", PLIST], capture_output=True, text=True)
    print(f"cardwatch: on-mount agent installed → {PLIST}" + (f" (launchctl: {r.stderr.strip()})" if r.returncode else ""))

def uninstall():
    subprocess.run(["launchctl", "unload", PLIST], capture_output=True)
    if os.path.exists(PLIST): os.remove(PLIST)
    print("cardwatch: on-mount agent removed")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["scan"]: scan("--dry" in a)
    elif a[:1] == ["relink"]: relink()
    elif a[:1] == ["install"]: install()
    elif a[:1] == ["uninstall"]: uninstall()
    else: sys.exit(__doc__)
