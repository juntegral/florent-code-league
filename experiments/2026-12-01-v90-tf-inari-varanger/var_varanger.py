"""v90 varanger: hand variants of TF's newest seat order (TF wins the second tiebreak 27 v 25 harvesters by building three
harvesters on the 2x2 Voltium block beside (20,8) at r996/997/999; seat A coordinates, seat B is the point mirror
x' = 35 - x, y' = 35 - y).  The fourth tile (21,9) has walls to the east and south: it can only be built from (21,8)
or (20,9) before those get their harvesters.  Variant "four<k>": builder 4 ends its (8,1) pulse k rounds earlier,
walks the same path k rounds earlier and builds all four: (21,9) from (21,8), then (21,8) and (20,9) from (20,8), then
(20,8) from (20,7).  Scored vs an idle bot by (collected, live harvesters, stored) (eval90.Ev).
  python3 -I var_varanger.py BASE SCR TFDATA_A.py TFDATA_B.py [OUT_DATA.py VARIANT]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from eval90 import Ev, load  # noqa: E402

FLIP = {"north": "south", "south": "north", "east": "west", "west": "east", None: None}


def mirror_op(op, n=35):
    op = tuple(op)
    if op[0] == "m":
        return ("m", op[1], n - op[2], n - op[3])
    if op[0] == "d":
        return ("d", op[1], n - op[2], n - op[3])
    if op[0] == "b":
        return ("b", op[1], op[2], n - op[3], n - op[4], FLIP[op[5]])
    if op[0] in ("p", "q"):
        return (op[0], op[1], op[2], n - op[3], n - op[4]) + tuple(op[5:])
    raise ValueError(op)


def mirror_seat(seat, n=35):
    s = dict(seat)
    s["ops"] = {k: [mirror_op(o, n) for o in ops] for k, ops in seat["ops"].items()}
    s["spawns"] = [(r, n - x, n - y) for r, x, y in seat["spawns"]]
    return s


def four(seat, k):
    """seat A order: builder 4's tail rewritten (pulse end 975 - k, walk k earlier, four Voltium harvesters)."""
    s = dict(seat, ops={kk: list(v) for kk, v in seat["ops"].items()})
    ops = [tuple(o) for o in s["ops"][4]]
    i = [j for j, o in enumerate(ops) if o[0] == "p" and o[3:5] == (8, 1)][0]
    p = ops[i]
    walk = [o for o in ops[i + 1:] if o[0] == "m" and o[1] <= 995]
    assert walk[-1][2:] == (20, 8), walk[-1]
    new = ops[:i] + [(p[0], p[1], p[2] - k) + tuple(p[3:])] + [("m", o[1] - k) + tuple(o[2:]) for o in walk]
    t = walk[-1][1] - k  # arrival on (20,8)
    new += [("m", t + 1, 21, 8), ("b", t + 2, "harvester", 21, 9, None), ("m", t + 3, 20, 8),
            ("b", t + 4, "harvester", 21, 8, None), ("b", t + 5, "harvester", 20, 9, None), ("m", t + 6, 20, 7),
            ("b", t + 7, "harvester", 20, 8, None)]
    assert new[-1][1] <= 999, new[-1]
    s["ops"][4] = new
    s["src"] = "%s four%d" % (seat.get("src"), k)
    return s


VARIANTS = {"tf": lambda s: s}
for _k in range(3, 9):
    VARIANTS["four%d" % _k] = (lambda kk: (lambda s: four(s, kk)))(_k)

def death(seat, k, d):
    s = dict(seat, deaths=list(seat["deaths"]))
    s["deaths"][k] = s["deaths"][k] - d
    s["src"] = "%s death%d-%d" % (seat.get("src"), k, d)
    return s


for _d in (1, 2, 3):
    VARIANTS["d3m%d" % _d] = (lambda dd: (lambda s: death(s, 3, dd)))(_d)


def pulse_end(seat, k, d):
    """builder k's last pulse range ends d rounds later (d < 0: earlier); the death round moves with it when it was the end."""
    s = dict(seat, ops={kk: list(v) for kk, v in seat["ops"].items()}, deaths=list(seat["deaths"]))
    ops = [tuple(o) for o in s["ops"][k]]
    i = max(j for j, o in enumerate(ops) if o[0] in ("p", "q"))
    s["ops"][k] = ops[:i] + [ops[i][:2] + (ops[i][2] + d,) + ops[i][3:]] + ops[i + 1:]
    if s["deaths"][k] is not None and s["deaths"][k] == ops[i][2] + 1:
        s["deaths"][k] += d
    s["src"] = "%s pulse%d%+d" % (seat.get("src"), k, d)
    return s


for _d in (-3, -2, -1, 1, 2):
    VARIANTS["p3%+d" % _d] = (lambda dd: (lambda s: pulse_end(s, 3, dd)))(_d)


def extra_files(base):
    """DIE=1: the copy's mapcfg.py also sets race.die_now on varanger (as inari / oresund)."""
    if os.environ.get("DIE") != "1":
        return {}
    txt = open(os.path.join(base, "mapcfg.py")).read()
    return {"mapcfg.py": txt + '\nMAPCFG["varanger"] = dict(MAPCFG["varanger"], **{"race.die_now": True})\n'}


if __name__ == "__main__":
    base, scr, fa, fb = sys.argv[1:5]
    A = load(fa)["varanger"][(2, 2)]
    if len(sys.argv) > 6 and sys.argv[5] != "-":
        out, name = sys.argv[5], sys.argv[6]
        sa = VARIANTS[name](A)
        sb = mirror_seat(sa)
        with open(out, "w") as fo:
            fo.write("SCHEDS = %r\n" % ({"varanger": {(2, 2): sa, (32, 32): sb}},))
        print("wrote", out)
        sys.exit()
    B = load(fb)["varanger"][(32, 32)]
    print("mirror(A) == extracted B ops:", mirror_seat(A)["ops"] == {k: [tuple(o) for o in v] for k, v in B["ops"].items()})
    ev = Ev(base, scr, par=int(os.environ.get("PAR", "1")), extra=extra_files(base))
    names = sys.argv[7:] or list(VARIANTS)
    cands = []
    for n in names:
        sa = VARIANTS[n](A)
        cands += [("varanger", (2, 2), sa), ("varanger", (32, 32), mirror_seat(sa))]
    for (m, c, s), r in zip(cands, ev.run(cands)):
        print(s["src"], c, "us", r[0], "tb", r[2], flush=True)
