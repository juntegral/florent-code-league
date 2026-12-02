#!/usr/bin/env python3
"""Job lines for v145 (US OPP MAP SEAT SEED): python3 -I jobs145.py ARM[,ARM...] SEEDS_PUP SEEDS_ARCH > jobs.txt
(seed lists like 1 or 1-2). Puppets are the server-team puppets of the combat cells (run140 slugs); RUSHT / CUTT on
every combat map and seat; mirror on tjorn / sognefjord / dovre."""
import sys

PUPS = {
    ("tjorn", "A"): ["tf_tjorn_A", "tf78_tjorn_A", "tf90a_tjorn_A", "clk78_tjorn_A", "fab88a_tjorn_A", "o1_88a_tjorn_A"],
    ("tjorn", "B"): ["tfr_tjorn_B", "tf90b_tjorn_B", "clk79_tjorn_B", "fab90b_tjorn_B", "o1_90b_tjorn_B"],
    ("sognefjord", "A"): ["fabs1_sognefjord_A", "fabs2_sognefjord_A", "tf84a_sognefjord_A", "tf88a_sognefjord_A",
                          "clk87a_sognefjord_A", "clk88a_sognefjord_A", "tf84al813_sognefjord_A+av"],
    ("sognefjord", "B"): ["tf85b_sognefjord_B", "tf88b_sognefjord_B", "fabs_sognefjord_B"],
    ("dovre", "A"): ["clk78_dovre_A", "fab92am_dovre_A", "tf88a_dovre_A"],
    ("dovre", "B"): ["clk79_dovre_B", "clk80_dovre_B", "tf78_dovre_B"],
    ("samso", "A"): ["tf84_samso_A", "tf88_samso_A"],
    ("samso", "B"): ["clk79_samso_B"],
    ("fano", "A"): ["tf90a_fano_A", "clk90a_fano_A", "fab92a_fano_A"],
    ("fano", "B"): ["tf92b_fano_B", "clk92b_fano_B"],
}
COMBAT = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja",
          "sognefjord", "tjorn")
MIRROR = ("tjorn", "sognefjord", "dovre")


def seeds(s):
    if "-" in s:
        a, b = s.split("-")
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def main():
    arms = sys.argv[1].split(",")
    sp, sa = seeds(sys.argv[2]), seeds(sys.argv[3])
    for arm in arms:
        for (m, seat), slugs in PUPS.items():
            for sl in slugs:
                for s in sp:
                    print(arm, "pup:" + sl, m, seat, s)
        for m in COMBAT:
            for seat in "AB":
                for opp in ("rusht", "cutt") + (("mirror",) if m in MIRROR else ()):
                    for s in sa:
                        print(arm, opp, m, seat, s)


if __name__ == "__main__":
    main()
