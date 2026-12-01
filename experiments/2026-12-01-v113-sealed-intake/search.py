"""Random search of Ti-neutral order edits (cands.py edit strings) on one map and seat; plays each against an idle bot
(ev113.play, 2 games at a time) and appends one JSON line per candidate to OUT.
usage: python3 search.py BASE_UPLOAD SCR MAP SEAT N OUT [SEED]"""
import json, random, sys
from concurrent.futures import ThreadPoolExecutor
import cands
import ev113

base, scr, m, seat, n, out = sys.argv[1:7]
rnd = random.Random(int(sys.argv[7]) if len(sys.argv) > 7 else 1)
NORTH = [(1, 2), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7), (0, 8), (0, 9), (0, 10), (0, 11), (1, 11)]


def t(ts):
    return ";".join("%d,%d" % p for p in ts)


def gen_inari():
    """b0 (from r82, after its row-1 tiles) lays the first j north tiles in flow order; b1 (from r77 or r85) lays the rest
    in a random near/far order; optionally the core-end three in another order."""
    j = rnd.randint(3, 7)
    a = NORTH[:j]
    rest = NORTH[j:]
    mode = rnd.choice(["flow", "rev", "shuffle", "pair"])
    if mode == "rev":
        rest = rest[::-1]
    elif mode == "shuffle":
        rnd.shuffle(rest)
    elif mode == "pair":
        rest = sorted(rest, key=lambda p: (abs(p[1] - 7) + rnd.random() * 2))
    r1 = rnd.choice([77, 80, 85])
    return "r0@82:%s+r1@%d:%s" % (t(a), r1, t(rest))


def main():
    names = set()
    jobs = []
    while len(jobs) < int(n):
        nm = gen_inari() if m == "inari" else None
        if nm in names:
            continue
        names.add(nm)
        try:
            order, note = cands.make(m, seat, nm)
        except Exception as e:      # a plan with no path or a dropped build: not a candidate
            continue
        jobs.append((nm, order))
    f = open(out, "a")

    def one(j):
        nm, order = j
        r = ev113.play(base, scr, m, seat, order, "s%d" % (abs(hash(nm)) % 10 ** 9))
        r["cand"] = nm
        return r
    with ThreadPoolExecutor(2) as ex:
        for r in ex.map(one, jobs):
            f.write(json.dumps(r) + "\n")
            f.flush()


main()
