"""Print gauntlet res.jsonl rows (us W/L) of the given run folders.  python3 -I show.py S DIR [DIR ...]"""
import json, os, sys
S = sys.argv[1]
for d in sys.argv[2:]:
    p = os.path.join(S, d, "res.jsonl")
    if not os.path.exists(p):
        print("==", d, "none")
        continue
    seen = {}
    for l in open(p):
        r = json.loads(l)
        seen[(r["cell"], r["bot"], r["seed"])] = r
    print("==", d, len(seen))
    for k in sorted(seen):
        r = seen[k]
        print("  %-14s %-4s s%d %s %s r%-4s %-12s Ti %5s/%-5s tb%d tle%d perr%d" % (
            r["cell"], r["bot"], r["seed"], r["us"], "W" if r["winner"] == "us" else ("L" if r["winner"] == "them" else "-"),
            r["turns"], (r["cond"] or "")[:12], r["ti_us"], r["ti_them"], r["our_tb"], r["our_tle"], r["pup_err"]))
