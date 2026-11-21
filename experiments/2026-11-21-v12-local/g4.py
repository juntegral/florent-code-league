#!/usr/bin/env python3
"""13.2 G4 local check (docs/selection-argument-3.md 13.2): in local games where ring.hold2 placed a conveyor, does our
count of connected harvesters (tools/replay/graphfeat.flow_features "connected": harvesters whose output reaches our core)
drop to 0 afterwards, against v11 SHIP (bots/v11/c_report.py) in the same pairing (opponent, map, seed, seat)?
Definition fixed before the games were read: r0 = the round of ring.hold2's first placement (event "ld ring conveyor"
in the c_log_hold2 log); "drop" = connected >= 1 at r0 and connected == 0 at some later round. The v11 game is read with
the same r0. A pairing where the hold2 game drops and the v11 game does not is "worse" (G4: read such games before
uploading).
  python3 -I g4.py specs HOLD2_ROWS.jsonl...                 -> rungames.py SPEC arguments of the v11 games
  python3 -I g4.py compare HOLD2_ROWS.jsonl... V11_ROWS.jsonl"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import lr  # noqa: E402
import graphfeat as G  # noqa: E402

H2 = "bots/v12/c_log_hold2.py"
V11 = "bots/v11/c_report.py"


def acted(rows):
    out = []
    for r in rows:
        if H2 not in (r["a"], r["b"]) or not r.get("replay_path"):
            continue
        L = lr.read_log(r["replay_path"] + ".err")
        pl = [rr for rr, u, n, xy, evs in L for e in evs if e.startswith("ld ring conveyor")]
        if pl:
            out.append((r, min(pl)))
    return out


def conn(path, us):
    return [G.flow_features(st, us)[0]["connected"] for st in G.iter_states(path)]


def drop(c, r0):
    return r0 < len(c) and c[r0] >= 1 and any(v == 0 for v in c[r0 + 1:])


def main():
    mode = sys.argv[1]
    if mode == "specs":
        rows = [json.loads(l) for f in sys.argv[2:] for l in open(f)]
        sp = []
        for r, r0 in acted(rows):
            a = V11 if r["a"] == H2 else r["a"]
            b = V11 if r["b"] == H2 else r["b"]
            sp.append("%s,%s,%s,%d" % (a, b, r["map"], r["seed"]))
        print(" ".join(sp))
        return
    rows = [json.loads(l) for f in sys.argv[2:-1] for l in open(f)]
    v11 = {}
    for x in open(sys.argv[-1]):
        r = json.loads(x)
        v11[(r["a"], r["b"], r["map"], r["seed"])] = r
    worse = same = better = 0
    for r, r0 in acted(rows):
        us = "A" if r["a"] == H2 else "B"
        k = (V11 if us == "A" else r["a"], V11 if us == "B" else r["b"], r["map"], r["seed"])
        o = v11.get(k)
        c2 = conn(r["replay_path"], us)
        d2 = drop(c2, r0)
        d1 = None
        if o is not None and o.get("replay_path"):
            c1 = conn(o["replay_path"], us)
            d1 = drop(c1, r0)
        opp = (r["b"] if us == "A" else r["a"]).split("/")[-1]
        tag = "worse" if d2 and d1 is False else "better" if d1 and not d2 else "same"
        worse += tag == "worse"
        better += tag == "better"
        same += tag == "same"
        print("%-22s %-22s seat %s r0 %d: hold2 drop %s (connected at r0 %s, min after %s) | v11 drop %s -> %s; "
              "winners hold2 %s v11 %s" % (opp, r["map"], us, r0, d2, c2[r0] if r0 < len(c2) else None,
                                           min(c2[r0 + 1:]) if r0 + 1 < len(c2) else None, d1, tag,
                                           r["res"]["winner"], o["res"]["winner"] if o else None))
    print("pairings %d: worse %d, same %d, better %d" % (worse + same + better, worse, same, better))


if __name__ == "__main__":
    main()
