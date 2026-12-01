"""v87 arms: a copy of an upload folder (BASE) with MAPCFG["sognefjord"] overrides appended to its mapcfg.py.
  python3 -I mk87.py BASEDIR OUTROOT ARM ...        (ARM names from ARMS; OUTROOT/ARM is (re)made)
  python3 -I mk87.py --write ARM                    (append the arm's override to bots/v15/mapcfg.py, once)"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

ARMS = {
    "S2": {"lam.starve": (2, ())},
    "S3": {"lam.starve": (3, ())},
    "S2h": {"lam.starve": (2, ()), "lam.hold_all": ("throw_spike", "throw_spawn", "throw_lau", "raid", "raid_heal")},
    "S2r": {"lam.starve": (2, ()), "throw.raid": False},
    "R0": {"throw.raid": False},
}


def line(arm):
    return "\n# v87 arm %s (experiments/2026-12-01-v87-sognefjord-clankers/mk87.py)\nMAPCFG[\"sognefjord\"] = dict(MAPCFG[\"sognefjord\"], **%r)\n" % (
        arm, ARMS[arm])


if sys.argv[1] == "--write":
    p = os.path.join(ROOT, "bots", "v15", "mapcfg.py")
    s = open(p).read()
    assert "v87 arm" not in s
    open(p, "a").write(line(sys.argv[2]))
    print("wrote", sys.argv[2], ARMS[sys.argv[2]])
else:
    base, out = sys.argv[1], sys.argv[2]
    for arm in sys.argv[3:]:
        dst = os.path.join(out, arm)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(base, dst)
        open(os.path.join(dst, "mapcfg.py"), "a").write(line(arm))
        print(arm, ARMS[arm])
