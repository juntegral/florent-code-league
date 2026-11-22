#!/usr/bin/env python3
"""Marked entry against its unmarked reference (ref_A.py / ref_C.py): same opponent, map, seed and seat must give the same
CLI result (winner, end round, win condition, titanium, units, buildings), and the max unit-turn time (us) is compared.
  python3 -I identity.py ROWS.jsonl..."""
import json
import sys

B = "bots/v14/"
REF = {"A": B + "ref_A.py", "C": B + "ref_C.py"}
ARM = {B + n: "A" for n in ("main.py", "c_report_armA.py", "c_log.py")}
ARM.update({B + n: "C" for n in ("main_armC.py", "c_report_armC.py", "c_log_armC.py")})
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]


def key(r):
    res = dict(r["res"] or {})
    res.pop("replay", None)
    return json.dumps(res, sort_keys=True)


games = {}
for r in rows:
    for seat, ent, opp in (("A", r["a"], r["b"]), ("B", r["b"], r["a"])):
        mx = (r.get("replay") or {}).get("max_exec_us", {}).get(seat, 0)
        tle = (r.get("replay") or {}).get("tle_turns", {}).get(seat, 0)
        games[(ent, seat, opp, r["map"], r["seed"])] = (key(r), mx, tle)
tot = {}
cpu = {}
for (ent, seat, opp, mp, seed), (k, mx, tle) in sorted(games.items()):
    if ent not in ARM:
        continue
    ref = REF[ARM[ent]]
    rk = (ref, seat, opp, mp, seed)
    if rk not in games:
        continue
    same = games[rk][0] == k
    o = tot.setdefault(ent, {"same": 0, "diff": []})
    if same:
        o["same"] += 1
    else:
        o["diff"].append("%s %s s%d seat %s" % (opp.split("/")[-1], mp, seed, seat))
    c = cpu.setdefault(ent, {"marked": 0, "ref": 0, "tle": 0, "n": 0})
    c["marked"] = max(c["marked"], mx)
    c["ref"] = max(c["ref"], games[rk][1])
    c["tle"] += tle + games[rk][2]
    c["n"] += 1
    print("%-18s seat %s opp %-18s %-24s s%d %s marked_max_us=%d ref_max_us=%d" % (
        ent.split("/")[-1], seat, opp.split("/")[-1], mp, seed, "SAME" if same else "DIFF", mx, games[rk][1]))
print()
for ent, o in tot.items():
    print("%-18s vs %-8s same %d / %d  diff: %s" % (ent.split("/")[-1], REF[ARM[ent]].split("/")[-1], o["same"],
                                                  o["same"] + len(o["diff"]), ", ".join(o["diff"]) or "none"))
print()
for ent, c in cpu.items():
    print("CPU %-18s games %d: max unit-turn marked %d us, unmarked ref %d us, timed-out turns (both) %d" % (
        ent.split("/")[-1], c["n"], c["marked"], c["ref"], c["tle"]))
