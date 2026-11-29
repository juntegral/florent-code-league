"""tables.md from rows.jsonl + all_games.json.  python3 -I summarize.py > tables.md"""
import json, os
from collections import Counter, defaultdict
H = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(H, "rows.jsonl"))]
allg = json.load(open(os.path.join(H, "all_games.json")))
def cls(r):
    if r["cond"] == "core_destroyed":
        t0, t1 = r["opp_first_turret_near_r"], r["our_first_turret_r"]
        late = t1 is None or r["ti_final"]["us"] <= 400 or (t0 is not None and t1 - t0 > 30)
        return "A1 core_destroyed, no/late defence" if late else "A2 core_destroyed, defence present"
    if r["cond"] == "titanium_collected":
        a, b = r["ti_final"]["us"], r["ti_final"]["opp"]
        return "B1 tiebreak, Ti <=35%% of opp" if a <= .35 * b else "B2 tiebreak, Ti >35%% of opp"
    return "C other (%s)" % r["cond"]
print("## 전체(해독 불가 포함) 판수")
print("v32 서버 판 %d (래더 %d, 정찰표 %d). 해독 대상(읽을 수 있는 맵, 따로 둔 판 아님) %d, 나머지 %d는 채점·판정 맵 또는 따로 둔 판이라 승패만 센다." % (
    len(allg), sum(g["kind"] == "ladder" for g in allg), sum(g["kind"] != "ladder" for g in allg), len(rows), len(allg) - len(rows)))
print("전체 승패: 승 %d 패 %d. 해독 대상 승 %d 패 %d." % (sum(g["d"] == 1 for g in allg), sum(g["d"] == 0 for g in allg), sum(r["result"] == 1 for r in rows), sum(r["result"] == 0 for r in rows)))
print("\n## 상대별 승-패 (v32, 전체 판; 해독 불가 판 포함)\n|상대|승|패|\n|---|---|---|")
o = defaultdict(lambda: [0, 0])
for g in allg: o[g["team"]][0 if g["d"] == 1 else 1] += 1
for k, v in sorted(o.items(), key=lambda x: -x[1][1]): print("|%s|%d|%d|" % (k, v[0], v[1]))
L = [r for r in rows if r["result"] == 0]; W = [r for r in rows if r["result"] == 1]
print("\n## 진 판 승리 조건\n", dict(Counter(r["cond"] for r in L)), " (이긴 판:", dict(Counter(r["cond"] for r in W)), ")")
print("\n## 메커니즘 묶음 (해독한 진 판)")
g = defaultdict(list)
for r in L: g[cls(r)].append(r)
def med(x):
    x = sorted(v for v in x if v is not None); return x[len(x) // 2] if x else None
print("|묶음|판|r150 우리/적(중앙)|r500 우리/적|최종 Ti 우리/적(중앙)|첫 끊김 r|끊김 까닭|빌더 죽음 까닭 합|가시 설치/원정|\n|---|---|---|---|---|---|---|---|---|")
for k in sorted(g):
    rs = g[k]
    cc = Counter(); bk = Counter()
    for r in rs:
        if r["first_cut_cause"]: cc[r["first_cut_cause"]] += 1
        bk.update(r["our_builders_killed_all"])
    print("|%s|%d|%s/%s|%s/%s|%s/%s|%s|%s|%s|%s/%s|" % (k, len(rs), med([r["c150"] for r in rs]), med([r["c150_opp"] for r in rs]), med([r["c500"] for r in rs]), med([r["c500_opp"] for r in rs]),
          med([r["ti_final"]["us"] for r in rs]), med([r["ti_final"]["opp"] for r in rs]), med([r["first_cut_r"] for r in rs]), dict(cc), dict(bk), med([r["spikes"] for r in rs]), med([r["raid_spikes"] for r in rs])))
print("\n이긴 판 비교(중앙): r150 우리/적 %s/%s, 최종 Ti %s/%s, 첫 끊김 r %s, 끊김 까닭 %s, 빌더 죽음 %s, 가시 %s/원정 %s" % (
    med([r["c150"] for r in W]), med([r["c150_opp"] for r in W]), med([r["ti_final"]["us"] for r in W]), med([r["ti_final"]["opp"] for r in W]), med([r["first_cut_r"] for r in W]),
    dict(Counter(r["first_cut_cause"] for r in W if r["first_cut_cause"])), dict(sum((Counter(r["our_builders_killed_all"]) for r in W), Counter())), med([r["spikes"] for r in W]), med([r["raid_spikes"] for r in W])))
print("\n## 진 판 목록\n|상대|맵|종류|조건|r|r150 우/적|r500 우/적|Ti 우/적|첫끊김|묶음|\n|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(L, key=lambda r: (cls(r), r["opp"])):
    print("|%s|%s|%s|%s|%d|%s/%s|%s/%s|%s/%s|%s %s|%s|" % (r["opp"], r["map"], r["kind"], r["cond"], r["rounds"], r["c150"], r["c150_opp"], r["c500"], r["c500_opp"], r["ti_final"]["us"], r["ti_final"]["opp"], r["first_cut_r"], r["first_cut_cause"], cls(r)[:2]))
