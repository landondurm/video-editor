"""serve.py <job>/storyboard/<name> | projects/ [port] — one storyboard, or a whole tree of them (a batch) — serves the storyboard locally (http://localhost:<port>/) and saves the review.
POST /api/review → review.json in that folder (with a timestamp; previous saves kept as review.<n>.json). Notes marked
"permanent rule" are appended to RULES.md at the repo root (job, beat, date, the note) unless the same text is already there."""
import json, os, sys, datetime, http.server, functools, glob, hashlib
ROOT = os.path.realpath(sys.argv[1]); DIR = ROOT; PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 8765
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RULES = os.environ.get("STORYBOARD_RULES", os.path.join(REPO, "RULES.md"))   # override only for tests
class H(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if not self.path.rstrip("/").endswith("/api/review"): return self.send_error(404)
        try:
            sub = self.path.rstrip("/")[: -len("/api/review")].lstrip("/")          # serving a root of many storyboards
            DIR = os.path.realpath(os.path.join(ROOT, sub))
            if not DIR.startswith(ROOT) or not os.path.exists(os.path.join(DIR, "beats.json")): return self._json(404, {"error": "no storyboard here"})
            body = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            beats = body.get("beats", []); now = datetime.datetime.now().isoformat(timespec="seconds")
            meta = json.load(open(os.path.join(DIR, "beats.json")))
            rp = os.path.join(DIR, "review.json")
            if os.path.exists(rp): os.rename(rp, os.path.join(DIR, f"review.{len(glob.glob(os.path.join(DIR, 'review.*.json'))) + 1}.json"))
            vid = meta.get("video"); vsha = None                       # the exact file this review is about: publish only
            if vid and os.path.exists(vid):                                # ever posts a file whose bytes match an approval
                h = hashlib.sha256()
                with open(vid, "rb") as f:
                    for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
                vsha = h.hexdigest()
            json.dump({"saved": now, "job": meta.get("job"), "name": meta.get("name"), "video": vid, "video_sha256": vsha, "beats": beats},
                      open(rp, "w"), indent=1)
            added = 0; have = open(RULES).read() if os.path.exists(RULES) else ""
            for b in beats:
                if b.get("decision") == "flag" and b.get("kind") == "rule" and b.get("note") and b["note"] not in have:
                    with open(RULES, "a") as f: f.write(f"- {b['note']}  \n  _(from the {meta.get('job')} · {meta.get('name')} storyboard, beat {b['id']}, {now[:10]})_\n")
                    added += 1; have += b["note"]
            self._json(200, {"saved": now, "rules_added": added})
        except Exception as e: self._json(500, {"error": str(e)})
    def _json(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); self.send_header("content-type", "application/json"); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def end_headers(self):                                            # stills are rebuilt under the same names: never
        self.send_header("Cache-Control", "no-store"); super().end_headers()   # let the browser show an old copy
    def log_message(self, *a): pass
print(f"storyboard: http://localhost:{PORT}/   (saving to {DIR}/review.json; rules → {RULES})", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)).serve_forever()
