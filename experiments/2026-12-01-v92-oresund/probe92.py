"""v92 probe: the oresund TF order (race_sched_v83) and its tail variants vs an idle bot, seat A and B.
  python3 -I probe92.py BASE SCR [names...]   (prints the tuple and the last 12 rounds of each)"""
import copy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ev92 import Ev, load  # noqa: E402
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BASE = load(os.path.join(ROOT, "bots", "v15", "race_sched_v83.py"))


def pulse(seat, s=None, e=None):
    st = copy.deepcopy(seat)
    for b, ops in st["ops"].items():
        for i, a in enumerate(ops):
            if a[0] == "p":
                ops[i] = ("p", s or a[1], e or a[2], a[3], a[4])
    return st


VARS = {
    "base": lambda s: s,
    "e994": lambda s: pulse(s, e=994),
    "e995": lambda s: pulse(s, e=995),
    "s229": lambda s: pulse(s, s=229),
    "s228": lambda s: pulse(s, s=228),
}

if __name__ == "__main__":
    base, scr = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or list(VARS)
    ev = Ev(base, scr, par=4)
    cands = [(core, VARS[n](seat), None, 1, 12) for n in names for core, seat in sorted(BASE.items())]
    res = ev.run(cands)
    for (core, *_), n, r in zip(cands, [n for n in names for _ in BASE], res):
        print(n, core, "us", r[0], "tb", r[2], "w", r[3])
        print("   ", " ".join("%d:%d/%d/%d" % (i, *t) for i, t in r[4]))
