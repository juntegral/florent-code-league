"""M1' count, part I: the 18 (ㄱ) blocked cases, whether the BASE run's harvester was connected to the core (truth) just before the deciding spike
stood (r_place - 1; the definition of stranded.py), with the M1' gate flag (m1p_count.json A) and the cost miss. For the open question of 15 (A:
blocks on a harvester already cut in the base world). Facts only.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/a_place.py > experiments/2026-11-27-m1p-count/a_place.md"""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
from m1p_count import reach_series, conn  # noqa: E402

A = {r["gid"]: r for r in json.load(open(os.path.join(HERE, "m1p_count.json")))["A"]}
rows = json.load(open(os.path.join(MAT, "ga27.json")))
print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/a_place.py > experiments/2026-11-27-m1p-count/a_place.md\n")
print("| game | opponent | H | r_place | base conn at r_place-1 | M1' gate | cost miss |")
print("|---|---|---|---|---|---|---|")
C = Counter()
for row in rows:
    k = row["kill"]
    if not k or not row["death"]["blocked"]:
        continue
    g = json.load(open(os.path.join(MAT, "runs_g", row["gid"] + ".json")))
    assert g["map"] not in common.SEEN_FORBID
    base = os.path.join(common.WORK27, "g", row["gid"], g["pair"]["ref_run"] + ".replay26")
    rs = reach_series(base, row["seat"])
    H = (k[0], k[1])
    rp = k[5]
    cb = conn(rs, H, rp - 1)
    a = A[row["gid"]]
    print("| %s | %s | %s | %d | %s | %s | %s |" % (row["gid"][:8] + row["gid"][-2:], row["team"], H, rp, cb, a["conn_gate"], a["cost_miss"]))
    if a["conn_gate"]:
        C["kept"] += 1
        C["kept_cost_miss"] += a["cost_miss"]
        if cb:
            C["kept_conn_before"] += 1
            C["kept_conn_before_cost_miss"] += a["cost_miss"]
        else:
            C["kept_cut_before"] += 1
            C["kept_cut_before_cost_miss"] += a["cost_miss"]
print("\ncounts:", dict(C))
