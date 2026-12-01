"""v115: the base / v115 rows of the screens and the final batch in one file (labels "base", "v115"), for summ115.py.
The screened variant that became v115 in each cell counts as v115 there (same seat order and settings).
  python3 -I combine.py OUT.jsonl RES.jsonl [RES.jsonl ...]"""
import json
import sys

FIN = {"loA_full100": ("lofoten", "A"), "loB_full80": ("lofoten", "B"), "alA_full80h0": ("aland", "A"),
       "alB_full40h0": ("aland", "B")}
seen = {}
for p in sys.argv[2:]:
    for l in open(p):
        r = json.loads(l)
        if "fail" in r:
            continue
        u = r["us"]
        if u in ("v75", "base"):
            lab = "base"
        elif u == "v115" or FIN.get(u) == (r["map"], r["seat"]):
            lab = "v115"
        else:
            continue
        seen[(lab, r["opp"], r["map"], r["seat"], r["seed"])] = dict(r, us=lab)
with open(sys.argv[1], "w") as f:
    for r in seen.values():
        f.write(json.dumps(r) + "\n")
