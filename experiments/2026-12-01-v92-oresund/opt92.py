"""v92 oresund: random multi-mutation search around TF's order (race_sched_v83, unchanged in TF's v69-era games).
Unlike opt2/opt3 (one mutation at a time, objective (collected, stored)), each candidate carries 2-4 mutations at once
and the objective is the whole tiebreak tuple (collected, harvesters, stored), lexicographic. Seat A only (seat B is
the mirror; checked after). Mutations: one op -2..+1 rounds (non-decreasing kept), a builder's suffix from op i
-2..+2, a spawn round -2..+3, a death -2..+2, the pulse start -2..+2.
  python3 -I opt92.py BASE SCR OUT.jsonl N [SEED]"""
import copy, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ev92 import Ev, load  # noqa: E402
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CORE = (3, 9)
TF = load(os.path.join(ROOT, "bots", "v15", "race_sched_v83.py"))[CORE]


def ok(ops):
    rs = [a[1] for a in ops]
    return all(x <= y for x, y in zip(rs, rs[1:])) and all(x >= 0 for x in rs)


def mutate(seat, rng):
    st = copy.deepcopy(seat)
    kind = rng.choice(["op", "op", "suffix", "spawn", "death", "pstart"])
    b = rng.choice(sorted(st["ops"]))
    ops = st["ops"][b]
    if kind == "op":
        i = rng.randrange(len(ops))
        if ops[i][0] == "p":
            return st, None
        d = rng.choice([-2, -1, 1])
        new = list(ops)
        a = list(new[i]); a[1] += d; new[i] = tuple(a)
        if not ok(new):
            return st, None
        st["ops"][b] = new
        return st, "op b%d #%d %+d" % (b, i, d)
    if kind == "suffix":
        i = rng.randrange(len(ops))
        d = rng.choice([-2, -1, 1, 2])
        new = [tuple([a[0], a[1] + d] + list(a[2:])) if j >= i and a[0] != "p" else a for j, a in enumerate(ops)]
        if not ok([a for a in new if a[0] != "p"]):
            return st, None
        st["ops"][b] = new
        return st, "suffix b%d #%d %+d" % (b, i, d)
    if kind == "spawn":
        d = rng.choice([-2, -1, 1, 2, 3])
        sp = list(st["spawns"])
        r, x, y = sp[b]
        if r + d < 0:
            return st, None
        sp[b] = (r + d, x, y)
        st["spawns"] = sp
        return st, "spawn b%d %+d" % (b, d)
    if kind == "death":
        if st["deaths"][b] is None:
            return st, None
        d = rng.choice([-2, -1, 1, 2])
        de = list(st["deaths"]); de[b] += d
        st["deaths"] = de
        return st, "death b%d %+d" % (b, d)
    for bb, oo in st["ops"].items():
        for j, a in enumerate(oo):
            if a[0] == "p":
                d = rng.choice([-2, -1, 1, 2])
                oo[j] = ("p", a[1] + d, a[2], a[3], a[4])
                return st, "pstart %+d" % d
    return st, None


if __name__ == "__main__":
    base, scr, out, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    rng = random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 92)
    cands = []
    while len(cands) < n:
        st, tags = TF, []
        for _ in range(rng.choice([2, 3, 4])):
            st2, t = mutate(st, rng)
            if t:
                st, tags = st2, tags + [t]
        if len(tags) >= 2:
            cands.append((tags, st))
    ev = Ev(base, scr, par=4)
    res = ev.run([(CORE, st, None, 1, 0) for _, st in cands])
    with open(out, "w") as f:
        for (tags, st), r in zip(cands, res):
            f.write(json.dumps({"tags": tags, "us": r[0], "tb": r[2], "seat": repr(st)}) + "\n")
    best = sorted(zip(cands, res), key=lambda z: z[1][0], reverse=True)[:8]
    for (tags, _), r in best:
        print(r[0], r[2], tags)
