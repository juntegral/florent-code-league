#!/usr/bin/env python3
"""Command line for the core.
  python3 -I harness/core/run_race.py race  --backend fake|h1|command --backend-config JSON|FILE --base SPEC
        --candidates FILE --budget TXT [--budget-screen TXT] [--config JSON|FILE] [--workers N] [--cluster-stats] --out DIR
  python3 -I harness/core/run_race.py score --backend ... --backend-config ... --race-dir DIR --a SPEC --b SPEC
        --budget TXT --n N [--workers N] [--cluster-stats] --out DIR
  python3 -I harness/core/run_race.py check --out DIR
Exit status 1 if the record check fails or the run raised."""
import os
import sys

if __package__ in (None, ""):
    _pkg = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.dirname(_pkg))
    import importlib
    sys.exit(importlib.import_module(os.path.basename(_pkg) + ".run_race").main())

import argparse
import json

from . import race, record


def _json_arg(v):
    if v is None:
        return {}
    if v.lstrip().startswith("{"):
        return json.loads(v)
    with open(v, encoding="utf-8") as f:
        return json.load(f)


def make_backend(kind, cfg):
    if kind == "fake":
        from .backends.fake import FakeBackend
        return FakeBackend(**cfg)
    if kind == "h1":
        from .backends.h1 import H1Backend
        return H1Backend(**cfg)
    if kind == "command":
        from .backends.command import CommandBackend
        return CommandBackend(cfg)
    raise SystemExit("unknown backend %r" % kind)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("race", "score"):
        p = sub.add_parser(name)
        p.add_argument("--backend", required=True)
        p.add_argument("--backend-config")
        p.add_argument("--budget", required=True)
        p.add_argument("--out", required=True)
        p.add_argument("--workers", type=int, help="concurrent pairs (only for a parallel-safe backend; otherwise 1)")
        p.add_argument("--cluster-stats", action="store_true", help="mean / SE over cluster means")
    pr = sub.choices["race"]
    pr.add_argument("--base", required=True)
    pr.add_argument("--candidates", required=True)
    pr.add_argument("--budget-screen")
    pr.add_argument("--metric", choices=("d", "m"), help="the deciding score (default d)")
    pr.add_argument("--config")
    ps = sub.choices["score"]
    ps.add_argument("--race-dir", required=True)
    ps.add_argument("--a", required=True)
    ps.add_argument("--b", required=True)
    ps.add_argument("--n", type=int, default=100)
    pc = sub.add_parser("check")
    pc.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    if a.cmd == "check":
        probs = record.check(a.out)
        for x in probs:
            print("PROBLEM", x)
        print("check: %d problem(s)" % len(probs))
        return 1 if probs else 0

    be = make_backend(a.backend, _json_arg(a.backend_config))
    if a.cmd == "race":
        cj = _json_arg(a.config)
        if a.workers is not None:
            cj["workers"] = a.workers
        if a.cluster_stats:
            cj["cluster_stats"] = True
        if a.metric is not None:
            cj["metric"] = a.metric
        cfg = race.RaceConfig(**cj)
        with open(a.candidates, encoding="utf-8") as f:
            cands = json.load(f)
        rec, rows = race.run_race(be, a.base, cands, a.budget, a.budget_screen, cfg)
        record.write(a.out, rec, rows)
        d = rec["decision"]
        print("DECISION %s chosen=%s code=%s line=%s" % (d["action"], d["chosen"], d["code"], d["rule_line"]))
        for r in rec["rounds"]:
            print("ROUND %s status=%s units=%d" % (r["phase"], r["status"], r["units"]["n"]))
            for t in r["table"]:
                print("  %s valid=%d mean=%s se=%s" % (t["cand"], t["valid"], t["mean"], t["se"]))
        print("LEDGER %s" % json.dumps(rec["ledger"]["spent"]))
        print("FLAGS %s" % rec["flags"])
        print("PREDICTIONS %s" % rec["predictions_scored"])
        probs = record.check(a.out)
        for x in probs:
            print("PROBLEM", x)
        print("check: %d problem(s)" % len(probs))
        return 1 if probs else 0
    _, rows = record.read(a.race_dir)
    used = {r["unit"] for r in rows}
    res, srows = race.score(be, a.a, a.b, a.budget, a.n, used, a.cluster_stats, a.workers or 1)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "score.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    with open(os.path.join(a.out, "score_pairs.jsonl"), "w", encoding="utf-8") as f:
        for r in srows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("SCORE %s" % json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
