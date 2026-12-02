#!/usr/bin/env python3
"""v75 -> ARM per cell over every paired seed in the given result files (Korean header for the build doc).
  python3 -I cells132.py ARM OUT.md RES.jsonl [RES.jsonl ...]"""
import json
import sys
from collections import defaultdict

arm, out = sys.argv[1], sys.argv[2]
R = {}
for f in sys.argv[3:]:
    for line in open(f):
        o = json.loads(line)
        R[(o["us"], o["opp"], o["map"], o["seat"], o["seed"])] = o
cells = defaultdict(lambda: defaultdict(dict))
for k, o in R.items():
    if k[0] in ("v75", arm):
        cells[k[1:4]][k[0]][k[4]] = o


def m(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def f(x):
    return "-" if x is None else "%.1f" % x


def g(x):
    return "-" if x is None else "%d" % x


rows = []
T = [0, 0, 0, 0, 0, 0, 0]
for c in sorted(cells):
    b, a = cells[c]["v75"], cells[c][arm]
    sd = sorted(set(a) & set(b))
    if not sd:
        continue
    B = [b[s] for s in sd]
    A = [a[s] for s in sd]
    lw = sum(1 for s in sd if a[s]["us_w"] and not b[s]["us_w"])
    wl = sum(1 for s in sd if b[s]["us_w"] and not a[s]["us_w"])
    same = sum(1 for s in sd if (a[s]["us_w"], a[s]["turns"], a[s]["us_ti"], a[s]["op_ti"]) ==
               (b[s]["us_w"], b[s]["turns"], b[s]["us_ti"], b[s]["op_ti"]))
    tb, ta = sum(o.get("tle", 0) or 0 for o in B), sum(o.get("tle", 0) or 0 for o in A)
    ex = sum(o.get("tb", 0) or 0 for o in A + B)
    for i, v in enumerate((len(sd), lw, wl, same, tb, ta, ex)):
        T[i] += v
    rows.append("| %s %s %s | %s | %d→%d | %d | %d | %d | %s→%s | %s→%s / %s→%s | %s | %s→%s / %s→%s | %d→%d |" % (
        c[0], c[1], c[2], ",".join(map(str, sd)), sum(o["us_w"] for o in B), sum(o["us_w"] for o in A), lw, wl, same,
        f(m([o.get("sp_n") for o in B])), f(m([o.get("sp_n") for o in A])),
        f(m([o["sp_alive"].get("300") for o in B])), f(m([o["sp_alive"].get("300") for o in A])),
        f(m([o["sp_alive"].get("500") for o in B])), f(m([o["sp_alive"].get("500") for o in A])),
        f(m([o.get("sp_heals") for o in A])),
        g(m([o["en_ti"].get("300") for o in B])), g(m([o["en_ti"].get("300") for o in A])),
        g(m([o["en_ti"].get("500") for o in B])), g(m([o["en_ti"].get("500") for o in A])), tb, ta))
hdr = ("| 상대 지도 자리 | 씨앗 | 우리 승 v75→%s | L→W | W→L | 판까지 같음 | 습격 가시 수 | 산 가시 r300 / r500 | %s 치유(=Ti) "
       "| 적 Ti 수집 r300 / r500 | 시간 초과 턴 v75→%s |\n|---|---|---|---|---|---|---|---|---|---|---|\n" % (arm, arm, arm))
tail = "\n\n합: 짝 %d, L→W %d, W→L %d, 판까지 같음 %d, 시간 초과 턴 v75 %d / %s %d, 예외(Traceback) %d\n" % (
    T[0], T[1], T[2], T[3], T[4], arm, T[5], T[6])
open(out, "w").write(hdr + "\n".join(rows) + tail)
print(hdr + "\n".join(rows) + tail)
