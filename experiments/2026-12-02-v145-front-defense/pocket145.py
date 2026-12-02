#!/usr/bin/env python3
"""tjorn pocket: the enemy turret on the pocket tile (seat A (7,10), seat B (14,10)) - born, died, life - and my first
spike on the pocket's side tiles (A (6,11) (6,9), B (15,11) (15,9)), from local replays.
  python3 -I pocket145.py REPLAY SEAT [REPLAY SEAT ...]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

T = {"A": ((7, 10), ((6, 11), (6, 9))), "B": ((14, 10), ((15, 11), (15, 9)))}


def one(rep, seat):
    d = D.decode(rep, with_entities=True)
    o = "B" if seat == "A" else "A"
    T_, sides = T[seat]
    end = len(d["rounds"]) - 1
    foe = [(lf["born"], lf.get("died"), lf["kind"]) for lf in d["lifetimes"]
           if lf["team"] == o and (lf["x"], lf["y"]) == T_ and lf["kind"] in ("sentinel", "spike", "gunner")]
    mine = sorted(lf["born"] for lf in d["lifetimes"]
                  if lf["team"] == seat and lf["kind"] == "spike" and (lf["x"], lf["y"]) in sides)
    life = sum(((di if di is not None else end) - b) for b, di, _k in foe)
    return {"foe_turrets": foe, "foe_life": life, "my_side_spikes": mine[:3]}


def main():
    a = sys.argv[1:]
    for i in range(0, len(a), 2):
        print(os.path.basename(a[i]), one(a[i], a[i + 1]))


if __name__ == "__main__":
    main()
