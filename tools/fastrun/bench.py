#!/usr/bin/env python3
"""Throughput bench: a fixed game list played with one backend at a given parallelism; no cache.

  python3 -I tools/fastrun/bench.py --backend cli|fast [--par 4] [--set bench24|verify48] [--us bots/v16]
        [--opp bots/v15] [--out RUN.jsonl]

Prints wall time, games/min, mean/median per-game wall time, total turns and turns/s. Each row keeps the state hash,
so two bench runs are also an exactness comparison (tools/fastrun/verify.py --compare A.jsonl B.jsonl).
"""
import argparse
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
from batch import run_jobs  # noqa: E402

SETS = {
    # 6 maps of different size and symmetry x seeds 1-2 x both seats
    "bench24": (["dev/gen_mx_10x10", "dev/gen_my_16x16", "dev/gen_rot_20x20", "dev/dev_walls16", "dev/gen_mx_24x14",
                 "dev/gen_rot_12x20"], [1, 2]),
    # 8 maps x seeds 1-3 x both seats (exactness set)
    "verify48": (["dev/gen_mx_10x10", "dev/gen_my_16x16", "dev/gen_rot_20x20", "dev/dev_walls16", "dev/gen_mx_24x14",
                  "dev/gen_rot_12x20", "bank/b02_mx_12x8", "bank/b04_rot_22x22"], [1, 2, 3]),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="fast", choices=["fast", "cli"])
    ap.add_argument("--par", type=int, default=4)
    ap.add_argument("--set", default="bench24", choices=sorted(SETS))
    ap.add_argument("--us", default="bots/v16")
    ap.add_argument("--opp", default="bots/v15")
    ap.add_argument("--tle", type=int, default=10)
    ap.add_argument("--out")
    ap.add_argument("--turn-hashes", action="store_true")
    ap.add_argument("--pin", action="store_true")
    o = ap.parse_args()
    maps, seeds = SETS[o.set]
    jobs = common.make_jobs(o.us, o.opp, maps, ["A", "B"], seeds, o.tle)
    t0 = time.perf_counter()
    rows = run_jobs(jobs, o.par, o.backend, cache_path=None, use_cache=False, turn_hashes=o.turn_hashes,
                    pin=o.pin)
    wall = time.perf_counter() - t0
    ok = [r for r in rows if not r.get("fail")]
    per = [r["wall_s"] for r in ok]
    turns = sum(r["turns"] for r in ok)
    summ = {"backend": o.backend, "par": o.par, "pin": o.pin, "set": o.set, "us": o.us, "opp": o.opp, "games": len(rows),
            "failed": len(rows) - len(ok), "wall_s": round(wall, 1), "games_per_min": round(len(rows) / wall * 60, 2),
            "per_game_mean_s": round(statistics.mean(per), 2), "per_game_median_s": round(statistics.median(per), 2),
            "turns": turns, "turns_per_s": round(turns / wall, 1),
            "tle_games": sum(1 for r in ok if r["tle_us"] or r["tle_op"])}
    if o.out:
        with open(o.out, "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
