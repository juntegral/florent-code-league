"""R1 counts, step 3: tables from out/*.jsonl (no new measurement). Headline population = the 69 v15 games that reproduce with up9/base
(baserepro/repro.txt); the 70th game (EXCLUDE70, reproduced only by the instrumented copy) is excluded and listed on its own line.
  python3 -I experiments/2026-11-25-r1-counts/report.py > experiments/2026-11-25-r1-counts/tables.md"""
import json, os, statistics, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
EXCL = "8b59d180-7c76-4f8a-82d4-b423eafff352_game_4"
OUT = os.path.join(HERE, "out")


def rd(f):
    return [json.loads(l) for l in open(os.path.join(OUT, f))]


games = [g for g in rd("games.jsonl") if g["gid"] != EXCL]
G70 = [g for g in rd("games.jsonl") if g["gid"] == EXCL]
scenes = [r for r in rd("scenes.jsonl") if r["gid"] != EXCL]
pairs = [r for r in rd("pairs_f6f3.jsonl") if r["gid"] != EXCL]
OPP = sorted(set(g["team"] for g in games))


def by(rows, f=lambda r: r["team"]):
    d = defaultdict(list)
    for r in rows:
        d[f(r)].append(r)
    return d


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "|".join("---" for _ in head) + "|")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    print()


def pct(a, b):
    return "%d/%d (%d%%)" % (a, b, round(100 * a / b)) if b else "%d/0" % a


def med(xs):
    return ("%g" % statistics.median(xs)) if xs else "-"


def q(xs, p):
    if not xs:
        return "-"
    xs = sorted(xs)
    return "%g" % xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]


dmg = [r for r in scenes if r["damage"]]
S0 = [r for r in dmg if r["n_holders"] > 0]
S1 = [r for r in S0 if r["H_alive_loss"]]
S2 = [r for r in S1 if r["best"]]
S3 = [r for r in S2 if r["H_alive_clear"]]
K = [r for r in S3 if r["best"].get("know") == "free"]
K1 = [r for r in K if r["nth_loss"] == 1]
TO = [r for r in S3 if r["best"].get("know") != "free"]
gname = {g["gid"]: g["team"] for g in games}
print("# R1 장면 세기 (기계 일, 판정 없음): 표\n")
print("명령: `python3 -I experiments/2026-11-25-r1-counts/report.py > experiments/2026-11-25-r1-counts/tables.md` (EXIT 0). 표본은 v15 서버 판의 로컬 재현 %d판(baserepro 69판), fidelity null %d/70(`run_log.txt`). 70번째 판(%s)은 baserepro에서는 갈렸으나 이 계측 사본에서는 null이라 머리 표본에서 뺐다(그 판의 컨베이어 죽음 %s)." % (len(games), 70, EXCL[:8] + "_game_4", G70[0]["conv_deaths_damage"] if G70 else "-"))
print("\n정의(결과 전 §14.2 문구 그대로, 근사는 아래): 컨베이어(분배기 제외)가 피해로 죽은 턴 r_d, 그 턴에 어떤 우리 빌더의 기억(`ESP`)에 체비쇼프 1 안의 적 가시가 있음(S0). 그 칸을 지나는 줄(하베스터 H의 출력이 r_d−1에 물리적으로 그 칸을 거침, `fwd_reach`)의 H가 r_d에 살아 있음(S1; 그 줄이 r_d−1에 코어까지 이어져 있었고 이 죽음으로 끊긴 것은 `cut_this`로 따로 센다). 같은 빌더가 나중에 (칸이 비고 빌더 r²≤20 안이고 그 빌더 기억에 곁 가시 없음)인 첫 라운드 r_c가 있음(S2). H가 r_c에 살아 있음(S3 = 머리 장면). 앎(K) = S3 가운데 그 r_c의 빌더가 r_d..r_c 사이 그 칸의 잃음을 `lost`로 봤고, 그때 기억에 곁 가시가 있고, 그 턴에 `b.ld` 없음·공격조/eco/pulser/cull 아님·가지가 defend/home_clear/emergency 아님. 앎 밖 = S3 − K(참값만). 칸을 이번 판에서 잃은 횟수(nth)가 1인 것만 R1의 \"두 번 잃으면 버림\" 아래서 켜진다(K1).\n")

print("## 0. 판 수와 컨베이어 죽음\n")
rows = []
for t in OPP:
    gs = [g for g in games if g["team"] == t]
    rows.append([t, len(gs), sum(g["conv_deaths"] for g in gs), sum(g["conv_deaths_damage"] for g in gs)])
rows.append(["합", len(games), sum(g["conv_deaths"] for g in games), sum(g["conv_deaths_damage"] for g in games)])
table(["상대", "판", "내 컨베이어 죽음(전체)", "그중 피해로 죽음"], rows)

print("## 1. R1 장면 (F7), 상대별 깔때기\n")
rows = []
for t in OPP + [None]:
    f = (lambda L: [r for r in L if r["team"] == t]) if t else (lambda L: L)
    ng = len([g for g in games if g["team"] == t]) if t else len(games)
    s3 = f(S3); k = f(K); k1 = f(K1)
    gS3 = len(set(r["gid"] for r in s3)); gK = len(set(r["gid"] for r in k)); gK1 = len(set(r["gid"] for r in k1))
    rows.append([t or "합", ng, len(f(S0)), len(f(S1)), len(f(S2)), len(s3), len(k), len(k1), len(f(TO)),
                 "%d/%d" % (gS3, ng), "%d/%d" % (gK, ng), "%d/%d" % (gK1, ng), len([r for r in s3 if r["cut_this"]]), len([r for r in k if r["cut_this"]]), "%d/%d" % (len(set(r["gid"] for r in k if r["cut_this"])), ng)])
table(["상대", "판", "S0 기억에 곁 가시", "S1 +그 줄의 H가 r_d에 삶", "S2 +빌더가 빈 칸 봄(r_c)", "S3 +H가 r_c에 삶(머리 장면)", "앎(K)", "K 중 nth=1(K1)", "앎 밖(참값만)",
       "S3 있는 판", "K 있는 판", "K1 있는 판", "S3 중 cut_this", "K 중 cut_this", "cut_this K 있는 판"], rows)
print("- 같은 죽음 턴의 같은 사슬(같은 H)을 하나로 묶은 수(S3의 서로 다른 (판, H, r_d)): %d, K: %d, K1: %d. 한 가시가 곁 8칸을 한 번에 쳐서 한 사슬의 여러 칸이 한꺼번에 죽는 일이 흔하다(§6 F6 표)." % (
    len(set((r["gid"], tuple(r["H_xy"] or ()), r["r_d"]) for r in S3)), len(set((r["gid"], tuple(r["H_xy"] or ()), r["r_d"]) for r in K)),
    len(set((r["gid"], tuple(r["H_xy"] or ()), r["r_d"]) for r in K1))))
print("- 피해가 아닌 원인으로 죽은 컨베이어 중 기억에 곁 가시가 있던 것: %d (머리 표에서 뺌)." % len([r for r in scenes if not r["damage"] and r["n_holders"] > 0]))
d = [r["delay"] for r in S3]
print("- 끊김 뒤 빈 칸을 처음 본 때까지(r_c − r_d), S3 n=%d: 중앙 %s, 사분위 %s–%s, 최대 %s; 60라운드 안 %s. K n=%d: 중앙 %s." % (len(d), med(d), q(d, .25), q(d, .75), max(d) if d else "-", pct(sum(x <= 60 for x in d), len(d)), len(K), med([r["delay"] for r in K])))
print("- S3 중 r_c에 그 H가 여전히 끊김(`still_cut_at_clear`): %s." % pct(sum(1 for r in S3 if r.get("still_cut_at_clear")), len(S3)))
print("- (마①) S3 중 r_c에 참값으로 칸 곁에 산 적 가시가 있음(기억이 틀림): %s; K 중 %s." % (pct(sum(1 for r in S3 if r["truth_spike_at_clear"]), len(S3)), pct(sum(1 for r in K if r["truth_spike_at_clear"]), len(K))))
print()
print("### 1b. 앎 밖(S3−K)의 첫 막힌 조건: 선택된 빌더(앎 후보가 없으면 가장 빨리 본 빌더)\n")
c = Counter(r["best"].get("know") for r in S3)
rows = []
for t in OPP + [None]:
    f = (lambda L: [r for r in L if r["team"] == t]) if t else (lambda L: L)
    cc = Counter(r["best"].get("know") for r in f(S3))
    rows.append([t or "합", sum(cc.values()), cc["free"], cc["not_seen"], cc["no_spike_mem_at_sight"], cc["busy:ld"], cc["busy:sq"], cc["busy:eco"], cc["busy:pul"], cc["busy:cull"], cc["busy:defend"], cc["busy:home_clear"], cc["busy:emergency"]])
table(["상대", "S3", "앎 free", "잃음을 못 봄", "본 때 기억에 가시 없음", "ld 있음", "공격조", "eco", "pulser", "cull", "defend", "home_clear", "emergency"], rows)
print("- (한 장면에 후보 빌더가 여럿이면 앎 후보를 먼저 고르므로, 위는 '앎 후보가 하나라도 있으면 free'다.)\n")

print("## 2. R1c 덮개: 죽은 칸이 코어 시야 안인가 (r² ≤ 36, 코어 2×2 발판의 가장 가까운 칸에서 잼: `world_home.py:135-136 in_core_vision`, 규칙 장부 R-CORE-12)\n")
print("시야는 정적이라 잃은 턴과 빈 칸이 된 때 값이 같다. `칸+곁 가시 모두`는 칸과 r_d−1에 그 칸 곁에 서 있던 참값 적 가시 전부가 코어 시야 안(코어가 가시가 사라진 것도 봄). 곁 가시가 참값에 없던 장면(기억이 낡음)은 `곁 가시 모두`에서 칸만 본다.\n")
rows = []
def cov(L):
    a = sum(1 for r in L if r["core_vis_T"])
    b = sum(1 for r in L if r["core_vis_T"] and r["core_vis_spikes"] in (True, None))
    return a, b, len(L)
for t in OPP + [None]:
    f = (lambda L: [r for r in L if r["team"] == t]) if t else (lambda L: L)
    a3, b3, n3 = cov(f(S3)); ak, bk, nk = cov(f(K)); ao, bo, no = cov(f(TO))
    rows.append([t or "합", pct(a3, n3), pct(b3, n3), pct(ak, nk), pct(bk, nk), pct(ao, no), pct(bo, no)])
table(["상대", "S3 칸이 코어 시야", "S3 칸+곁 가시 모두", "K 칸", "K 칸+곁 가시", "앎 밖 칸", "앎 밖 칸+곁 가시"], rows)
# truth base: damage deaths with a truth spike, H cut alive at loss, truth clear exists, H alive at it
TB = [r for r in dmg if r["truth_spike_at_loss"] and r["H_alive_loss"] and r["r_truth_clear"] is not None and r["H_alive_truth_clear"]]
TBc = [r for r in TB if r["core_vis_T"] and r["core_vis_spikes"] in (True, None)]
print("참값 바탕(빌더 무관): 피해로 죽은 컨베이어, 죽을 때 곁에 참값 적 가시, 그 칸을 지나는 줄의 H가 r_d에 살아 있음, 참값으로 곁 가시가 사라지고 칸이 빈 라운드가 있고 H가 그때 삶. 상대별:\n")
rows = []
for t in OPP + [None]:
    f = (lambda L: [r for r in L if r["team"] == t]) if t else (lambda L: L)
    tb = f(TB)
    a = sum(1 for r in tb if r["core_vis_T"]); b = sum(1 for r in tb if r["core_vis_T"] and r["core_vis_spikes"] in (True, None))
    bf = sum(1 for r in tb if r["best"])
    bfk = sum(1 for r in tb if r["best"] and r["best"].get("know") == "free")
    rows.append([t or "합", len(tb), pct(a, len(tb)), pct(b, len(tb)), pct(bf, len(tb)), pct(bfk, len(tb))])
table(["상대", "참값 장면 n", "R1c: 칸이 코어 시야", "R1c: 칸+곁 가시 모두", "R1: 빌더가 빈 칸 봄(S3 꼴)", "R1: 앎(K)"], rows)

print("## 3. 설계 범위 밖 (F6): 같은 사슬에 다른 죽은 칸이 있어 한 칸만 놓으면 안 이어짐\n")
print("### 3a. relay-diag의 쌍 87(41판, `cut_b` still_cut_at_d). 시점 = 가시가 사라진 d. 사슬의 칸 = k−1 최단 이어짐 경로의 컨베이어/분배기 칸. 빠진 칸 = d에 내 컨베이어/분배기가 없는 것. (이 표의 칸은 경로 칸만이다. 가시가 죽인 곁 칸 중 경로 밖은 `n_dead_off_path`로 따로 센다.)\n")
rows = []
for t in OPP + [None]:
    L = [p for p in pairs if (p["team"] == t or t is None)]
    c = Counter(min(p["n_missing_at_d"], 5) for p in L)
    rows.append([t or "합", len(L), c[0], c[1], c[2], c[3] + c[4], c[5], pct(sum(1 for p in L if p["restore_any_single_connects"]), len(L)), pct(sum(1 for p in L if p["restore_all_missing_connects"]), len(L))])
table(["상대", "쌍", "빠진 칸 0", "1", "2", "3–4", "5+", "한 칸만 놓아도 이어짐(어느 한 칸)", "빠진 칸을 다 놓으면 이어짐"], rows)
print("### 3b. 머리 장면 S3 중 그 줄이 r_d−1에 이어져 있던 것(cut_this), 시점 = r_c(그 빌더가 빈 칸을 본 때). 경로 = r_d−1 최단 이어짐 경로. 다른 빠진 칸 = 그 경로에서 이 칸 말고 내 컨베이어/분배기가 없는 칸. '이 칸만 놓으면 이어짐'은 r_c−1 상태에 이 칸만 원래 방향으로 더해 `chain_connected`.\n")
rows = []
for t in OPP + [None]:
    for nm, L0 in (("S3", S3), ("K", K)):
        L = [r for r in L0 if (r["team"] == t or t is None) and r.get("f6_other_missing") is not None]
        c = Counter(min(r["f6_other_missing"], 4) for r in L)
        rows.append([t or "합", nm, len(L), c[0], c[1], c[2], c[3] + c[4], pct(sum(1 for r in L if r["f6_restoreT_connects"]), len(L)), pct(sum(1 for r in L if r["f6_restoreAll_connects"]), len(L)), pct(sum(1 for r in L if r["f6_missing_all_empty"]), len(L))])
table(["상대", "집합", "n(cut_this만)", "다른 빠진 칸 0", "1", "2", "3+", "이 칸만 놓으면 이어짐", "빠진 칸 전부 놓으면 이어짐", "빠진 칸이 전부 비어 있음"], rows)

print("## 4. 다시 끊김률 (F3): 바탕이 스스로 다시 놓은 사슬\n")
print("다시 놓음 = 바탕이 옛 경로 칸에 내 컨베이어를 놓은 첫 라운드 t. 이어짐 = t 이후 60라운드 안 첫 `chain_connected`. 또 끊김 = 이어진 뒤 20라운드 안에 H가 산 채 다시 끊김. 새 가시 = 처음 가시가 아닌 적 가시가 (d, 이어짐+20] 안에 태어나 죽은 칸이나 H의 체비쇼프 1에 섬(다시 놓기 전 / 후로 나눔).\n")
def f3tab(L, label):
    rows = []
    for t in OPP + [None]:
        X = [r for r in L if (r["team"] == t or t is None)]
        rec = [r for r in X if r["f3"]["rec"] is not None]
        ca = [r for r in rec if r["f3"]["cut_again"] is not None]
        ns_b = [r for r in X if r["f3"]["new_spike_before"]]
        ns_a = [r for r in X if r["f3"]["new_spike_after"]]
        ns = [r for r in X if r["f3"]["new_spike_before"] or r["f3"]["new_spike_after"]]
        ca_ns = [r for r in ca if r["f3"]["new_spike_before"] or r["f3"]["new_spike_after"]]
        rows.append([t or "합", len(X), len(rec), len(ca), len(ca_ns), len(ns), len(ns_b), len(ns_a)])
    print("### %s\n" % label)
    table(["상대", "다시 놓은 사슬 n", "그 뒤 이어짐", "이어진 뒤 20라운드 안에 또 끊김", "그중 새 가시 곁에 있음", "새 가시(전체)", "새 가시: 다시 놓기 전", "새 가시: 다시 놓은 뒤"], rows)
P3 = [p for p in pairs if p.get("f3")]
f3tab(P3, "4a. 쌍 87 중 바탕이 d 이후 옛 경로 칸에 놓은 것 (`first_conv_on_old_path` 있음)")
f3tab([r for r in S1 if r.get("f3")], "4b. S1 장면 중 바탕이 그 죽은 칸 T에 나중에 컨베이어를 놓은 것(칸 단위, 같은 사슬 여러 칸이 겹쳐 셈)")
print("- 쌍 87 중 바탕이 다시 놓은 비율: %s (cut_b 전체 표본에서는 229/729=31%%)." % pct(len(P3), len(pairs)))
print()

print("## 5. 가장 가까운 자유 빌더가 그 대신 한 일 (F5, 값 쪽)\n")
print("r_c(S3 장면)에 (i) 장면의 빌더(빈 칸을 본 그 빌더), (ii) 내 빌더 가운데 '자유'(ld 없음, 공격조/eco/pulser/cull 아님, 가지가 defend/home_clear/emergency 아님)이고 그 칸 이웃까지 걷기 거리(`scene.bfs_len`)가 가장 가까운 빌더의 그 턴 가지. `task`면 그 광석 O에 r_c부터 30라운드 안에 하베스터가 서서 코어에 이어졌나(`chain_connected`): delivering_in_30 / placed_not_delivering / no_harvester / already_delivering(r_c−1에 이미 배달 중).\n")
def f5tab(key, L, label):
    rows = []
    for t in OPP + [None]:
        X = [r for r in L if (r["team"] == t or t is None) and r.get(key)]
        c = Counter(r[key]["br"] for r in X)
        v = Counter(r[key]["val"] for r in X)
        rows.append([t or "합", len(X), c["task"], c["explore"], c["ld"], c["squad"], c["defend"] + c["home_clear"] + c["emergency"],
                     len(X) - c["task"] - c["explore"] - c["ld"] - c["squad"] - c["defend"] - c["home_clear"] - c["emergency"],
                     v["delivering_in_30"], v["placed_not_delivering"], v["no_harvester"], v["already_delivering"], v["not_ore_task"]])
    print("### %s\n" % label)
    table(["상대", "n", "task", "explore", "ld", "squad", "defend/home_clear/emergency", "그 밖", "task→delivering_in_30", "placed_not_delivering", "no_harvester", "already_delivering", "ore 목표 없음(task 아닌 가지 포함)"], rows)
f5tab("f5_scene_builder", S3, "5a. 장면의 빌더 (S3)")
f5tab("f5_nearest_free", S3, "5b. 가장 가까운 자유 빌더 (S3)")
f5tab("f5_scene_builder", K, "5c. 장면의 빌더 (K)")
f5tab("f5_nearest_free", K, "5d. 가장 가까운 자유 빌더 (K)")
x = [r["f5_nearest_free"]["dist"] for r in S3 if r.get("f5_nearest_free")]
print("- 가장 가까운 자유 빌더까지 걷기 거리(S3 n=%d): 중앙 %s, 사분위 %s–%s; 장면의 빌더와 같은 빌더인 비율 %s." % (len(x), med(x), q(x, .25), q(x, .75), pct(sum(1 for r in S3 if r.get("f5_nearest_free") and r["f5_nearest_free"]["is_scene_builder"]), len(x))))
tdel = [r["f5_scene_builder"]["t_deliv"] for r in S3 if r["f5_scene_builder"].get("t_deliv") is not None]
print("- 장면의 빌더가 task였고 30라운드 안에 배달된 경우의 걸린 라운드(n=%d): 중앙 %s." % (len(tdel), med(tdel)))
print("\n## 6. 끝난 이유 (S0 중 S2에 못 간 장면)\n")
c = Counter()
for r in S0:
    if r["n_H_feed"] == 0:
        c["그 칸을 지나는 하베스터 없음(줄만 있고 H 없음, 또는 H가 이미 죽음)"] += 1
    elif not r["H_alive_loss"]:
        c["그 줄의 H가 r_d에 죽음"] += 1
    elif not r["best"]:
        c["빈 칸을 못 봄: " + "/".join(r["clear_ends"])] += 1
    elif not r["H_alive_clear"]:
        c["H가 r_c 전에 죽음"] += 1
    else:
        c["S3"] += 1
table(["끝난 이유", "n"], sorted(c.items(), key=lambda x: -x[1]))

print("\n## 4c. 다시 끊김률, 넓은 표본: 이어져 있던 줄이 한 턴의 피해 죽음으로 끊긴 모든 사건\n")
print("사건 = (판, H, r_d)로 묶은 cut_this 장면(H 산 채). 이어짐 = r_d+1부터 200라운드 안 첫 `chain_connected`(누가 놓았든). 또 끊김 = 이어진 뒤 20라운드 안에 H가 산 채 다시 끊김. 새 가시 = 처음 가시가 아닌 적 가시가 (r_d, 이어짐+20] 안에 태어나 그 사건의 죽은 칸이나 H의 체비쇼프 1에 섬.\n")
ev = []
for g in games:
    pass
ev = [e for e in rd("games.jsonl") if e["gid"] != EXCL]
EV = [x for g in ev for x in g.get("cutev", [])]
rows = []
for t in OPP + [None]:
    X = [e for e in EV if (e["team"] == t or t is None)]
    rec = [e for e in X if e["rec"] is not None]
    ca = [e for e in rec if e["cut_again"] is not None]
    ns = [e for e in X if e["new_spike_before"] or e["new_spike_after"]]
    ca_ns = [e for e in ca if e["new_spike_before"] or e["new_spike_after"]]
    rows.append([t or "합", len(X), len(rec), len(ca), len(ca_ns), len(ns), pct(len(rec), len(X)), pct(len(ca), len(rec))])
table(["상대", "끊긴 사건 n", "다시 이어짐(200라운드 안)", "이어진 뒤 20라운드 안에 또 끊김", "그중 새 가시 곁에 있음", "새 가시(전체)", "이어짐 비율", "또 끊김 비율(이어진 것 중)"], rows)
print("- 이어진 사건의 이어짐까지 걸린 라운드(n=%d): 중앙 %s, 사분위 %s–%s." % (len([e for e in EV if e["rec"] is not None]), med([e["rec"] - e["r_d"] for e in EV if e["rec"] is not None]), q([e["rec"] - e["r_d"] for e in EV if e["rec"] is not None], .25), q([e["rec"] - e["r_d"] for e in EV if e["rec"] is not None], .75)))

# per game appendix
pg = open(os.path.join(HERE, "tables_pergame.md"), "w")
sys.stdout = pg
print("# 판별 장면 수 (report.py 부록)\n")
rows = []
for g in sorted(games, key=lambda g: (g["team"], g["map"], g["gid"])):
    L = [r for r in S3 if r["gid"] == g["gid"]]
    rows.append([g["team"], g["map"], g["gid"][:8] + "_" + g["gid"][-1], g["conv_deaths_damage"], len([r for r in S0 if r["gid"] == g["gid"]]), len([r for r in S1 if r["gid"] == g["gid"]]),
                 len(L), len([r for r in K if r["gid"] == g["gid"]]), len([r for r in K1 if r["gid"] == g["gid"]])])
table(["상대", "맵", "판", "피해로 죽은 컨베이어", "S0", "S1", "S3", "K", "K1"], rows)
