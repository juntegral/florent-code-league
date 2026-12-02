#!/usr/bin/env python3
"""v136 summary: pairs of BASE and each other arm on the same (opp, map, seat, seed), from run136.py result files.
  python3 -I sum136.py BASE RES.jsonl [RES.jsonl ...]
Prints one row per pair (us-W/L before -> after, condition, turns, Ti us/them, the v136 numbers, marks) and per arm the
counts: pairs, L->W, W->L, same result, identical game (same result, turns, Ti both sides), exceptions, timeouts."""
import json
import sys

base = sys.argv[1]
rows = {}
for f in sys.argv[2:]:
    for line in open(f):
        o = json.loads(line)
        rows[(o["us"], o["opp"], o["map"], o["seat"], int(o["seed"]))] = o


def res(o):
    if o.get("fail"):
        return "F"
    return "W" if o["us_w"] else "L"


def short(o):
    v = o.get("v136", {})
    mk = {k: x for k, x in v.get("mk", {}).items() if not k.endswith("_r")}
    first = {k[:-2]: x for k, x in v.get("mk", {}).items() if k.endswith("_r")}
    return "%s %s r%s Ti %s/%s esen%s ebar%s apron%s hit %s hp340 %s %s" % (
        res(o), (o.get("cond") or "")[:5], o.get("turns"), o.get("us_ti"), o.get("op_ti"), v.get("esen"), v.get("ebar"),
        v.get("apron"), v.get("hit"), v.get("hp340"),
        " ".join("%s:%d@%s" % (k.replace("core.", "").replace("spike.", ""), n, first.get(k)) for k, n in sorted(mk.items())))


arms = sorted(set(k[0] for k in rows) - {base})
for arm in arms:
    st = {"pairs": 0, "L->W": 0, "W->L": 0, "same": 0, "identical": 0, "tb": 0, "tle": 0}
    print("## %s vs %s" % (arm, base))
    for k in sorted(rows):
        if k[0] != arm:
            continue
        b = rows.get((base,) + k[1:])
        if b is None:
            continue
        a = rows[k]
        st["pairs"] += 1
        ra, rb = res(a), res(b)
        if rb == "L" and ra == "W":
            st["L->W"] += 1
        elif rb == "W" and ra == "L":
            st["W->L"] += 1
        else:
            st["same"] += 1
        ident = ra == rb and a.get("turns") == b.get("turns") and a.get("us_ti") == b.get("us_ti") and \
            a.get("op_ti") == b.get("op_ti")
        st["identical"] += ident
        st["tb"] += a.get("tb", 0) or 0
        st["tle"] += a.get("tle", 0) or 0
        tag = "=" if ident else ("FLIP+" if (rb, ra) == ("L", "W") else "FLIP-" if (rb, ra) == ("W", "L") else "~")
        print("%-6s %-22s %-10s %s %2d | %s || %s" % (tag, k[1], k[2], k[3], k[4], short(b), short(a)))
    print(st)
