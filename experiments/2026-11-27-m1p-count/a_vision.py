"""M1' count, part H: the 18 (ㄱ) blocked cases (m1p_count.json part A) by place: squared distance of H to our core's 2 x 2 (doc:897 core vision
radius^2 36), with the stranded flag (cut_timing.json: arm last connected round before R) and the cost miss. Facts only.
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/a_vision.py > experiments/2026-11-27-m1p-count/a_vision.md"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MAT = os.path.join(HERE, "..", "2026-11-27-arg11-material")
sys.path.insert(0, MAT)
sys.path.insert(0, HERE)
import common27 as common  # noqa: E402
from m1p_count import core_tiles  # noqa: E402

A = json.load(open(os.path.join(HERE, "m1p_count.json")))["A"]
CT = {r["gid"]: r for r in json.load(open(os.path.join(HERE, "cut_timing.json")))}
print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-m1p-count/a_vision.py > experiments/2026-11-27-m1p-count/a_vision.md\n")
print("| game | opponent | map | H | d2 to core | in vision | conn at gate | stranded at R (arm last conn < R) | cost miss |")
print("|---|---|---|---|---|---|---|---|---|")
n = {}
for r in A:
    g = json.load(open(os.path.join(MAT, "runs_g", r["gid"] + ".json")))
    pp = g["pair"]
    path = os.path.join(common.WORK27, "g", r["gid"], pp["arm_run"] + ".replay26")
    us = 0 if g["seat"] == "A" else 1
    ct = core_tiles(path, us)
    H = tuple(r["H"])
    d2 = min((H[0] - a) ** 2 + (H[1] - b) ** 2 for a, b in ct)
    c = CT[r["gid"]]
    st = c["arm_last_conn"] is None or c["arm_last_conn"] < c["R"]
    vis = d2 <= 36
    print("| %s | %s | %s | %s | %d | %s | %s | %s | %s |" % (r["gid"][:8] + r["gid"][-2:], r["team"], r["map"], H, d2, vis, r["conn_gate"], st, r["cost_miss"]))
    k = (vis, r["conn_gate"])
    n.setdefault(k, [0, 0, 0])
    n[k][0] += 1
    n[k][1] += st
    n[k][2] += r["cost_miss"]
print("\n(in vision, conn at gate): [blocked, stranded at R, cost miss]:", {str(k): v for k, v in n.items()})
