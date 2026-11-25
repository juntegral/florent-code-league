#!/usr/bin/env python3
"""Lever count 3, step 3: tables from lever3_rows.jsonl -> lever3.md (no verdicts). Usage: python3 -I lever3_tables.py"""
import json
import os
import statistics as S
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "lever3_rows.jsonl"))]
games = defaultdict(dict)
for r in rows:
    games[(r["match_id"], r["game"])][r["side"]] = r
OTH = {"A": "B", "B": "A"}


def sides(group):
    for (m, g), d in games.items():
        for s in ("A", "B"):
            r = d[s]
            if group == "a" and not r["is_us"] or r["group"] != ("a" if group == "a" else "b"):
                continue
            yield r, d[OTH[s]]


def val(r, R, key):
    x = r["R"].get(str(R))
    if x is None:
        return None
    if key == "terr":
        return x["terr_us"]
    if key == "terr_other":
        return x["terr_them"]
    return x[key]


def ratio(r, o, R, key):
    if key == "terr":
        a, b = val(r, R, "terr"), val(r, R, "terr_other")
    else:
        a, b = val(r, R, key), val(o, R, key)
    if a is None or b is None:
        return None
    return (a + 0.5) / (b + 0.5)


def bin3(x):
    return 0 if x < 0.8 else (1 if x <= 1.25 else 2)


def cell(w, n):
    return "%d/%d (%s)" % (w, n, "-" if n == 0 else "%.0f%%" % (100.0 * w / n))


def med(xs):
    xs = [x for x in xs if x is not None]
    return "-" if not xs else ("%.1f" % S.median(xs))


def quart(xs):
    xs = sorted(x for x in xs if x is not None)
    if len(xs) < 4:
        return "-"
    q = S.quantiles(xs, n=4)
    return "%.0f / %.0f / %.0f" % (q[0], q[1], q[2])


out = []
P = out.append
P("# 레버 셈 3: 하베스터가 왜 티타늄 납품이 되지 않나 (판정 없음, 셈만)\n")
P("정의는 `tools/replay/graphfeat.py` 독스트링과 `lever3.py` 독스트링을 따른다. 비율 = (쪽 값+0.5)/(상대 값+0.5), 영역 점유는 (우리 영역+0.5)/(상대 영역+0.5), 칸은 `이긴 쪽 수/쪽 수 (%)`. (a) = 우리 쪽만, (b) = 상위10끼리 두 쪽 모두.\n")
GN = {"a": "(a) 우리 vs 상위10", "b": "(b) 상위10 vs 상위10"}
KEYS = [("connected_ti", "connected_ti"), ("connected", "connected"), ("harvesters", "harvesters"), ("territory", "terr")]

P("## 1. 구간표 (비율 <0.8 / 0.8–1.25 / >1.25 → 이김/쪽)\n")
P("| 묶음 | 상태 | R | <0.8 | 0.8–1.25 | >1.25 |\n|---|---|---|---|---|---|")
for g in ("a", "b"):
    for nm, k in KEYS:
        for R in (100, 150):
            b = [[0, 0] for _ in range(3)]
            for r, o in sides(g):
                x = ratio(r, o, R, k)
                if x is None:
                    continue
                i = bin3(x)
                b[i][1] += 1
                b[i][0] += r["won"]
            P("| %s | %s | %d | %s | %s | %s |" % (GN[g], nm, R, *[cell(*c) for c in b]))
P("")

REASONS = ("voltium", "cut", "leak", "isolated", "other")
P("## 2. 변환: 하베스터 비율 ≥1.25인 쪽에서\n")
for R in (100, 150):
    P("### R=%d\n" % R)
    P("2a. connected_ti 비율 분포 (같은 쪽의 하베스터 비율 ≥1.25)\n")
    P("| 묶음 | 쪽 수 | <0.5 | 0.5–0.8 | 0.8–1.25 | >1.25 | 중앙값 | 이김 |\n|---|---|---|---|---|---|---|---|")
    det = {}
    for g in ("a", "b"):
        sel = []
        for r, o in sides(g):
            hr = ratio(r, o, R, "harvesters")
            cr = ratio(r, o, R, "connected_ti")
            if hr is None or cr is None or hr < 1.25:
                continue
            sel.append((r, o, cr))
        det[g] = sel
        c = [0, 0, 0, 0]
        for _, _, cr in sel:
            c[0 if cr < 0.5 else 1 if cr < 0.8 else 2 if cr <= 1.25 else 3] += 1
        n = len(sel)
        P("| %s | %d | %s | %s | %s | %s | %s | %s |" % (GN[g], n, *["%d (%.0f%%)" % (x, 100.0 * x / n) if n else "-" for x in c],
                                                      med([cr for _, _, cr in sel]), cell(sum(r["won"] for r, _, _ in sel), n)))
    P("\n2b. 하베스터 대비 비납품 이유 (그 쪽들의 합계; 하베스터 = connected_ti + 아래 다섯)\n")
    P("| 묶음 | 하베스터 합 | connected_ti | voltium | cut | leak | isolated | other | 쪽당 중앙 비납품 비율 |\n|---|---|---|---|---|---|---|---|---|")
    for g in ("a", "b"):
        sel = det[g]
        H = sum(r["R"][str(R)]["harvesters"] for r, _, _ in sel)
        T = sum(r["R"][str(R)]["connected_ti"] for r, _, _ in sel)
        rs = {k: sum(r["R"][str(R)]["reasons"][k] for r, _, _ in sel) for k in REASONS}
        assert H == T + sum(rs.values()), (g, R, H, T, rs)
        nd = [1 - r["R"][str(R)]["connected_ti"] / r["R"][str(R)]["harvesters"] for r, _, _ in sel if r["R"][str(R)]["harvesters"]]
        pc = lambda x: "%d (%.0f%%)" % (x, 100.0 * x / H) if H else "-"  # noqa: E731
        P("| %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (GN[g], H, pc(T), *[pc(rs[k]) for k in REASONS],
                                                           "-" if not nd else "%.2f" % S.median(nd)))
    P("\n2c. 같은 쪽들의 연결 구조 (쪽당 중앙값)\n")
    P("| 묶음 | 사슬 수 | 사슬당 타일(전체 사슬 중앙) | cut 타일 수 | 적 스파이크 사거리 안 cut 타일 | 누출 있는 하베스터 | 영역 점유 |\n|---|---|---|---|---|---|---|")
    for g in ("a", "b"):
        sel = det[g]
        X = [r["R"][str(R)] for r, _, _ in sel]
        tp = [t for x in X for t in x["tiles_per_chain"]]
        P("| %s | %s | %s | %s | %s | %s | %s |" % (GN[g], med([x["n_chains"] for x in X]), med(tp), med([x["cuts"] for x in X]),
                                                    med([x["cuts_under_spike"] for x in X]),
                                                    med([x["harvesters_with_leak"] for x in X]),
                                                    "-" if not X else "%.3f" % S.median([x["share"] for x in X])))
    P("")

P("## 3. 확장: R=100에서 하베스터 비율 <0.8인(뒤진) 쪽\n")
P("| 묶음 | 쪽 수 | 첫 하베스터 라운드 중앙 (Q1/Q2/Q3) | 첫 티타늄 하베스터 라운드 중앙 (Q1/Q2/Q3) | 티타늄 하베스터 없음 | 건설봇 r50 (쪽/상대 중앙) | 건설봇 r100 (쪽/상대 중앙) | 영역 점유 r100 중앙 | 하베스터 r100 (쪽/상대 중앙) |\n|---|---|---|---|---|---|---|---|---|")
for g in ("a", "b"):
    sel = [(r, o) for r, o in sides(g) if (ratio(r, o, 100, "harvesters") or 9) < 0.8]
    n = len(sel)
    fh = [r["first_harvester_round"] for r, _ in sel]
    ft = [r["first_ti_harvester_round"] for r, _ in sel]
    P("| %s | %d | %s -> %s | %s -> %s | %d | %s / %s | %s / %s | %s | %s / %s |" % (
        GN[g], n, med(fh), quart(fh), med(ft), quart(ft), sum(1 for x in ft if x is None),
        med([val(r, 50, "builders") for r, _ in sel]), med([val(o, 50, "builders") for _, o in sel]),
        med([val(r, 100, "builders") for r, _ in sel]), med([val(o, 100, "builders") for _, o in sel]),
        med([val(r, 100, "share") for r, _ in sel]),
        med([val(r, 100, "harvesters") for r, _ in sel]), med([val(o, 100, "harvesters") for _, o in sel])))
P("\n참고: 뒤지지 않은 쪽(비율 ≥0.8) 같은 열\n")
P("| 묶음 | 쪽 수 | 첫 하베스터 라운드 중앙 | 첫 티타늄 하베스터 라운드 중앙 | 건설봇 r50 | 건설봇 r100 | 영역 점유 r100 |\n|---|---|---|---|---|---|---|")
for g in ("a", "b"):
    sel = [(r, o) for r, o in sides(g) if (ratio(r, o, 100, "harvesters") or 0) >= 0.8]
    P("| %s | %d | %s | %s | %s | %s | %s |" % (GN[g], len(sel), med([r["first_harvester_round"] for r, _ in sel]),
                                                med([r["first_ti_harvester_round"] for r, _ in sel]),
                                                med([val(r, 50, "builders") for r, _ in sel]),
                                                med([val(r, 100, "builders") for r, _ in sel]),
                                                med([val(r, 100, "share") for r, _ in sel])))
P("\n")

P("## 4. 상대별 (a) connected_ti 구간표, R=150\n")
P("| 상대 | <0.8 | 0.8–1.25 | >1.25 | 합 |\n|---|---|---|---|---|")
byopp = defaultdict(lambda: [[0, 0] for _ in range(3)])
for r, o in sides("a"):
    x = ratio(r, o, 150, "connected_ti")
    if x is None:
        continue
    i = bin3(x)
    byopp[r["opp_name"]][i][1] += 1
    byopp[r["opp_name"]][i][0] += r["won"]
for nm in sorted(byopp, key=lambda k: -sum(c[1] for c in byopp[k])):
    b = byopp[nm]
    P("| %s | %s | %s | %s | %d |" % (nm, *[cell(*c) for c in b], sum(c[1] for c in b)))
P("")

P("## 5. 사용한 판과 건너뛴 판\n")
P("선택 단계 출력(`lever3_log.txt`)과 이 표의 쪽 수는 아래와 같다.\n")
sel_all = json.load(open(os.path.join(HERE, "lever3_selected.json")))
P("| 항목 | 값 |\n|---|---|")
P("| 선택된 판 (a) / (b) | %d / %d |" % (sum(s["group"] == "a" for s in sel_all), sum(s["group"] == "b" for s in sel_all)))
P("| 해독해서 줄이 나온 판 (a) / (b) | %d / %d |" % tuple(sum(1 for d in games.values() if list(d.values())[0]["group"] == g) for g in "ab"))
for R in (50, 100, 150):
    P("| R=%d까지 가지 못한 판 (a) / (b) | %d / %d |" % (R, *[sum(1 for d in games.values() if list(d.values())[0]["group"] == g and str(R) not in d["A"]["R"]) for g in "ab"]))
P("| 건너뜀 사유 | `lever3_log.txt`의 skipped 줄 참조 |")
open(os.path.join(HERE, "lever3_tables_body.md"), "w").write("\n".join(out))
print("\n".join(out))
