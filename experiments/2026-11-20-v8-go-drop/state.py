#!/usr/bin/env python3
"""State that blocked GO in v8's band no-GO combat games, set against v4d's (submission 5) games on the same
(opponent, map). From tools/replay/losstag.py analyze (our seat, layout v3) per game: voltium and titanium collected by
r50/r100/r200 (us, them), our first harvester round, our builders lost by cause, our buildings killed by enemy spikes,
our core's first hit (round, by), end round, win condition, losstag tags. Only games in gate.jsonl (non-held-out band).
Usage: python3 -I experiments/2026-11-20-v8-go-drop/state.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gate  # noqa: E402
sys.path.insert(0, os.path.join(gate.ROOT, "tools", "replay"))
import losstag  # noqa: E402


def info(g):
    path = os.path.join(gate.SCR, "%s_game_%s.replay26" % (g["match_id"], g["game"]))
    A = losstag.analyze(path, g["seat"], "v3")
    m = A["metrics"]
    us, th = m["sides"]["us"], m["sides"]["them"]
    return {"V100": us["volt_collected"].get("100"), "V200": us["volt_collected"].get("200"),
            "T100": us["ti_collected"].get("100"), "T200": us["ti_collected"].get("200"),
            "oppT200": th["ti_collected"].get("200"), "harv1": us["first_harvester"],
            "lost": {k: v for k, v in us["builders_lost"].items() if v and k != "self_removed"},
            "spiked": {k: v for k, v in th["killed_by_spike"].items() if v},
            "corehit": us["core_first_hit"], "tags": sorted(set(t["tag"] for t in A["tags"]))}


def fmt(g, i):
    ch = i["corehit"] or {}
    return ("v%d %s %-6s t%-4d %s V100 %-4s V200 %-4s T200 %-5s oppT200 %-5s harv1 %-4s lost %s spikedByThem %s corehit %s/%s tags %s"
            % (g["our_version"], g["seat"], ("GO%d" % g["go"]) if g["go"] is not None else "--", g["turns"],
               "W" if g["won"] else "L", i["V100"], i["V200"], i["T200"], i["oppT200"], i["harv1"], i["lost"],
               i["spiked"], ch.get("round"), ch.get("by"), ",".join(i["tags"])))


def main():
    rows = [json.loads(x) for x in open(os.path.join(HERE, "gate.jsonl")) if x.strip()]
    for x in sorted(rows, key=lambda r: (r["opponent"], r["map"])):
        if x["our_version"] != 8 or x["go"] is not None:
            continue
        same = [y for y in rows if y["our_version"] == 5 and (y["opponent"], y["map"]) == (x["opponent"], x["map"])]
        print("== %s %s (v5 GO %d/%d)" % (x["opponent"], x["map"], sum(1 for y in same if y["go"] is not None), len(same)))
        print("   " + fmt(x, info(x)))
        for y in same:
            print("   " + fmt(y, info(y)))


if __name__ == "__main__":
    main()
