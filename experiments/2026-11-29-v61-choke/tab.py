"""v61 choke build: per local game (DIR/*.rep, names <A>_<B>_<map>_<seed>.rep from run.sh) and seat: winner, win condition,
rounds, Ti collected r100/r200/end, connected Ti harvesters at r50..r500 (the top-7 study's analyze(), graphfeat flow),
first Ti harvester round, siege spikes by r200.  Usage: python3 -I tab.py DIR [DIR ...]"""
import glob
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-top7-study"))
from extract import analyze  # noqa: E402

RS = (50, 100, 150, 200, 250, 300, 400, 500)
print("game\tseat\tbot\twin\tcond\trounds\tTi100\tTi200\tTiEnd\tconn@" + ",".join(map(str, RS)) + "\tfirstTi\tsiege200")
for D in sys.argv[1:]:
    for p in sorted(glob.glob(os.path.join(D, "*.rep"))):
        g = os.path.basename(p)[:-4]
        a, b = g.split("_")[:2]
        try:
            res, N, sides = analyze(p)
        except Exception as e:  # noqa: BLE001
            print("%s\t-\tFAIL %s" % (g, e))
            continue
        for t, bot in (("A", a), ("B", b)):
            s = sides[t]
            fl = s["flow"]
            conn = ",".join(str((fl.get(r) or {}).get("conn_ti", "-")) for r in RS)
            print("\t".join(str(x) for x in (g, t, bot, res["winner"] == t, res["win_condition"], N,
                                             s["ti_coll_at"].get(100), s["ti_coll_at"].get(200), s["ti_coll_end"], conn,
                                             s["first_ti_harv_r"], (s.get("spike_class_by200") or {}).get("enemy_core", 0))))
