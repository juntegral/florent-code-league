#!/usr/bin/env python3
"""(a) Rule arithmetic of the four pressure types (no replay). Every constant is a rule value with its source:
builder attack 2 Ti -> 2 damage, one action a round (doc:1016, R-SCALE-03, R-ATK-02, R-ACT-01); heal 1 Ti -> +4 on all
friendly entities of one orthogonal tile (doc:1028, R-HEAL-01); HP conveyor 20, harvester 30, barrier 30, spike 40,
sentinel 40, builder 40 (doc:1366-1376); spike 12 every 4 rounds to each of 8 neighbours, an enemy bot on a building tile
shields it (doc:1119-1121, R-SPK-01, R-SPK-03); sentinel 18 every 2 rounds, 10 ammo (doc:1090); gunner 7 a round,
4 ammo (doc:1080); 2 ammo per Voltium (R-AMMO-01); barrier 3 Ti, spike 20 Ti, gunner 20 Ti, conveyor 3 Ti base
(doc:1376, doc:1370); the core's income estimate rate <- 0.95 rate + 0.05 x (now) each round (bots/v4d/core_unit.py:266).
Usage: python3 -I experiments/2026-11-21-homecut-why/rule_arith.py"""
import math

HP = {"conveyor": 20, "harvester": 30, "barrier": 30, "spike": 40, "sentinel": 40, "builder": 40}
print("builder hits to remove (2 per hit): " + ", ".join("%s %d (= %d Ti)" % (k, math.ceil(v / 2), 2 * math.ceil(v / 2)) for k, v in HP.items()))
print("one healer (+4 per round, 1 Ti) against k attackers (2 each per round): net HP per round " +
      ", ".join("k=%d: %+d (Ti per round ours 1, theirs %d)" % (k, 4 - 2 * k, 2 * k) for k in (1, 2, 3)))
print("one attacker on a conveyor with the healer healing only when hurt: heals needed per round 2/4 = %.2f (Ti per round %.2f vs their 2)" % (2 / 4, 2 / 4))
print("spike on a building with no bot of ours on it: conveyor dies at strike %d (round %d after the first strike), harvester at strike %d" % (
    math.ceil(20 / 12), 4 * (math.ceil(20 / 12) - 1), math.ceil(30 / 12)))
print("spike vs one tile kept alive by heals: loss 12 per 4 rounds = 3 per round; heals needed per 4 rounds %d (Ti %d); a spike touching n line tiles needs %s heals per 4 rounds" % (
    math.ceil(12 / 4), math.ceil(12 / 4), ", ".join("n=%d: %d" % (n, n * math.ceil(12 / 4)) for n in (1, 2, 3, 5))))
print("a builder attacking a spike stands in its reach: the spike needs %d hits (%d rounds, %d Ti); the builder dies at strike %d (by round %d after the first strike)" % (
    math.ceil(40 / 2), math.ceil(40 / 2), 2 * math.ceil(40 / 2), math.ceil(40 / 12), 4 * (math.ceil(40 / 12) - 1)))
print("a gunner on a spike from outside its reach: %d shots = %d ammo = %d Voltium, 20 Ti base" % (math.ceil(40 / 7), 4 * math.ceil(40 / 7), 4 * math.ceil(40 / 7) // 2))
print("own spike beside an enemy barrier ring: each barrier dies at strike %d (round %d after the first), all barriers it touches at once" % (
    math.ceil(30 / 12), 4 * (math.ceil(30 / 12) - 1)))
print("barrier exchange: their 3 Ti base vs our %d Ti by builder hits = %.0fx" % (2 * math.ceil(30 / 2), 2 * math.ceil(30 / 2) / 3.0))
print("sentinel on one line tile: 18 per 2 rounds = 9 per round; healers needed to hold it %d (4 each); a conveyor dies at shot %d" % (
    math.ceil(9 / 4), math.ceil(20 / 18)))
print("core income estimate after every entrance empties: share of the old estimate left after k rounds: " +
      ", ".join("k=%d %.2f" % (k, 0.95 ** k) for k in (5, 10, 14, 20, 30)))
