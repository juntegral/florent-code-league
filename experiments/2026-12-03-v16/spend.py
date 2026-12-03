"""Where a team's titanium goes: per game, placements by kind (cost = base x the team's scale at that moment, rebuilt
from the team's own placements and removals: conveyor/splitter/barrier/mine +1%, harvester +5%, launcher/spike +10%,
builder/gunner/sentinel +20%, docs/florent-docs.md 1334), heals (1 Ti) and builder hits (2 Ti). Question
(2026-12-03): server v113 lets enemy spikes in its base live a median 125 rounds (top teams 21-57) and cannot pay the
side spike; what does it spend titanium on instead?
  python3 spend.py --ours 'GLOB' DIR | --local DIR[,DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402

BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20,
        "builder_bot": 30, "gunner": 20, "sentinel": 30}
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}


def main():
    agg = collections.defaultdict(lambda: collections.Counter())
    ng = collections.Counter()
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        name = {"A": na, "B": nb}
        scale = {"A": 100, "B": 100}
        kind_of = {}
        for e in g.d["events"]:
            if e[1] == "place" and e[4] in BASE:
                t = e[3]
                if e[0] > 0:
                    agg[name[t]][e[4]] += BASE[e[4]] * scale[t] // 100
                scale[t] += INC[e[4]]
                kind_of[e[2]] = (t, e[4])
            elif e[1] == "remove" and e[2] in kind_of:
                t, k = kind_of.pop(e[2])
                scale[t] -= INC[k]
            elif e[1] == "heal":
                agg[name[e[3]]]["heal"] += 1
            elif e[1] == "attack":
                agg[name[e[3]]]["hit"] += 2
        for s in "AB":
            ng[name[s]] += 1
    ks = ["harvester", "conveyor", "splitter", "spike", "mine", "barrier", "builder_bot", "sentinel", "gunner",
          "launcher", "heal", "hit"]
    print("team          games  Ti per game by use: " + " ".join("%9s" % k[:9] for k in ks) + "     total")
    for t, c in sorted(agg.items(), key=lambda kv: -ng[kv[0]]):
        n = ng[t]
        tot = sum(c.values()) / n
        print("%-16s %3d  %s  %8.0f" % (t[:16], n, " ".join("%9.0f" % (c[k] / n) for k in ks), tot))


if __name__ == "__main__":
    main()
