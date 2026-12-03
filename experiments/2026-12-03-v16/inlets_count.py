"""Core inlets (own conveyors orthogonally beside the own core facing into it) per round, and pulses (harvester
placements) per 100 rounds, for one side of local replays. Question (2026-12-03): inlet pricing in nav.chain_field
raised Ti on varanger/dovre/andoya but lowered inari from r300; does it reach more inlets, and what changes late?
  python3 inlets_count.py SIDE REPLAY..."""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402

V = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def main():
    side = sys.argv[1]
    for p in sys.argv[2:]:
        g = Game(p)
        cx, cy = [c["pos"] for c in g.d["header"]["cores"] if c["team"] == side][0]
        core = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
        row = []
        for r in (50, 100, 200, 300, 500, len(g.d["rounds"]) - 1):
            if r >= len(g.d["rounds"]):
                continue
            n = 0
            for e in g.entities(r):
                if e["team"] == side and e["kind"] == "conveyor" and e["dir"] in V:
                    dx, dy = V[e["dir"]]
                    if (e["x"] + dx, e["y"] + dy) in core:
                        n += 1
            row.append("r%d:%d" % (r, n))
        pl = collections.Counter(e[0] // 100 for e in g.d["events"] if e[1] == "place" and e[4] == "harvester"
                                 and e[3] == side)
        print(os.path.basename(os.path.dirname(p)), os.path.basename(p), " ".join(row), "harv_placed/100r:",
              [pl[i] for i in range(10)])


if __name__ == "__main__":
    main()
