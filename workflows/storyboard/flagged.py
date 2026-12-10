"""flagged.py <job>/storyboard/<name> — what to redo: ONLY the flagged beats (id, time range, note, one-time vs rule).
Approved beats are not touched. Exit 1 while any beat is still unreviewed (the export waits for a full review)."""
import json, os, sys
D = sys.argv[1]; B = {b["id"]: b for b in json.load(open(os.path.join(D, "beats.json")))["beats"]}
rp = os.path.join(D, "review.json")
if not os.path.exists(rp): print("no review saved yet"); sys.exit(1)
R = json.load(open(rp)); dec = {b["id"]: b for b in R["beats"]}
todo = [b for b in R["beats"] if b.get("decision") == "flag"]; open_ = [i for i in B if not dec.get(i, {}).get("decision")]
print(f"review {R['saved']}: {sum(1 for b in R['beats'] if b.get('decision') == 'approve')} approved, {len(todo)} flagged, {len(open_)} unreviewed")
for b in todo:
    x = B[b["id"]]; print(f"REDO {b['id']} {x['t0']:.2f}–{x['t1']:.2f}s [{'PERMANENT RULE' if b.get('kind') == 'rule' else 'one-time'}] {b['note']}")
if open_: print("unreviewed:", ", ".join(open_))
sys.exit(1 if open_ else 0)
