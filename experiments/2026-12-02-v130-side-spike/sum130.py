#!/usr/bin/env python3
"""Paired summary of run130.py results (us = our seat).  python3 -I sum130.py RES.jsonl [RES...] --arm SS [--base v75]
Per cell (opponent, map, seat): pairs, our wins base -> arm, L->W, W->L, games identical (same condition, turns, Ti both),
games where the arm built a side spike, the posted episodes (count / rounds held / enemy builder dead / enemy spike dead,
summed over the pairs, base -> arm), enemy heals, our heals, our spikes beside, our lines lost beside S, Ti collected
r200 (mean), tracebacks, TLE turns, puppet errors."""
import json
import sys
from collections import defaultdict

args = sys.argv[1:]
ARM = args[args.index("--arm") + 1]
BASE = args[args.index("--base") + 1] if "--base" in args else "v75"
files = [a for a in args if a.endswith(".jsonl")]
res = {}
for f in files:
    for l in open(f):
        d = json.loads(l)
        res[(d["us"], d["opp"], d["map"], d["seat"], int(d["seed"]))] = d
cells = defaultdict(list)
for (us, opp, m, seat, sd), d in res.items():
    if us == ARM and (BASE, opp, m, seat, sd) in res:
        cells[(opp, m, seat)].append((res[(BASE, opp, m, seat, sd)], d))


def s(v, k):
    return sum(x.get(k) or 0 for x in v)


print("| 상대 · 지도 · 자리 | 짝 | 승 바탕→팔 | L→W | W→L | 같은 판 | 켜짐(build) | 꼴 수 | 버틴 라운드 | 적 일꾼 죽음 | 적 가시 죽음 | "
      "적 치유 | 우리 치유 | 우리 곁 가시 | 곁 줄 잃음 | Ti r200 | 예외/시간초과/인형오류 |")
print("|" + "---|" * 17)
tot = defaultdict(int)
for k in sorted(cells):
    v = cells[k]
    b = [x[0] for x in v]
    a = [x[1] for x in v]
    lw = sum(1 for x, y in v if not x.get("us_w") and y.get("us_w"))
    wl = sum(1 for x, y in v if x.get("us_w") and not y.get("us_w"))
    same = sum(1 for x, y in v if (x.get("cond"), x.get("turns"), x.get("us_ti"), x.get("op_ti")) ==
               (y.get("cond"), y.get("turns"), y.get("us_ti"), y.get("op_ti")))
    fired = sum(1 for y in a if (y.get("mk") or {}).get("side.spike build"))
    n = len(v)
    err = "%d/%d/%d" % (s(a, "tb") + s(b, "tb"), s(a, "tle") + s(b, "tle"), s(a, "pup_err") + s(b, "pup_err"))
    t2 = [x.get("ti200") for x in b if x.get("ti200") is not None]
    t2a = [x.get("ti200") for x in a if x.get("ti200") is not None]
    print("| %s %s %s | %d | %d→%d | %d | %d | %d | %d | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %d→%d | %s→%s | %s |" % (
        k[0], k[1], k[2], n, sum(1 for x in b if x.get("us_w")), sum(1 for x in a if x.get("us_w")), lw, wl, same, fired,
        s(b, "ep_n"), s(a, "ep_n"), s(b, "ep_len"), s(a, "ep_len"), s(b, "ep_bdead"), s(a, "ep_bdead"),
        s(b, "ep_sdead"), s(a, "ep_sdead"), s(b, "ep_heals"), s(a, "ep_heals"), s(b, "ep_oheals"), s(a, "ep_oheals"),
        s(b, "ep_osp"), s(a, "ep_osp"), s(b, "ep_lostc"), s(a, "ep_lostc"),
        int(sum(t2) / len(t2)) if t2 else "-", int(sum(t2a) / len(t2a)) if t2a else "-", err))
    for kk, vv in (("n", n), ("lw", lw), ("wl", wl), ("same", same), ("fired", fired)):
        tot[kk] += vv
print("\n합: 짝 %(n)d, L→W %(lw)d, W→L %(wl)d, 같은 판 %(same)d, 켜진 판 %(fired)d" % tot)
