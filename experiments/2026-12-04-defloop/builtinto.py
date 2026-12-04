"""Our economy pieces (conveyor / harvester / splitter) placed r100-r600 and how they ended: killed beside an enemy spike
that already stood when we placed them (built into its reach), killed by a spike placed after them, or other.
  python3 -I builtinto.py REPLAY..."""
import collections
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def seat_of(p):
    b = os.path.basename(p)[:-4].split("_")
    return b[-1] if b[-1] in ("A", "B") else b[-3]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def main():
    tot = collections.Counter()
    for p in sys.argv[1:]:
        us = seat_of(p)
        them = "B" if us == "A" else "A"
        d = decode(p, with_entities=True)
        life = d["lifetimes"]
        spikes = [l for l in life if l["team"] == them and l["kind"] == "spike"]
        c = collections.Counter()
        scenes = []
        for l in life:
            if l["team"] != us or l["kind"] not in ("conveyor", "harvester", "splitter") or not (100 <= l["born"] < 600):
                continue
            c["placed"] += 1
            pos = (l["x"], l["y"])
            if l["died"] is None:
                c["alive"] += 1
                continue
            near = [s for s in spikes if cheb((s["x"], s["y"]), pos) == 1 and s["born"] <= l["died"]
                    and (s["died"] is None or s["died"] >= l["died"] - 1)]
            if not near:
                c["died_other"] += 1
                continue
            pre = [s for s in near if s["born"] <= l["born"]]
            if pre:
                c["into_reach"] += 1
                if len(scenes) < 3:
                    s = pre[0]
                    scenes.append("%s r%d-%d by spike (%d,%d) b%d" % (l["kind"], l["born"], l["died"], s["x"], s["y"], s["born"]) + " at %s" % (pos,))
            else:
                c["spike_after"] += 1
        tot.update(c)
        print("%-26s %s" % (os.path.basename(p), dict(c)))
        for s in scenes:
            print("     ", s)
    print("TOTAL", dict(tot))


main()
