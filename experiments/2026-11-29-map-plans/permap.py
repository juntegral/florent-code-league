"""Per-map tables from the decoded sides (top-7 study sides.jsonl + sides_new.jsonl) and the game index.
Usage: python3 -I permap.py > permap.txt
Per map: (1) top-7 vs top-7 record per team (all indexed games, decoded or not) and win conditions; (2) medians, winners vs
losers in decoded top-vs-top games: connected Ti harvesters r100/r200 (flow.conn_ti), Ti collected r200, entrance siege
spikes by r200 (spike_class_by200.enemy_core), sentinels by r200, launchers by r200, mines, first damage to the enemy core,
rounds of core kills; (3) the strongest team's own medians; (4) our games vs top-7 there (index: W-L by version)."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_mp import MAPS, ROOT, TOP7, US  # noqa: E402

NAMES = set(TOP7.values())


def med(L):
    L = [x for x in L if x is not None]
    return statistics.median(L) if L else None


def f(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return ("%.1f" % v).rstrip("0").rstrip(".")
    return str(v)


def g(r, path):
    v = r
    for k in path.split("."):
        if not isinstance(v, dict):
            return None
        v = v.get(k)
    return v


MET = (("connTi100", "flow.100.conn_ti"), ("connTi200", "flow.200.conn_ti"), ("Ti@200", "ti_coll_at.200"),
       ("siege200", "spike_class_by200.enemy_core"), ("ownSpk200", "spike_class_by200.own_core"),
       ("sen200", "sentinel.by200"), ("senFirst", "sentinel.first_r"), ("gun200", "gunner.by200"),
       ("lau200", "launcher.by200"), ("mines", "mines"), ("V@200", "v_harv_at.200"), ("dmgCore", "first_dmg_enemy_core_r"),
       ("harvBuilt", "ti_harv_built"))


SB = []


def main():
    for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        try:
            SB.append(json.loads(l))
        except ValueError:
            pass
    sides = [json.loads(l) for l in open(os.path.join(ROOT, "experiments", "2026-11-29-top7-study", "sides.jsonl"))]
    p = os.path.join(HERE, "sides_new.jsonl")
    if os.path.isfile(p):
        sides += [json.loads(l) for l in open(p)]
    seen = set()
    rows = []
    for r in sides:
        k = (r["gid"], r["seat"])
        if k not in seen:
            seen.add(k)
            rows.append(r)
    idx = [json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl"))]
    summary = {}
    for mp in MAPS:
        print("=" * 100)
        print("MAP", mp)
        games = [x for x in idx if x["map"] == mp and x["A"]["id"] in TOP7 and x["B"]["id"] in TOP7 and x["winner_side"]]
        rec = collections.defaultdict(lambda: [0, 0])
        conds = collections.Counter()
        h2h = collections.defaultdict(lambda: [0, 0])
        for x in games:
            w = x["winner_side"]
            l = "B" if w == "A" else "A"
            rec[TOP7[x[w]["id"]]][0] += 1
            rec[TOP7[x[l]["id"]]][1] += 1
            h2h[(TOP7[x[w]["id"]], TOP7[x[l]["id"]])][0] += 1
            conds[x["win_condition"]] += 1
        print("top-vs-top games (index) %d  conds %s" % (len(games), dict(conds)))
        order = sorted(rec, key=lambda t: (-(rec[t][0] / max(1, sum(rec[t]))), -sum(rec[t])))
        print("  record: " + "  ".join("%s %d-%d" % (t, rec[t][0], rec[t][1]) for t in order))
        dec = [r for r in rows if r["map"] == mp and r["team"] in NAMES and r["opp"] in NAMES]
        W = [r for r in dec if r["won"]]
        L = [r for r in dec if not r["won"]]
        print("  decoded top-vs-top sides %d (games %d); core kills %d; median rounds of core kills %s" % (
            len(dec), len({r["gid"] for r in dec}), len({r["gid"] for r in W if r["cond"] == "core_destroyed"}),
            f(med([r["rounds"] for r in W if r["cond"] == "core_destroyed"]))))
        print("  %-14s %s" % ("", " ".join("%9s" % n for n, _ in MET)))
        print("  %-14s %s" % ("winners", " ".join("%9s" % f(med([g(r, pth) for r in W])) for _, pth in MET)))
        print("  %-14s %s" % ("losers", " ".join("%9s" % f(med([g(r, pth) for r in L])) for _, pth in MET)))
        for t in order[:4]:
            tw = [r for r in dec if r["team"] == t]
            if not tw:
                continue
            cd = sum(1 for r in tw if r["won"] and r["cond"] == "core_destroyed")
            nw = sum(1 for r in tw if r["won"])
            print("  %-14s %s  | wins %d (core kill %d) lost core %d" % (
                t[:14], " ".join("%9s" % f(med([g(r, pth) for r in tw])) for _, pth in MET), nw, cd,
                sum(1 for r in tw if not r["won"] and r["cond"] == "core_destroyed")))
        ours = [x for x in idx if x["map"] == mp and US in (x["A"]["id"], x["B"]["id"]) and x["winner_side"]]
        ur = collections.defaultdict(lambda: [0, 0])
        for x in ours:
            us = "A" if x["A"]["id"] == US else "B"
            op = x["B" if us == "A" else "A"]
            k = (TOP7.get(op["id"], op["name"]), x[us]["v"])
            ur[k][0 if x["winner_side"] == us else 1] += 1
        print("  us vs top-7 (index): " + ("  ".join("%s v%s %d-%d" % (k[0], k[1], v[0], v[1]) for k, v in sorted(ur.items())) or "none"))
        usd = [r for r in rows if r["map"] == mp and r["team"] == "us"]
        if usd:
            print("  %-14s %s  | n %d won %d" % ("us (decoded)", " ".join("%9s" % f(med([g(r, pth) for r in usd])) for _, pth in MET),
                                                 len(usd), sum(r["won"] for r in usd)))
        sb = [r for r in SB if r.get("map") == mp and r.get("opp") in NAMES and (r.get("ver") or 0) >= 40]
        if sb:
            byo = collections.defaultdict(lambda: [0, 0])
            for r in sb:
                byo[r["opp"]][0 if r["result"] == 1.0 else 1] += 1
            lo = [r for r in sb if r["result"] != 1.0]
            print("  us v40+ vs top-7 (ops/scoreboard_rows): %d-%d  %s" % (
                sum(v[0] for v in byo.values()), sum(v[1] for v in byo.values()),
                "  ".join("%s %d-%d" % (o, v[0], v[1]) for o, v in sorted(byo.items()))))
            print("    losses: conds %s  median rounds %s  first core dmg r %s  Ti harv built by150 %s (wins %s)  sentinel-rush losses %d" % (
                dict(collections.Counter(r["cond"] for r in lo)), f(med([r["rounds"] for r in lo])),
                f(med([r.get("first_core_damage_r") for r in lo])), f(med([r.get("ti_harv_built150") for r in lo])),
                f(med([r.get("ti_harv_built150") for r in sb if r["result"] == 1.0])), sum(1 for r in lo if r.get("sentinel_rush_loss"))))
        summary[mp] = {"games": len(games), "conds": dict(conds), "record": {t: rec[t] for t in order},
                       "us": {"%s v%s" % k: v for k, v in ur.items()}}
    json.dump(summary, open(os.path.join(HERE, "permap.json"), "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
