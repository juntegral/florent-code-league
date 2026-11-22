#!/usr/bin/env python3
"""The finishing salvo in the three core_destroyed games of S2 (G1, G2, G4), and what our bot's gates would have asked at
the same moment. Read-only (tools/replay/decode.py through read_s2.py); the holdout refusal runs first.

Per game, for the winner W and the loser L:
  window          first round a W sentinel hits L's core .. the kill round.
  sentinels       W sentinels alive per round in the window (min/median/max) and their placement rounds.
  stock           W's ammo // 2 + voltium (the quantity of bots/v11/strike.py:110) at each sentinel placement, and the
                  first round it reached 60 and 140 (depart_volt / fire_volt, bots/v11/config.py:26).
  titanium        W's titanium at each sentinel placement.
  scale [model]   1 + the cost-scale contributions of W's living entities in the round before the placement, from the
                  rulebook (docs/florent-docs.md:1688: conveyors/splitters/barriers/mines +1%, harvesters +5%,
                  launchers/spikes +10%, builder bots/gunners/sentinels +20%; destroying removes the contribution).
                  The core is not counted. Assumption, not probed: an entity removed by damage also stops counting
                  (the rule says "destroying"). The sentinel cost is floor(30 x scale) (doc:1706, R-SCALE-01) and
                  need_ti is bots/v11/strike.py:11-21 (1.1 x the first min(guns,4)=4 sentinels at +20% each).
  heal race       per round in the window: damage to L's core and L's heals on it (+4 HP each, R-HEAL-01); L builders
                  alive; L ammo (0 = no gunner/sentinel can shoot, docs/florent-docs.md:1070).
Usage: python3 -I experiments/scout/2026-11-22-S2/kill_s2.py"""
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import read_s2 as RS  # noqa: E402

INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}


def need_ti(s):
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(4))


def run(gk):
    mid, n, mp_ = RS.GAMES[gk]
    path = os.path.join(RS.REPLAYS, "%s_game_%d.replay26" % (mid, n))
    RS.render._refuse_holdout(path)
    nm = RS.names(mid)
    D = RS.decode.decode(path, with_entities=True)
    res = D["result"]
    if res["win_condition"] != "core_destroyed":
        return
    W = res["winner"]
    L = RS.other(W)
    rows = D["rounds"]
    N = len(rows)
    life = D["lifetimes"]
    lc = next(lf for lf in life if lf["kind"] == "core" and lf["team"] == L)
    ctiles = {(lc["x"] + dx, lc["y"] + dy) for dx in (0, 1) for dy in (0, 1)}
    shots = [e for e in D["events"] if e[1] == "fire" and e[2] == W and e[3] == "sentinel" and (e[6], e[7]) in ctiles]
    w0 = shots[0][0]
    stock = [rows[r][W]["ammo"] // 2 + rows[r][W]["voltium"] for r in range(N)]
    s60 = next((r for r in range(N) if stock[r] >= 60), None)
    s140 = next((r for r in range(N) if stock[r] >= 140), None)
    print("%s %s: winner %s, %s core killed r%d; first %s sentinel shot at the core r%d (window %d rounds)" % (
        gk, mp_, nm[W], nm[L], N - 1, nm[W], w0, N - 1 - w0))
    print("  %s stock (ammo//2+volt) reached 60 at r%s, 140 at r%s; at the first core shot %d" % (nm[W], s60, s140, stock[w0]))
    for lf in [lf for lf in life if lf["team"] == W and lf["kind"] == "sentinel"]:
        r = lf["born"]
        sc = 100 + sum(INC.get(x["kind"], 0) for x in life if x["team"] == W and x["born"] < r
                       and (x["died"] is None or x["died"] >= r))
        s = sc / 100.0
        print("  sentinel r%d (%d,%d) d_enemy %d died %s: %s titanium %d, stock %d, scale %d%% [model] -> sentinel cost %d,"
              " our need_ti (4 sentinels) %.0f" % (r, lf["x"], lf["y"], RS.cheb_block((lf["x"], lf["y"]), (lc["x"], lc["y"])),
                                                   lf["died"], nm[W], rows[max(0, r - 1)][W]["titanium"], stock[max(0, r - 1)],
                                                   sc, int(30 * s), need_ti(s)))
    alive = [rows[r][W]["kinds"].get("sentinel", 0) for r in range(w0, N)]
    print("  %s sentinels alive in the window: min %d median %s max %d" % (nm[W], min(alive), statistics.median(alive), max(alive)))
    dmg = sum(-e[7] for e in D["events"] if e[1] == "damage" and e[2] == lc["id"] and e[0] >= w0)
    heals = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == L and (e[6], e[7]) in ctiles and e[0] >= w0)
    bl = [rows[r][L]["kinds"].get("builder_bot", 0) for r in range(w0, N)]
    am = [rows[r][L]["ammo"] for r in range(w0, N)]
    print("  %s core in the window: damage %d, heals %d (+%d HP); %s builders alive median %s; %s ammo max %d" % (
        nm[L], dmg, heals, 4 * heals, nm[L], statistics.median(bl), nm[L], max(am)))
    tot = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == L and (e[6], e[7]) in ctiles)
    print("  %s heals on its core over the whole game: %d" % (nm[L], tot))
    # the loser's earlier sentinels (G2): how long each lived, while alone
    for lf in [lf for lf in life if lf["team"] == L and lf["kind"] == "sentinel"]:
        r = lf["born"]
        print("  %s sentinel r%d died %s; %s ammo at placement %d" % (nm[L], r, lf["died"], nm[L], rows[max(0, r - 1)][L]["ammo"]))
    print("")


def main():
    for g in ("G1", "G2", "G3", "G4"):
        run(g)


if __name__ == "__main__":
    main()
