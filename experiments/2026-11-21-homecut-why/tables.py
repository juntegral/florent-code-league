#!/usr/bin/env python3
"""Tables of episodes.jsonl (exchange.py) by group and pressure type. Groups: the four weak-matchup opponents
(rr.WEAK4) lost / won, and 5m + Leviathan won (the games our strike wins). Medians are of the rows that have the value.
Usage: python3 -I experiments/2026-11-21-homecut-why/tables.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-20-replay-reading"))
import rr  # noqa: E402


def med(xs):
    xs = sorted(x for x in xs if x is not None)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def pct(a, b):
    return "%d/%d" % (a, b)


def group(o):
    if o["opponent"] in rr.WEAK4:
        return "weak4_lost" if not o["won"] else "weak4_won"
    if o["opponent"] in ("5m", "Leviathan") and o["won"]:
        return "5m_lev_won"
    return "other"


def main():
    eps = [json.loads(l) for l in open(os.path.join(HERE, "episodes.jsonl"))]
    games = [g for g in rr.band_games() if g["map"] != rr.ECO_MAP and not g["held_out"]]
    ng = {}
    for g in games:
        k = group({"opponent": g["opponent"], "won": g["won"]})
        ng[k] = ng.get(k, 0) + 1
    for grp in ("weak4_lost", "weak4_won", "5m_lev_won"):
        E = [o for o in eps if group(o) == grp]
        print("=" * 110)
        print("%s: %d games" % (grp, ng.get(grp, 0)))
        for typ in ("HIT", "SPIKE", "BARRIER", "SENTINEL"):
            T = [o for o in E if o["type"] == typ]
            gs = len(set(o["gid"] for o in T))
            print("-- %s: %d episodes in %d games" % (typ, len(T), gs))
            if not T:
                continue
            if typ == "HIT":
                K = [o for o in T if o["killed"]]
                print("   killed %s; target kinds killed %s; distance of the tile to our core block median %s" % (
                    pct(len(K), len(T)), {k: sum(1 for o in K if o["kind"] == k) for k in ("conveyor", "splitter", "harvester")},
                    med([o["d_core"] for o in K])))
                print("   enemy per killed tile: hits median %s, Ti median %s (sum %d), attackers 1: %d, 2+: %d; most hits in one round 1: %d, 2+: %d" % (
                    med([o["hits"] for o in K]), med([o["enemy_ti"] for o in K]), sum(o["enemy_ti"] for o in K),
                    sum(1 for o in K if o["attackers"] == 1), sum(1 for o in K if o["attackers"] >= 2),
                    sum(1 for o in K if o["max_per_round"] == 1), sum(1 for o in K if o["max_per_round"] >= 2)))
                print("   our loss per killed tile: base value sum %d; harvesters cut at the kill > 0 in %d (sum %d); restore never (before FIRE/end) %d; restore rounds median %s; rebuilt on the tile %d, rounds median %s; income model sum %.0f (rows with a restore)" % (
                    sum(o["loss"]["value"] for o in K), sum(1 for o in K if o["loss"]["drop"] > 0), sum(o["loss"]["drop"] for o in K),
                    sum(1 for o in K if o["loss"]["drop"] > 0 and o["loss"]["restore"] is None),
                    med([o["loss"]["restore"] for o in K if o["loss"]["drop"] > 0]),
                    sum(1 for o in K if o["loss"]["rebuilt_after"] is not None), med([o["loss"]["rebuilt_after"] for o in K]),
                    sum(o["loss"]["income_model"] or 0 for o in K)))
                print("   answer room at the first hit (killed tiles): attacker seen %d; builder of ours could stand beside the tile before the kill (walk <= rounds to kill) %d; walk median %s, rounds to kill median %s; our Ti >= 1 %d; our Ti >= 100 %d" % (
                    sum(1 for o in K if o["seen"]), sum(1 for o in K if o["walk"] is not None and o["time_avail"] is not None and o["walk"] <= o["time_avail"]),
                    med([o["walk"] for o in K]), med([o["time_avail"] for o in K]), sum(1 for o in K if o["our_ti"] >= 1),
                    sum(1 for o in K if o["our_ti"] >= 100)))
                print("   our answer: heals on the tile > 0 in %d of %d episodes (killed %d); our spike within 2 %d" % (
                    sum(1 for o in T if o["heals"]), len(T), sum(1 for o in K if o["heals"]), sum(1 for o in T if o["our_spikes_near"])))
                cut = [o for o in K if o["loss"]["drop"] > 0]
                print("   phase at the first hit of a cutting kill: PREP %d, GO+ %d; before stock60 %d" % (
                    sum(1 for o in cut if (o["phase"] or 0) == 0), sum(1 for o in cut if (o["phase"] or 0) >= 1),
                    sum(1 for o in cut if o["milestones"]["stock60"] is None or o["first"] < o["milestones"]["stock60"])))
            elif typ == "SPIKE":
                L = [o for o in T if o["lost"]]
                print("   with a loss %s; tiles lost sum %d, base value sum %d; enemy cost (scaled 모형) median %s; line tiles touched median %s" % (
                    pct(len(L), len(T)), sum(o["lost"] for o in T), sum(o["lost_value"] for o in T), med([o["enemy_ti"] for o in T]),
                    med([o["line_nbrs"] for o in T])))
                cut = [x for o in L for x in o["losses"] if x["drop"] > 0]
                print("   losses that cut harvesters %d (sum %d), never restored %d; rounds to the first loss median %s" % (
                    len(cut), sum(x["drop"] for x in cut), sum(1 for x in cut if x["restore"] is None), med([o["time_avail"] for o in L])))
                print("   answer room at placement: seen %d; our builder could stand beside it (walk) median %s, <= 4 in %d; our ammo >= 24 (defend.py gunner gate) %d; our Ti >= 60 %d" % (
                    sum(1 for o in T if o["seen"]), med([o["walk"] for o in T]), sum(1 for o in T if o["walk"] is not None and o["walk"] <= 4),
                    sum(1 for o in T if o["our_ammo"] >= 24), sum(1 for o in T if o["our_ti"] >= 60)))
                print("   our answer: heals on a touched line tile %d; builder attacks on the spike %d; our spike beside it %d; our gunner/sentinel lined up %d; spike removed before our FIRE %d" % (
                    sum(1 for o in T if o["heals"]), sum(1 for o in T if o["attacks"]), sum(1 for o in T if o["our_spike_beside"]),
                    sum(1 for o in T if o["our_gunner_on"]), sum(1 for o in T if o["spike_removed"] is not None and o["spike_removed"] < (o["milestones"]["fire"] or 10 ** 9))))
            elif typ == "BARRIER":
                print("   barriers on our ring per game median %s (sum %d), on entrance tiles sum %d; enemy Ti (scaled 모형) median %s sum %.0f; most entrance tiles held at once: median %s, >= 6 in %d" % (
                    med([o["n"] for o in T]), sum(o["n"] for o in T), sum(o["on_entrance"] for o in T), med([o["enemy_ti"] for o in T]),
                    sum(o["enemy_ti"] for o in T), med([o["entrance_max"] for o in T]), sum(1 for o in T if o["entrance_max"] >= 6)))
                print("   first barrier round median %s; our builder beside a ring barrier then (walk 0) %d; seen %d" % (
                    med([o["first"] for o in T]), sum(1 for o in T if o["walk"] == 0), sum(1 for o in T if o["seen"])))
                print("   our answer: builder attacks on ring barriers > 0 in %d games (sum %d hits = %d Ti); ring barriers removed %d; our spike touching one %d" % (
                    sum(1 for o in T if o["our_attacks"]), sum(o["our_attacks"] for o in T), 2 * sum(o["our_attacks"] for o in T),
                    sum(o["barriers_removed"] for o in T), sum(1 for o in T if o["our_spike_touching"])))
                print("   rule cost to clear them by builder hits (30 HP / 2 per hit = 15 hits = 30 Ti each, doc:1259, doc:1016): sum %d Ti vs their %.0f Ti" % (
                    30 * sum(o["n"] for o in T), sum(o["enemy_ti"] for o in T)))
            else:
                L = [o for o in T if o["lost"]]
                print("   shots at home median %s (ammo sum %d); with a loss %s, base value lost sum %d, cutting losses %d; enemy cost median %s" % (
                    med([o["shots"] for o in T]), sum(o["enemy_ammo"] for o in T), pct(len(L), len(T)), sum(o["lost_value"] for o in T),
                    sum(1 for o in L for x in o["losses"] if x["drop"] > 0), med([o["enemy_ti"] for o in T])))
                print("   our answer: builder attacks on it %d; our turret within 3 %d; removed %d; walk median %s; our ammo >= 24 %d" % (
                    sum(1 for o in T if o["attacks"]), sum(1 for o in T if o["our_gunner_on"]), sum(1 for o in T if o["sentinel_removed"] is not None),
                    med([o["walk"] for o in T]), sum(1 for o in T if o["our_ammo"] >= 24)))
    # by opponent, the weak four lost: which pressure types appear
    print("=" * 110)
    print("weak4 lost, games with each pressure type (before our FIRE), by opponent")
    for opp in rr.WEAK4:
        gl = [g for g in games if g["opponent"] == opp and not g["won"]]
        row = []
        for typ in ("HIT", "SPIKE", "BARRIER", "SENTINEL"):
            n = len(set(o["gid"] for o in eps if o["opponent"] == opp and not o["won"] and o["type"] == typ
                         and (typ != "HIT" or o["killed"]) and (typ not in ("SPIKE", "SENTINEL") or o["lost"] or typ == "SENTINEL")))
            row.append("%s %d" % (typ, n))
        print("  %-22s %2d games: %s  (HIT = a line tile killed by builder hits; SPIKE = a spike that killed a tile)" % (opp, len(gl), ", ".join(row)))


if __name__ == "__main__":
    main()
