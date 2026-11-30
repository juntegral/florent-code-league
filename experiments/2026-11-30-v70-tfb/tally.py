"""Wins per (map, our arm, opponent, our seat) from run70.py result lines, plus safety (errors, Tracebacks, timed-out turns
of our side) and the games where the arm `fin` and the base `cur` (same map, seed, opponent, seat) differ.
  python3 -I tally.py RES.jsonl"""
import collections, json, sys
rows = [json.loads(l) for l in open(sys.argv[1])]
W = collections.defaultdict(lambda: [0, 0])
pair = {}
bad = []
for g in rows:
    if g["A"].split("/")[0] in ("fin", "cur") and g["A"].endswith("v65log"):
        us, arm, opp = "A", g["A"].split("/")[0], g["B"]
    else:
        us, arm, opp = "B", g["B"].split("/")[0], g["A"]
    o = opp.split("/")[1].split("_")[0]
    k = (g["map"], arm, o, us)
    W[k][1] += 1
    W[k][0] += g["winner"] == us
    pair[(g["map"], g["seed"], arm, o, us)] = (g["winner"] == us, g["turns"], g["tiA" if us == "A" else "tiB"])
    if g.get("errors", {}).get(us) or g.get("tracebacks") or g.get("tled", {}).get(us) or g.get("exit"):
        bad.append((g["tag"], g.get("errors"), g.get("tracebacks"), g.get("tled"), g.get("exit")))
for k in sorted(W):
    print("%-8s %-4s %-6s seat %s: %d/%d" % (k + tuple(W[k])))
print("safety problems:", bad or "none")
for (m, s, arm, o, us), v in sorted(pair.items()):
    if arm == "fin":
        b = pair.get((m, s, "cur", o, us))
        if b and b[0] != v[0]:
            print("FLIP %s s%s %s seat %s: cur %s r%s Ti %s -> fin %s r%s Ti %s" % (m, s, o, us, "W" if b[0] else "L", b[1], b[2],
                                                                            "W" if v[0] else "L", v[1], v[2]))
