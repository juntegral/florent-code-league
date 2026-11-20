#!/usr/bin/env python3
"""Detail of calc.py A: inside the window from "ready" (GO phase, stock >= 140, someone arrived) to PLACE or the end, the
rounds by blocking reason (plan.plan_rows), per version and opponent; and the spans of the three v10 Flotte games with a GO.
  python3 -I experiments/2026-11-21-selection-2/gate_detail.py > experiments/2026-11-21-selection-2/gate_detail.txt"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for d in ("2026-11-20-replay-reading", "2026-11-21-v10-local", "2026-11-21-v10-server"):
    sys.path.insert(0, os.path.join(ROOT, "experiments", d))
import plan  # noqa: E402
import rr  # noqa: E402
import scene_server  # noqa: E402


def one(g):
    if g["map"] in scene_server.SEALED or g["map"] in ("oresund", "inari"):
        return None
    try:
        rr.open_game(g)
    except rr.Refused:
        return None
    rows = plan.plan_rows(g)
    go = next((x["r"] for x in rows if x["phase"] == 1), None)
    if go is None:
        return None
    pl = next((x["r"] for x in rows if x["phase"] is not None and x["phase"] >= 2), None)
    end = pl if pl is not None else len(rows)
    seg = [x for x in rows[go:end] if x["phase"] == 1]
    i = next((k for k, x in enumerate(seg) if x["stock"] >= 140 and x["arrived"] > 0), None)
    why = {}
    full = None
    if i is not None:
        for x in seg[i:]:
            why[x["why"]] = why.get(x["why"], 0) + 1
        # first round with everyone arrived (or the arrival wait over) and stock >= 140: only titanium is left
        full = next((x for x in seg[i:] if x["why"] in ("ti<gate", "gate-open?")), None)
    sp = [(a, b, v, rows[b]["stock"], rows[b]["ti"], rows[b]["need_ti"], rows[b]["squad"], rows[b]["arrived"])
          for a, b, v in plan.spans(rows, "why")]
    return {"opp": g["opponent"], "map": g["map"], "won": g["won"], "ver": g["version"], "go": go, "place": pl, "why": why,
            "ti_only": None if full is None else (end - full["r"]), "ti_at": None if full is None else (full["ti"], full["need_ti"]),
            "spans": sp, "end": len(rows) - 1}


def main():
    import multiprocessing as mp
    with mp.Pool(2) as pool:
        res = [o for o in pool.map(one, scene_server.games()) if o is not None]
    for ver, name in ((9, "v10"), (5, "v4d")):
        R = [o for o in res if o["ver"] == ver]
        print("==== %s games with a GO %d" % (name, len(R)))
        for op in sorted(set(o["opp"] for o in R)) + ["ALL"]:
            S = [o for o in R if op == "ALL" or o["opp"] == op]
            tot = {}
            for o in S:
                for k, v in o["why"].items():
                    tot[k] = tot.get(k, 0) + v
            T = [o for o in S if o["ti_only"] is not None]
            T10 = [o for o in T if o["ti_only"] >= 10]
            v = sorted(o["ti_only"] for o in T)
            print("  %-12s ready->PLACE/end rounds by reason %s | games where only titanium was left at some round: %d, rounds from "
                  "then to PLACE/end median %s, >=10 in %d (won %d, PLACE %d), >=30 in %d" % (
                      op[:12], sorted(tot.items()), len(T), v[len(v) // 2] if v else None, len(T10), sum(o["won"] for o in T10),
                      sum(1 for o in T10 if o["place"] is not None), sum(1 for o in T if o["ti_only"] >= 30)))
    for o in res:
        if o["ver"] == 9 and o["opp"].startswith("The Flotte"):
            print("v10 Flotte %s %s go %s place %s end %s" % (o["map"], "W" if o["won"] else "L", o["go"], o["place"], o["end"]))
            for a, b, v, st, ti, need, sq, ar in o["spans"]:
                if b - a >= 2 or v == "-":
                    print("    r%d-%d %-12s stock %d Ti %d need_ti %.0f squad %d arrived %d" % (a, b, v, st, ti, need, sq, ar))


if __name__ == "__main__":
    main()
