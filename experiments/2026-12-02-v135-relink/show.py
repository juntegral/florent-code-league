"""python3 -I show.py RES.jsonl [...]: one line per local game of run135.py (us-side W/L, condition, turns, Ti, census)."""
import json, sys

for f in sys.argv[1:]:
    for l in open(f):
        d = json.loads(l)
        print("%-8s %-28s %-10s %s s%-2d %s %-18s t=%-4s ti=%s/%s tc200=%s tc500=%s ab=%s down=%s/%s rel=%s mk=%s" % (
            d["us"], d["opp"], d["map"], d["seat"], d["seed"], "W" if d.get("us_w") else "L", d.get("cond"), d.get("turns"),
            d.get("us_ti"), d.get("op_ti"), d.get("tc200"), d.get("tc500"), d.get("aband_ti"), d.get("down500_near"),
            d.get("down500_far"), d.get("rel_rounds"), {k: v for k, v in d.get("mk", {}).items() if not k.endswith("_r")}))
