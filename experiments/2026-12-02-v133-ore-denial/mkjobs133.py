#!/usr/bin/env python3
"""v133 job lists for run133.py. Usage: python3 -I mkjobs133.py NAME > jobs_NAME.txt
  main   seat B, seeds 1-6 (TF puppets tf85b / tf88b, mirror) or 1-3 (the rest), arms v75 (base) / B4 (+ B8 on 1-3), against TF / Clankers / Fable / O(1) puppets and the test opponents
  fresh  seat B, seeds 7-12 (tf85b / tf88b / mirror) or 4-6 (the rest), arms v75 / B4 (seeds not used to choose)
  ident  bit-identity of the switch's other cells: seat A and other maps, arms v75 / new (code in, switch off) / GS4"""
import sys

OPPS = ["pup:tf85b_sognefjord_B", "pup:tf88b_sognefjord_B", "pup:tf_sognefjord_B", "pup:tf71a_sognefjord_B", "mirror", "rusht",
        "cutt", "spiker", "sentry", "pup:clk69b_sognefjord_B", "pup:fable_sognefjord_B", "pup:o1_sognefjord_B"]


def main():
    k = sys.argv[1]
    if k == "main":     # by priority (one game at a time on a loaded machine): seeds 1-6 where the switch aims, 1-3 else
        for o in OPPS:
            for s in range(1, 7 if o in ("pup:tf85b_sognefjord_B", "pup:tf88b_sognefjord_B", "mirror") else 4):
                for a in ("v75", "B4"):
                    print(a, o, "sognefjord", "B", s)
        for o in ("pup:tf85b_sognefjord_B", "pup:tf88b_sognefjord_B", "mirror"):
            for s in range(1, 4):
                print("B8", o, "sognefjord", "B", s)
    elif k == "fresh":
        for o in OPPS:
            for s in (range(7, 13) if o in ("pup:tf85b_sognefjord_B", "pup:tf88b_sognefjord_B", "mirror") else range(4, 7)):
                for a in ("v75", "B4"):
                    print(a, o, "sognefjord", "B", s)
    elif k == "ident":
        for m, seat, o in (("sognefjord", "A", "mirror"), ("sognefjord", "A", "rusht"), ("sognefjord", "A", "pup:tf84a_sognefjord_A"),
                           ("andoya", "A", "rusht"), ("andoya", "B", "rusht"), ("tjorn", "B", "rusht"), ("fano", "A", "cutt"),
                           ("hallands", "B", "mirror")):
            for a in ("v75", "new", "GS4"):
                print(a, o, m, seat, 1)


if __name__ == "__main__":
    main()
