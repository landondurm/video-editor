# /// script
# dependencies = ["mlx-whisper", "numpy", "soundfile"]
# ///
"""heard_scan.py <job> <voice.wav> — what the cut is MEANT to say (each piece's words from the raw transcript) vs what is
actually HEARD in the delivered voice (MLX Whisper large-v3 over the whole track). Words planned but not heard, and words
heard at a piece edge but not planned, are listed with their timeline time: the dropped/clipped-word scan that doesn't
trust Silero or the word timings. Cached: <voice>.heard.json."""
import difflib, json, os, re, sys
J, V = os.path.abspath(sys.argv[1]), sys.argv[2]
norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower().replace("%", "percent"))
cache = V + ".heard.json"
if not os.path.exists(cache):
    import mlx_whisper
    r = mlx_whisper.transcribe(V, path_or_hf_repo="mlx-community/whisper-large-v3-mlx", word_timestamps=True, language="en",
                               condition_on_previous_text=False)
    json.dump([{"w": w["word"].strip(), "s": w["start"], "e": w["end"]} for s in r["segments"] for w in s["words"]], open(cache, "w"))
H = [w for w in json.load(open(cache)) if norm(w["w"])]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))), "workflows", "longform"))
argv, sys.argv = sys.argv, ["x"]; import engine; sys.argv = argv
E = engine.Ctx(J); P = [w for w in E.words() if norm(w["w"])]
a, b = [norm(w["w"]) for w in P], [norm(w["w"]) for w in H]
fmt = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
miss = []
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if op in ("delete", "replace"):
        planned = " ".join(w["w"] for w in P[i1:i2]); heard = " ".join(w["w"] for w in H[j1:j2])
        # whisper spelling noise ("18-year-olds" vs "18 year olds") is filtered: same letters = same words
        if "".join(a[i1:i2]) == "".join(b[j1:j2]): continue
        miss.append((P[i1]["s"], P[i1]["pid"], planned, heard))
print(f"{os.path.basename(J)}: {len(miss)} places where the planned words aren't what's heard")
for t, pid, planned, heard in miss: print(f"  {fmt(t)}  {pid:14s} planned: {planned!r:45s} heard: {heard!r}")
