#!/usr/bin/env python3
"""Selection argument 6: the rule arithmetic of a counter-raid spike, and the cost of four corner spikes that
docs/selection-argument-5.md asserted without computing (its 13.2 O9).
A. arithmetic from the rules only (doc = docs/florent-docs.md; R-... = rules/register.jsonl). No replay.
B. corner spikes and one raid spike as a delay of the departure, in OUR WON games: the list and the checks of scan6.py
   (sealed maps and the verdict-only maps lofoten, samso, inari dropped by name before any decode; Holdout.why and
   graphfeat.refuse_holdout for both team ids). One process. Per won game with a departure (go = PREP -> GO, rr.phases):
     s6        [model] our scale at round 6 = 1 + the shares of our entities alive then (doc:1334)
     direct4   sum of floor(20 x (s6 + 0.1 k)), k = 0..3 (doc:1708): four spikes bought at round 6
     extra4    0.40 x the base cost of everything we placed in rounds 7..go (four spikes add 0.40 to the scale for
               every later build; floors ignored, so +-1 Ti a build) [model]
     need4     strike.need_ti at (s_go + 0.40) - at s_go (bots/v12/strike.py:11-21), s_go = [model] scale at go
     income    (titanium_collected[go] - titanium_collected[go - 20]) / 20 + 2.5 passive (R-PASS-01), Ti a round
     delay     (direct4 + extra4 + need4) / income: rounds by which the titanium side of the departure gate moves, IF
               titanium is what the gate waits for (if the stock binds instead, the delay is 0: an upper bound)
   and the same for ONE spike bought at go - 20 (direct1 = floor(20 x s_go), extra1 = 0, need1).

  python3 -I experiments/2026-11-22-selection-6/cost6.py > experiments/2026-11-22-selection-6/cost6.txt"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22-selection-5"))
import scan5  # noqa: E402

rr = scan5.rr
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
VERDICT_MAPS = {"lofoten", "samso", "inari"}
SHARE = {"builder_bot": 0.20, "gunner": 0.20, "sentinel": 0.20, "launcher": 0.10, "spike": 0.10, "harvester": 0.05,
         "conveyor": 0.01, "splitter": 0.01, "barrier": 0.01, "mine": 0.01}          # doc:1334
BASE = {"builder_bot": 30, "gunner": 20, "sentinel": 30, "launcher": 20, "spike": 20, "harvester": 20, "conveyor": 3,
        "splitter": 6, "barrier": 3, "mine": 6}                                      # doc:1700-1709


def need(s):
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(4))


def q3(xs):
    xs = sorted(xs)
    if not xs:
        return "-/-/-"
    f = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]
    return "%.1f/%.1f/%.1f" % (f(0.25), f(0.5), f(0.75))


def part_a():
    print("\n== A. rule arithmetic")
    print("A1 a spike costs floor(20 x s) Ti and adds 0.10 to the scale while it stands (doc:1708, doc:1334); the share leaves when the enemy removes it (R-SCALE-04)")
    print("%5s %7s %14s %16s %18s" % ("s", "spike", "need_ti rise", "builder (lost)", "harv-rounds = price"))
    for s in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        print("%5.1f %7d %14.1f %16d %18.1f" % (s, int(20 * s), need(s + 0.1) - need(s), int(30 * s), int(20 * s) / 2.5))
    print("   need_ti rise = strike.need_ti(s + 0.10) - need_ti(s): what one standing spike adds to the salvo's titanium gate (bots/v12/strike.py:11-21)")
    print("   harv-rounds = spike price / 2.5: a harvester delivers 10 every 4 rounds (doc:1219), so a spike is paid back, in titanium the enemy does not")
    print("   receive, once (harvesters cut) x (rounds cut) reaches that number")
    for name, hp in (("conveyor", 20), ("splitter", 20), ("harvester", 30), ("builder", 40), ("spike", 40)):
        n = math.ceil(hp / 12)
        print("A2 strikes to remove an unhealed %-9s (%d HP, 12 a strike, reload 4: R-SPK-01): %d; at most %d rounds after the first strike" % (name, hp, n, 4 * (n - 1)))
    print("A3 healers needed to hold n tiles in one spike's reach: a heal gives +4 to ONE tile a round (R-HEAL-01, R-ACT-01) = 16 per 4 rounds;")
    print("   the spike takes 12 per 4 rounds off each tile: healers = ceil(12 n / 16)")
    print("   " + "  ".join("n=%d: %d" % (n, math.ceil(12 * n / 16)) for n in range(1, 7)))
    print("   so a spike that touches 2 or more delivering tiles is not held by one healer; with 1 tile one healer holds it (16 > 12). That is the")
    print("   rule behind forward_min = 2 (bots/v12/config.py:57)")
    print("A4 a spike of ours inside the reach of ONE enemy spike, unhealed: it is gone at their 4th strike, 12 to 16 rounds after it is placed;")
    print("   in 12 rounds ours strikes 3 times if its first strike comes within 4 rounds [unprobed: the first-strike delay of a new spike]: 36 >= 20 (conveyor), >= 30 (harvester)")
    print("   inside the reach of TWO enemy spikes: gone at their 2nd strikes, 4 to 8 rounds after it is placed; ours strikes 1 or 2 times: a conveyor may survive")
    print("A5 their decisive blow needs ammo: core 500 HP / 18 a sentinel shot = %d shots x 10 ammo = %d ammo = %d Voltium (R-AMMO-01) = %d stacks = %d rounds of ONE Voltium harvester" % (
        math.ceil(500 / 18), 10 * math.ceil(500 / 18), 5 * math.ceil(500 / 18), math.ceil(5 * math.ceil(500 / 18) / 10), 4 * math.ceil(5 * math.ceil(500 / 18) / 10)))
    print("   (no healing of the core counted; doc:1706, doc:1219). Each round their only Voltium line is cut moves that clock by one round")
    print("A6 the other tool, a builder attack: 2 damage for 2 Ti a round, flat (R-ATK-02, R-SCALE-03): one conveyor = 10 rounds and 20 Ti; one healer")
    print("   undoes it (+4 > 2 a round). A spike: at most 8 rounds, floor(20 s) Ti, every tile in reach, and it strikes the healer if he stands in reach (R-SPK-03)")
    print("A7 the walk: one tile a round, the build in the next round (R-ACT-01, R-MOV-01); a builder lost costs floor(30 s) to replace (doc:1700)")
    print("A8 the passive income is 10 Ti every 4 rounds (R-PASS-01) = 2.5 a round: with no delivering harvester a spike at scale s takes floor(20 s) / 2.5 rounds of it:")
    print("   " + "  ".join("s=%.1f: %.0f" % (s, int(20 * s) / 2.5) for s in (1.5, 2.0, 2.5, 3.0, 3.5)))


def part_b_table():
    print("\n== B1. four corner spikes at the start: arithmetic")
    print("%5s %9s %12s %10s | delay in rounds of direct4 + need4 at income 2.5 x (1 + h), h = connected titanium harvesters" % ("s", "direct4", "scale", "need4"))
    for s in (1.0, 1.2, 1.4, 1.6, 1.8, 2.0):
        d4 = sum(int(20 * (s + 0.1 * k)) for k in range(4))
        n4 = need(s + 0.4) - need(s)
        print("%5.1f %9d %12s %10.1f | %s" % (s, d4, "+0.40", n4, "  ".join("h=%d: %.0f" % (h, (d4 + n4) / (2.5 * (1 + h))) for h in (0, 1, 2, 3, 4, 6))))
    print("   and every later build costs 0.40 x its base more: harvester +8, builder +12, sentinel +12, conveyor +1.2 (doc:1700-1709)")


def part_b_games():
    print("\n== B2. the same in our won games with a departure (definitions in the docstring)")
    H, games = scan5.game_list()
    rows = []
    skipped = {}
    for g in games:
        if g["map"] in SEALED or g["map"] in VERDICT_MAPS:
            skipped["sealed or verdict-only map (not decoded)"] = skipped.get("sealed or verdict-only map (not decoded)", 0) + 1
            continue
        if not g["won"]:
            continue
        why = scan5.refuse(H, g)
        if why:
            skipped[why[:30]] = skipped.get(why[:30], 0) + 1
            continue
        path = rr.replay_path(g)
        D = rr.decode.decode(path, with_entities=True)
        us = g["us"]
        N = len(D["rounds"])
        core = next(tuple(c["pos"]) for c in D["header"]["cores"] if c["team"] == us)
        ph, layout, mode = rr.phases(path, us, core)
        ph = [(p or 0) for p in ph] + [0] * max(0, N - len(ph))
        go = next((r for r in range(1, N) if ph[r] >= 1 and ph[r - 1] == 0), None)
        if go is None or go < 26:
            rows.append({"pop": g["pop"], "opp": g["opp"], "go": None, "also_band": g.get("also_band", False)})
            continue
        mine = [lf for lf in D["lifetimes"] if lf["team"] == us and lf["kind"] in SHARE]

        def scale_at(r):
            return 1.0 + sum(SHARE[lf["kind"]] for lf in mine if lf["born"] <= r and (lf["died"] is None or lf["died"] > r))

        s6 = scale_at(6)
        sg = scale_at(go)
        direct4 = sum(int(20 * (s6 + 0.1 * k)) for k in range(4))
        extra4 = 0.4 * sum(BASE[lf["kind"]] for lf in mine if 6 < lf["born"] <= go)
        need4 = need(sg + 0.4) - need(sg)
        tc = [D["rounds"][r][us]["titanium_collected"] for r in range(N)]
        income = (tc[go] - tc[go - 20]) / 20.0 + 2.5
        direct1 = int(20 * sg)
        need1 = need(sg + 0.1) - need(sg)
        rows.append({"pop": g["pop"], "opp": g["opp"], "go": go, "s6": s6, "sg": sg, "direct4": direct4, "extra4": extra4, "need4": need4,
                     "income": income, "delay4": (direct4 + extra4 + need4) / income, "delay4_direct": (direct4 + need4) / income,
                     "direct1": direct1, "need1": need1, "delay1": (direct1 + need1) / income, "also_band": g.get("also_band", False),
                     "ti_go": D["rounds"][go][us]["titanium"]})
    print("skipped: %s" % json.dumps(skipped, sort_keys=True))
    for pop in ("band", "top8"):
        rs = [r for r in rows if r["pop"] == pop]
        gs = [r for r in rs if r["go"] is not None]
        print("%s: won games %d, with a departure at round >= 26: %d" % (pop, len(rs), len(gs)))
        if not gs:
            continue
        print("   go round %s | s6 %s | s_go %s | income at go %s Ti a round | Ti at go %s" % (
            q3([r["go"] for r in gs]), q3([r["s6"] for r in gs]), q3([r["sg"] for r in gs]), q3([r["income"] for r in gs]), q3([r["ti_go"] for r in gs])))
        print("   four corner spikes: direct4 %s | extra4 %s | need4 %s | delay (direct + need) %s rounds | delay (with extra) %s rounds; >= 10 rounds in %d, >= 20 in %d of %d" % (
            q3([r["direct4"] for r in gs]), q3([r["extra4"] for r in gs]), q3([r["need4"] for r in gs]), q3([r["delay4_direct"] for r in gs]),
            q3([r["delay4"] for r in gs]), sum(1 for r in gs if r["delay4"] >= 10), sum(1 for r in gs if r["delay4"] >= 20), len(gs)))
        print("   one raid spike before go: direct1 %s | need1 %s | delay %s rounds; >= 10 rounds in %d of %d" % (
            q3([r["direct1"] for r in gs]), q3([r["need1"] for r in gs]), q3([r["delay1"] for r in gs]), sum(1 for r in gs if r["delay1"] >= 10), len(gs)))


def main():
    print("$ python3 -I experiments/2026-11-22-selection-6/cost6.py")
    part_a()
    part_b_table()
    part_b_games()
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
