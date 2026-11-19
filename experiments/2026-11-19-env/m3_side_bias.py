"""M3: side bias (A vs B) in starter-vs-starter games, and the size of game-to-game noise.

3 dev maps x 24 seeds, --tle 10, 4 processes at once. The starter uses unseeded `random`
(m2_determinism.txt), so --seed here mostly labels independent repeats.
Run: python3 experiments/2026-11-19-env/m3_side_bias.py > experiments/2026-11-19-env/m3_side_bias.txt
"""
import json
import math
import statistics as st
from _lib import MAPS, run_many

SEEDS = list(range(1, 25))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


if __name__ == "__main__":
    jobs = [dict(a="starter", b="starter", mp=m, seed=s, tle=10) for m in MAPS for s in SEEDS]
    print(f"# M3 side bias. starter vs starter, --tle 10, seeds {SEEDS[0]}..{SEEDS[-1]}, 4 processes at once")
    recs = run_many(jobs, procs=4)
    out = {"maps": {}}
    tot_a = tot_n = 0
    for m in MAPS + ["ALL"]:
        rs = [r["result"] for r in recs if (m == "ALL" or r["map"] == m) and r["result"]]
        n = len(rs)
        a = sum(1 for x in rs if x["winner"] == "A")
        b = sum(1 for x in rs if x["winner"] == "B")
        lo, hi = wilson(a, n)
        cond = {}
        for x in rs:
            cond[x["win_condition"]] = cond.get(x["win_condition"], 0) + 1
        diff = [x["a_titanium_collected"] - x["b_titanium_collected"] for x in rs]
        coll = [x["a_titanium_collected"] for x in rs] + [x["b_titanium_collected"] for x in rs]
        zero = sum(1 for c in coll if c == 0)
        print(f"SUMMARY map={m} n={n} A_wins={a} B_wins={b} other={n - a - b} A_rate={a / n:.3f} wilson95=[{lo:.3f},{hi:.3f}] "
              f"win_conditions={json.dumps(cond, sort_keys=True)}")
        print(f"SUMMARY map={m} collected_A_minus_B mean={st.mean(diff):.0f} sd={st.pstdev(diff):.0f} | "
              f"collected per side mean={st.mean(coll):.0f} sd={st.pstdev(coll):.0f} min={min(coll)} max={max(coll)} sides_with_zero={zero}/{len(coll)}")
        out["maps"][m] = {"n": n, "A_wins": a, "B_wins": b, "A_rate": a / n, "wilson95": [lo, hi],
                          "win_conditions": cond, "diff_mean": st.mean(diff), "diff_sd": st.pstdev(diff),
                          "collected_mean": st.mean(coll), "collected_sd": st.pstdev(coll)}
    fails = sum(1 for r in recs if r["exit"] != 0)
    print(f"SUMMARY failed_commands={fails}")
    out["failed_commands"] = fails
    json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1, sort_keys=True)
