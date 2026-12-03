"""What hits a core in the games where it dies: per losing side, the shots on its core tiles by shooter kind (fire
events whose target is a core tile, and builder 'attack' events), the number of distinct enemy sentinels that shot it,
the round of the first shot and the death round. Question (2026-12-03): the sentinel answer fix (spike on any tile
beside an enemy sentinel) raised the answered share 9% -> 25% locally but core-kill losses stayed 26 -> 27; what kills
our core in the local set, and how long between the first shot and the death?
  python3 core_killer.py --ours 'GLOB' DIR | --local DIR[,DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g.d["rounds"])
        last = g.d["rounds"][n - 1]
        name = {"A": na, "B": nb}
        for c in g.d["header"]["cores"]:
            t = c["team"]
            if last[t].get("core_hp", 1) > 0:
                continue
            cx, cy = c["pos"]
            tiles = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
            kinds = collections.Counter()
            sents = set()
            first = None
            for e in g.d["events"]:
                if e[1] == "fire" and e[2] != t and (e[6], e[7]) in tiles:
                    kinds[e[3]] += 1
                    if e[3] == "sentinel":
                        sents.add((e[4], e[5]))
                    first = e[0] if first is None else first
                elif e[1] == "attack" and e[3] != t and (e[6], e[7]) in tiles:
                    kinds["builder"] += 1
                    first = e[0] if first is None else first
            d = agg[name[t]]
            d["n"].append(1)
            d["death"].append(n - 1)
            d["first"].append(first if first is not None else n - 1)
            d["nsent"].append(len(sents))
            for k, v in kinds.items():
                d["k_" + k].append(v)
            d["games"].append("%s %s r%d first=%s sent=%d %s" % (os.path.basename(p)[:-4], mp, n - 1, first, len(sents),
                                                                  dict(kinds)))

    def med(v):
        v = sorted(v)
        return v[len(v) // 2] if v else -1
    print("killed side       n  death_med  first_shot_med  shots_to_death_rounds_med  sentinels_med  shots: sentinel/gunner/builder per game")
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1]["n"])):
        k = len(d["n"])
        print("%-16s %3d %10d %15d %26d %14d   %s" % (
            t[:16], k, med(d["death"]), med(d["first"]), med([a - b for a, b in zip(d["death"], d["first"])]),
            med(d["nsent"]), " / ".join("%.0f" % (sum(d["k_" + x]) / k) for x in ("sentinel", "gunner", "builder"))))
    if "-v" in sys.argv:
        for t, d in agg.items():
            for s in d["games"]:
                print(t, s)


if __name__ == "__main__":
    main()
