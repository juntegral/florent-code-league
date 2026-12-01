"""Write the v104 job queue in priority order, leaving out games already in RES (docs/build-v104-intercept-all-2026-12-01.md 3).
  python3 -I queue104.py RES.jsonl JOBS.txt"""
import json
import sys

done = set()
for line in open(sys.argv[1]):
    d = json.loads(line)
    done.add("%s %s %s %s %d" % (d["us"], d["opp"], d["map"], d["seat"], d["seed"]))
L = []


def a(us, o, m, s, seeds):
    for x in seeds:
        j = "%s %s %s %s %d" % (us, o, m, s, x)
        if j not in L:
            L.append(j)


a("v75", "cutt", "hallands", "B", [1])
a("X", "mirror", "sognefjord", "B", [1])
P = {"A": "clk62a_sognefjord_A", "B": "clk69b_sognefjord_B"}
for s in "AB":
    a("H", "pup:" + P[s], "sognefjord", s, [1, 2, 3])
    a("v75", "pup:" + P[s], "sognefjord", s, [1, 2, 3])
for s in "AB":
    a("H", "mirror", "sognefjord", s, [2, 3, 4, 5, 6])
    a("v75", "mirror", "sognefjord", s, [2, 3, 4, 5, 6])
for s in "AB":
    a("H", "pup:" + P[s], "sognefjord", s, [4, 5, 6])
    a("v75", "pup:" + P[s], "sognefjord", s, [4, 5, 6])
for s in "AB":
    for o in ("cutt", "rusht"):
        a("H", o, "sognefjord", s, [2, 3, 4, 5, 6])
    a("H", "spiker", "sognefjord", s, [1])
    a("H", "sentry", "sognefjord", s, [1])
for o in ("mirror", "rusht", "cutt"):
    a("X", o, "hallands", "B", [2, 3, 4, 5, 6])
for s in "AB":
    a("H", "pup:" + P[s], "sognefjord", s, [7, 8, 9, 10, 11, 12])
    a("v75", "pup:" + P[s], "sognefjord", s, [7, 8, 9, 10, 11, 12])
for s in "AB":
    a("H", "mirror", "sognefjord", s, [7, 8, 9])
    a("v75", "mirror", "sognefjord", s, [7, 8, 9])
for m, s in (("fano", "B"), ("tjorn", "B"), ("fano", "A"), ("dovre", "B"), ("heimaey", "B"), ("samso", "B"),
             ("lofoten", "A"), ("lofoten", "B"), ("aland", "B"), ("andoya", "B")):
    for o in ("mirror", "rusht", "cutt"):
        a("X", o, m, s, [1])
L = [x for x in L if x not in done]
open(sys.argv[2], "w").write("\n".join(L) + "\n")
print(len(L))
