#!/usr/bin/env python3
"""v122 job lists for run122.py (one game per line `US OPP MAP SEAT SEED`, base and arm interleaved per seed).
  python3 -I mkjobs122.py main  > jobs_main.txt     (seeds 1-3 / 1-2: TF + Clankers puppets, RUSHT / CUTT / mirror /
                                                      SPIKER / SENTRY both seats)
  python3 -I mkjobs122.py fresh > jobs_fresh.txt    (TF puppets seeds 4-9, Clankers puppets 3-4, test opponents 4-6)
  python3 -I mkjobs122.py other > jobs_other.txt    (other maps, seed 1: base = arm expected)
ARMS: env-free constants below (v75 = branch head before v122, m2 = v122)."""
import sys

ARMS = ("v75", "m2")
TF = (("tf85b_sognefjord_B", "B"), ("tf84a_sognefjord_A", "A"), ("tf88b_sognefjord_B", "B"), ("tf88a_sognefjord_A", "A"))
CLK = (("clk62a_sognefjord_A", "A"), ("clk88a_sognefjord_A", "A"), ("clk87a_sognefjord_A", "A"),
       ("clk84a_sognefjord_A", "A"), ("clk69b_sognefjord_B", "B"))
ARCH = ("rusht", "cutt", "mirror", "spiker", "sentry")


def add(out, opp, seat, seeds, m="sognefjord"):
    for s in seeds:
        for a in ARMS:
            out.append("%s %s %s %s %d" % (a, opp, m, seat, s))


def main():
    global ARMS
    what = sys.argv[1]
    out = []
    if what == "gfresh":
        # seeds not used while choosing (7-12; Clankers puppet 4-6), seat A, shipped code g against the base
        ARMS = ("v75", "g")
        add(out, "pup:tf84a_sognefjord_A", "A", (7, 8, 9, 10, 11, 12))
        add(out, "mirror", "A", (7, 8, 9, 10, 11, 12))
        add(out, "pup:clk87a_sognefjord_A", "A", (4, 5, 6))
        for o in ("spiker", "sentry"):
            add(out, o, "A", (7, 8, 9))
        for o in ("rusht", "cutt"):
            add(out, o, "A", (7, 8))
        print("\n".join(out))
        return
    if what == "g":
        # the shipped code "g" (seat A mine only; seat B and commit off): seat A everything seeds 1-6 (Clankers 1-3);
        # seat B and another map: identity with the base expected (base results are in res_main / res_final)
        ARMS = ("g",)
        for p, seat in TF + CLK:
            if seat == "A":
                add(out, "pup:" + p, seat, (1, 2, 3, 4, 5, 6) if p.startswith("tf") else (1, 2, 3))
        for o in ARCH:
            add(out, o, "A", (1, 2, 3, 4, 5, 6))
        for o in ("rusht", "mirror", "sentry", "pup:tf85b_sognefjord_B"):
            add(out, o, "B", (1,))
        add(out, "rusht", "A", (1,), "andoya")
        print("\n".join(out))
        return
    if what == "final":
        # the final code "f": seat B (its config changed after the main run) seeds 1-3, two seat-A identity checks against
        # m2, the other maps (base = f expected), then seeds 4-6 (Clankers puppets 3) for both seats
        ARMS = ("f",)
        for p, seat in TF:
            if seat == "B":
                add(out, "pup:" + p, seat, (1, 2, 3))
        add(out, "pup:clk69b_sognefjord_B", "B", (1, 2))
        for o in ARCH:
            add(out, o, "B", (1, 2, 3))
        add(out, "mirror", "A", (1,))
        add(out, "pup:tf84a_sognefjord_A", "A", (1,))
        ARMS = ("v75", "f")
        for m in ("andoya", "hallands", "fano", "tjorn"):
            for seat in "AB":
                add(out, "rusht", seat, (1,), m)
        for p, seat in TF:
            add(out, "pup:" + p, seat, (4, 5, 6))
        for o in ARCH:
            for seat in "AB":
                add(out, o, seat, (4, 5, 6))
        for p, seat in CLK:
            add(out, "pup:" + p, seat, (3,))
        print("\n".join(out))
        return
    if what in ("main", "fresh"):
        sp, sc, sa = ((1, 2, 3), (1, 2), (1, 2, 3)) if what == "main" else ((4, 5, 6, 7, 8, 9), (3, 4), (4, 5, 6))
        for p, seat in TF:
            add(out, "pup:" + p, seat, sp)
        for p, seat in CLK:
            add(out, "pup:" + p, seat, sc)
        for o in ARCH:
            for seat in "AB":
                add(out, o, seat, sa)
    elif what == "other":
        for m in ("andoya", "hallands", "fano", "tjorn"):
            for seat in "AB":
                add(out, "rusht", seat, (1,), m)
    print("\n".join(out))


if __name__ == "__main__":
    main()
