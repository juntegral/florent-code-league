#!/usr/bin/env python3
"""Cost of one change by stage (docs/change-process.md stages 1-6; rows before 2026-11-22 evening use the old 1-8), from ops/token_log.jsonl.

  python3 -I ops/stage_costs.py [LOOP or CHANGE]   (rows are grouped by "loop", else by "change")

Rows with a "change" and a "stage" field are summed per change and stage. Only agent tokens are logged (the main
session's own tokens are not measurable from here); the stage of the main session's own work is noted in the
change's row of docs/change-process.md instead. Weekly-usage percent is an estimate: 2026-11-22 the user reported 28%
for one day in which the logged agents used about 7.2M tokens, so 1% ~ 257k agent tokens (model, not exact).
"""
import collections
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NAMES = {1: "재료", 2: "먼저 세기", 3: "논증", 4: "독립 검토", 5: "짓기", 6: "서버", 7: "판정", 8: "되돌림"}
PER_PCT = 7196966 / 28.0


def main():
    want = sys.argv[1] if len(sys.argv) > 1 else None
    rows = [json.loads(x) for x in open(os.path.join(ROOT, "ops", "token_log.jsonl")) if x.strip()]
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        key = r.get("loop") or r.get("change")
        if key and r.get("stage"):
            by[key][int(r["stage"])].append(r)
    for ch in sorted(by):
        if want and ch != want:
            continue
        tot = 0
        print("change %s" % ch)
        for st in range(1, 9):
            rs = by[ch].get(st, [])
            n = sum(r.get("tokens", 0) for r in rs)
            tot += n
            print("  %d %-8s %9d  ~%4.1f%%  %s" % (st, NAMES[st], n, n / PER_PCT, ", ".join(
                "%s(%s)" % (r["agent"], r.get("model", "?")) for r in rs) or "-"))
        print("  total      %9d  ~%4.1f%% of weekly usage (estimate)" % (tot, tot / PER_PCT))


if __name__ == "__main__":
    main()
