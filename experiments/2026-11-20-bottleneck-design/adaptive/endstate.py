#!/usr/bin/env python3
"""How the combat band games ended (same games and holdout filter as observe.py; read only).
Per opponent: wins/losses by win condition; in losses on titanium at round 1000: our and their titanium_collected;
our builders alive and our harvesters at r100 and r300. Usage: python3 -I endstate.py"""
import json, os, sys, statistics as S
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import observe as O
ob = [r for r in map(json.loads, open(os.path.join(H, "observe.jsonl"))) if r.get("mode") != "eco"]
Hd = O.holdout.Holdout(O.ROOT)
out = []
for r in ob:
    path = os.path.join(O.SCRATCH, "%s_game_%s.replay26" % (r["match_id"], r["game"]))
    if O.refused(path, r["map"], None):
        continue
    D = O.decode.decode(path)
    us = r["seat"]; th = "B" if us == "A" else "A"
    rows = D["rounds"]
    def at(t, tm, f):
        return rows[min(t, len(rows) - 1)][tm][f] if isinstance(f, str) else f(rows[min(t, len(rows) - 1)][tm])
    out.append({"opp": r["opponent"], "map": r["map"], "won": r["won"], "wc": r["win_condition"], "turns": len(rows),
                "tc_us": rows[-1][us]["titanium_collected"], "tc_th": rows[-1][th]["titanium_collected"],
                "tc100": (at(100, us, "titanium_collected"), at(100, th, "titanium_collected")),
                "tc300": (at(300, us, "titanium_collected"), at(300, th, "titanium_collected")),
                "ti300": at(300, us, "titanium"), "ti_end": rows[-1][us]["titanium"],
                "bots100": at(100, us, lambda a: a["kinds"].get("builder_bot", 0)), "harv100": at(100, us, lambda a: a["kinds"].get("harvester", 0)),
                "harv300": at(300, us, lambda a: a["kinds"].get("harvester", 0)), "eharv300": at(300, th, lambda a: a["kinds"].get("harvester", 0)),
                "ebots100": at(100, th, lambda a: a["kinds"].get("builder_bot", 0))})
json.dump(out, open(os.path.join(H, "endstate.json"), "w"))
med = lambda x: S.median(x) if x else "-"
for o in sorted(set(x["opp"] for x in out)):
    g = [x for x in out if x["opp"] == o]
    c = {}
    for x in g:
        k = ("W " if x["won"] else "L ") + str(x["wc"])
        c[k] = c.get(k, 0) + 1
    print("%-22s %s" % (o, "  ".join("%s %d" % kv for kv in sorted(c.items()))))
    lt = [x for x in g if not x["won"] and x["wc"] != "core_destroyed"]
    print("    losses not by core (n %d): median titanium_collected ours %s theirs %s | our unspent Ti at end median %s | our harvesters r300 median %s, theirs %s" % (
        len(lt), med([x["tc_us"] for x in lt]), med([x["tc_th"] for x in lt]), med([x["ti_end"] for x in lt]), med([x["harv300"] for x in lt]), med([x["eharv300"] for x in lt])))
    print("    all games: r100 titanium_collected ours median %s theirs %s | our builders r100 median %s, their builders %s | our harvesters r100 median %s" % (
        med([x["tc100"][0] for x in g]), med([x["tc100"][1] for x in g]), med([x["bots100"] for x in g]), med([x["ebots100"] for x in g]), med([x["harv100"] for x in g])))
