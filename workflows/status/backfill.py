#!/usr/bin/env python3
"""backfill.py — seed workflows/status/history.jsonl with how long each step really took on past jobs, read from this
project's Claude Code session logs (each pipeline command's start time → its result, or → its background-completion
notice). Only commands that START a pipeline script count (not greps that mention one), only successful runs, only
runs over 2 s. Re-running replaces the earlier backfill; live records (status.py) are kept.

  python3 workflows/status/backfill.py [--dry]"""
import datetime, glob, json, os, re, statistics, sys

HERE = os.path.dirname(os.path.abspath(__file__)); HISTORY = os.path.join(HERE, "history.jsonl")
LOGS = os.path.expanduser("~/.claude/projects/-Users-lanceengelman-Claude-Code-content-video-editor")
RUN = r"(?:^|[;&|]\s*|\s)(?:[A-Z_]+=\S+\s+)*(?:uv run|python3?|bash|sh|node|\./|\S*/)\s*\S*"
STEPS = [   # (regex on the command, step, stage)
    (r"transcribe\.sh", "transcribe", "cutting"),
    (r"RENDER=0[^;&|]*splice\.sh", "splice-edl", "cutting"),
    (r"splice\.sh", "splice-render", "render"),
    (r"render-chunks\.py", "base-render", "render"),
    (r"longform/shorts\.py", "shorts-render", "render"),
    (r"prerender\.py\s+render", "prerender", "render"),
    (r"prerender\.py\s+voice", "auphonic-export", "auphonic"),
    (r"auphonic-sync\.py", "auphonic-sync", "auphonic"),
    (r"voice_hybrid\.py", "voice-hybrid", "auphonic"),
    (r"engine\.py\s+\S+\s+final|review-fix-finals\.sh", "engine-final", "render"),
    (r"engine\.py\s+\S+\s+(?:sfx|overlays|render)", "engine-overlays", "render"),
    (r"paid-social/build\.py\s+\S*\s*render|paid-social/build\.py.*\brender\b", "paid-social-render", "render"),
    (r"templates/render\.py\s+render", "hf-render", "render"),
    (r"preship\.py", "preship", "checks"),
    (r"edge_scan\.py|heard_scan\.py", "edge-scan", "checks"),
    (r"final-qc\.py", "final-qc", "checks"),
    (r"anim_qa\.mjs", "anim-qa", "checks"),
    (r"sfx/sfx\.py", "sfx", "pass2"),
]
ts = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

def classify(cmd):
    first = re.split(r"\n|\s#", cmd)[0] if "\n" not in cmd else cmd
    if re.match(r"\s*(grep|rg|cat|sed|head|tail|ls|echo|wc|find)\b", re.sub(r"^\s*cd [^;&]+[;&]+\s*", "", first)): return None
    for rx, step, stage in STEPS:
        m = re.search(rx, cmd)
        if m and re.search(RUN + re.escape(m.group(0).split()[0].split("/")[-1].split(".")[0]), cmd): return step, stage
    return None

def scan():
    recs = []
    for f in glob.glob(os.path.join(LOGS, "*.jsonl")):
        uses, bg = {}, {}
        for line in open(f, errors="replace"):
            try: o = json.loads(line)
            except Exception: continue
            t = o.get("timestamp")
            if o.get("type") == "queue-operation" and o.get("operation") == "enqueue" and "<task-notification>" in str(o.get("content")):
                c = o["content"]; tid = re.search(r"<task-id>(\w+)</task-id>", c); st = re.search(r"<status>(\w+)</status>", c)
                if tid and tid.group(1) in bg and st and st.group(1) == "completed" and "exit code" not in c.lower().replace("exit code 0", ""):
                    t0, step, stage = bg.pop(tid.group(1)); recs.append((step, stage, ts(t) - t0, t0))
                continue
            m = o.get("message")
            if not isinstance(m, dict) or not t or not isinstance(m.get("content"), list): continue
            for c in m["content"]:
                if c.get("type") == "tool_use" and c.get("name") == "Bash":
                    k = classify(c["input"].get("command", ""))
                    if k: uses[c["id"]] = (ts(t), *k, bool(c["input"].get("run_in_background")))
                elif c.get("type") == "tool_result" and c.get("tool_use_id") in uses:
                    t0, step, stage, isbg = uses.pop(c["tool_use_id"]); txt = json.dumps(c.get("content"))
                    if isbg:
                        b = re.search(r"background with ID: (\w+)", txt)
                        if b: bg[b.group(1)] = (t0, step, stage)
                    elif not c.get("is_error") and "Exit code" not in txt and "Traceback" not in txt:
                        recs.append((step, stage, ts(t) - t0, t0))
    return [r for r in recs if 2 < r[2] < 6 * 3600]

if __name__ == "__main__":
    recs = scan(); by = {}
    for step, stage, secs, at in recs: by.setdefault(step, []).append(secs)
    for k, v in sorted(by.items()): print(f"  {k:20} {len(v):4} runs   median {statistics.median(v):7.0f} s   max {max(v):6.0f} s")
    if "--dry" in sys.argv: sys.exit()
    keep = [l for l in (open(HISTORY) if os.path.exists(HISTORY) else []) if '"src": "backfill"' not in l]
    with open(HISTORY, "w") as f:
        for l in keep: f.write(l if l.endswith("\n") else l + "\n")
        for step, stage, secs, at in sorted(recs, key=lambda r: r[3]):
            f.write(json.dumps({"kind": "step", "step": step, "stage": stage, "secs": round(secs, 1), "media_s": None, "job": None, "at": at, "src": "backfill"}) + "\n")
    print(f"→ {HISTORY}: {len(recs)} past runs")
