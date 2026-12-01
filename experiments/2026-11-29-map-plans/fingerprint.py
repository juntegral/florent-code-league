"""Can the bot tell the 15 rotation maps apart at round 1?  Key = (engine W, H, pit, both core positions) as
bots/v15/eco_script.match uses (W, H, core, pit).  For keys shared by several maps, list the tiles nearest each core
(Chebyshev, engine coordinates) whose terrain differs, so a map switch can check one tile it sees.
Usage: python3 -I fingerprint.py > fingerprint.txt"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_mp import MAPS  # noqa: E402
from mapfeat import load  # noqa: E402
import mapcodec as mc  # noqa: E402

keys = collections.defaultdict(list)
info = {}
for n in MAPS:
    m, W, H, g = load(n)
    cores = tuple(sorted((c[1], c[2]) for c in m["cores"]))
    pit = (m["pit"]["axis"], m["pit"]["at"], m["pit"]["width"]) if m["pit"] else None
    keys[(W, H, pit, cores)].append(n)
    info[n] = (g, cores)
for k, ns in keys.items():
    print("%-12s W%d H%d pit %s cores %s" % ("+".join(ns), k[0], k[1], k[2], k[3]))
    if len(ns) > 1:
        a, b = ns[0], ns[1]
        ga, gb = info[a][0], info[b][0]
        for c in k[3]:
            diff = sorted((max(abs(x - c[0]), abs(y - c[1])), (x, y)) for (x, y) in ga if ga[(x, y)] != gb.get((x, y)))
            print("   near core %s: %s" % (c, ", ".join("%s d%d %s/%s" % (p, d, mc.CHAR[ga[p]], mc.CHAR[gb[p]]) for d, p in diff[:6])))
print("unique keys %d of %d maps" % (len(keys), len(MAPS)))
