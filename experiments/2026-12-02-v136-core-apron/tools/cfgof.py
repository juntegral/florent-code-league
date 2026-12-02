"""cfgof.py BOTDIR MAP CX CY KEY... : resolved setting values for a map seat, from mapid's MAPCFG composition (best effort)."""
import sys

sys.path.insert(0, sys.argv[1])
import params  # noqa: E402
from entries import V75, MARK  # noqa: E402
from mapcfg import MAPCFG  # noqa: E402

m, cx, cy = sys.argv[2], sys.argv[3], sys.argv[4]
sets = [V75, MARK]
if m in MAPCFG:
    sets.append(MAPCFG[m])
k = "%s@%s,%s" % (m, cx, cy)
if k in MAPCFG:
    sets.append(MAPCFG[k])
c = params.as_cfg(*sets)
for key in sys.argv[5:]:
    a, b = key.split(".", 1)
    print(key, c[a][b])
