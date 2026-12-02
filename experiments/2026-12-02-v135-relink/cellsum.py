"""Per-seat totals of base vs an arm over several run135 result files (an arm name may be given as A=B to read B as A).
python3 -I cellsum.py ARM [--alias FIN=RC3] MAP:SEAT [MAP:SEAT ...] -- RES.jsonl [...]"""
import json, statistics as st, sys

argv = sys.argv[1:]
arm = argv.pop(0)
alias = {}
if argv and argv[0] == "--alias":
    a, b = argv[1].split("=")
    alias[a] = b
    argv = argv[2:]
i = argv.index("--")
cells = [tuple(c.split(":")) for c in argv[:i]]
rows = []
for f in argv[i + 1:]:
    for l in open(f):
        d = json.loads(l)
        d["us"] = alias.get(d["us"], d["us"])
        rows.append(d)
by = {(d["us"], d["opp"], d["map"], d["seat"], d["seed"]): d for d in rows}
for cell in cells:
    ps = [(by[k], by[(arm,) + k[1:]]) for k in by if k[0] == "base" and k[2:4] == cell and (arm,) + k[1:] in by]

    def f(key, j):
        return round(st.mean([p[j].get(key) or 0 for p in ps]))
    print("%s %s pairs %d | base W %d | %s W %d | L->W %d | W->L %d | abandoned %d -> %d | down<=4 %d -> %d | down5+ %d -> %d"
          " | tc200 %d -> %d | tc500 %d -> %d | end Ti %d -> %d | TLE %d | tracebacks %d" % (
              cell[0], cell[1], len(ps), sum(1 for a, b in ps if a.get("us_w")), arm, sum(1 for a, b in ps if b.get("us_w")),
              sum(1 for a, b in ps if not a.get("us_w") and b.get("us_w")), sum(1 for a, b in ps if a.get("us_w") and not b.get("us_w")),
              f("aband_ti", 0), f("aband_ti", 1), f("down500_near", 0), f("down500_near", 1), f("down500_far", 0),
              f("down500_far", 1), f("tc200", 0), f("tc200", 1), f("tc500", 0), f("tc500", 1), f("us_ti", 0), f("us_ti", 1),
              sum((a.get("tle") or 0) + (b.get("tle") or 0) for a, b in ps), sum((a.get("tb") or 0) + (b.get("tb") or 0) for a, b in ps)))
