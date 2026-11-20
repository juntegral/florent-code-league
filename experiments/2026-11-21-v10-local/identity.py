#!/usr/bin/env python3
"""Identity check (requirement 1): for every combat map and seat, the CLI result JSON (without the replay path) of each v10
entry against v4d must equal that of v4d against v4d in the same seat, map and seed.
  python3 -I identity.py a_ident.jsonl [a_main.jsonl]
Rows whose v10 entry plays the first candidate (main.py, c_report.py) are compared too but reported apart: equality there
is not required (it says only that no alert changed a decision in that game)."""
import json
import sys

REF = "bots/v4d/c_report.py"
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]


def key(r):
    res = dict(r["res"] or {})
    res.pop("replay", None)
    return json.dumps(res, sort_keys=True)


ref = {}
for r in rows:
    if r["a"] == REF and r["b"] == REF:
        ref[(r["map"], r["seed"])] = key(r)
out = {}
for r in rows:
    if r["a"] == REF and r["b"] == REF:
        continue
    seat = "A" if r["a"] != REF else "B"
    ent = r["a"] if seat == "A" else r["b"]
    same = key(r) == ref.get((r["map"], r["seed"]))
    o = out.setdefault(ent, {"same": 0, "diff": []})
    if same:
        o["same"] += 1
    else:
        o["diff"].append("%s s%d seat %s" % (r["map"], r["seed"], seat))
    print("%-32s seat %s %-9s s%d %s" % (ent, seat, r["map"], r["seed"], "SAME" if same else "DIFF"))
print()
for ent, o in sorted(out.items()):
    print("%-32s same %d / %d  diff: %s" % (ent, o["same"], o["same"] + len(o["diff"]), ", ".join(o["diff"]) or "none"))
