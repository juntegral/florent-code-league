#!/usr/bin/env python3
"""Tables from games.jsonl (income.py). Counts only; medians are of the listed n.
Usage: python3 -I summ.py"""
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
WEAK = ["Pantheon", "Big O", "The Flotte Experience", "Lorem Ipsum"]
STRONG = ["5m", "Leviathan"]
ENEMY = ("spike", "turret", "builder", "other", "mine")


def med(xs):
    xs = [x for x in xs if x is not None]
    return "-" if not xs else "%g" % statistics.median(xs)


def rng(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    return "%g/%g/%g (n %d)" % (xs[0], statistics.median(xs), xs[-1], len(xs))


def cnt(xs):
    d = {}
    for x in xs:
        d[x] = d.get(x, 0) + 1
    return dict(sorted(d.items(), key=lambda kv: -kv[1]))


def volt_h(g):
    return [h for h in g["harv"] if h["res"] == "volt"]


def cls(g):
    """why stock 60 was not reached (or 'ok')"""
    if g["stock60"] is not None:
        return "reached60"
    vh = volt_h(g)
    if not vh:
        return "a_no_volt_harvester"
    if g["volt_conn_first"] is None:
        return "b_never_connected"
    if g["blackout"]:
        return "c_connected_then_blackout"
    return "d_connected_slow"


def main():
    G = [json.loads(x) for x in open(os.path.join(HERE, "games.jsonl")) if x.strip()]
    G = [g for g in G if "error" not in g]
    print("games %d" % len(G))
    print("\n== S1 funnel per opponent (rounds: min/median/max)")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o]
        print("%-22s n %2d won %2d | volt harvester placed %2d  connected %2d  stock60 %2d  GO %2d  PLACE %2d" % (
            o, len(gs), sum(g["won"] for g in gs), sum(1 for g in gs if volt_h(g)),
            sum(1 for g in gs if g["volt_conn_first"] is not None), sum(1 for g in gs if g["stock60"] is not None),
            sum(1 for g in gs if g["go"] is not None), sum(1 for g in gs if g["place"] is not None)))
        print("   first volt harvester %s | first connected %s | stock60 %s | GO %s" % (
            rng([volt_h(g)[0]["born"] for g in gs if volt_h(g)]), rng([g["volt_conn_first"] for g in gs]),
            rng([g["stock60"] for g in gs]), rng([g["go"] for g in gs])))
        print("   enemy builder within 6 of our core %s | first enemy turret in our half %s | our core first hit %s" % (
            rng([g["enemy_builder_near6"] for g in gs]), rng([g["enemy_tur"][0]["r"] for g in gs if g["enemy_tur"]]),
            rng([g["core_hit"] for g in gs])))
    print("\n== S2 why stock 60 was never reached (games without stock60), per opponent and per map")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o]
        print("%-22s %s" % (o, cnt(cls(g) for g in gs)))
    maps = sorted(set(g["map"] for g in G))
    for m in maps:
        gs = [g for g in G if g["map"] == m and g["opponent"] in WEAK]
        print("  weak4 %-9s n %2d %s | core distance %s | nearest volt ore dcore %s" % (
            m, len(gs), cnt(cls(g) for g in gs), sorted(set(g["core_dist"] for g in gs)),
            sorted(set(g["volt_ores"][0]["dcore"] for g in gs if g["volt_ores"]))))
    print("\n== S2b games that reached stock60: GO or not, and the round gap; GO without PLACE")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o and g["stock60"] is not None]
        print("%-22s reached60 %2d GO %2d (GO-stock60 %s) noGO %2d | of GO: PLACE %2d" % (
            o, len(gs), sum(1 for g in gs if g["go"] is not None),
            rng([g["go"] - g["stock60"] for g in gs if g["go"] is not None]), sum(1 for g in gs if g["go"] is None),
            sum(1 for g in gs if g["place"] is not None)))
    print("\n== S3 voltium disconnect events before stock60 (or game end), weak four: who cut what, where, when")
    for o in WEAK + STRONG:
        ds = []
        for g in G:
            if g["opponent"] != o:
                continue
            lim = g["stock60"] if g["stock60"] is not None else g["N"]
            ds += [d for d in g["discs"] if d["res"] == "volt" and d["r"] < lim]
        en = [d for d in ds if d["cause"] in ENEMY]
        print("%-22s events %3d | cause %s" % (o, len(ds), cnt(d["cause"] for d in ds)))
        print("   enemy-caused %d: removed kind %s | round %s | tile dcore %s | chain len %s" % (
            len(en), cnt(d.get("kind") for d in en), rng([d["r"] for d in en]), rng([d.get("dcore") for d in en]),
            rng([d["chain_len"] for d in en])))
        print("   enemy builders within 2 of the tile: >=1 in %d | enemy spike adjacent in %d | own builder within 3 in %d" % (
            sum(1 for d in en if d.get("enemy_builders_r2")), sum(1 for d in en if d.get("enemy_spike_adj")),
            sum(1 for d in en if d.get("our_builders_r3"))))
        print("   tile afterwards (30 rounds): %s" % cnt(("%s %s" % (d["replaced"]["team"], d["replaced"]["kind"]))
                                                        if d.get("replaced") else "nothing" for d in en))
        rec = [d["recon"] - d["r"] for d in en if d["recon"] is not None]
        print("   reconnected later %d/%d, rounds to reconnect %s" % (len(rec), len(en), rng(rec)))
    print("\n== S4 titanium disconnect events before r200")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o]
        ds = [d for g in gs for d in g["discs"] if d["res"] == "ti" and d["r"] < 200]
        en = [d for d in ds if d["cause"] in ENEMY]
        rec = [d["recon"] - d["r"] for d in en if d["recon"] is not None]
        print("%-22s events %3d in %d games | cause %s | enemy-caused round %s dcore %s | reconnected %d/%d in %s" % (
            o, len(ds), len(gs), cnt(d["cause"] for d in ds), rng([d["r"] for d in en]),
            rng([d.get("dcore") for d in en]), len(rec), len(en), rng(rec)))
        print("   tile afterwards: %s" % cnt(("%s %s" % (d["replaced"]["team"], d["replaced"]["kind"]))
                                             if d.get("replaced") else "nothing" for d in en))
    print("\n== S5 connected harvesters (volt, ti) and stock at checkpoints: median per opponent")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o]
        for r in ("50", "100", "200"):
            a = [g for g in gs if g["N"] > int(r)]
            print("%-22s r%-3s n %2d | conn volt %s ti %s | alive volt %s ti %s | Ti collected us %s them %s | Ti stock %s | "
                  "volt collected %s | builders %s | enemy turrets in our half %s barriers %s" % (
                      o, r, len(a), med([g["nconn"][r][0] for g in a]), med([g["nconn"][r][1] for g in a]),
                      med([g["nconn"][r][2] for g in a]), med([g["nconn"][r][3] for g in a]),
                      med([g["tc"][r] for g in a]), med([g["opp_tc"][r] for g in a]), med([g["ti"][r] for g in a]),
                      med([g["vc"][r] for g in a]), med([g["builders"][r] for g in a]),
                      med([sum(g["etur_at"].get(r, {}).values()) for g in a]),
                      med([g["enemy_barr_at"].get(r, 0) for g in a])))
    print("\n== S6 first enemy turrets in our half (first 3 per game): kind, round, distance from our core")
    for o in WEAK + STRONG:
        ts = [t for g in G if g["opponent"] == o for t in g["enemy_tur"][:3]]
        print("%-22s %s | round %s | dcore %s" % (o, cnt(t["kind"] for t in ts), rng([t["r"] for t in ts]),
                                                    rng([t["dcore"] for t in ts])))
    print("\n== S7 our harvesters by position on the core-to-core axis (fwd: 0 our core, 1 enemy core), weak four,"
          " built before r150: built / cut by the enemy before r200 (own death or a disconnect with an enemy cause)")
    for res in ("volt", "ti"):
        for lo, hi in ((-9, 0.0), (0.0, 0.15), (0.15, 0.3), (0.3, 0.5), (0.5, 9)):
            n = k = 0
            for g in G:
                if g["opponent"] not in WEAK:
                    continue
                cut = set(d["hid"] for d in g["discs"] if d["cause"] in ENEMY and d["r"] < 200)
                for h in g["harv"]:
                    if h["res"] != res or h["born"] >= 150 or not (lo <= h["fwd"] < hi):
                        continue
                    n += 1
                    if h["id"] in cut or (h["died"] is not None and h["died"] < 200 and h["cause"] in ENEMY):
                        k += 1
            print("  %-4s fwd [%5.2f, %5.2f)  built %3d  cut %3d  %s" % (res, lo, hi, n, k, "" if not n else "%.0f%%" % (100.0 * k / n)))
    print("\n== S8 was a voltium ore further from the enemy available? (weak four, games with a voltium harvester)")
    rows = []
    for g in G:
        if g["opponent"] not in WEAK or not volt_h(g):
            continue
        h = volt_h(g)[0]
        alt = [o for o in g["volt_ores"] if o["fwd"] < h["fwd"] - 0.05 and o["dcore"] <= h["dcore"] + 4]
        rows.append((g["map"], g["seat"], h["dcore"], h["fwd"], len(alt)))
    for k, v in sorted(cnt(rows).items()):
        print("  map %-9s seat %s first volt harvester dcore %2d fwd %5.2f | ores with fwd lower by > 0.05 within +4 tiles: %d | games %d" % (k + (v,)))
    print("\n== S9 builders lost by r150, by cause (sum over games)")
    for o in WEAK + STRONG:
        tot = {}
        gs = [g for g in G if g["opponent"] == o]
        for g in gs:
            for k, v in g["builders_lost_150"].items():
                tot[k] = tot.get(k, 0) + v
        print("%-22s n %2d %s" % (o, len(gs), tot))
    print("\n== S10 our own turrets (first per game): kind, round")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o]
        ts = [g["our_tur"][0] for g in gs if g["our_tur"]]
        print("%-22s games with a turret of ours %2d/%2d | first: %s round %s" % (o, len(ts), len(gs), cnt(t["kind"] for t in ts),
                                                                             rng([t["r"] for t in ts])))
    print("\n== S11 voltium income once connected: rounds from first connection to stock60 (games that reached it)")
    for o in WEAK + STRONG:
        gs = [g for g in G if g["opponent"] == o and g["stock60"] is not None and g["volt_conn_first"] is not None]
        print("%-22s %s" % (o, rng([g["stock60"] - g["volt_conn_first"] for g in gs])))
    print("\n== S12 class c (connected, then voltium blackout before stock60): the blackout round and the cut that started it")
    for g in G:
        if g["opponent"] in WEAK and cls(g) == "c_connected_then_blackout":
            b = g["blackout"]
            ds = [d for d in g["discs"] if d["res"] == "volt" and d["r"] == b["r"]]
            d = ds[0] if ds else {}
            print("  %-22s %-9s %s conn %s blackout r%s until %s | %s %s dcore %s by %s | vc_final %s | enemy near6 r%s" % (
                g["opponent"], g["map"], g["seat"], g["volt_conn_first"], b["r"], b["until"], d.get("kind"),
                (d.get("x"), d.get("y")), d.get("dcore"), d.get("cause"), g["vc_final"], g["enemy_builder_near6"]))


if __name__ == "__main__":
    main()
