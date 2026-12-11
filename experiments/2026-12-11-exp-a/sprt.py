#!/usr/bin/env python3
"""v75 gate: pentanomial GSPRT of US against OPP on side-swapped pairs over a folder of fresh generated maps.

  python3 -I experiments/2026-12-11-exp-a/sprt.py --us DIR --opp DIR --maps-dir DIR --out RES.jsonl
        [--nelo0 0 --nelo1 35 --alpha 0.05 --beta 0.05] [--par 4] [--order-seed 1] [--max-pairs 0] [--keep-replays DIR]

Unit = one map, US in seat A and in seat B (seed 1). Classes: HEAD points over the pair x 2 (LL, LD, WL/DD, WD, WW).
The LLR is harness/eval/gsprt.llr (Fishtest normalized Elo). Jobs go out in pairs in a shuffled map order (order-seed);
at the first crossing no new job is sent; pairs already running are finished and reported but the verdict is the
crossing. Games: one `fcode run ... --tle 10 --json --replay` per game (tools/fastrun play_cli). One JSON line per game in --out, a
summary line per pair on stdout, and a final summary (verdict, counts, score, nElo, TLE and traceback totals)."""
import argparse
import glob
import json
import os
import queue
import random
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "fastrun"))
import batch  # noqa: E402
import common  # noqa: E402
from harness.eval import gsprt  # noqa: E402


def pts(r):
    if r.get("fail"):
        return None
    if r["winner"] == r["seat"]:
        return 2
    if r["winner"] in ("A", "B"):
        return 0
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--us", required=True)
    ap.add_argument("--opp", required=True)
    ap.add_argument("--maps-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--nelo0", type=float, default=0.0)
    ap.add_argument("--nelo1", type=float, default=35.0)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--beta", type=float, default=0.05)
    ap.add_argument("--par", type=int, default=4)
    ap.add_argument("--order-seed", type=int, default=1)
    ap.add_argument("--max-pairs", type=int, default=0)
    ap.add_argument("--keep-replays")
    ap.add_argument("--no-stop", action="store_true", help="play all (max-pairs) maps; the verdict is still the first crossing")
    a = ap.parse_args()
    maps = sorted(glob.glob(os.path.join(a.maps_dir, "*.map26")))
    random.Random(a.order_seed).shuffle(maps)
    if a.max_pairs:
        maps = maps[:a.max_pairs]
    jobs = common.make_jobs(os.path.abspath(a.us), os.path.abspath(a.opp), maps, ["A", "B"], [1])
    lo, hi = gsprt.bounds(a.alpha, a.beta)
    todo = queue.Queue()
    for j in jobs:
        todo.put(j)
    stop = threading.Event()
    lock = threading.Lock()
    half = {}
    counts = [0] * 5
    state = {"llr": 0.0, "verdict": None, "at_pairs": None, "games": 0, "tle_us": 0, "tle_op": 0, "tb": 0, "fail": 0,
             "pairs": 0}
    fh = open(a.out, "a")
    if a.keep_replays:
        os.makedirs(a.keep_replays, exist_ok=True)

    def done(r):
        with lock:
            fh.write(json.dumps({k: v for k, v in r.items() if k != "result"}) + "\n")
            fh.flush()
            state["games"] += 1
            state["tle_us"] += r.get("tle_us", 0) or 0
            state["tle_op"] += r.get("tle_op", 0) or 0
            state["tb"] += r.get("tb", 0) or 0
            p = pts(r)
            if p is None:
                state["fail"] += 1
            m = r["map"]
            if m not in half:
                half[m] = p
                return
            q = half.pop(m)
            if p is None or q is None:
                return
            counts[p + q] += 1
            state["pairs"] += 1
            state["llr"] = gsprt.llr(counts, a.nelo0, a.nelo1)
            if state["verdict"] is None and (state["llr"] >= hi or state["llr"] <= lo):
                state["verdict"] = "H1" if state["llr"] >= hi else "H0"
                state["at_pairs"] = list(counts)
                if not a.no_stop:
                    stop.set()
            n = sum(counts)
            sc = sum(i * c for i, c in enumerate(counts)) / (4.0 * n)
            print("pair %4d %-40s %s  counts %s score %.3f llr %+.3f [%.2f, %.2f]%s" % (
                n, os.path.basename(m)[:40], p + q, counts, sc, state["llr"], lo, hi,
                (" VERDICT " + state["verdict"]) if state["verdict"] else ""), flush=True)

    def loop():
        # one `fcode run` process per game (tools/fastrun play_cli): warm workers ended games at turn 50 as "timeout"
        # after some dozens of games on fcode 2.7.0 (2026-12-11 baseline, 487 of 698 games)
        while not stop.is_set():
            try:
                j = todo.get_nowait()
            except queue.Empty:
                return
            r = batch.play_cli(j, a.keep_replays)
            if r.get("cond") == "timeout" and (r.get("turns") or 0) < 1000:
                r["fail"] = True
            done(r)

    ts = [threading.Thread(target=loop) for _ in range(a.par)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    fh.close()
    n = sum(counts)
    est = gsprt.estimate(counts) if n else None
    summ = {"verdict": state["verdict"] or "undecided", "counts_at_verdict": state["at_pairs"], "counts_all": counts,
            "llr": state["llr"], "bounds": [lo, hi], "pairs": n, "games": state["games"], "fail": state["fail"],
            "tle_us": state["tle_us"], "tle_op": state["tle_op"], "tb": state["tb"],
            "score": sum(i * c for i, c in enumerate(counts)) / (4.0 * n) if n else None, "estimate": est,
            "us": a.us, "opp": a.opp, "maps_dir": a.maps_dir, "nelo": [a.nelo0, a.nelo1]}
    print("SUMMARY " + json.dumps(summ))


if __name__ == "__main__":
    main()
