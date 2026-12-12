"""serve.py [port] — the default-style picker (http://localhost:<port>/). Pick a font pairing, a color scheme and a card
style while they preview live on three real default-tier cards; Save writes the picks as the editor's default style:
  presets/default-style.json   the picks + every token (previous saves kept as default-style.<n>.json)
  presets/default-style.css    @font-face + :root tokens + the card classes, ready to paste into a job's build.py CSS
  assets/fonts/default-style/  the picked fonts as TTF (downloaded from Google Fonts; the headless render needs files)
GET /api/current → the saved picks, so reloading the page shows the current default."""
import json, os, re, sys, glob, datetime, http.server, functools, urllib.request, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8766
OUT_JSON = os.environ.get("STYLE_PICKER_JSON", os.path.join(REPO, "presets", "default-style.json"))   # override only for tests
OUT_CSS = os.path.splitext(OUT_JSON)[0] + ".css"
FONT_DIR = os.path.join(REPO, "assets", "fonts", "default-style")

def fetch_font(family, weight):
    """One static TTF per family+weight → assets/fonts/default-style/<Family>-<weight>.ttf (cached)."""
    name = f"{family.replace(' ', '')}-{weight}.ttf"; path = os.path.join(FONT_DIR, name)
    if not os.path.exists(path):
        q = urllib.parse.quote_plus(family) + f":wght@{weight}"
        css = urllib.request.urlopen(f"https://fonts.googleapis.com/css2?family={q}", timeout=20).read().decode()
        url = re.search(r"url\((https://[^)]+\.ttf)\)", css)
        if not url: raise RuntimeError(f"no TTF for {family} {weight}")
        os.makedirs(FONT_DIR, exist_ok=True)
        data = urllib.request.urlopen(url.group(1), timeout=30).read()
        with open(path, "wb") as f: f.write(data)
    return f"assets/fonts/default-style/{name}"

class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.rstrip("/") == "/api/current":
            return self._json(200, json.load(open(OUT_JSON)) if os.path.exists(OUT_JSON) else {})
        return super().do_GET()
    def do_POST(self):
        if self.path.rstrip("/") != "/api/save": return self.send_error(404)
        try:
            b = json.loads(self.rfile.read(int(self.headers.get("content-length", 0))) or b"{}")
            font, scheme, card = b["font"], b["scheme"], b["card"]
            faces, files = [], {}
            for role, fam, weights in (("head", font["head"], [font["headWeight"]]), ("body", font["body"], font["bodyWeights"])):
                for w in weights:
                    rel = fetch_font(fam, w); files[f"{role}-{w}"] = rel
                    faces.append(f"@font-face{{font-family:'{fam}';src:url('{rel}');font-weight:{w};}}")
            now = datetime.datetime.now().isoformat(timespec="seconds")
            if os.path.exists(OUT_JSON):
                n = len(glob.glob(os.path.splitext(OUT_JSON)[0] + ".*.json")) + 1
                os.rename(OUT_JSON, os.path.splitext(OUT_JSON)[0] + f".{n}.json")
            json.dump({"saved": now, "font": font, "scheme": scheme, "card": card, "font_files": files,
                       "css": os.path.relpath(OUT_CSS, REPO)}, open(OUT_JSON, "w"), indent=1)
            with open(OUT_CSS, "w") as f:
                f.write(f"/* Editor default style — picked {now} with workflows/style-picker/.\n"
                        f"   Font: {font['name']} · Colors: {scheme['name']} · Card: {card['name']}.\n"
                        f"   Copy assets/fonts/default-style/ into the job's assets/fonts/default-style/ (paths are comp-relative). */\n"
                        + "\n".join(faces) + "\n" + b["css"].strip() + "\n")
            self._json(200, {"saved": now, "json": os.path.relpath(OUT_JSON, REPO), "css": os.path.relpath(OUT_CSS, REPO),
                             "fonts": sorted(set(files.values()))})
        except Exception as e: self._json(500, {"error": str(e)})
    def _json(self, code, obj):
        d = json.dumps(obj).encode(); self.send_response(code); self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(d))); self.end_headers(); self.wfile.write(d)
    def end_headers(self): self.send_header("Cache-Control", "no-store"); super().end_headers()
    def log_message(self, *a): pass

print(f"style picker: http://localhost:{PORT}/   (saving to {os.path.relpath(OUT_JSON, REPO)} + .css)", flush=True)
http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=HERE)).serve_forever()
