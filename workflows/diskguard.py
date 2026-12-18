#!/usr/bin/env python3
"""diskguard.py — keep ≥ 30 GB free before any render (user rule, 2026-12-18: a full disk failed renders four times).

  python3 workflows/diskguard.py [--need GB] [--keep job[,job]] [--quiet]     (exit 0 = OK to render, 2 = not enough space)

Below the floor it runs ./prune.sh --apply (only regenerable caches: HyperFrames scratch, stray node_modules, hf-graphics
render caches, superseded renders; never raw/outputs/finals), skipping the --keep jobs (PRUNE_KEEP), then re-checks.
Still below → stops the render before it starts and lists the biggest job folders. Import: `from diskguard import require`."""
import os, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOOR_GB = float(os.environ.get("DISK_FLOOR_GB", 30))

def free_gb(): return shutil.disk_usage(REPO).free / 1e9

def require(need=FLOOR_GB, keep="", quiet=False, label="render"):
    f = free_gb()
    if f >= need:
        if not quiet: print(f"diskguard: {f:.0f} GB free (floor {need:.0f}) ✓")
        return True
    print(f"diskguard: only {f:.1f} GB free before this {label} (floor {need:.0f} GB): pruning regenerable caches …", flush=True)
    env = dict(os.environ, PRUNE_KEEP=keep or os.environ.get("PRUNE_KEEP", ""))
    out = subprocess.run([os.path.join(REPO, "prune.sh"), "--apply"], env=env, capture_output=True, text=True).stdout
    print("  " + (out.strip().splitlines()[-1] if out.strip() else "prune: nothing"))
    f = free_gb()
    if f >= need:
        print(f"diskguard: {f:.0f} GB free after prune ✓"); return True
    big = subprocess.run(f"du -sh '{REPO}/projects'/* 2>/dev/null | sort -h | tail -6", shell=True, capture_output=True, text=True).stdout
    job = os.environ.get("VE_JOB")           # the job whose step called us (status.py sets it): its dashboard card turns red
    if job:
        try:
            sys.path.insert(0, os.path.join(REPO, "workflows", "status")); import status
            status.block(job, "disk", f"only {f:.0f} GB free, renders need {need:.0f} GB (prune already ran)")
        except Exception: pass
    print(f"diskguard: ✗ still only {f:.1f} GB free; not starting the {label}. Biggest job folders:\n{big}"
          "Free space by hand (old jobs' processed pieces, finished rounds), or override once with DISK_FLOOR_GB=<n>.")
    return False

if __name__ == "__main__":
    a = sys.argv[1:]
    need = float(a[a.index("--need") + 1]) if "--need" in a else FLOOR_GB
    keep = a[a.index("--keep") + 1] if "--keep" in a else ""
    sys.exit(0 if require(need, keep, "--quiet" in a) else 2)
