"""How defenders kill enemy sentinels aimed at their core (line reaches a core tile: 5 straight / 4 diagonal, R-TUR-02):
per sentinel, the defender's hits on its tile while it stood: builder attacks ('attack' events), sentinel/gunner shots
('fire' with the sentinel's tile as target), spike shots (a defender spike within Chebyshev 1 that fired), and heals the
defender put on its own core tiles during the sentinel's life. Question (2026-12-03): the local sentinel answer arms
(spike beside on any side tile; counter sentinel first) leave the kill share at ~30% and core-kill losses at 26-27 of
90; in tjorn B v75 three of four builders healed the core while one placed spikes. What do top teams spend on a
sentinel aimed at their core: hits, their own sentinel's shots, spikes, or core heals?
  python3 sentinel_kill_how.py --ours 'GLOB' DIR | --local DIR[,DIR]"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
from cut_recovery import games  # noqa: E402
from sentinel_answer import hits  # noqa: E402


def main():
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, na, nb, mp in games(sys.argv[1:]):
        g = Game(p)
        n = len(g.d["rounds"])
        cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
        name = {"A": na, "B": nb}
        place, gone = {}, {}
        for e in g.d["events"]:
            if e[1] == "place":
                place[e[2]] = e
            elif e[1] == "remove":
                gone[e[2]] = e[0]
        spikes = [q for q in place.values() if q[4] == "spike"]
        evs = [e for e in g.d["events"] if e[1] in ("fire", "attack", "heal")]
        for e in place.values():
            if e[4] != "sentinel":
                continue
            dfn = "B" if e[3] == "A" else "A"
            cx, cy = cores[dfn]
            if not hits(e[5], e[6], cx, cy):
                continue
            r0, r1 = e[0], gone.get(e[2], n)
            killed = r1 < n and g.removed_hp.get((r1, e[2]), 1) <= 0
            sx, sy = e[5], e[6]
            ctiles = {(cx + i, cy + j) for i in (0, 1) for j in (0, 1)}
            myspk = {(q[5], q[6]) for q in spikes if q[3] == dfn and max(abs(q[5] - sx), abs(q[6] - sy)) == 1
                     and q[0] < r1 and gone.get(q[2], n) > r0}
            c = collections.Counter()
            for v in evs:
                if not (r0 <= v[0] < r1):
                    continue
                if v[1] == "attack" and v[3] == dfn and (v[6], v[7]) == (sx, sy):
                    c["hit"] += 1
                elif v[1] == "fire" and v[2] == dfn:
                    if v[3] in ("sentinel", "gunner") and (v[6], v[7]) == (sx, sy):
                        c["turret"] += 1
                    elif v[3] == "spike" and (v[4], v[5]) in myspk:
                        c["spike"] += 1
                elif v[1] == "heal" and v[3] == dfn and (v[6], v[7]) in ctiles:
                    c["heal_core"] += 1
            d = agg[name[dfn]]
            d["n"].append(1)
            d["killed"].append(killed)
            for k in ("hit", "turret", "spike", "heal_core"):
                d[k].append(c[k])
                d["any_" + k].append(c[k] > 0)
    print("defender           n  killed%  per sentinel: builder_hits  turret_shots  spike_shots  core_heals   "
          "share with any: hits/turret/spike/heal")
    for t, d in sorted(agg.items(), key=lambda kv: -len(kv[1]["n"])):
        k = len(d["n"])
        print("%-16s %4d %7.0f %14.1f %13.1f %12.1f %11.1f      %s" % (
            t[:16], k, 100 * sum(d["killed"]) / k, sum(d["hit"]) / k, sum(d["turret"]) / k, sum(d["spike"]) / k,
            sum(d["heal_core"]) / k, " / ".join("%.0f%%" % (100 * sum(d["any_" + x]) / k)
                                                 for x in ("hit", "turret", "spike", "heal_core"))))


if __name__ == "__main__":
    main()
