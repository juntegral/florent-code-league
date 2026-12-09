#!/usr/bin/env python3
"""Exactness check: the fast path against the official `fcode run`, game by game.

  python3 -I tools/fastrun/verify.py play [--set verify48] [--par 1] [--out-dir DIR]
      plays every game of the set with `fcode run` (cli) and with a warm worker (fast), per-turn state hashes on,
      and compares them (writes DIR/cli.jsonl, DIR/fast.jsonl).
  python3 -I tools/fastrun/verify.py compare A.jsonl B.jsonl
      compares two result files by key: winner, win condition, turn count, the whole engine result dict, final state
      hash, and (when both have them) the first turn whose state hash differs.

State hash: tools/fastrun/statehash.py (every replay update of every turn, BotOutput.exec_time_us excluded).
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common  # noqa: E402
from statehash import first_diff  # noqa: E402


def load(p):
    out = {}
    with open(p) as fh:
        for line in fh:
            r = json.loads(line)
            out[r["key"]] = r
    return out


def compare(a, b, label_a="A", label_b="B", verbose=True):
    keys = [k for k in a if k in b]
    same = diff = 0
    diffs = []
    for k in keys:
        x, y = a[k], b[k]
        fields = []
        for f in ("winner", "cond", "turns", "result", "hash"):
            if x.get(f) != y.get(f):
                fields.append(f)
        if not fields:
            same += 1
            continue
        diff += 1
        fd = None
        if x.get("turn_hashes") and y.get("turn_hashes"):
            fd = first_diff(x["turn_hashes"], y["turn_hashes"])
        d = {"map": x["map"], "seat": x["seat"], "seed": x["seed"], "fields": fields, "first_diff_turn": fd,
             label_a: [x.get("winner"), x.get("turns"), x.get("tle_us", 0) + x.get("tle_op", 0)],
             label_b: [y.get("winner"), y.get("turns"), y.get("tle_us", 0) + y.get("tle_op", 0)]}
        diffs.append(d)
    winner_flips = sum(1 for d in diffs if "winner" in d["fields"])
    if verbose:
        for d in diffs:
            print("DIFF", json.dumps(d))
    summ = {"compared": len(keys), "identical": same, "different": diff, "winner_differs": winner_flips,
            "only_in_" + label_a: len(set(a) - set(b)), "only_in_" + label_b: len(set(b) - set(a))}
    print(json.dumps(summ))
    return summ


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("play")
    p.add_argument("--set", default="verify48")
    p.add_argument("--par", type=int, default=1)
    p.add_argument("--us", default="bots/v16")
    p.add_argument("--opp", default="bots/v15")
    p.add_argument("--tle", type=int, default=10)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--only", choices=["cli", "fast"])
    c = sub.add_parser("compare")
    c.add_argument("a")
    c.add_argument("b")
    o = ap.parse_args()
    if o.cmd == "compare":
        compare(load(o.a), load(o.b), "a", "b")
        return
    from batch import run_jobs
    from bench import SETS
    maps, seeds = SETS[o.set]
    jobs = common.make_jobs(o.us, o.opp, maps, ["A", "B"], seeds, o.tle)
    os.makedirs(o.out_dir, exist_ok=True)
    for be in ("cli", "fast"):
        if o.only and be != o.only:
            continue
        rows = run_jobs(jobs, o.par, be, cache_path=None, use_cache=False, turn_hashes=True)
        with open(os.path.join(o.out_dir, be + ".jsonl"), "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        print(be, "done", len(rows), flush=True)
    if not o.only:
        compare(load(os.path.join(o.out_dir, "cli.jsonl")), load(os.path.join(o.out_dir, "fast.jsonl")), "cli", "fast")


if __name__ == "__main__":
    main()
