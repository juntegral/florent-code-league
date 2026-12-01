#!/usr/bin/env python3
"""Paired-seed table of run85.py results: per (map, seat, opponent) cell, NEW vs BASE on the same seeds — wins, mean
Ti collected at r200 and at the end (ours), games whose result flipped (L->W, W->L), rstar-hold marks by kind and the
games with a class change (rstar-cls), tracebacks and tle turns.
  python3 -I summ85.py RES.jsonl [NEW BASE]   (default v76 v75base)"""
import json
import sys

res = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
new, base = (sys.argv[2], sys.argv[3]) if len(sys.argv) > 3 else ("v76", "v75base")
by = {}
for g in res:
    if "map" not in g:
        print("ERR", g.get("tag"), g.get("out", "")[:120])
        continue
    by.setdefault((g["map"], g["us"], g["opp"]), {}).setdefault(g["bot"], {})[g["seed"]] = g
tot = {"n": 0, "wn": 0, "wb": 0, "lw": 0, "wl": 0, "tb": 0, "tle": 0, "hold": {}}
print("| 칸 | 시드 | %s 승 | %s 승 | 뒤집힘 L→W / W→L | r200 Ti %s / %s | 끝 Ti %s / %s | hold 표시 (%s) | 등급 바뀜 판 |" % (
    base, new, base, new, base, new, new))
print("|---|---|---|---|---|---|---|---|---|")
for k in sorted(by):
    d = by[k]
    if new not in d or base not in d:
        continue
    seeds = sorted(set(d[new]) & set(d[base]))
    if not seeds:
        continue
    N = [d[new][s] for s in seeds]
    Bs = [d[base][s] for s in seeds]
    wn = sum(g["win"] == "us" for g in N)
    wb = sum(g["win"] == "us" for g in Bs)
    lw = sum(1 for a, b in zip(N, Bs) if a["win"] == "us" and b["win"] != "us")
    wl = sum(1 for a, b in zip(N, Bs) if a["win"] != "us" and b["win"] == "us")
    m = lambda L, f: sum(f(g) for g in L) / len(L)  # noqa: E731
    hold = {}
    for g in N:
        for kk, v in g.get("hold", {}).items():
            hold[kk] = hold.get(kk, 0) + v
            tot["hold"][kk] = tot["hold"].get(kk, 0) + v
    cl = sum(1 for g in N if g.get("cls_n"))
    tb = sum(g.get("tb", 0) for g in N + Bs)
    tle = sum(g.get("tle", 0) for g in N + Bs)
    for x, v in (("n", len(seeds)), ("wn", wn), ("wb", wb), ("lw", lw), ("wl", wl), ("tb", tb), ("tle", tle)):
        tot[x] += v
    print("| %s %s %s | %d | %d | %d | %d / %d%s | %.0f / %.0f | %.0f / %.0f | %s | %d |" % (
        k[0], k[1], k[2], len(seeds), wb, wn, lw, wl, " **" if wl else "",
        m(Bs, lambda g: g["ti200"][0]), m(N, lambda g: g["ti200"][0]),
        m(Bs, lambda g: g["ti"][0]), m(N, lambda g: g["ti"][0]),
        ",".join("%s:%d" % kv for kv in sorted(hold.items())) or "-", cl))
print()
print("total pairs %d: %s wins %d, %s wins %d, L->W %d, W->L %d; tracebacks %d, tle %d; holds %s" % (
    tot["n"], base, tot["wb"], new, tot["wn"], tot["lw"], tot["wl"], tot["tb"], tot["tle"],
    ",".join("%s:%d" % kv for kv in sorted(tot["hold"].items()))))
