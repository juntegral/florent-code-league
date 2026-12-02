"""v125: print a seat-B order (extract_sched) up to a round: spawns, per builder its builds (kind, tile, round), first
and last step, and how many harvester / conveyor / spike / mine / sentinel / gunner / launcher / barrier builds.
  python3 -I show125.py REPLAY TEAM CAP"""
import os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v61-race"))
import extract_sched  # noqa: E402


def main():
    p, team, cap = sys.argv[1], sys.argv[2], int(sys.argv[3])
    s = extract_sched.extract(p, team)
    print("core", s["core"], "spawns", [tuple(x) for x in s["spawns"] if x[0] <= cap])
    for k in range(len(s["spawns"])):
        if s["spawns"][k][0] > cap:
            continue
        ops = [a for a in s["sched"].get(str(k), s["sched"].get(k, [])) if a[0] <= cap]
        c = Counter(a[2] for a in ops if a[1] == "b")
        mv = [a for a in ops if a[1] == "m"]
        print("b%d spawn r%d %s  moves %d last %s  builds %s" % (k, s["spawns"][k][0], tuple(s["spawns"][k][1:]), len(mv),
                                                              (mv[-1][0], mv[-1][2], mv[-1][3]) if mv else None, dict(c)))
        print("   " + " ".join("r%d:%s(%d,%d)%s" % (a[0], a[2][:4], a[3], a[4], (a[5] or "")[:1]) if a[1] == "b"
                               else "r%d:x(%d,%d)" % (a[0], a[2], a[3]) for a in ops if a[1] != "m"))


if __name__ == "__main__":
    main()
