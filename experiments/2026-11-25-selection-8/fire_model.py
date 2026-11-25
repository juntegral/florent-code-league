#!/usr/bin/env python3
"""Fire-count model of docs/selection-argument-8.md 6.1 (모형; the inputs are counts already in the repo, cited below).

P(switch fires in a game) = P(scene in the game) x P(fire | scene). The count of games that fire over the 35 games of an
arm (5 opponents x 7 maps) is then a sum of independent Bernoullis (Poisson-binomial). Printed: the expected count and
the 5% / 95% points; a count below the 5% point reads "the scene premise fails for these opponents" (condition out),
one above the 95% point is checked fire by fire for misfires (6.1).

Inputs
  P(fire | scene), local forced-scene games on the six pool maps (experiments/2026-11-25-hyp-build):
    C1 line.hold vs spike_harvester (the probe that always puts a spike beside a harvester): 9 of 12 games fired
       (on_c1.txt seat A/B spike_harvester rows of senja, fano, dovre, hallands, tjorn, heimaey)
    A2 chain.path=risk vs the three spike probes: 16 of 36 games fired (on_a2.txt, the same six maps)
  P(scene):
    EMPEROR Tung (pin 9b439a18): 1 for both. C1: 49 of 87 of our harvesters got a #1-team spike beside them in 13 games
       (hypotheses angle_b.txt:5); A2: 87 of 752 of our conveyor placements went into a standing #1-team spike's reach
       (angle_c.txt:24). Both are several per game, so the scene is taken as present in every game (assumption).
    ladder four: the share of spike-early games of the pinned submission (opponents.txt), a proxy; the premise that a
       spike-early opponent also puts spikes beside our harvesters / chains is a hypothesis this ticket tests.
  B1 chain.ring is decided at plan time from the map and our seat (local runs: dovre r1 in 6/6 games of both seats,
    on_b1.txt; oresund 0/2, ring_local.txt). We are side B in challenges (angle_b.txt:2). Seat-B local fires per map:
    dovre 3/3, senja 0/3, fano 0/3, hallands 0/3, heimaey 0/3, tjorn 1/3 (spike_raider r63, no divergence), oresund 0/1.
Standard library only."""

OPP = {"EMPEROR": None, "Pantheon": (5, 7), "Torsko": (4, 8), "Cookie SE": (4, 6), "Erebus": (4, 4)}
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
FIRE_GIVEN_SCENE = {"C1": 9 / 12, "A2": 16 / 36}
B1_SEAT_B = {"dovre": 3 / 3, "senja": 0 / 3, "fano": 0 / 3, "hallands": 0 / 3, "heimaey": 0 / 3, "tjorn": 1 / 3,
             "oresund": 0 / 1}


def pb(ps):
    d = [1.0]
    for p in ps:
        n = [0.0] * (len(d) + 1)
        for k, v in enumerate(d):
            n[k] += v * (1 - p)
            n[k + 1] += v * p
        d = n
    return d


def points(d):
    c, lo, hi = 0.0, None, None
    for k, v in enumerate(d):
        if lo is None and c + v > 0.05:
            lo = k
        c += v
        if hi is None and c >= 0.95:
            hi = k
    return lo, hi


for sw in ("C1", "A2"):
    ps, per = [], {}
    for o, sg in OPP.items():
        scene = 1.0 if sg is None else sg[0] / sg[1]
        p = scene * FIRE_GIVEN_SCENE[sw]
        ps += [p] * len(MAPS)
        lo, hi = points(pb([p] * len(MAPS)))
        per[o] = (p, 7 * p, lo, hi)
    d = pb(ps)
    lo, hi = points(d)
    print("%s all 35: expected %.1f, 5%% point %d, 95%% point %d" % (sw, sum(ps), lo, hi))
    for o, (p, e, l, h) in per.items():
        print("   %-10s p %.2f expected %.1f of 7, 5%% point %d, 95%% point %d" % (o, p, e, l, h))
ps = [B1_SEAT_B[m] for m in MAPS] * len(OPP)
lo, hi = points(pb(ps))
print("B1 all 35 (seat B): expected %.1f, 5%% point %d, 95%% point %d; dovre fires in every ticket (5/5) if the plan is"
      " opponent-free as locally" % (sum(ps), lo, hi))
