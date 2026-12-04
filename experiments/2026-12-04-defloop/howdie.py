"""Enemy spikes on our half that killed pieces of ours: how each ended (alive at the end / took damage from us / removed
with no damage = taken down by its owner) and how many of our pieces it killed, by whether our spike stood beside it.
  python3 -I howdie.py REPLAY..."""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
src = open(os.path.join(HERE, "spikelife.py")).read().replace("\nmain()\n", "\n")
g = {"__file__": os.path.join(HERE, "spikelife.py")}
exec(src, g)


def main():
    c = collections.Counter()
    k = collections.Counter()
    lives = collections.defaultdict(list)
    for p in ARGS:
        us = g["seat_of"](p)
        them = "B" if us == "A" else "A"
        d, rows = g["analyse"](p)
        dmg = collections.Counter()
        for e in d["events"]:
            if e[1] == "damage" and e[3] == them and e[4] == "spike":
                dmg[(e[5], e[6], e[0] // 1)] += 1
        for rw in rows:
            if rw["killed"] == 0:
                continue
            pos, b = rw["pos"], rw["born"]
            dd = rw["died"]
            took = sum(v for (x, y, r), v in dmg.items() if (x, y) == pos and b <= r <= (dd if dd is not None else 10 ** 6))
            ans = "answered" if rw["counterspikes"] else "unanswered"
            how = "alive_end" if dd is None else ("we_hit" if took else "owner_removed")
            c[(ans, how)] += 1
            k[(ans, how)] += rw["killed"]
            lives[(ans, how)].append(rw["life"])
            if "-v" in os.environ.get("HOWDIE", "") and how == "alive_end" and ans == "unanswered":
                print("   ", os.path.basename(p), pos, "b%d" % b, "dcore%d" % rw["dcore"], "killed%d" % rw["killed"], "heals%d" % rw["heals"])
    for key in sorted(c):
        ls = sorted(lives[key])
        print(key, "n=%d killed=%d life median %d" % (c[key], k[key], ls[len(ls) // 2]))


main()
