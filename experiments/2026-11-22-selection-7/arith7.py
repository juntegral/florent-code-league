#!/usr/bin/env python3
"""Selection argument 7: rule arithmetic only (no game is read). Every constant is a rule:
  costs (base Ti) builder 30, harvester 20, conveyor 3, spike 20, gunner 20, sentinel 30   doc:1366-1376, doc:1699-1708 (tables)
  scale shares builder/gunner/sentinel +0.20, spike/launcher +0.10, harvester +0.05, belt/barrier/mine +0.01, cost =
        floor(base x scale), removed again on destruction                         doc:1334, doc:1395; R-SCALE-01, R-SCALE-04
  harvester: one stack every 4 rounds, the first on the build round when a receiver is adjacent; a stack is 10
        doc:1703, doc:1159 and doc:1824 (stack 10); R-HAR-02; no receiver: holds, loses nothing    R-HAR-03
  builder: one move OR one action a round                                                R-ACT-01
  builder attack 2 dmg for a flat 2 Ti                                                    R-ATK-02, R-SCALE-03
  heal +4 HP to one orthogonal tile for 1 Ti                                              R-HEAL-01
  spike: 12 to every enemy on its 8 neighbours every 4 rounds, first strike the round after it is built, no ammo
        R-SPK-01, R-SPK-03, R-SPK-05, doc:1119
  gunner: 7 a round, 4 ammo a shot, line stops at the first building or bot             doc:1705, R-GUN-01
  sentinel: 18 every 2 rounds, 10 ammo a shot                                             doc:1706
  ammo: 1 Voltium -> 2 ammo, one conversion a round                                       R-AMMO-01
  HP: builder 40, spike 40, sentinel 40, gunner 25, harvester 30, conveyor 20, core 500  doc:1366-1376, doc:1699-1708
  score: titanium delivered by harvesters and belts; stock and passive income count 0     R-TIE-01
  python3 -I experiments/2026-11-22-selection-7/arith7.py > experiments/2026-11-22-selection-7/arith7.txt"""
import math

SH = {"builder": 0.20, "gunner": 0.20, "sentinel": 0.20, "spike": 0.10, "harvester": 0.05, "conveyor": 0.01}
BASE = {"builder": 30, "gunner": 20, "sentinel": 30, "spike": 20, "harvester": 20, "conveyor": 3}
RATE = 10 / 4          # Ti a round from one connected harvester


def cost(kind, s):
    return math.floor(BASE[kind] * s + 1e-9)


print("A. builder k: cost at scale 1 + 0.2(k-1) (builders only), and what +0.20 adds to later buys at that scale")
for k in range(1, 8):
    s = 1 + 0.2 * (k - 1)
    add = {x: cost(x, s + 0.2) - cost(x, s) for x in ("harvester", "spike", "sentinel", "gunner", "conveyor")}
    print("  k=%d  scale before %.1f  builder cost %d  cumulative %d  +0.20 adds: %s" % (
        k, s, cost("builder", s), sum(cost("builder", 1 + 0.2 * (j - 1)) for j in range(1, k + 1)), add))

print("\nB. one titanium harvester with an L-conveyor chain: Ti cost, builder turns (walk W ~ L, then L + 1 actions),"
      " rounds to pay back its Ti at 2.5 a round")
for s in (1.6, 2.0, 2.5):
    for L in (0, 2, 4, 8, 12):
        c = cost("harvester", s) + L * cost("conveyor", s)
        print("  scale %.1f  L=%2d  Ti %3d  turns ~%2d  payback %5.1f rounds" % (s, L, c, L + L + 1, c / RATE))

print("\nC. a voltium line at walk distance v: Ti, builder turns (walk v, then ~v actions), first ammo >= 24")
print("   the first stack leaves on the build round (R-HAR-02) and walks one belt a round; 1 stack = 10 V = 20 ammo,"
      " so ammo >= 24 needs the second stack, 4 rounds later")
for s in (1.6, 2.0):
    for v in (5, 8, 12, 16, 22):
        L = max(0, v - 1)
        c = cost("harvester", s) + L * cost("conveyor", s)
        print("  scale %.1f  v=%2d  Ti %3d  turns ~%2d  ammo>=24 at (built round) + %d + 4" % (s, v, c, v + L + 1, L))
print("   ammo income of one connected V harvester: 10 V / 4 rounds = %.1f ammo a round = %.2f gunner shots or %.2f"
      " sentinel shots a round" % (20 / 4, 20 / 4 / 4, 20 / 4 / 10))


def kill_spike(hp, h=0, healer_struck=False):
    """rounds from building a spike until a target of hp dies; h healers heal it +4 a round each (R-HEAL-01);
    healer_struck: the healers stand on the spike's 8 neighbours too and take 12 a strike (40 HP: dead at the 4th)."""
    t, cur, alive = 0, hp, h
    nxt = 1
    for t in range(1, 400):
        if t == nxt:
            cur -= 12
            if healer_struck and alive:
                if (t - 1) // 4 + 1 >= 4:
                    alive = 0
            nxt += 4
            if cur <= 0:
                return t
        cur = min(hp, cur + 4 * alive)
    return None


def kill_gunner(hp, h=0):
    net = 7 - 4 * h
    return math.ceil(hp / net) if net > 0 else None


print("\nD. answers: rounds to remove a target (spike: from its build; gunner: shots = rounds)")
for name, hp in (("builder", 40), ("spike", 40), ("sentinel", 40), ("gunner", 25), ("harvester", 30), ("conveyor", 20)):
    print("  %-9s HP %2d  spike: h0 %s, h1 %s, h1 healer in reach %s   gunner: h0 %s shots (%s ammo, %s V), h1 %s, h2 %s" % (
        name, hp, kill_spike(hp), kill_spike(hp, 1), kill_spike(hp, 1, True), kill_gunner(hp),
        (kill_gunner(hp) or 0) * 4, (kill_gunner(hp) or 0) * 2, kill_gunner(hp, 1), kill_gunner(hp, 2)))
print("  core damage while one enemy sentinel stands: 18 every 2 rounds = 9 a round; while a spike removes it (13"
      " rounds): %d; while a gunner removes it (6 rounds): %d" % (9 * 13, 9 * 6))
print("  n sentinels end a full core in ceil(500 / 9n) rounds: %s" % {n: math.ceil(500 / (9 * n)) for n in (1, 2, 3, 4, 6)})

print("\nE. what a defence costs at scale s: Ti, scale share it adds, and the volt line it needs")
for s in (1.6, 2.0, 2.5):
    print("  scale %.1f  spike %d Ti (+0.10)   gunner %d Ti (+0.20) + 4 ammo a shot (a volt line, C)   heal 1 Ti / +4"
          % (s, cost("spike", s), cost("gunner", s)))

print("\nF. claim first vs chain first for one ore with an L-conveyor chain (same builder)")
print("   actions: L + 1 either way; delivery starts when the last piece stands either way (R-HAR-03: a harvester with no"
      " receiver holds its first stack and gives it the round a receiver appears)")
print("   what the enemy needs to take the ore: empty ore -> 1 build action (R-BLD-01); our harvester on it -> 15 builder"
      " attacks (30 HP / 2, R-ATK-02) = 30 Ti flat (R-SCALE-03), or a spike's 3rd strike (9 rounds after its first)")
for s in (1.6, 2.0, 2.5):
    for L in (2, 4, 8, 12):
        extra = L * (cost("conveyor", s + 0.05) - cost("conveyor", s))
        print("  scale %.2f  L=%2d  Ti extra from building the harvester first (its +0.05 on the L conveyors): %d" % (s, L, extra))

print("\nG. the scale a posture leaves for the force it buys later (sentinel 30 base, spike 20 base): builders only")
for nb in (3, 4, 5, 6):
    s = 1 + 0.2 * nb
    print("  %d builders: scale %.1f  spike %d  sentinel %d  harvester %d  -- 4 sentinels %d Ti" % (
        nb, s, cost("spike", s), cost("sentinel", s), cost("harvester", s),
        sum(cost("sentinel", s + 0.2 * j) for j in range(4))))

print("\nH. what one builder adds when builder turns bind: claims one more ore every (W + L + 1) turns; each claimed ore"
      " adds 2.5 Ti a round to the score (R-TIE-01) from its completion")
for W, L in ((4, 3), (6, 5), (10, 9)):
    per = W + L + 1
    for horizon in (100, 250):
        n = horizon // per
        gain = sum(RATE * (horizon - per * (j + 1)) for j in range(n))
        print("  W=%2d L=%2d: one ore per %2d turns; over %3d rounds with free ore all along: %d ores, +%d Ti delivered"
              " (if free ore runs out after m ores, the gain stops at m)" % (W, L, per, horizon, n, gain))
