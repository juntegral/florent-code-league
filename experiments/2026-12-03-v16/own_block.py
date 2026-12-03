"""Own spikes / barriers placed on a tile where an own conveyor stood earlier in the game (and was removed): such a
piece blocks the line's way home (repair skips a tile our own building holds). Per game: how many, the first round,
and the own Ti collected after it vs before. Question (2026-12-03): server v113 vs Clankers lofoten collected 500 by
r100 and nothing after; our spike stands at (6,2), on the cut north line between the cut and the core.
  python3 own_block.py --ours 'GLOB' DIR | --local DIR[,DIR]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def main():
    tot = {}
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        name = {"A": na, "B": nb}
        conv_gone = {}
        convs = {}
        hits = {"A": [], "B": []}
        for e in g.d["events"]:
            if e[1] == "place":
                if e[4] == "conveyor":
                    convs[e[2]] = (e[3], e[5], e[6])
                elif e[4] in ("spike", "barrier") and conv_gone.get((e[3], e[5], e[6])) is not None:
                    hits[e[3]].append((e[0], e[4], e[5], e[6]))
            elif e[1] == "remove" and e[2] in convs:
                t, x, y = convs.pop(e[2])
                conv_gone[(t, x, y)] = e[0]
        for s in "AB":
            if not name[s].startswith("US"):
                continue
            k = tot.setdefault(name[s], [0, 0])
            k[0] += 1
            if hits[s]:
                k[1] += 1
                print(name[s], os.path.basename(p), mp, s, len(hits[s]), hits[s][:4])
    for t, (n, b) in tot.items():
        print("%s: games %d, with an own spike/barrier on a former own line tile %d" % (t, n, b))


if __name__ == "__main__":
    main()
