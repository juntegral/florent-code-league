#!/usr/bin/env python3
"""v109 arms (docs/build-v109-raider-tempo-2026-12-01.md): a copy of an upload folder (BASE, built from bots/v15 with the
v109 code) with MAPCFG overrides appended to its mapcfg.py (mk103.py's method).
  python3 -I mk109.py BASEDIR OUTROOT ARM ...        (OUTROOT/ARM is (re)made)
  python3 -I mk109.py --write ARM ...                (append the arms' overrides to bots/v15/mapcfg.py)
Options (throwraid.py v109): hop (keep, land_min), avoid, nostall. T = TEMPO = all three.
  SA / SB / S   sognefjord seat A / B / both: the map's throw.raid entries (v98 siege, r12 every 30) + T
  SA3 / SB3 / S3   the same with the first raider at r3 (then every 30)
  HB           hallands B: v103 HB5 (walking siege, r8 every 30, keep 150) + T
  HBH          hallands B: HB5 + hop only;  HBA: HB5 + avoid + nostall only;  HBK: HB with hop keep 150 (HB lost the mirror)
  AN           andoya both seats: the v67 entries + hop + avoid"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
T = {"hop": (40, 6), "avoid": True, "nostall": True}
SOG_A = ((2, 11), (16, 15), (15, 15), ((19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14), (20, 15), (19, 14)))
SOG_B = ((32, 11), (19, 15), (20, 15), ((16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14), (15, 15), (16, 14)))
AND_A = ((2, 5), (10, 10), (9, 10), ((14, 10), (13, 10), (14, 8), (13, 12), (14, 11), (13, 8), (14, 9), (15, 10)))
AND_B = ((20, 5), (13, 10), (14, 10), ((9, 10), (10, 10), (9, 8), (10, 12), (9, 11), (10, 8), (9, 9), (8, 10)))
HB5 = {"E": (1, 1), "siege": (3, True, 4), "sched": (8, 30, 4), "keep": 150}


def o(e, **kw):
    return e + (dict(kw),)


ARMS = {
    "SA": ("sognefjord", {"throw.raid": (12, 30, 10, o(SOG_A, **T), SOG_B)}),
    "SB": ("sognefjord", {"throw.raid": (12, 30, 10, SOG_A, o(SOG_B, **T))}),
    "S": ("sognefjord", {"throw.raid": (12, 30, 10, o(SOG_A, **T), o(SOG_B, **T))}),
    "SA3": ("sognefjord", {"throw.raid": (12, 30, 10, o(SOG_A, sched=(3, 30, 10), **T), SOG_B)}),
    "SB3": ("sognefjord", {"throw.raid": (12, 30, 10, SOG_A, o(SOG_B, sched=(3, 30, 10), **T))}),
    "S3": ("sognefjord", {"throw.raid": (12, 30, 10, o(SOG_A, sched=(3, 30, 10), **T), o(SOG_B, sched=(3, 30, 10), **T))}),
    "HB": ("hallands", {"throw.raid": (8, 30, 4, ((28, 28), None, (27, 27), (), dict(HB5, **T)))}),
    "HBH": ("hallands", {"throw.raid": (8, 30, 4, ((28, 28), None, (27, 27), (), dict(HB5, hop=T["hop"])))}),
    "HBA": ("hallands", {"throw.raid": (8, 30, 4, ((28, 28), None, (27, 27), (), dict(HB5, avoid=True, nostall=True)))}),
    "HBK": ("hallands", {"throw.raid": (8, 30, 4, ((28, 28), None, (27, 27), (), dict(HB5, hop=(150, 6), avoid=True, nostall=True)))}),
    "AN": ("andoya", {"throw.raid": (40, 40, 10, o(AND_A, hop=T["hop"], avoid=True), o(AND_B, hop=T["hop"], avoid=True))}),
}


def lines(arms):
    out = []
    for a in arms:
        m, kv = ARMS[a]
        out.append("# v109 arm %s (experiments/2026-12-01-v109-raider-tempo/mk109.py)\n" % a)
        out.append("MAPCFG[%r] = dict(MAPCFG.get(%r, {}), **%r)\n" % (m, m, kv))
    return "".join(out)


def main():
    if sys.argv[1] == "--write":
        with open(os.path.join(ROOT, "bots", "v15", "mapcfg.py"), "a") as f:
            f.write(lines(sys.argv[2:]))
        return
    base, outroot = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        d = os.path.join(outroot, a)
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(base, d)
        with open(os.path.join(d, "mapcfg.py"), "a") as f:
            f.write("\n" + lines([a]))
        print(a, d)


if __name__ == "__main__":
    main()
