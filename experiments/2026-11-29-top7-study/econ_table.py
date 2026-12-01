"""Economy shape per team from sides.jsonl: alive / connected Ti harvesters over time, chain layout, harvester placement.
Usage: python3 -I experiments/2026-11-29-top7-study/econ_table.py [sides.jsonl] [--vs-top]
hA@r = alive Ti harvesters, cT@r = connected Ti harvesters (graphfeat), inc = Ti collected per round over the window,
chains/entries/maxlen/deliv-per-conn at r200 (prot200 / flow.200), own% = share of Ti harvesters built by r200 with s < -0.25
(own half), dist = median Manhattan of those harvesters to own core centre, built = Ti harvesters built in the game,
bots = builders ever spawned."""
import collections
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
vs_top = "--vs-top" in sys.argv
rows = [json.loads(l) for l in open(args[0] if args else os.path.join(HERE, "sides.jsonl"))]


def med(L):
    L = [x for x in L if x is not None]
    return statistics.median(L) if L else None


def f(v):
    return "-" if v is None else ("%.1f" % v if isinstance(v, float) else str(v))


by = collections.defaultdict(list)
for r in rows:
    if vs_top and r["opp"] == "us":
        continue
    if r["team"] == "us" or r["opp"] != "us" or not vs_top:
        by[r["team"]].append(r)
hdr = ["n", "hA100", "hA200", "hA400", "hA600", "hA800", "cT100", "cT200", "cT400", "cT600", "cT800", "inc0-200", "inc200-400",
       "inc400-800", "chains", "entries", "maxlen", "dlv/c", "guards", "own%", "dist", "built", "bots"]
print("%-14s" % "team" + "".join("%9s" % h for h in hdr))
for team, L in sorted(by.items()):
    g = lambda k, r: (r.get("ti_harv_at") or {}).get(k)  # noqa: E731
    c = lambda k, r: ((r.get("flow") or {}).get(k) or {}).get("conn_ti")  # noqa: E731
    ti = lambda k, r: (r.get("ti_coll_at") or {}).get(k)  # noqa: E731
    long = [r for r in L if r["rounds"] >= 800]
    vals = [len(L)] + [med([g(k, r) for r in L if r["rounds"] > int(k)]) for k in ("100", "200", "400", "600", "800")] + \
        [med([c(k, r) for r in L if r["rounds"] > int(k)]) for k in ("100", "200", "400", "600", "800")] + \
        [med([ti("200", r) / 200.0 for r in L if r["rounds"] > 200]),
         med([(ti("400", r) - ti("200", r)) / 200.0 for r in L if r["rounds"] > 400]),
         med([(ti("800", r) - ti("400", r)) / 400.0 for r in long])]
    vals += [med([((r.get("flow") or {}).get("200") or {}).get("n_chains") for r in L]),
             med([(r.get("prot200") or {}).get("core_entries") for r in L]),
             med([((r.get("flow") or {}).get("200") or {}).get("max_chain_tiles") for r in L]),
             med([(((r.get("flow") or {}).get("200") or {}).get("deliv") or 0) / max(1, ((r.get("flow") or {}).get("200") or {}).get("conn") or 0)
                  for r in L if ((r.get("flow") or {}).get("200") or {}).get("conn")]),
             med([sum(((r.get("prot200") or {}).get("guards_near_deliv") or {}).values()) for r in L if r.get("prot200")]),
             med([100.0 * sum(1 for s in r["harv_s_by200"] if s < -0.25) / len(r["harv_s_by200"]) for r in L if r["harv_s_by200"]]),
             med([med(r["harv_core_dist_by200"]) for r in L if r["harv_core_dist_by200"]]),
             med([r["ti_harv_built"] for r in L]), med([len(r["bot_spawn_r"]) for r in L])]
    print("%-14s" % team + "".join("%9s" % f(v) for v in vals))
