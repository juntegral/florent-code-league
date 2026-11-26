#!/usr/bin/env python3
"""Tables for topteam-count (reads rows.jsonl.gz, writes tables.md). Counting only; no verdicts.

Sets: U = our side in group a, U20 = U with our version >= 20, O = the top-10 opponent side in group a,
T = both sides of group b (top-10 vs top-10).  Offensive spike (OFF) = a spike placed at Chebyshev 1 of an enemy harvester / conveyor / splitter that already stood
at b-1 (contact at birth). Other spikes are split in A0 (birth_other / later_econ / none)."""
import gzip
import json
import os
import statistics as st
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for g_ in "ab" for l in gzip.open(os.path.join(HERE, "rows_%s.jsonl.gz" % g_), "rt")]
SETS = {"U": [], "U20": [], "O": [], "T": []}
for r in rows:
    if r["group"] == "a":
        if r["is_us"]:
            SETS["U"].append(r)
            if (r["version"] or 0) >= 20:
                SETS["U20"].append(r)
        else:
            SETS["O"].append(r)
    else:
        SETS["T"].append(r)
NAMES = list(SETS)
out = []


def P(s=""):
    out.append(s)
    print(s)


def q(xs, f="%.0f"):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    n = len(xs)
    g = lambda p: xs[min(n - 1, int(p * (n - 1) + 0.5))]  # noqa: E731
    return (f + " (" + f + "–" + f + ")") % (g(0.5), g(0.25), g(0.75))


def pct(a, b):
    return "%.0f%% (%d/%d)" % (100.0 * a / b, a, b) if b else "-"


def mean(xs):
    xs = list(xs)
    return "%.2f" % (sum(xs) / len(xs)) if xs else "-"


def off(s):
    """offensive = placed beside an enemy harvester / conveyor / splitter that already stood (contact at birth)"""
    return bool(s["contact_at_birth"])


def cls(s):
    if s["contact_at_birth"]:
        return "birth_econ"
    if s["ring_en"]:
        return "birth_other"      # an enemy mine / barrier / turret / core-side building beside it at birth, no econ building
    if s["contact"] is not None:
        return "later_econ"       # an enemy harvester / belt was built (or stood) beside it later
    return "none"


def table(title, header, body):
    P("\n### " + title + "\n")
    P("| " + " | ".join(header) + " |")
    P("|" + "---|" * len(header))
    for b in body:
        P("| " + " | ".join(str(x) for x in b) + " |")


P("# topteam-count 표 (자동 생성, 셈과 상관, 판정 없음)\n")
table("0. 표본", ["집합", "쪽", "판", "종류"],
      [[k, len(v), len(set((r['match_id'], r['game']) for r in v)),
        {"U": "우리 쪽(그룹 a)", "U20": "우리 v20+", "O": "상위 10 상대 쪽(그룹 a)", "T": "상위끼리 두 쪽(그룹 b)"}[k]]
       for k, v in SETS.items()])
vc = Counter((r["version"] or 0) for r in SETS["U"])
P("\n우리 쪽 버전 분포(U): " + ", ".join("v%d:%d" % (k, v) for k, v in sorted(vc.items())))
tc = Counter(r["team_name"] for r in SETS["T"])
P("\nT의 팀 이름 상위: " + ", ".join("%s:%d" % kv for kv in tc.most_common(10)))
oc = Counter(r["team_name"] for r in SETS["O"])
P("\nO의 팀 이름 상위: " + ", ".join("%s:%d" % kv for kv in oc.most_common(10)))

# ---------------------------------------------------------------- A1 counts per side-game
P("\n## A. 공격 가시")
body = []
for k in NAMES:
    allsp = [s for r in SETS[k] for s in r["spikes"]]
    n = len(allsp)
    c = Counter(cls(s) for s in allsp)
    body.append([k, n] + [pct(c[x], n) for x in ("birth_econ", "birth_other", "later_econ", "none")])
table("A0. 가시 전체의 갈래(끝까지)", ["집합", "가시", "birth_econ(공격: 놓을 때 적 하베스터·벨트 곁)", "birth_other(적 지뢰·방벽·포탑만 곁)", "later_econ(나중에 적 경제 건물이 곁에 섬)", "none(곁에 아무것도 없었음)"], body)
body = []
for k in NAMES:
    S = SETS[k]
    row = [k, len(S)]
    for R in (100, 150, 300, 10 ** 9):
        al = [sum(1 for s in r["spikes"] if s["b"] <= R) for r in S]
        of = [sum(1 for s in r["spikes"] if s["b"] <= R and off(s)) for r in S]
        row.append("%s / %s" % (mean(al), mean(of)))
    body.append(row)
table("A1. 쪽당 가시 수(전체 / 공격) 평균, 태어난 라운드 ≤ R (공격 = 놓을 때 이미 서 있던 적 하베스터·컨베이어·분배기와 체비쇼프 1)",
      ["집합", "쪽", "r100", "r150", "r300", "끝까지"], body)
body = []
for k in NAMES:
    S = SETS[k]
    row = [k]
    for R in (100, 150, 300, 10 ** 9):
        row.append(pct(sum(1 for r in S if any(off(s) and s["b"] <= R for s in r["spikes"])), len(S)))
    first = [min(s["b"] for s in r["spikes"] if off(s)) for r in S if any(off(s) for s in r["spikes"])]
    row.append(q(first))
    body.append(row)
table("A2. 공격 가시를 하나라도 놓은 쪽의 몫(≤R)과 첫 공격 가시 라운드(놓은 쪽만, 중앙 (Q1–Q3))",
      ["집합", "r100", "r150", "r300", "끝까지", "첫 라운드"], body)

body = []
for k in NAMES:
    O = [s for r in SETS[k] for s in r["spikes"] if off(s)]
    n = len(O)
    body.append([k, n, q([s["b"] for s in O]), pct(sum(1 for s in O if s["b"] <= 100), n), pct(sum(1 for s in O if s["b"] <= 150), n),
                 pct(sum(1 for s in O if s["b"] <= 300), n)])
table("A3. 공격 가시의 시점", ["집합", "공격 가시", "놓은 라운드 중앙(Q1–Q3)", "≤100", "≤150", "≤300"], body)

body = []
for k in NAMES:
    O = [s for r in SETS[k] for s in r["spikes"] if off(s)]
    n = len(O)
    tk = Counter(s["tile"] for s in O)
    body.append([k, n, q([s["d_h"] for s in O]), q([s["d_belt"] for s in O]), q([s["d_core"] for s in O]), q([s["d_own"] for s in O]),
                 pct(sum(1 for s in O if s["contact_at_birth"]), n),
                 "ti %d%% volt %d%% floor %d%%" % tuple(100 * tk[t] // n for t in ("ti", "volt", "floor")) if n else "-",
                 pct(sum(1 for s in O if s["contact"] and s["contact"][1] == "harvester"), n)])
table("A4. 어디(공격 가시, 놓을 때 b−1 기준 체비쇼프 거리: 가장 가까운 적 하베스터 / 적 컨베이어·분배기 / 적 코어 / 제 코어)",
      ["집합", "공격 가시", "적 하베스터", "적 벨트", "적 코어", "제 코어", "놓을 때 이미 닿음(적 건물이 먼저 있었음)", "칸 종류", "처음 닿은 것이 하베스터"], body)

body = []
for k in NAMES:
    O = [s for r in SETS[k] for s in r["spikes"] if off(s) and "builder" in s]
    n = len(O)
    body.append([k, n, q([s.get("b_stand_own") for s in O]), q([s.get("b_maxown") for s in O]), q([s.get("b_age") for s in O]),
                 q([s.get("b_moves") for s in O]), q([s.get("b_moves30") for s in O]), q([min(30, s["b_age"]) - s["b_moves30"] for s in O if "b_age" in s]),
                 q([s.get("b_dwell2") for s in O]), q([s.get("b_nspikes") for s in O])])
table("A5. 놓은 빌더(공격 가시, build_action으로 귀속된 것만)",
      ["집합", "n", "서 있던 자리의 제 코어 거리", "그 전 최대 제 코어 거리", "빌더 나이(b−born)", "그때까지 걸음 수", "b−30 이후 걸음", "b−30 이후 가만히 선 라운드(≤30)", "가시 칸 체비쇼프 2 안 머묾(dwell2)", "그 빌더가 놓은 가시 수"],
      body)
P("\n공격 가시를 놓은 빌더 수 / 쪽(평균) 와 빌더당 공격 가시:")
for k in NAMES:
    nb = [len(set(s["builder"] for s in r["spikes"] if off(s) and "builder" in s)) for r in SETS[k]]
    P("- %s: 쪽당 서로 다른 공격 빌더 %s (공격 가시가 있는 쪽만: %s)" % (k, mean(nb), mean([x for x in nb if x])))

# kills
body = []
for k in NAMES:
    O = [s for r in SETS[k] for s in r["spikes"] if off(s)]
    n = len(O)
    kall = [len(s["kills"]) for s in O]
    kh = [sum(1 for x in s["kills"] if x[0] == "harvester") for s in O]
    kb = [sum(1 for x in s["kills"] if x[0] in ("conveyor", "splitter")) for s in O]
    ko = [sum(1 for x in s["kills"] if x[0] not in ("harvester", "conveyor", "splitter")) for s in O]
    body.append([k, n, mean(kall), mean(kh), mean(kb), mean(ko), pct(sum(1 for x in kall if x), n), pct(sum(1 for x in kh if x), n),
                 pct(sum(1 for s in O if s["died"] is not None), n)])
table("A6. 죽임 비율(공격 가시당 죽인 적 건물 수, 귀속은 가장 먼저 놓인 곁 가시)",
      ["집합", "공격 가시", "건물/가시", "하베스터/가시", "벨트/가시", "그 밖/가시", "≥1 죽임", "≥1 하베스터 죽임", "그 가시가 끝에 죽음"], body)

# share of harvester kills from spikes
body = []
for k in NAMES:
    row = [k]
    for R in (150, 300, 10 ** 9):
        tot = Counter()
        for r in SETS[k]:
            for c, rr in r["dcause"]["harvester"].items():
                tot[c] += sum(1 for x in rr if x <= R)
        n = sum(tot.values())
        n2 = n - tot["self_removed"]
        row.append("스파이크 %d / 전부 %d (%.0f%%); 제 손 제외 %d (%.0f%%)" % (tot["spike"], n, 100.0 * tot["spike"] / n if n else 0, n2, 100.0 * tot["spike"] / n2 if n2 else 0))
    body.append(row)
table("A7. 그 쪽이 죽인 적 하베스터 가운데 가시가 죽인 몫(죽은 라운드 ≤ R, 까닭은 losstag 규칙; 가시 = 그 쪽의 가시 전체, 공격 구분 없음)",
      ["집합", "≤150", "≤300", "끝까지"], body)
P("\n까닭 전체 분포(끝까지, 적 하베스터 죽음):")
for k in NAMES:
    tot = Counter()
    for r in SETS[k]:
        for c, rr in r["dcause"]["harvester"].items():
            tot[c] += len(rr)
    P("- %s: %s" % (k, dict(tot)))

# target harvester age and ring
body = []
for k in NAMES:
    O = [s for r in SETS[k] for s in r["spikes"] if off(s) and "tgt_age" in s]
    n = len(O)
    late = sum(1 for s in O if s["tgt_born_after"])
    ex = [s for s in O if not s["tgt_born_after"]]
    row = [k, n, pct(late, n), q([s["tgt_age"] for s in ex])]
    for N in (4, 10, 20, 50):
        row.append(pct(sum(1 for s in ex if s["tgt_age"] >= N), len(ex)))
    row += [q([s["tgt_ring_free"] for s in ex]), pct(sum(1 for s in ex if s["tgt_tile_free_at_birth"]), len(ex)),
            pct(sum(1 for s in O if s["tgt_ti"]), n), pct(sum(1 for s in O if s["tgt_killed_by_spike"]), n), q([s["tgt_core_d"] for s in O])]
    body.append(row)
table("A8. 공격 가시 옆 하베스터(처음 닿은 적 하베스터): 나이와 고리(논증 11의 거울)",
      ["집합", "공격 가시(하베스터 닿음)", "가시가 먼저(하베스터가 나중에 섬)", "하베스터 나이 b−born", "≥4", "≥10", "≥20", "≥50", "가시 직전 하베스터 고리 빈 칸", "그 칸이 하베스터 설 때 빈 칸이었음", "Ti 광석", "그 하베스터가 가시에 죽음", "하베스터의 적 코어 거리"],
      body)

# Ti spent on offense
body = []
for k in NAMES:
    S = SETS[k]
    row = [k]
    for R, key in ((150, "r150"), (10 ** 9, "end")):
        offc = sum(s["cost"] or 0 for r in S for s in r["spikes"] if off(s) and s["b"] <= R)
        allc = sum(s["cost"] or 0 for r in S for s in r["spikes"] if s["b"] <= R)
        sp = sum(r["spent"][key] for r in S)
        row += ["%.1f" % (offc / len(S)), "%.1f" % (allc / len(S)), "%.1f" % (sp / len(S)), "%.1f%%" % (100.0 * offc / sp if sp else 0)]
    body.append(row)
table("A9. 공격에 쓴 Ti(모형: floor(기본×배율), count_gap과 같은 배율 모형), 쪽당 평균",
      ["집합", "r150 공격 가시", "r150 가시 전체", "r150 쓴 Ti 전체", "r150 공격/전체", "끝 공격 가시", "끝 가시 전체", "끝 쓴 Ti 전체", "끝 공격/전체"], body)

# opportunity
P("\n### A10. 기회(모방했을 때 마주칠 판 수): 상대 하베스터 가운데 가시를 놓을 빈 고리 칸이 있는 것(방어 쪽 시점, r에 산 것)\n")
P("| 집합(방어 쪽) | r | 쪽 | 하베스터 평균 | Ti 평균 | 빈 칸 ≥1 평균 | 빈 칸 ≥2 평균 | 빈 칸 ≥1 하베스터가 1개 이상인 판 | 고리 빈 칸 평균 |")
P("|---|---|---|---|---|---|---|---|---|")
for k in ("O", "T", "U"):
    S = SETS[k]
    for r_ in ("50", "100", "150"):
        xs = [r["ring_of_this_side"][r_] for r in S if r_ in r["ring_of_this_side"]]
        if not xs:
            continue
        P("| %s | %s | %d | %s | %s | %s | %s | %s | %s |" % (k, r_, len(xs), mean(x["alive"] for x in xs), mean(x["ti"] for x in xs), mean(x["free1"] for x in xs),
                                                          mean(x["free2"] for x in xs), pct(sum(1 for x in xs if x["free1"] >= 1), len(xs)),
                                                          mean(x["free_sum"] / x["alive"] for x in xs if x["alive"])))
P("\n(O 줄이 \"우리가 상위 팀에게 가시를 놓으려 할 때 마주칠 하베스터\", T는 상위끼리, U는 상위 팀이 우리에게 마주치는 것.)")

# ---------------------------------------------------------------- B
P("\n## B. 하베스터 부수고 다시 짓기(제 손으로 지운 하베스터가 5라운드 안에 같은 칸에 다시 섬)")
body = []
for k in NAMES:
    S = SETS[k]
    row = [k, len(S)]
    for R in (150, 300, 10 ** 9):
        c = [sum(1 for x in r["rebuilds"] if x["d"] <= R) for r in S]
        row.append("%s; 한 번 이상 %s; ≥10 %s" % (mean(c), pct(sum(1 for x in c if x >= 1), len(S)), pct(sum(1 for x in c if x >= 10), len(S))))
    norb = [len(r["selfrem_norebuild"]) for r in S]
    row.append("%s; 한 번 이상 %s" % (mean(norb), pct(sum(1 for x in norb if x), len(S))))
    body.append(row)
table("B1. 쪽당 다시 짓기 횟수(죽은 라운드 ≤ R)", ["집합", "쪽", "≤150", "≤300", "끝까지", "제 손으로 지우고 다시 짓지 않음(끝까지)"], body)

body = []
for k in NAMES:
    S = SETS[k]
    pulsers = [r for r in S if sum(1 for x in r["rebuilds"]) >= 10]
    row = [k, len(pulsers)]
    cn = [sum(1 for x in r["rebuilds"]) for r in pulsers]
    row.append(q(cn))
    # per side by version for U
    body.append(row)
table("B1b. 다시 짓기를 10번 이상 한 쪽(\"맥박\" 쪽)", ["집합", "쪽", "다시 짓기 횟수 중앙(Q1–Q3)"], body)

P("\n우리 쪽(U) 버전별(다시 짓기 ≥1 / ≥10 쪽의 몫, 끝까지):")
byv = defaultdict(list)
for r in SETS["U"]:
    byv[r["version"] or 0].append(r)
for v in sorted(byv):
    S = byv[v]
    P("- v%d: 쪽 %d, ≥1 %s, ≥10 %s, 평균 %s" % (v, len(S), pct(sum(1 for r in S if r["rebuilds"]), len(S)),
                                                pct(sum(1 for r in S if len(r["rebuilds"]) >= 10), len(S)), mean(len(r["rebuilds"]) for r in S)))
P("\n우리 쪽(U) 다시 짓기가 시작된 첫 라운드 분포(≥1인 쪽):")
fr = [min(x["d"] for x in r["rebuilds"]) for r in SETS["U"] if r["rebuilds"]]
P("- 첫 라운드 중앙(Q1–Q3): %s; ≤300 %s" % (q(fr), pct(sum(1 for x in fr if x <= 300), len(fr))))
P("\n다시 짓기가 있는 쪽, 맵별(U / T 횟수):")
for k in ("U", "T"):
    m = defaultdict(lambda: [0, 0])
    for r in SETS[k]:
        m[r["map"]][0] += 1
        m[r["map"]][1] += 1 if len(r["rebuilds"]) >= 10 else 0
    P("- %s: " % k + ", ".join("%s %d/%d" % (a, v[1], v[0]) for a, v in sorted(m.items(), key=lambda kv: -kv[1][1] / max(1, kv[1][0]))[:12]))

body = []
for k in NAMES:
    R_ = [x for r in SETS[k] for x in r["rebuilds"]]
    n = len(R_)
    known = [x for x in R_ if x.get("conn_before") is not None]
    nk = len(known)
    body.append([k, n, pct(sum(1 for x in R_ if x["ti"]), n), pct(sum(1 for x in known if x["conn_before"]), nk), pct(sum(1 for x in known if x["conn_after"]), nk),
                 pct(sum(1 for x in known if x["conn_after"] and x["ti"]), nk), q([x["core_d"] for x in R_]), pct(sum(1 for x in R_ if x["gap"] == 0), n),
                 pct(sum(1 for x in R_ if x["gap"] <= 1), n)])
table("B2. 어느 하베스터(다시 짓기 한 건당)", ["집합", "건", "Ti 광석", "지우기 전 코어까지 이어져 있었음", "다시 지은 뒤 이어짐", "다시 지은 뒤 이어진 Ti", "코어 체비쇼프 거리", "같은 라운드에 다시 지음", "≤1라운드"], body)

body = []
for k in NAMES:
    R_ = [x for r in SETS[k] for x in r["rebuilds"]]
    n = len(R_)
    c = Counter(x["age_old"] for x in R_)
    bins = [("1", lambda a: a == 1), ("2", lambda a: a == 2), ("3", lambda a: a == 3), ("4", lambda a: a == 4), ("5–8", lambda a: 5 <= a <= 8), ("9–20", lambda a: 9 <= a <= 20), ("21+", lambda a: a >= 21)]
    ph = Counter(x["phase"] for x in R_)
    body.append([k, n] + [pct(sum(v for a, v in c.items() if f(a)), n) for _, f in bins] + [" / ".join("%d:%d%%" % (p, 100 * ph[p] // n) for p in range(4)) if n else "-"])
table("B3. 시점: 지운 하베스터의 나이(age = 지운 라운드 − 태어난 라운드; 출력 라운드는 age%4=0, R-HAR-02) 와 위상 age%4",
      ["집합", "건", "age 1", "2", "3", "4", "5–8", "9–20", "21+", "위상 age%4"], body)

body = []
for k in NAMES:
    R_ = [x for r in SETS[k] for x in r["rebuilds"]]
    n = len(R_)
    bal = [x["ti_bal"] for x in R_]
    rat = [x["ti_bal"] / x["cost"] for x in R_ if x.get("cost")]
    body.append([k, n, q(bal), q([x.get("cost") for x in R_]), q(rat, "%.1f"), pct(sum(1 for x in R_ if x.get("cost") and x["ti_bal"] >= 2 * x["cost"]), n),
                 pct(sum(1 for x in R_ if x["ti_bal"] < (x.get("cost") or 0)), n)])
table("B4. 하는 순간 Ti 잔고(지운 라운드 직전)", ["집합", "건", "잔고 중앙(Q1–Q3)", "다시 짓는 값(모형)", "잔고/값", "잔고 ≥ 2×값", "잔고 < 값"], body)

# model of collected difference (MODEL): per tile, chains of linked rebuilds (the old harvester of rebuild i is the new harvester of rebuild i-1)
def chains(R_):
    by_tile = defaultdict(list)
    for x in sorted(R_, key=lambda x: x["d"]):
        by_tile[(x["x"], x["y"])].append(x)
    out_ = []
    for t, xs in by_tile.items():
        cur = [xs[0]]
        for x in xs[1:]:
            if x["d"] - x["age_old"] == cur[-1]["reb"]:
                cur.append(x)
            else:
                out_.append(cur)
                cur = [x]
        out_.append(cur)
    return out_


def model_side(r):
    """stacks gained = sum_i (1 + a_i//4) - (sum a_i)//4 over a chain (actual outputs of the destroyed harvesters + the last
    rebuild's first stack, versus one harvester left standing over the same span; R-HAR-02: first stack in the build round,
    then every 4 rounds). Ti only; times the share of rebuilds seen connected afterwards (known ones)."""
    R_ = r["rebuilds"]
    known = [x for x in R_ if x.get("conn_after") is not None]
    fc = (sum(1 for x in known if x["conn_after"]) / len(known)) if known else 1.0
    gain = 0
    for ch in chains([x for x in R_ if x["ti"]]):
        gain += sum(1 + x["age_old"] // 4 for x in ch) - sum(x["age_old"] for x in ch) // 4
    return 10 * gain * fc, sum(x.get("cost") or 0 for x in R_), fc


body = []
for k in NAMES:
    S = SETS[k]
    res = [model_side(r) for r in S]
    ends = [r["coll"]["end"] for r in S]
    pulse = [i for i, r in enumerate(S) if len(r["rebuilds"]) >= 10]
    mg = sum(x[0] for x in res)
    me = sum(ends)
    body.append([k, len(S), "%.0f" % (mg / len(S)), "%.0f" % (sum(x[1] for x in res) / len(S)), "%.0f" % (me / len(S)), "%.1f%%" % (100.0 * mg / me if me else 0),
                 len(pulse),
                 "%.0f / %.0f / %.0f" % tuple(sum(f(i) for i in pulse) / max(1, len(pulse)) for f in (lambda i: res[i][0], lambda i: res[i][1], lambda i: ends[i]))])
table("B5. 모형: 다시 짓기가 더하는 모은 Ti(스택 수 × 10 × 다시 지은 뒤 이어진 몫) 와 다시 짓는 값 합, 쪽당 평균, 끝까지 (R-HAR-02: 짓는 라운드에 첫 스택, 4라운드마다)",
      ["집합", "쪽", "모형 +모은 Ti", "다시 짓는 값 합(모형)", "실제 모은 Ti(끝)", "모형/실제", "맥박 쪽(≥10) 수", "맥박 쪽만: 이득 / 값 / 모은 Ti"], body)
P("\n모형 +모은 Ti가 실제 모은 Ti의 몫으로 어느 정도인가 맥박 쪽만(≥10)에서 보면(끝까지):")
for k in NAMES:
    S = SETS[k]
    pl = [r for r in S if len(r["rebuilds"]) >= 10]
    g_ = sum(model_side(r)[0] for r in pl)
    e_ = sum(r["coll"]["end"] for r in pl)
    P("- %s: 맥박 쪽 %d, 모형 이득 %.0f / 모은 Ti %.0f = %.1f%%; 값 합 %.0f" % (k, len(pl), g_, e_, 100.0 * g_ / e_ if e_ else 0, sum(model_side(r)[1] for r in pl)))
P("\n맥박 시작(첫 다시 짓기)의 라운드와 그때 Ti 잔고(≥1인 쪽):")
for k in NAMES:
    fs = [min(r["rebuilds"], key=lambda x: x["d"]) for r in SETS[k] if r["rebuilds"]]
    P("- %s: 쪽 %d, 첫 라운드 %s, 잔고 %s, 첫 라운드 ≤150 %s, ≤300 %s" % (k, len(fs), q([x["d"] for x in fs]), q([x["ti_bal"] for x in fs]),
                                                              pct(sum(1 for x in fs if x["d"] <= 150), len(fs)), pct(sum(1 for x in fs if x["d"] <= 300), len(fs))))
P("\n맵별 맥박(≥10) 쪽의 몫과 첫 라운드 중앙:")
P("| 맵 | U | O | T |")
P("|---|---|---|---|")
maps = sorted(set(r["map"] for r in rows))
for mname in maps:
    cells = []
    for k in ("U", "O", "T"):
        S = [r for r in SETS[k] if r["map"] == mname]
        pl = [r for r in S if len(r["rebuilds"]) >= 10]
        f1 = [min(x["d"] for x in r["rebuilds"]) for r in pl]
        cells.append("%s, 첫 %s" % (pct(len(pl), len(S)), q(f1)))
    P("| %s | %s |" % (mname, " | ".join(cells)))

# chains
body = []
for k in NAMES:
    L = []
    nt = []
    nb = []
    for r in SETS[k]:
        R_ = sorted(r["rebuilds"], key=lambda x: x["d"])
        by_tile = defaultdict(list)
        for x in R_:
            by_tile[(x["x"], x["y"])].append(x)
        mx = 0
        for t, xs in by_tile.items():
            run = 1
            mx = max(mx, run)
            for a, b in zip(xs, xs[1:]):
                if b["d"] - b["age_old"] == a["reb"]:
                    run += 1
                else:
                    run = 1
                mx = max(mx, run)
        if R_:
            L.append(mx)
            nt.append(len(by_tile))
            nb.append(len(set(x["builder"] for x in R_ if x["builder"] is not None)))
    body.append([k, len(L), q(L), q(nt), q(nb)])
table("B6. 한 쪽 안의 꼴(다시 짓기가 있는 쪽만)", ["집합", "쪽", "한 칸에서 이어진 다시 짓기 가장 긴 줄", "다시 지은 서로 다른 칸 수", "서로 다른 빌더 수"], body)

# opportunity B
P("\n### B7. 기회: 체크라운드에 이어진 Ti 하베스터가 있고 Ti 잔고가 있는 쪽의 몫(우리가 따라 한다면 이 상태가 있는 판)\n")
P("| 집합 | r | 쪽 | 이어진 Ti 하베스터 평균 | ≥1 인 쪽 | Ti 잔고 중앙(Q1–Q3) | 잔고 ≥ 60 & ≥1 | 잔고 ≥ 120 & ≥1 |")
P("|---|---|---|---|---|---|---|---|")
for k in NAMES:
    for r_ in ("100", "150", "300"):
        xs = [r["chk"][r_] for r in SETS[k] if r_ in r["chk"]]
        if not xs:
            continue
        P("| %s | %s | %d | %s | %s | %s | %s | %s |" % (k, r_, len(xs), mean(x["conn_ti"] for x in xs), pct(sum(1 for x in xs if x["conn_ti"] >= 1), len(xs)), q([x["ti_bal"] for x in xs]),
                                                       pct(sum(1 for x in xs if x["conn_ti"] >= 1 and x["ti_bal"] >= 60), len(xs)),
                                                       pct(sum(1 for x in xs if x["conn_ti"] >= 1 and x["ti_bal"] >= 120), len(xs))))


# by team / by map (frequency of the behaviours per side-game)
P("\n### A11/B8. 팀별(O ∪ T의 쪽, 쪽 ≥ 30인 팀): 공격 가시와 맥박의 빈도\n")
P("| 팀 | 쪽 | 공격 가시 ≥1 (≤r100) | (≤r150) | 쪽당 공격 가시 ≤r150 | 쪽당 공격 가시 끝 | 맥박(≥10)이 있는 쪽, 끝까지 | ≤r300 |")
P("|---|---|---|---|---|---|---|---|")
byt = defaultdict(list)
for r in SETS["O"] + SETS["T"]:
    byt[r["team_name"]].append(r)
for tn, S in sorted(byt.items(), key=lambda kv: -len(kv[1])):
    if len(S) < 30:
        continue
    f = lambda R: pct(sum(1 for r in S if any(off(x) and x["b"] <= R for x in r["spikes"])), len(S))  # noqa: E731
    P("| %s | %d | %s | %s | %s | %s | %s | %s |" % (tn, len(S), f(100), f(150),
                                                    mean(sum(1 for x in r["spikes"] if off(x) and x["b"] <= 150) for r in S),
                                                    mean(sum(1 for x in r["spikes"] if off(x)) for r in S),
                                                    pct(sum(1 for r in S if len(r["rebuilds"]) >= 10), len(S)),
                                                    pct(sum(1 for r in S if sum(1 for x in r["rebuilds"] if x["d"] <= 300) >= 10), len(S))))
P("\n### A12. 맵별(O ∪ T 쪽): 공격 가시 ≥1 (≤r150)의 몫, U는 같은 맵의 우리 쪽\n")
P("| 맵 | O | T | U |")
P("|---|---|---|---|")
for mname in sorted(set(r["map"] for r in rows)):
    cells = []
    for k in ("O", "T", "U"):
        S = [r for r in SETS[k] if r["map"] == mname]
        cells.append(pct(sum(1 for r in S if any(off(x) and x["b"] <= 150 for x in r["spikes"])), len(S)))
    P("| %s | %s |" % (mname, " | ".join(cells)))

open(os.path.join(HERE, "tables.md"), "w").write("\n".join(out) + "\n")
