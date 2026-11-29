"""Decode the local v54 self-play games of localrun.sh (scratch dir) with the top-7 study's analyze() and print, per map
and seat: winner, win condition, rounds, Ti collected r100/r200/end, connected Ti harvesters r100/r200, first Ti harvester
round, siege spikes by r200, sentinels by r200.  Usage: python3 -I local_table.py > local_table.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common_mp import MAPS, ROOT  # noqa: E402
sys.path.insert(1, os.path.join(ROOT, "experiments", "2026-11-29-top7-study"))
from extract import analyze  # noqa: E402

G = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/mapplans_local"
print("map\tseat\twin\tcond\trounds\tTi@100\tTi@200\tTiEnd\tconn100\tconn200\tfirstTi\tsiege200\tsen200\tV@200")
for mp in MAPS:
    p = os.path.join(G, mp + ".replay26")
    if not os.path.isfile(p):
        print("%s\t-\tmissing" % mp)
        continue
    try:
        res, N, sides = analyze(p)
    except Exception as e:  # noqa: BLE001
        print("%s\t-\tFAIL %s" % (mp, e))
        continue
    for t in "AB":
        s = sides[t]
        fl = s["flow"]
        print("\t".join(str(x) for x in (mp, t, res["winner"] == t, res["win_condition"], N, s["ti_coll_at"].get(100),
                                         s["ti_coll_at"].get(200), s["ti_coll_end"], (fl.get(100) or {}).get("conn_ti"),
                                         (fl.get(200) or {}).get("conn_ti"), s["first_ti_harv_r"],
                                         (s.get("spike_class_by200") or {}).get("enemy_core", 0), s["sentinel"]["by200"],
                                         s["v_harv_at"].get(200))))
