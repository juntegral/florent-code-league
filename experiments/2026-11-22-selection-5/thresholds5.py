#!/usr/bin/env python3
"""Selection argument 5: the rule arithmetic the design uses, and the fixed layer-3 game lists (no replay is opened).
A. clocks from the rules (doc = docs/florent-docs.md; R-... = rules/register.jsonl):
   conveyor 20 HP (doc:1701), harvester 30 (doc:1703), spike 40 HP / 12 per strike / reload 4 (doc:1708, R-SPK-01),
   gunner 7 a round for 4 ammo (doc:1705), sentinel 18 every 2 rounds (doc:1706), heal +4 (R-HEAL-01), core 500 (doc:1699),
   builder 40 HP (doc:1700), one move or one action a round (R-ACT-01).
B. the departure clock comparison of gate.clock (section 5.3): leave only if D + 500 / (9 x 4) < hp / rho.
C. cost of the answers at a scale s (spike 20 Ti +10%, conveyor 3 Ti +1%: doc:1701, doc:1708).
D. layer-3 lists from scan5_games.jsonl by rules fixed here (written to layer3_lists.json).

  python3 -I experiments/2026-11-22-selection-5/thresholds5.py > experiments/2026-11-22-selection-5/thresholds5.txt"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    print("$ python3 -I experiments/2026-11-22-selection-5/thresholds5.py")
    print("\n== A. clocks")
    for name, hp in (("conveyor", 20), ("harvester", 30), ("builder", 40), ("spike", 40)):
        n = math.ceil(hp / 12)
        print("A1 spike strikes to remove an unhealed %-9s (%d HP): %d; rounds from the first strike: %d; from placement at worst (first strike <= 4 rounds after): %d" % (
            name, hp, n, 4 * (n - 1), 4 * (n - 1) + 4))
    print("A2 a chain tile placed in reach of a live enemy spike lives at most 8 rounds (2 strikes, the first within 4 rounds); a harvester 12")
    print("A3 a stack moves one tile a round and a harvester gives one stack every 4 rounds: a chain of L new tiles rebuilt one tile every 2 rounds")
    print("   (walk 1 + build 1, R-ACT-01) needs 2L rounds; with every tile in reach none is older than 8 rounds only if L <= 4")
    shots = math.ceil(40 / 7)
    print("A4 gunner shots to remove an unhealed spike or sentinel (40 HP, 7 a shot): %d; ammo %d = the ammo_reserve gate (bots/v12/config.py:39); voltium %d" % (
        shots, 4 * shots, 2 * shots))
    print("   in harvester stacks of 10 (doc:1219): %d stacks; the gate opens with the 2nd voltium stack delivered" % math.ceil(2 * shots / 10))
    print("A5 spike vs spike with one healer out of reach: 12 lost per 4 rounds against +16 healed (R-SPK-01, R-HEAL-01); the enemy spike (unhealed) is gone")
    print("   at my 4th strike: at most 4 + 12 = 16 rounds after mine stands; answer.spike_clock = 14 (bots/v12/answer.py)")
    print("A6 healer-rounds: a duel pins one builder for at most 14 rounds (the duel2 stop) + the walk")

    print("\n== B. gate.clock: our clock lower bound = D + T(4, 0), T(4, 0) = 500 / 36 = %.1f rounds; enemy clock = hp / rho" % (500 / 36.0))
    print("   rho = core HP lost over the alarm window / window rounds (measured, 20 rounds: bots/v12/config.py:36)")
    print("%-28s %5s %6s %8s %8s %8s" % ("case", "hp", "rho", "enemy T", "D", "leave?"))
    for name, hp, rho, D in (("1 sentinel, D 11", 482, 9.0, 11), ("2 sentinels, D 11 (senja-like)", 410, 18.0, 11), ("2 sentinels, D 30", 410, 18.0, 30),
                             ("3 sentinels, D 11", 446, 27.0, 11), ("1 builder hitting (2/round), D 30", 480, 2.0, 30),
                             ("1 sentinel, D 40", 482, 9.0, 40), ("1 sentinel healed by 2 (9-8), D 40", 490, 1.0, 40)):
        te = hp / rho
        ours = D + 500 / 36.0
        print("%-28s %5d %6.1f %8.1f %8d %8s" % (name[:28], hp, rho, te, D, "yes" if ours < te else "no"))
    print("B2 at HP 500 and the least travel D = 5 (bots/v12/strike.py:100) a departure is blocked only by rho > 500 / (5 + 13.9) = %.1f a round: three sentinels (27)" % (500 / (5 + 500 / 36.0)))
    print("B3 one builder hitting the core (2 a round, R-ATK-03) gives an enemy clock of 250 rounds at HP 500: it blocks only if D + 13.9 >= 250, i.e. never on a map of this pool")
    print("\n== C. cost at scale s (floor(base x s)); scale steps: spike +0.10, conveyor +0.01")
    print("%5s %8s %10s %12s %14s" % ("s", "spike", "conveyor", "4 corner sp", "need_ti rise/4sp"))
    for s in (1.0, 1.5, 2.0, 2.5, 3.0):
        four = sum(int(20 * (s + 0.1 * k)) for k in range(4))
        need = lambda sc: 1.1 * sum(int(30 * (sc + 0.2 * k)) for k in range(4))
        print("%5.1f %8d %10d %12d %14.1f" % (s, int(20 * s), int(3 * s), four, need(s + 0.4) - need(s)))

    print("\n== D. layer-3 lists (rules; rows of scan5_games.jsonl)")
    R = [json.loads(l) for l in open(os.path.join(HERE, "scan5_games.jsonl"))]
    seen = set()
    lists = {"REACH": [], "CLOCK": [], "D2": []}
    reach_c = []
    for r in sorted(R, key=lambda r: (r["pop"] != "top8", r["gid"])):
        if r["gid"] in seen:
            continue
        seen.add(r["gid"])
        out_touch = sorted(t[4] for t in r["touch"] if not t[3])
        # REACH: our v11 or v4d games (same chain planner: bots/v12/builder.py plan), lost, with at least one line building
        # placed in reach of an enemy spike outside the core's vision; first game per (opponent, map), v11 before v4d;
        # branch 2 rounds before that spike first touches our line (>= 1)
        if r["tag"] in ("v11", "v4d") and not r["won"] and r["placed"]["out"][0] >= 1 and out_touch:
            reach_c.append({"gid": r["gid"], "opp": r["opp"], "map": r["map"], "tag": r["tag"], "until": max(1, out_touch[0] - 2),
                            "placed_out": r["placed"]["out"][0], "placed_vis": r["placed"]["vis"][0]})
        # CLOCK: v11 or v4d games with a departure while the core was under fire; branch 20 rounds (the alarm window) before it
        for q in r["gos"]:
            if q["under_fire"] and r["tag"] in ("v11", "v4d"):
                lists["CLOCK"].append({"gid": r["gid"], "opp": r["opp"], "map": r["map"], "tag": r["tag"], "won": r["won"],
                                       "go": q["r"], "hp": q["hp"], "until": max(1, q["r"] - 20)})
                break
        # D2: v11 lost games with an enemy spike at d2 of our core; first game per (opponent, map); branch 2 rounds before it
        if r["tag"] == "v11" and not r["won"] and r["d2_first"] is not None:
            key = (r["opp"], r["map"])
            if key not in [(x["opp"], x["map"]) for x in lists["D2"]]:
                lists["D2"].append({"gid": r["gid"], "opp": r["opp"], "map": r["map"], "until": max(1, r["d2_first"] - 2),
                                    "d2_first": r["d2_first"]})
    for x in sorted(reach_c, key=lambda x: (x["tag"] != "v11", x["gid"])):
        if (x["opp"], x["map"]) not in [(y["opp"], y["map"]) for y in lists["REACH"]]:
            lists["REACH"].append(x)
    # the three dissect games (experiments/deep-reads/2026-11-22/wer-dissect/summary.md section 6), fixed by that note
    dis = "746d1c50-0f4d-4d6b-b87f-655a71ce0941"
    lists["REACH"].append({"gid": dis + "_1", "opp": "we eat rocks", "map": "hallands", "until": 86, "note": "dissect game 1"})
    lists["D2"].append({"gid": dis + "_2", "opp": "we eat rocks", "map": "heimaey", "until": 13, "note": "dissect game 2"})
    lists["CLOCK"].append({"gid": dis + "_3", "opp": "we eat rocks", "map": "senja", "tag": "v11", "won": False, "go": 86, "hp": 410,
                           "until": 66, "note": "dissect game 3; diagnosis branch at 79 with LOG first"})
    for k in ("REACH", "CLOCK", "D2"):
        print("%s: %d games" % (k, len(lists[k])))
        for x in lists[k]:
            print("   %s" % json.dumps(x, sort_keys=True))
    with open(os.path.join(HERE, "layer3_lists.json"), "w") as fh:
        json.dump(lists, fh, indent=1, sort_keys=True)
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
