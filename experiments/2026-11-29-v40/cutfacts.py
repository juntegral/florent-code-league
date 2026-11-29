"""v40 facts per local game (replay): for seat T, the enemy spikes born before r100 (born, Chebyshev to my core),
my first line losses to an enemy spike / turret / builder (round, kind, cause, Chebyshev to my core), r150 connected Ti
harvesters us/them (experiments/2026-11-29-v35b/ledger.py).
  python3 -I experiments/2026-11-29-v40/cutfacts.py REPLAY T [REPLAY T ...]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-29-v35b"))
import ledger  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-cut-count"))
import cutlib as CL  # noqa: E402


def facts(rep, S):
    ctx = CL.Ctx(rep)
    E = CL.other(S)
    core = ctx.core[S]
    cd = lambda x, y: min(CL.cheb((x, y), q) for q in core)
    ev = []
    for l in ctx.life:
        if l["team"] == S and l["kind"] in ("conveyor", "splitter", "harvester") and l["died"] is not None:
            c = ctx.cause(l["died"], l["id"], S, l["x"], l["y"])
            if c in ("spike", "builder", "turret"):
                ev.append((l["died"], l["kind"][:4], c, cd(l["x"], l["y"])))
    ev.sort()
    sp = sorted((l["born"], cd(l["x"], l["y"])) for l in ctx.life if l["team"] == E and l["kind"] == "spike" and l["born"] < 100)
    c = ledger.ledger(rep, S)["c150"]
    return ev, sp, c


if __name__ == "__main__":
    a = sys.argv[1:]
    for i in range(0, len(a), 2):
        ev, sp, c = facts(a[i], a[i + 1])
        print("%-28s T=%s cut1=%s c150=%s/%s losses<100=%d first=%s | espikes<100 %s" % (
            os.path.basename(a[i]), a[i + 1], ev[0][0] if ev else None, c[0], c[1],
            sum(1 for e in ev if e[0] < 100), ev[:3], sp[:6]))
