#!/usr/bin/env python3
"""Review recounts from S5/scan5_games.jsonl only (no replay opened). Touch row = [born, died, d, vis, t0] (scan5.py):
t0 == born means one of our line buildings stood beside the spike when it was placed ("pre": the spike cut a line
that existed); t0 > born means our first line building beside it came after the spike ("into": we built into it).
  python3 -I experiments/2026-11-22-selection-5/review/recount.py"""
import collections
import json
import os
import statistics
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "..", "scan5_games.jsonl"))]
print("$ python3 -I experiments/2026-11-22-selection-5/review/recount.py")


def pop(name, X):
    return [(name, X)]


groups = []
for p in ("band", "top8"):
    P = [r for r in R if r["pop"] == p]
    groups += [(p + " all", P), (p + " v11+v4d", [r for r in P if r["tag"] in ("v11", "v4d")])]
print("\n== A. touch spikes by vision x (pre | into)")
print("%-16s %6s %6s %6s %6s | %8s %8s | %10s %10s" % ("group", "vis pre", "vis in", "out pre", "out in",
      "g outpre", "W outpre", "out pre d7+", "outpre died"))
for name, X in groups:
    c = collections.Counter()
    for r in X:
        for b, d, dist, v, t0 in r["touch"]:
            c[(v, t0 == b)] += 1
    gp = [r for r in X if any(not t[3] and t[4] == t[0] for t in r["touch"])]
    d7 = sum(1 for r in X for t in r["touch"] if not t[3] and t[4] == t[0] and t[2] >= 7)
    died = sum(1 for r in X for t in r["touch"] if not t[3] and t[4] == t[0] and t[1] is not None)
    print("%-16s %6d %6d %6d %6d | %8d %8d | %10d %10d" % (name, c[(1, True)], c[(1, False)], c[(0, True)], c[(0, False)],
          len(gp), sum(1 for r in gp if r["won"]), d7, died))
print("\n== B. won games with an out-of-vision 'pre' spike (the line.duel3 trigger's upper bound): per game")
for name, X in groups:
    for r in X:
        if not r["won"]:
            continue
        op = [t for t in r["touch"] if not t[3] and t[4] == t[0]]
        if op:
            print("  %-15s %-22s %-9s %-4s rounds %4d fire %s | out-pre spikes %d (born %s, d %s)" % (
                name, r["opp"], r["map"], r["tag"], r["rounds"], r["fire"], len(op), [t[0] for t in op], [t[2] for t in op]))
print("\n== C. out-of-vision 'pre' spikes per game, games that have one (upper bound on line.duel3 targets)")
for name, X in groups:
    n = [sum(1 for t in r["touch"] if not t[3] and t[4] == t[0]) for r in X]
    n = [k for k in n if k]
    if n:
        print("  %-16s games %3d median %s max %d sum %d" % (name, len(n), statistics.median(n), max(n), sum(n)))
print("\n== D. per opponent (v11+v4d): out pre / out into / out pre that died")
for p in ("band", "top8"):
    X = [r for r in R if r["pop"] == p and r["tag"] in ("v11", "v4d")]
    for o in sorted(set(r["opp"] for r in X)):
        Y = [r for r in X if r["opp"] == o]
        a = sum(1 for r in Y for t in r["touch"] if not t[3] and t[4] == t[0])
        b = sum(1 for r in Y for t in r["touch"] if not t[3] and t[4] != t[0])
        dd = sum(1 for r in Y for t in r["touch"] if not t[3] and t[4] == t[0] and t[1] is not None)
        print("  %-5s %-22s games %3d | out pre %4d | out into %4d | out pre died %3d" % (p, o, len(Y), a, b, dd))
print("EXIT lines: none")
