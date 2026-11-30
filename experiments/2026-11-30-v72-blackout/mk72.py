"""Builds the v72 arm folders under UP (made by experiments/2026-11-29-v37/mkup.py --src bots/v15) with mkarm.py:
  clxb    = clxt + its anti-turret answer by spikes (its gunners / counter-sentinels are refused by the proxy's controller,
            so the base answer never built anything) and no probing of my hidden mines before a step (mines.detect off: server
            v46+ vs Clankers / Coreflood, 69 of our mines stepped on, 72 mine damage events of any kind; minefate.py); on the four maps
  NAME    = v65 + cfg72.ARMS[NAME]
  NAMEnv  = NAME + the no-squad device (strike.depart_volt 1e6, strike.finish / tl.plan off) on senja / samso / hallands
  python3 -I mk72.py UP NAME [NAME ...]   (v65nv and clxb are always built)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cfg72  # noqa: E402
MK = os.path.join(HERE, "..", "2026-11-30-v71-midmaps", "mkarm.py")
up = sys.argv[1]
NV = {"strike.finish": False, "tl.plan": False, "strike.depart_volt": 1000000}
CB = {"defense.anti_turret": "spike", "defense.rush_ammo": 1000000, "defense.sentinel_first": False, "mines.detect": False}
DEV = ("senja", "samso", "hallands")


def mk(name, base, pairs):
    a = [sys.executable, "-I", MK, up, name, base]
    for m, ov in pairs:
        a += [m, json.dumps(ov)]
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL)


mk("clxb", "clxt", [(m, CB) for m in ("samso", "senja", "hallands", "gotland")])
mk("v65nv", "v65", [(m, NV) for m in DEV])
for n in sys.argv[2:]:
    pairs = list(cfg72.ARMS[n].items())
    mk(n, "v65", pairs)
    mk(n + "nv", "v65", pairs + [(m, NV) for m in DEV])
print("ok", sys.argv[2:])
