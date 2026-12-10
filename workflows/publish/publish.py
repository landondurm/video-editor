#!/usr/bin/env python3
"""publish.py — post APPROVED exports to Instagram through Composio, and pull their stats later (workflows/publish/README.md).

Nothing runs in the background. The user says "publish what's due" → `publish.py due`, which posts every queued video
whose time has come AND pulls every stats check that is due. Posting never happens anywhere else.

  publish.py queue <export.mp4> --at "YYYY-MM-DD HH:MM" (--caption "…" | --caption-file f) [--account <alias>] [--no-feed]
  publish.py due [--stop-before-publish]        post what's due + pull due stats; --stop-before-publish = upload only
  publish.py list                               the queue, with status
  publish.py accounts                           connected Instagram accounts (composio link instagram --alias <name> adds one)

THE GATE (checked at queue time AND again right before upload): the file's SHA-256 must equal the `video_sha256` of a
storyboard review.json in which EVERY beat is approved (workflows/storyboard/serve.py records it on save). A re-render,
a re-encode or a single changed byte after approval = not approved. No review, a flagged beat, or a mismatch → refused.

State: projects/_publish/queue.json (+ media/<id>.mp4, the exact bytes that were approved). Stats: projects/<job>/posts.json
(per post: hook structure + snapshots) and projects/_publish/stats.csv (one row per snapshot, all jobs).
"""
import csv, datetime as dt, glob, hashlib, json, os, shutil, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PUB = os.path.join(REPO, "projects", "_publish"); QUEUE = os.path.join(PUB, "queue.json")
COMPOSIO = shutil.which("composio") or os.path.expanduser("~/.local/bin/composio")
STATS_AFTER_DAYS = (3, 7)
METRICS = ["views", "reach", "likes", "comments", "saved", "shares", "total_interactions", "ig_reels_avg_watch_time",
           "ig_reels_video_view_total_time"]
CONTAINER_TTL_H = 23                                   # Instagram drops unpublished containers after 24 h


def die(m): sys.exit(f"✗ {m}")
def now(): return dt.datetime.now().astimezone()
def iso(t): return t.isoformat(timespec="seconds")
def sha(f):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for ch in iter(lambda: fh.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
def load(): return json.load(open(QUEUE)) if os.path.exists(QUEUE) else {"posts": []}
def save(q): os.makedirs(PUB, exist_ok=True); json.dump(q, open(QUEUE + ".tmp", "w"), indent=1); os.replace(QUEUE + ".tmp", QUEUE)


def composio(slug, data, account=None):
    cmd = [COMPOSIO, "execute", slug, "-d", json.dumps(data)] + (["--account", account] if account else [])
    r = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    try: out = json.loads(r.stdout[r.stdout.index("{"):])
    except (ValueError, json.JSONDecodeError): die(f"{slug}: no JSON from composio ({(r.stderr or r.stdout)[-400:]})")
    if not out.get("successful"): die(f"{slug} failed: {str(out.get('error'))[:400]}")
    return out.get("data") or {}


# ── the gate ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def approval(digest):
    """The storyboard review that approves exactly these bytes, or (None, reason)."""
    seen = []
    for rp in glob.glob(os.path.join(REPO, "projects", "**", "storyboard", "**", "review.json"), recursive=True):
        rv = json.load(open(rp))
        if rv.get("video_sha256") != digest: continue
        sb = os.path.dirname(rp); beats = json.load(open(os.path.join(sb, "beats.json"))).get("beats", [])
        dec = {b["id"]: b.get("decision") for b in rv.get("beats", [])}
        bad = [b["id"] for b in beats if dec.get(b["id"]) != "approve"]
        if not bad: return {"review": os.path.relpath(rp, REPO), "storyboard": sb, "saved": rv.get("saved")}, None
        seen.append(f"{os.path.relpath(rp, REPO)}: not approved: {', '.join(bad)}")
    return None, ("; ".join(seen) if seen else "no storyboard review approves this exact file (approve it in the storyboard "
                  "and click Save review; a re-render after approval needs a new approval)")


def job_of(sb):
    p = os.path.relpath(sb, os.path.join(REPO, "projects")).split(os.sep)
    return os.path.join(REPO, "projects", p[0]), p[-1]


def hook_structure(job_dir, tag, sb):
    """What the opening of this video was: logged next to its stats so hook structures can be compared."""
    h = {"variation": tag}
    bl = os.path.join(job_dir, "batch-log.json")
    if os.path.exists(bl):
        v = json.load(open(bl)).get("variations", {}).get(tag, {})
        h.update({k: v[k] for k in ("hook", "captions", "music") if k in v})
    beats = json.load(open(os.path.join(sb, "beats.json"))).get("beats", [])
    if beats:
        h["opening_line"] = beats[0].get("said")
        h["opening_flags"] = beats[0].get("flags", [])
    hp = sorted(glob.glob(os.path.join(job_dir, "hook", "**", "hook.json"), recursive=True))
    if hp:                                                            # hook-pass parts: context → lean → snapback
        try:
            j = json.load(open(hp[0]))
            h["hook_pass"] = {k: j[k] for k in ("context", "lean", "snapback", "order", "flags") if k in j}
        except Exception: pass
    return h


# ── commands ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def accounts():
    r = subprocess.run([COMPOSIO, "link", "instagram", "--list"], capture_output=True, text=True).stdout
    items = json.loads(r[r.index("{"):]).get("items", [])
    return [{"id": i["id"], "alias": i.get("alias"), "word_id": i.get("word_id"), "status": i["status"]} for i in items]


def ig_user(account):
    d = composio("INSTAGRAM_GET_USER_INFO", {"ig_user_id": "me", "fields": "id,user_id,username,account_type"}, account)
    if d.get("account_type") not in ("BUSINESS", "MEDIA_CREATOR"): die(f"@{d.get('username')} is {d.get('account_type')}: posting needs a Business or Creator account")
    return d


def cmd_queue(a):
    src = os.path.abspath(a.video)
    if not os.path.exists(src): die(f"no file: {src}")
    digest = sha(src); ok, why = approval(digest)
    if not ok: die(f"NOT APPROVED — refused. {why}")
    caption = a.caption if a.caption is not None else (open(a.caption_file).read().strip() if a.caption_file else None)
    if caption is None: die("give --caption or --caption-file")
    if len(caption) > 2200: die(f"caption is {len(caption)} characters; Instagram allows 2,200")
    try: at = dt.datetime.strptime(a.at, "%Y-%m-%d %H:%M").astimezone()
    except ValueError: die('--at must be "YYYY-MM-DD HH:MM" (local time)')
    u = ig_user(a.account)
    q = load(); pid = f"p{len(q['posts']) + 1:03d}-{now():%Y%m%d%H%M%S}"
    os.makedirs(os.path.join(PUB, "media"), exist_ok=True); media = os.path.join(PUB, "media", f"{pid}.mp4")
    shutil.copy2(src, media)
    if sha(media) != digest: die("copy verification failed")
    job_dir, tag = job_of(ok["storyboard"])
    q["posts"].append({"id": pid, "status": "scheduled", "at": iso(at), "account": a.account, "ig_user_id": u["id"], "username": u["username"],
                       "job": os.path.basename(job_dir), "variation": tag, "source": src, "media": os.path.relpath(media, REPO), "sha256": digest,
                       "approval": ok, "caption": caption, "share_to_feed": not a.no_feed, "queued": iso(now()),
                       "hook": hook_structure(job_dir, tag, ok["storyboard"]), "log": []})
    save(q)
    print(f"✓ queued {pid}: {os.path.basename(src)} → @{u['username']} at {at:%a %d %b %H:%M}\n  approved by {ok['review']} (saved {ok['saved']})\n"
          f"  caption: {caption[:120]}{'…' if len(caption) > 120 else ''}\n  nothing is posted until you say \"publish what's due\".")


def upload(p):
    """Create the Reel container (Instagram fetches the file from Composio's temporary URL) and wait for FINISHED."""
    d = composio("INSTAGRAM_POST_IG_USER_MEDIA", {"ig_user_id": p["ig_user_id"], "media_type": "REELS", "caption": p["caption"],
                                                   "share_to_feed": p["share_to_feed"], "video_file": p["media"]}, p["account"])
    cid = str(d.get("id") or d.get("creation_id") or (d.get("data") or {}).get("id") or "")
    if not cid: die(f"no container id in the upload response: {str(d)[:300]}")
    p.update({"container_id": cid, "uploaded": iso(now()), "status": "uploading"}); p["log"].append(f"{iso(now())} container {cid}")
    for _ in range(60):                                               # Reels usually process in 30–120 s
        s = composio("INSTAGRAM_GET_POST_STATUS", {"creation_id": cid}, p["account"])
        code = s.get("status_code") or (s.get("data") or {}).get("status_code")
        if code == "FINISHED": p["status"] = "uploaded"; p["log"].append(f"{iso(now())} container FINISHED"); return cid
        if code in ("ERROR", "EXPIRED"): p["status"] = "upload-failed"; p["log"].append(f"{iso(now())} container {code}: {s.get('status')}"); return None
        time.sleep(5)
    p["status"] = "upload-timeout"; return None


def publish(p):
    d = composio("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {"ig_user_id": p["ig_user_id"], "creation_id": p["container_id"], "max_wait_seconds": 60}, p["account"])
    mid = str(d.get("id") or (d.get("data") or {}).get("id") or "")
    if not mid: die(f"no media id in the publish response: {str(d)[:300]}")
    m = composio("INSTAGRAM_GET_IG_MEDIA", {"ig_media_id": mid, "fields": "id,permalink,timestamp,media_product_type"}, p["account"])
    t = now()
    p.update({"status": "published", "media_id": mid, "permalink": m.get("permalink"), "published": iso(t),
              "stats_due": [iso(t + dt.timedelta(days=k)) for k in STATS_AFTER_DAYS], "stats": []})
    p["log"].append(f"{iso(t)} PUBLISHED {mid} {m.get('permalink')}")


def pull_stats(p, due_at):
    d = composio("INSTAGRAM_GET_IG_MEDIA_INSIGHTS", {"ig_media_id": p["media_id"], "metric": METRICS}, p["account"])
    vals = {}
    for row in d.get("data", d if isinstance(d, list) else []):
        if isinstance(row, dict) and "name" in row: vals[row["name"]] = (row.get("values") or [{}])[0].get("value", row.get("total_value", {}).get("value"))
    days = round((now() - dt.datetime.fromisoformat(p["published"])).total_seconds() / 86400, 1)
    snap = {"pulled": iso(now()), "due": due_at, "days_after_post": days, **vals}
    p["stats"].append(snap); p["stats_due"].remove(due_at)
    jp = os.path.join(REPO, "projects", p["job"], "posts.json")      # next to the job: hook structure + every snapshot
    jj = json.load(open(jp)) if os.path.exists(jp) else {"posts": {}}
    jj["posts"][p["id"]] = {k: p[k] for k in ("variation", "username", "permalink", "published", "caption", "hook", "stats", "sha256")}
    json.dump(jj, open(jp, "w"), indent=1)
    cp = os.path.join(PUB, "stats.csv"); new = not os.path.exists(cp)
    with open(cp, "a", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["post", "job", "variation", "account", "hook_arrangement", "opening_line", "days_after_post"] + METRICS + ["permalink"])
        w.writerow([p["id"], p["job"], p["variation"], p["username"], p["hook"].get("hook", ""), p["hook"].get("opening_line", ""), days]
                   + [vals.get(k, "") for k in METRICS] + [p.get("permalink", "")])
    print(f"  stats {p['id']} @{p['username']} day {days}: " + ", ".join(f"{k} {vals[k]}" for k in METRICS if k in vals))


def cmd_due(a):
    q = load(); t = now(); did = False
    for p in q["posts"]:
        if p["status"] in ("scheduled", "uploaded-held") and dt.datetime.fromisoformat(p["at"]) <= t:
            did = True; print(f"→ {p['id']} {p['job']}/{p['variation']} → @{p['username']} (due {p['at']})")
            if sha(os.path.join(REPO, p["media"])) != p["sha256"]: p["status"] = "refused"; p["log"].append(f"{iso(t)} media changed"); print("  ✗ media changed since approval: refused"); continue
            ok, why = approval(p["sha256"])
            if not ok: p["status"] = "refused"; p["log"].append(f"{iso(t)} approval gone: {why}"); print(f"  ✗ no longer approved: {why}"); continue
            fresh = p["status"] == "uploaded-held" and (t - dt.datetime.fromisoformat(p["uploaded"])).total_seconds() < CONTAINER_TTL_H * 3600
            if not fresh:
                cid = upload(p); save(q)
                if not cid: print(f"  ✗ upload {p['status']}"); continue
                print(f"  ✓ uploaded, Instagram finished processing (container {cid}) — NOT published")
            if a.stop_before_publish:
                p["status"] = "uploaded-held"; p["log"].append(f"{iso(now())} held before publish (--stop-before-publish)"); save(q)
                print("  ■ stopped before the publish call, as asked. Nothing is live."); continue
            publish(p); save(q); print(f"  ✓ PUBLISHED {p['permalink']}")
    for p in q["posts"]:
        for due_at in list(p.get("stats_due", [])):
            if dt.datetime.fromisoformat(due_at) <= t: did = True; pull_stats(p, due_at); save(q)
    save(q)
    if not did: print("nothing due.")


def cmd_list(a):
    for p in load()["posts"]:
        print(f"{p['id']}  {p['status']:<14} {p['at'][:16]}  @{p['username']:<16} {p['job']}/{p['variation']}  {p.get('permalink') or ''}")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    q = sp.add_parser("queue"); q.add_argument("video"); q.add_argument("--at", required=True); q.add_argument("--caption")
    q.add_argument("--caption-file"); q.add_argument("--account"); q.add_argument("--no-feed", action="store_true")
    d = sp.add_parser("due"); d.add_argument("--stop-before-publish", action="store_true")
    sp.add_parser("list"); sp.add_parser("accounts")
    a = ap.parse_args()
    {"queue": cmd_queue, "due": cmd_due, "list": cmd_list, "accounts": lambda a: print(json.dumps(accounts(), indent=1))}[a.cmd](a)
