#!/usr/bin/env python3
"""Summary of ab.jsonl: for each (opponent, map, seat, seed), is v8's first GO round and its pre-GO fingerprint (our
titanium, voltium, ammo, units, buildings every round up to the first GO, or the whole game without GO) the same as
v4d's? Also GO counts per version and, for games without GO, whether the whole game is the same.
Usage: python3 -I experiments/2026-11-20-v8-go-drop/ab_summary.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    rows = [json.loads(x) for x in open(os.path.join(HERE, "ab.jsonl")) if x.strip()]
    d = {}
    for r in rows:
        d.setdefault((r["opp"], r["map"], r["seat"], r["seed"]), {})[r["ver"]] = r
    pairs = [v for v in d.values() if len(v) == 2]
    bad = [r for r in rows if r.get("exit") != 0 or "go" not in r]
    same = [v for v in pairs if (v["v8"].get("go"), v["v8"].get("pre_go_hash")) == (v["v4d"].get("go"), v["v4d"].get("pre_go_hash"))]
    print("games %d (failed %d), matched pairs %d" % (len(rows), len(bad), len(pairs)))
    print("pairs with identical first GO round and identical pre-GO fingerprint: %d / %d" % (len(same), len(pairs)))
    for v in pairs:
        if v not in same:
            a, b = v["v8"], v["v4d"]
            print("  DIFF %s %s %s s%s: v8 go %s pre %s %s | v4d go %s pre %s %s" % (
                a["opp"], a["map"], a["seat"], a["seed"], a.get("go"), a.get("pre_go_rounds"), a.get("pre_go_hash"),
                b.get("go"), b.get("pre_go_rounds"), b.get("pre_go_hash")))
    for ver in ("v8", "v4d"):
        rs = [v[ver] for v in pairs]
        print("%s: GO in %d / %d games" % (ver, sum(1 for r in rs if r.get("go") is not None), len(rs)))
    nogo = [v for v in pairs if v["v8"].get("go") is None]
    print("pairs where v8 had no GO: %d; of these v4d also no GO with the whole-game fingerprint identical: %d" % (
        len(nogo), sum(1 for v in nogo if v["v4d"].get("go") is None and v["v4d"]["pre_go_hash"] == v["v8"]["pre_go_hash"])))
    tle = sum(1 for r in rows if sum((r.get("tle_turns") or {}).values()))
    print("games with any timed-out turn (either side): %d" % tle)


if __name__ == "__main__":
    main()
