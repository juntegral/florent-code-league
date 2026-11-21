#!/usr/bin/env python3
"""Layer-2 version stability (docs/scout-method.md section 2: "판(제출 버전)이 안정됐다. 그 버전의 판이 셋 이상이다").
Per top-8 team (loop/ladder/20261121T233325Z-ladder.json ranks 1-8): every submission version seen in ops/features/*.json
(teams.<side>.version, ops/intel.py), with game counts: all games on disk (with or without us; the version is a property
of the team's submission, so every decoded game of it counts), games without us, and games without us against a
top-half opponent (ranks 1-25 of the snapshot) that are NOT refused (sealed map / held-out, scene_table.pool()).
stable = >= 3 games on that version over all games on disk (the rule's count). Also the first and last completed_at.
Usage: python3 -I experiments/scout/2026-11-22-layer01/stability.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene_table as S  # noqa: E402


def main():
    L = S.ladder()
    rank = {tid: v[0] for tid, v in L.items()}
    games = S.pool()
    top8 = sorted(v for v in L.values() if v[0] <= S.TOP8)
    print("version stability of the top 8 (stable = >= 3 games on the version, all games on disk)")
    for rk, nm, rt in top8:
        vers = {}
        for g in games:
            for s in "AB":
                if g["teams"][s]["team_name"] != nm:
                    continue
                o = S.other(s)
                v = g["teams"][s]["version"]
                d = vers.setdefault(v, {"all": 0, "no_us": 0, "no_us_tophalf_open": 0, "first": None, "last": None})
                d["all"] += 1
                if g["teams"][o]["team_name"] != S.US:
                    d["no_us"] += 1
                    if rank.get(g["teams"][o]["team_id"], 99) <= S.HALF and not g["refused"]:
                        d["no_us_tophalf_open"] += 1
                t = g["completed_at"] or ""
                d["first"] = t if d["first"] is None or t < d["first"] else d["first"]
                d["last"] = t if d["last"] is None or t > d["last"] else d["last"]
        print("%d %s (%.0f): %d versions" % (rk, nm, rt, len(vers)))
        for v in sorted(vers, key=lambda x: (x is None, x)):
            d = vers[v]
            print("   v%-5s all %4d  without_us %4d  without_us_vs_top_half_opened %4d  %-6s  %s .. %s" % (
                v, d["all"], d["no_us"], d["no_us_tophalf_open"], "stable" if d["all"] >= 3 else "-", d["first"][:16], d["last"][:16]))


if __name__ == "__main__":
    main()
