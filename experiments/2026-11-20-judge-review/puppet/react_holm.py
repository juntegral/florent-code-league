"""Re-run the judge's verdict rule (tools/replay/judge.py verdicts, Holm over every (cell, alt, metric)) on
experiments/2026-11-20-judge/rows.jsonl with the spike cell's local_guard and home_clear rows replaced by the
spike-reactive branches (react_branches.jsonl). Every other cell is left as the judge measured it (those are also
puppet-biased; replacing only these two can only make their Holm rank no worse than in a full re-run would be
'unverified').
  python3 -I react_holm.py > react_holm.out.txt"""
import json
import os
import sys

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import judge  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    rb = {}
    for l in open(os.path.join(HERE, "react_branches.jsonl")):
        o = json.loads(l)
        rb[(o["gid"], o["alt"])] = o
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments", "2026-11-20-judge", "rows.jsonl"))]
    orig = judge.verdicts(rows)
    new_rows = []
    rep = 0
    for r in rows:
        if r["cell"] == judge.SPIKE_CELL and r["alt"] in ("local_guard", "home_clear"):
            r = dict(r)
            r["base"] = rb[(r["gid"], "none")]["m"]
            r["alt_m"] = rb[(r["gid"], r["alt"])]["m"]
            rep += 1
        new_rows.append(r)
    new = judge.verdicts(new_rows)
    print("rows %d, replaced %d; tests %d" % (len(rows), rep, sum(len(v["metrics"]) for v in new)))
    for tag, res in (("judge puppet (recomputed)", orig), ("spike-reactive", new)):
        for v in res:
            if v["cell"] == judge.SPIKE_CELL and v["alt"] in ("local_guard", "home_clear"):
                m = v["metrics"]["losses"]
                print("%-26s %-11s verdict %-13s | losses mean %+.3f [%+.3f, %+.3f] p %.6f Holm p %.4f | why: %s" % (
                    tag, v["alt"], v["verdict"], m["mean"], m["lo"], m["hi"], m["p"], m["p_holm"], v["why"]))
        cnt = {}
        for v in res:
            cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
        print("%-26s verdict counts %s" % (tag, dict(sorted(cnt.items()))))


if __name__ == "__main__":
    main()
