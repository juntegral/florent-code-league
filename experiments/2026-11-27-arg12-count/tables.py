#!/usr/bin/env python3
"""arg12 count tables from rows.jsonl.gz (count.py). Per opponent and per our version (v20 ladder / other games, v27 = the PKG2 window),
and all. Counts only, no verdict. Definitions: count.py docstring.
Usage: python3 -I experiments/2026-11-27-arg12-count/tables.py > experiments/2026-11-27-arg12-count/tables.md"""
import gzip
import json
import os
import statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
FIVE = ("EMPEROR Tung", "Pantheon", "Torsko", "Cookie SE", "Erebus")


def med(xs):
    xs = [x for x in xs if x is not None]
    return st.median(xs) if xs else None


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.mean(xs) if xs else None


def pct(a, b):
    return "%d%% (%d/%d)" % (round(100.0 * a / b), a, b) if b else "-"


def f2(x):
    return "-" if x is None else ("%.2f" % x)


def groups(rows):
    out = []
    for o in FIVE:
        for v in (20, 27):
            rs = [r for r in rows if r["opp_name"] == o and r["version"] == v]
            if rs:
                out.append(("%s v%d" % (o, v), rs))
        out.append(("%s all" % o, [r for r in rows if r["opp_name"] == o]))
    out.append(("ALL v20", [r for r in rows if r["version"] == 20]))
    out.append(("ALL v27", [r for r in rows if r["version"] == 27]))
    out.append(("ALL", rows))
    out.append(("ALL not oresund", [r for r in rows if r["map"] != "oresund"]))
    return out


def main():
    rows = [json.loads(l) for l in gzip.open(os.path.join(HERE, "rows.jsonl.gz"), "rt")]
    G = groups(rows)
    print("# arg12 count tables (자동 생성, 셈만, 판정 없음)\n")
    print("표본: %d판. 맵별: %s\n" % (len(rows), ", ".join("%s %d" % (m, sum(1 for r in rows if r["map"] == m))
                                                    for m in sorted(set(r["map"] for r in rows)))))
    print("## 0. 판 길이\n")
    print("| 묶음 | 판 | 라운드 중앙 | r150 전에 끝남 | r300 전에 끝남 |\n|---|---|---|---|---|")
    for name, rs in G:
        print("| %s | %d | %s | %s | %s |" % (name, len(rs), med([r["rounds"] for r in rs]),
                                            pct(sum(1 for r in rs if r["rounds"] < 150), len(rs)),
                                            pct(sum(1 for r in rs if r["rounds"] < 300), len(rs))))
    for R in (50, 100, 150):
        k = str(R)
        print("\n## 1.%d 표적(적 Ti 하베스터, 빈 고리 칸 ≥ 1)과 그 곁의 막기, r%d에 산 판만\n" % (R // 50, R))
        print("| 묶음 | r%d에 산 판 | 표적 ≥1 판 | 표적/판 | 적 가시 곁 아닌 빈 칸 있음/판 | 우리가 본 적 있음/판 | 표적 가운데 지뢰(체비쇼프 2) ≥1 | "
              "적 가시(체비쇼프 2) | 포탑 줄 위 빈 칸 | 적 빌더(체비쇼프 2) | 적 런처(체비쇼프 2) | 적 런처/판 | 표적 나이 중앙 | 적 코어까지 중앙 | 우리 코어까지 중앙 |" % (R, ))
        print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for name, rs in G:
            ss = [r["snaps"][k] for r in rs if k in r["snaps"]]
            tg = sum(s["targets"] for s in ss)
            print("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                name, len(ss), pct(sum(1 for s in ss if s["targets"]), len(ss)), f2(mean([s["targets"] for s in ss])),
                f2(mean([s["safe"] for s in ss])), f2(mean([s["known"] for s in ss])),
                pct(sum(s["mine_h"] for s in ss), tg), pct(sum(s["spike2"] for s in ss), tg), pct(sum(s["gunline"] for s in ss), tg),
                pct(sum(s["ebot2"] for s in ss), tg), pct(sum(s["launch2"] for s in ss), tg), f2(mean([s["e_launchers"] for s in ss])),
                med([s["age_med"] for s in ss]), med([s["dE_med"] for s in ss]),
                med([s["dS_med"] for s in ss])))
    print("\n## 1.4 원정 규칙 칸(spikes.raid_rule을 참값에 댐: 빈 칸, 적 코어 4×4 밖, 적 경제 건물 ≥2 곁, 적 가시 곁 아님)\n")
    print("| 묶음 | r | 산 판 | 규칙 칸 ≥1 판 | 규칙 칸/판 | 그 가운데 적 하베스터 곁 | 가장 가까운 규칙 칸의 적 코어 거리 중앙 |\n|---|---|---|---|---|---|---|")
    for name, rs in G:
        for R in (30, 50, 100, 150):
            ss = [r["snaps"][str(R)] for r in rs if str(R) in r["snaps"]]
            print("| %s | %d | %d | %s | %s | %s | %s |" % (name, R, len(ss), pct(sum(1 for s in ss if s["rule_tiles"]), len(ss)),
                                                         f2(mean([s["rule_tiles"] for s in ss])),
                                                         pct(sum(s["rule_tiles_h"] for s in ss), sum(s["rule_tiles"] for s in ss)),
                                                         med([s["rule_dE_min"] for s in ss])))
    print("\n## 1.5 지렛대: 코어까지 이어진 Ti 하베스터(상대 / 우리), 산 판만\n")
    print("| 묶음 | r | 판 | 상대 | 우리 |\n|---|---|---|---|---|")
    for name, rs in G:
        for R in ("100", "150"):
            ss = [r["snaps"][R] for r in rs if R in r["snaps"]]
            print("| %s | %s | %d | %s | %s |" % (name, R, len(ss), f2(mean([s["e_conn_ti"] for s in ss])), f2(mean([s["s_conn_ti"] for s in ss]))))
    print("\n## 2. 우리 Ti와 값(모형 배율), 산 판만\n")
    print("| 묶음 | r | 판 | Ti 중앙 | 배율 중앙 | 가시 값 중앙 | Ti ≥ 가시 + 하베스터 값 |\n|---|---|---|---|---|---|---|")
    for name, rs in G:
        for R in (30, 50, 100, 150):
            ss = [r["snaps"][str(R)] for r in rs if str(R) in r["snaps"]]
            ok = sum(1 for s in ss if s["ti"] is not None and s["ti"] >= 2 * s["spike_cost"])
            print("| %s | %d | %d | %s | %s | %s | %s |" % (name, R, len(ss), med([s["ti"] for s in ss]), med([s["scale"] for s in ss]),
                                                          med([s["spike_cost"] for s in ss]), pct(ok, len(ss))))
    print("\n## 3. 우리 빌더: 적 구역(적 경제 건물 체비쇼프 3 안, 적 코어 쪽 반)과 가시 놓을 수 있던 라운드(빈 고리 칸의 직교 곁)\n")
    print("| 묶음 | 판 | 적 구역에 든 빌더/판 ≤r150 | ≤r300 | 첫 듦 중앙 | 가시 놓을 수 있던 라운드 ≥1 판 ≤r150 | ≤r300 | 끝까지 | "
          "그런 라운드/판 ≤r150 | ≤r300 | 끝까지 | 첫 그런 라운드 중앙 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for name, rs in G:
        zb150 = [sum(1 for b in r["bots"] if b["first_zone"] is not None and b["first_zone"] <= 150) for r in rs]
        zb300 = [sum(1 for b in r["bots"] if b["first_zone"] is not None and b["first_zone"] <= 300) for r in rs]
        fz = [min((b["first_zone"] for b in r["bots"] if b["first_zone"] is not None), default=None) for r in rs]
        rd = {k: [sum(b["ready_rounds"][k] for b in r["bots"]) for r in rs] for k in ("150", "300", "1000")}
        fr = [min((b["ready_first"] for b in r["bots"] if b["ready_first"] is not None), default=None) for r in rs]
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            name, len(rs), f2(mean(zb150)), f2(mean(zb300)), med(fz), pct(sum(1 for x in rd["150"] if x), len(rs)),
            pct(sum(1 for x in rd["300"] if x), len(rs)), pct(sum(1 for x in rd["1000"] if x), len(rs)), f2(mean(rd["150"])),
            f2(mean(rd["300"])), f2(mean(rd["1000"])), med(fr)))
    print("\n## 3b. 가시 놓을 수 있던 라운드 가운데 Ti 문(가시 + 하베스터 값)이 선 것, 그리고 원정꾼 이름 짓기 모형(r150까지)\n")
    print("| 묶음 | 판 | Ti 문까지 선 라운드 ≥1 판 ≤r150 | ≤r300 | 끝까지 | 그런 라운드/판 ≤r150 | 첫 그런 라운드 중앙 | 이름 짓기 모형이 선 판 | 그 라운드 중앙 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name, rs in G:
        rg = {k: [sum(b["readyg_rounds"][k] for b in r["bots"]) for r in rs] for k in ("150", "300", "1000")}
        fg = [min((b["readyg_first"] for b in r["bots"] if b["readyg_first"] is not None), default=None) for r in rs]
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
            name, len(rs), pct(sum(1 for x in rg["150"] if x), len(rs)), pct(sum(1 for x in rg["300"] if x), len(rs)),
            pct(sum(1 for x in rg["1000"] if x), len(rs)), f2(mean(rg["150"])), med(fg),
            pct(sum(1 for r in rs if r["name_proxy"] is not None), len(rs)), med([r["name_proxy"] for r in rs])))
    print("\n## 3c. 원정 규칙 칸의 직교 곁에 선 라운드(적 쪽 반, Ti 문까지): 지나가며 가시의 켜짐 셈\n")
    print("| 묶음 | 판 | ≥1 판 ≤r150 | ≤r300 | 끝까지 | 라운드/판 ≤r150 | ≤r300 | 첫 라운드 중앙 |\n|---|---|---|---|---|---|---|---|")
    for name, rs in G:
        rg = {k: [sum(b["rule_ready"][k] for b in r["bots"]) for r in rs] for k in ("150", "300", "1000")}
        fg = [min((b["rule_ready_first"] for b in r["bots"] if b["rule_ready_first"] is not None), default=None) for r in rs]
        print("| %s | %d | %s | %s | %s | %s | %s | %s |" % (name, len(rs), pct(sum(1 for x in rg["150"] if x), len(rs)),
                                                        pct(sum(1 for x in rg["300"] if x), len(rs)), pct(sum(1 for x in rg["1000"] if x), len(rs)),
                                                        f2(mean(rg["150"])), f2(mean(rg["300"])), med(fg)))
    print("\n## 4. 우리 빌더의 죽음(끝까지): 적 쪽 반에서 / 까닭\n")
    print("| 묶음 | 판 | 빌더 | 죽음 | 적 쪽 반에서 죽음 | 그 까닭(mine/spike/turret/그 밖) | 적 구역에 든 빌더 | 든 뒤 40라운드 안 죽음 |\n|---|---|---|---|---|---|---|---|")
    for name, rs in G:
        bs = [b for r in rs for b in r["bots"]]
        dd = [b for b in bs if b["died"] is not None]
        de = [b for b in dd if b["died_in_E_half"]]
        cz = {}
        for b in de:
            cz[b["cause"]] = cz.get(b["cause"], 0) + 1
        zb = [b for b in bs if b["first_zone"] is not None]
        z40 = sum(1 for b in zb if b["died"] is not None and b["died"] - b["first_zone"] <= 40)
        print("| %s | %d | %d | %d | %d | %s | %d | %s |" % (name, len(rs), len(bs), len(dd), len(de),
                                                         " / ".join("%s %d" % (k, v) for k, v in sorted(cz.items())), len(zb),
                                                         pct(z40, len(zb))))
    print("\n## 4b. 적 런처: 우리 빌더가 런처 체비쇼프 1(집어 올리는 거리)에서 끝낸 라운드, 던져진 수\n")
    print("| 묶음 | 판 | 런처 곁 빌더 라운드/판 ≤r150 | ≤r300 | 끝까지 | 그런 라운드가 있는 판 끝까지 | 던져지고 산 것/판 ≤r150 | ≤r300 | 끝까지 | 그런 판 (지뢰 위로 던져져 죽은 것은 `minedeath_log.txt`; 죽은 라운드는 위치 기록이 없어 여기서 빠짐) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for name, rs in G:
        la = {k: [sum(b["launch_adj"][k] for b in r["bots"]) for r in rs] for k in ("150", "300", "1000")}
        th = {k: [sum(b["thrown"][k] for b in r["bots"]) for r in rs] for k in ("150", "300", "1000")}
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            name, len(rs), f2(mean(la["150"])), f2(mean(la["300"])), f2(mean(la["1000"])), pct(sum(1 for x in la["1000"] if x), len(rs)),
            f2(mean(th["150"])), f2(mean(th["300"])), f2(mean(th["1000"])), pct(sum(1 for x in th["1000"] if x), len(rs))))
    print("\n## 5. 놂(움직임도 행동도 없는 빌더 라운드, ≤r150)\n")
    print("| 묶음 | 판 | 놂 빌더 라운드/판 | 빌더 하나의 가장 긴 놂 ≥10인 판 | ≥20인 판 |\n|---|---|---|---|---|")
    for name, rs in G:
        idl = [sum(b["idle150"] for b in r["bots"]) for r in rs]
        print("| %s | %d | %s | %s | %s |" % (name, len(rs), f2(mean(idl)),
                                             pct(sum(1 for r in rs if any(b["maxrun150"] >= 10 for b in r["bots"])), len(rs)),
                                             pct(sum(1 for r in rs if any(b["maxrun150"] >= 20 for b in r["bots"])), len(rs))))
    print("\n## 6. 상대의 공격 가시(우리 경제 곁, ≤r150)와 놓은 빌더\n")
    print("| 묶음 | 판 | 공격 가시 ≥1 판 | 쪽당 ≤r150 | 첫 라운드 중앙 | 놓은 빌더/판(있는 판) | 놓은 빌더가 끝까지 산 몫 | 놓을 때 제 코어 거리 중앙 | 우리 공격 가시/판 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for name, rs in G:
        o150 = [[o for o in r["e_off"] if o["b"] <= 150] for r in rs]
        has = [x for x in o150 if x]
        pls = [set(o["placer"] for o in x if o["placer"]) for x in has]
        allp = {}
        for r, x in zip(rs, o150):
            for o in x:
                if o["placer"]:
                    allp[(r["match_id"], r["game"], o["placer"])] = o["placer_died"]
        print("| %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (
            name, len(rs), pct(len(has), len(rs)), f2(mean([len(x) for x in o150])), med([min(o["b"] for o in x) for x in has]),
            f2(mean([len(p) for p in pls])), pct(sum(1 for v in allp.values() if v is None), len(allp)),
            med([o["placer_dOwn"] for x in o150 for o in x]), f2(mean([r["s_off"] for r in rs]))))
    print("\n## 7. 적 지뢰(≤r150에 놓은 것)/판, 우리 지뢰가 죽인 적 빌더/판(v27의 M1)\n")
    print("| 묶음 | 판 | 적 지뢰 ≤r150/판 | 우리 지뢰에 죽은 적 빌더/판 |\n|---|---|---|---|")
    for name, rs in G:
        print("| %s | %d | %s | %s |" % (name, len(rs), f2(mean([r["e_mines_150"] for r in rs])), f2(mean([r["our_mine_kills"] for r in rs]))))
    print("\n## 8. 첫 표적이 선 라운드, 우리가 처음 본 라운드(r300까지)\n")
    print("| 묶음 | 판 | 첫 적 Ti 하베스터 중앙 | 처음 본 판 | 처음 본 라운드 중앙 |\n|---|---|---|---|---|")
    for name, rs in G:
        print("| %s | %d | %s | %s | %s |" % (name, len(rs), med([r["first_target"] for r in rs]),
                                            pct(sum(1 for r in rs if r["first_known"] is not None), len(rs)),
                                            med([r["first_known"] for r in rs])))


if __name__ == "__main__":
    main()
