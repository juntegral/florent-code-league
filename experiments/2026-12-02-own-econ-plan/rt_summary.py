"""Summarise rt_eval.py result files: per file the mean Ti collected at r200 / r500 / r1000, wins, Tracebacks, TLE turns;
with two economy files (own-rt vs generic, each vs an idle bot) a per-map table of the end Ti.
  python3 -I rt_summary.py PREFIX      (reads PREFIX.<name>.jsonl)"""
import glob
import json
import os
import sys


def load(f):
    return [json.loads(x) for x in open(f) if x.strip()]


def main():
    pre = sys.argv[1]
    rows = {}
    for f in sorted(glob.glob(pre + ".*.jsonl")):
        name = f[len(pre) + 1:-6]
        rows[name] = load(f)
    for name, rs in rows.items():
        n = len(rs)
        ok = [r for r in rs if "c_end" in r]

        def mean(k):
            v = [r[k] for r in ok if k in r]
            return round(sum(v) / len(v)) if v else None
        tle = sum(sum((r.get("tle") or {}).values()) for r in ok)
        print("%-10s games %3d  c200 %6s  c500 %6s  c1000 %6s  harv %4s  wins %3d/%d  tb %d  tle %d  drops %d" % (
            name, n, mean("c200"), mean("c500"), mean("c_end"), mean("h_end"), sum(1 for r in ok if r.get("win")), n,
            sum(r.get("tb", 0) for r in rs), tle, sum(1 for r in ok if r.get("drop"))))
    if "eco_rt" in rows and "eco_gen" in rows:
        g = {(r["map"], r["seat"]): r for r in rows["eco_gen"]}
        print("\nmap seat: own-rt c200/c500/c1000 (harv) | generic c200/c500/c1000 (harv)")
        better = 0
        for r in rows["eco_rt"]:
            q = g.get((r["map"], r["seat"]))
            if not q:
                continue
            better += r.get("c_end", 0) > q.get("c_end", 0)
            print("%-22s %s  %6s/%6s/%6s (%2s) | %6s/%6s/%6s (%2s)" % (
                r["map"], r["seat"], r.get("c200"), r.get("c500"), r.get("c_end"), r.get("h_end"),
                q.get("c200"), q.get("c500"), q.get("c_end"), q.get("h_end")))
        print("own-rt ahead at r1000 on %d of %d map-seats" % (better, len(rows["eco_rt"])))


if __name__ == "__main__":
    main()
