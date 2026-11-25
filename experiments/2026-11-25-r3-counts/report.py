"""R3 counts, step 2: tables from out/events.jsonl.gz and r1-counts out/games.jsonl (no new measurement). Headline = 69 games (EXCL70 left out).
  python3 -I experiments/2026-11-25-r3-counts/report.py > experiments/2026-11-25-r3-counts/tables.md"""
import gzip, json, os, statistics
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.join(HERE, "..", "2026-11-25-r1-counts")
EXCL = "8b59d180-7c76-4f8a-82d4-b423eafff352_game_4"
games = [json.loads(l) for l in open(os.path.join(R1, "out", "games.jsonl"))]
ev_all = [json.loads(l) for l in gzip.open(os.path.join(HERE, "out", "events.jsonl.gz"), "rt")]
G70 = [e for e in ev_all if e["gid"] == EXCL]
ev = [e for e in ev_all if e["gid"] != EXCL]
games = [g for g in games if g["gid"] != EXCL]
OPP = sorted(set(g["team"] for g in games))
ng = Counter(g["team"] for g in games)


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


def dist(xs):
    return "n=%d 중앙 %s 사분위 %s–%s 최대 %s" % (len(xs), med(xs), q(xs, .25), q(xs, .75), max(xs) if xs else "-")


def by(rows):
    d = defaultdict(list)
    for r in rows:
        d[r["team"]].append(r)
    return d


def per_opp(fn, head, extra_total=True):
    rows = []
    d = by(ev)
    for o in OPP:
        rows.append([o, ng[o]] + fn(d.get(o, [])))
    rows.append(["합", sum(ng.values())] + fn(ev))
    table(["상대", "판"] + head, rows)


def ngames(rs):
    return len(set(r["gid"] for r in rs))


print("# R3 장면 세기 (기계 일, 판정 없음): 표\n")
print("명령: `python3 -I experiments/2026-11-25-r3-counts/report.py > experiments/2026-11-25-r3-counts/tables.md`. 표본 = r1-counts의 v15 서버 판 로컬 재현 %d판(70번째 판 %s 제외, 그 판의 사건 %d개는 따로), fidelity null 70/70. 정의는 `events.py` 머리와 README.\n" % (len(games), EXCL[:8] + "_game_4", len(G70)))

# ---------- 0 universe
print("## 0. 사건 모집단 (끊겼는데 H가 산 사슬 사건 = (판, H, 끊긴 라운드 rc))\n")
print("- `cut_this`: r1-counts 장면 중 피해로 죽은 컨베이어가 r_d−1에 이어져 있던 H의 줄을 r_d에 끊은 (판, H, r_d). `쌍`: relay-diag 쌍 87(k = 끊긴 라운드)의 (판, H, k). 둘의 합집합이 아래 사건이다.\n")


def f0(rs):
    st = Counter(r["status"] for r in rs)
    return [len(rs), ngames(rs), sum(r["cut_this"] for r in rs), sum(r["pair"] for r in rs), sum(r["cut_this"] and r["pair"] for r in rs),
            st["clear"], st["healed"], st["h_dead"], st["game_end"], st["no_path_at_cut"]]


per_opp(f0, ["사건 n", "사건 있는 판", "cut_this", "쌍", "둘 다", "참값 비움(clear)", "바탕이 먼저 다 다시 이음(healed)", "H 죽음(비움 전)", "판 끝(비움 전)", "경로 없음(rc−1에 이어져 있지 않음)"])
print("- 비움 전 H 죽음/판 끝인 사건의 마지막 막힘 조건(마지막으로 본 라운드에서): " + ", ".join("%s %d" % (k, v) for k, v in sorted(Counter(r["last_block"] for r in ev if r["status"] in ("h_dead", "game_end")).items(), key=lambda x: str(x[0]))) + " (occupied = 빠진 칸에 우리 줄이 아닌 건물, spike = 칸 곁 체비쇼프 1에 산 적 가시)\n")
print("- r1-counts S3(머리 장면: 빌더가 빈 칸을 보고 H가 r_c에 삶)에 든 cut_this 사건 n=%d(판 %d). 이 표의 사건은 S3 밖도 포함한다.\n" % (sum(r["s3"] for r in ev), ngames([r for r in ev if r["s3"]])))
print("- 모집단별 합: cut_this n=%d(판 %d), 쌍 n=%d(판 %d), 합집합 n=%d(판 %d). 같은 (판, H, rc) 키가 다른 상대·같은 맵에서 반복될 수 있다(서버 판 짝).\n" % (
    sum(r["cut_this"] for r in ev), ngames([r for r in ev if r["cut_this"]]), sum(r["pair"] for r in ev), ngames([r for r in ev if r["pair"]]), len(ev), ngames(ev)))

# ---------- 1 truth clear
print("## 1. 참값: 빠진 칸 M이 모두 비고 곁에 산 적 가시가 없어진 때 r_t (H가 살아 있을 때만)\n")
print("r_t = rc 뒤 첫 r, 스냅숏 r−1에서 M_r(옛 경로 중 내 컨베이어/분배기가 아닌 칸)의 모든 칸에 건물(빌더 제외)이 없고 그 칸들의 체비쇼프 1 안에 적 가시가 없음.\n")


def f1(rs):
    cl = [r for r in rs if r["status"] == "clear"]
    d = [r["delay_clear"] for r in cl]
    return [len(rs), len(cl), pct(len(cl), len(rs)), ngames(cl), "%s / %s–%s / %s" % (med(d), q(d, .25), q(d, .75), max(d) if d else "-")]


per_opp(f1, ["사건 n", "r_t 있음 n", "비율", "있는 판", "r_t−rc 중앙 / 사분위 / 최대"])
for nm, sub in (("cut_this만 n=%d", [r for r in ev if r["cut_this"]]), ("쌍 n=%d", [r for r in ev if r["pair"]])):
    cl = [r for r in sub if r["status"] == "clear"]
    print("- %s: r_t 있음 %s, 지연 %s" % (nm % len(sub), pct(len(cl), len(sub)), dist([r["delay_clear"] for r in cl])))
print()

# ---------- 2 coverage
print("## 2. 관찰 덮개: M의 칸마다 어느 빌더가 사라짐을 `lost` 로그로 봤나\n")
print("M = r_t가 있으면 r_t의 M_r, 없으면 마지막으로 본 라운드(H 죽음 직전·판 끝, healed는 rc+1)의 M. 빌더가 본 칸 = rc..기준 라운드 사이 그 빌더의 `lost (2|3,1,x,y)`. 분류는 서로 겹치지 않는다: 한 빌더가 M 전부(단독) / 둘 이상 합쳐 전부(합침) / 빌더들이 못 본 칸이 있으나 전부 코어 시야(r²≤36) 안(빌더+코어) / 빌더가 본 칸이 없고 코어가 전부(코어만) / 어느 빌더도 코어도 못 본 칸이 있음(못 봄).\n")
CATS = [("single", "한 빌더가 전부"), ("union", "둘 이상 합쳐 전부"), ("union_core", "빌더 합침+코어로 전부"), ("core_only", "코어만(빌더 0)"), ("unseen", "못 본 칸 있음")]


def f2(rs):
    c = Counter(r["cov_cat"] for r in rs if r["status"] != "no_path_at_cut")
    n = sum(c.values())
    return [n] + ["%d (%d%%)" % (c[k], round(100 * c[k] / n)) if n else "0" for k, _ in CATS] + [pct(sum(r["core_vis_all_M"] for r in rs if r["status"] != "no_path_at_cut"), n)]


print("### 2a. 모든 사건\n")
per_opp(f2, ["사건 n"] + [n for _, n in CATS] + ["코어 시야에 M 전부(core saw, 참값)"])
print("### 2b. r_t 있는 사건만 (M = r_t 때의 빠진 칸)\n")
rows = []
d = by([r for r in ev if r["status"] == "clear"])
for o in OPP + ["합"]:
    rs = d.get(o, []) if o != "합" else [r for r in ev if r["status"] == "clear"]
    rows.append([o] + f2(rs))
table(["상대", "사건 n"] + [n for _, n in CATS] + ["코어 시야에 M 전부"], rows)
ok = [r for r in ev if r["status"] != "no_path_at_cut"]
print("- 칸 단위(2a 사건의 M 칸 전체): 합 n=%d칸 중 코어 시야 안 %d칸. 못 본 칸이 있는 사건 %d개의 못 본 칸 수: %s; 그 못 본 칸이 전부 코어 시야인 사건 %d/%d.\n" % (
    sum(r["k_ref"] for r in ok), sum(r["core_vis_n"] for r in ok), sum(1 for r in ok if r["unseen_tiles"]),
    dist([len(r["unseen_tiles"]) for r in ok if r["unseen_tiles"]]), sum(1 for r in ok if r["unseen_tiles"] and r["core_vis_unseen_all"]), sum(1 for r in ok if r["unseen_tiles"])))
un = [r for r in ok if r["cov_cat"] == "union"]
print("- 합침 사건(n=%d)에서 M을 덮는 데 필요한 빌더 수(탐욕 최소): %s\n" % (len(un), dict(Counter(r.get("n_union_min") for r in un))))

# ---------- 3 builders at r_t
print("## 3. r_t에 그 덮는 빌더가 살아 있고 자유로운가, 걸음 거리, 기억에 가시가 남았나 (참값 대 기억 나눔)\n")
print("대상 = r_t 있는 사건 가운데 '단독' 덮개 사건(덮는 빌더 = 단독으로 M을 다 본 빌더들)과 '합침' 사건(덮는 빌더 = M의 칸을 하나 이상 본 빌더들). 자유 = 그 라운드 r_t의 BR 줄에서 ld 없음·sq/eco/pul/cull 0·가지가 defend/home_clear/emergency 아님. 거리 = r_t−1 스냅숏에서 M 칸의 네 이웃 중 가장 가까운 칸까지 걸음(`bfs_len`). 기억 가시 = 그 빌더의 마지막 ESP(≤ r_t)에 M 칸 체비쇼프 1 안의 가시가 있음. r_t는 참값으로 가시가 없는 때이므로 기억 가시는 낡은 기억이다.\n")
cl = [r for r in ev if r["status"] == "clear"]


def best_state(r):
    rows = r.get("at_clear", [])
    if not rows:
        return "no_builder"
    al = [x for x in rows if x["alive"]]
    if not al:
        return "all_dead"
    fr = [x for x in al if x.get("free")]
    if not fr:
        return "alive_not_free"          # alive but busy, or no turn record at r_t
    ok_mem = [x for x in fr if not x.get("mem_spike")]
    if ok_mem:
        return "free_mem_clear"
    return "free_mem_spike"


ST = [("no_builder", "덮는 빌더 0(코어만)"), ("all_dead", "모두 죽음"), ("alive_not_free", "산 빌더 있으나 자유 아님(바쁨/턴 기록 없음)"), ("free_mem_spike", "자유인 산 빌더 있으나 모두 기억에 가시 남음(낡은 기억)"), ("free_mem_clear", "자유이고 기억도 비어 있음(켜짐 가능)")]


def f3(rs):
    c = Counter(best_state(r) for r in rs)
    n = len(rs)
    return [n] + ["%d (%d%%)" % (c[k], round(100 * c[k] / n)) if n else "0" for k, _ in ST]


for nm, sub in (("단독 덮개", [r for r in cl if r["cov_cat"] == "single"]), ("합침(빌더 합침+코어) 덮개", [r for r in cl if r["cov_cat"] in ("union", "union_core")]), ("r_t 있는 모든 사건(빌더 없는 것 포함)", cl)):
    print("### 3 (%s)\n" % nm)
    rows = []
    d = by(sub)
    for o in OPP:
        rows.append([o] + f3(d.get(o, [])))
    rows.append(["합"] + f3(sub))
    table(["상대", "사건 n"] + [n for _, n in ST], rows)
sub = [r for r in cl if r["cov_cat"] == "single"]
sing = [x for r in sub for x in r.get("at_clear", []) if x["single"]]
print("- 단독 덮개 사건의 단독 덮는 빌더-행 n=%d: 살아 있음 %s; 턴 기록 있음 %s; 자유 %s; 기억에 가시 남음 %s; r_t에 M 칸이 시야(r²≤20) 안 %s." % (
    len(sing), pct(sum(x["alive"] for x in sing), len(sing)), pct(sum(x["rec"] for x in sing), len(sing)), pct(sum(bool(x.get("free")) for x in sing), len(sing)),
    pct(sum(bool(x.get("mem_spike")) for x in sing), len(sing)), pct(sum(bool(x.get("in_vis")) for x in sing), len(sing))))
dd = []
for r in sub:
    L = [x["dist"] for x in r.get("at_clear", []) if x["single"] and x["alive"] and x.get("free") and x.get("dist") is not None]
    if L:
        dd.append(min(L))
print("- 단독 덮개 사건 중 자유인 산 빌더가 있는 사건의 최근접 걸음 거리: %s; 거리 ≤ 4인 사건 %s." % (dist(dd), pct(sum(x <= 4 for x in dd), len(dd))))
dd2 = []
for r in sub:
    L = [x["dist"] for x in r.get("at_clear", []) if x["single"] and x["alive"] and x.get("dist") is not None]
    if L:
        dd2.append(min(L))
print("- (자유 아닌 것도 포함) 단독 덮개 사건의 산 빌더 최근접 걸음 거리: %s." % dist(dd2))
mb = Counter(x.get("br") for r in sub for x in r.get("at_clear", []) if x["single"] and x["alive"] and x["rec"] and not x.get("free"))
print("- 단독 덮개의 산 빌더 중 자유 아닌 것의 r_t 가지: %s\n" % dict(mb))

# ---------- 4 memory fire
print("## 4. §14.5의 정확한 조건(기억 기준)의 장면: 한 빌더가 M 전부의 사라짐을 봤고, 그 빌더 기억에 M 곁 가시가 없고, M 한 칸 이상이 시야(r²≤20) 안, H가 서 있고(참값으로 근사: H 기억 로그 없음), 자유\n")
print("장면 = 사건마다 rc+1부터 H 죽음 직전까지 처음으로 조건이 서는 라운드 r_f (그 라운드에서 선 빌더가 여럿이면 `n_fire_builders`). 참값 쪽: M 곁에 산 적 가시가 실제로 있으면 '잘못 켜짐(가시)', M 칸에 건물이 실제로 있으면 '잘못 켜짐(점유)'.\n")


def f4(rs):
    fr = [r for r in rs if r["fire"]]
    f = [r["fire"] for r in fr]
    wrong_sp = sum(1 for x in f if x["truth_spike"] > 0)
    wrong_oc = sum(1 for x in f if x["truth_occ"] > 0)
    right = sum(1 for x in f if x["truth_spike"] == 0 and x["truth_occ"] == 0)
    return [len(rs), len(fr), ngames(fr), right, ngames([r for r in fr if r["fire"]["truth_spike"] == 0 and r["fire"]["truth_occ"] == 0]), wrong_sp, wrong_oc, sum(1 for r in fr if r["status"] == "clear" and r["fire"]["r"] < r["r_t"]),
            sum(1 for r in fr if r["status"] == "clear" and r["fire"]["r"] >= r["r_t"])]


per_opp(f4, ["사건 n", "장면(조건 섬) n", "장면 있는 판", "참값도 맞음(가시 없음·점유 없음) n", "그 판", "잘못 켜짐: 곁에 산 가시", "잘못 켜짐: 칸 점유", "r_t 전에 켬(r_t 있는 사건 중)", "r_t 이후 켬"])
fr = [r for r in ev if r["fire"]]
print("- 장면 n=%d: 켜진 때까지 rc→r_f 지연 %s; r_t 있는 장면의 r_f−r_t %s; 켠 가지 %s; 켠 라운드의 걸음 거리 %s." % (
    len(fr), dist([r["fire"]["delay"] for r in fr]), dist([r["fire"]["r"] - r["r_t"] for r in fr if r["status"] == "clear"]),
    dict(Counter(r["fire"]["br"] for r in fr)), dist([r["fire"]["dist"] for r in fr if r["fire"]["dist"] is not None])))
print("- 잘못 켜진 장면의 칸을 차지한 건물(종류/팀, 장면 n=%d 중): %s" % (len(fr), dict(Counter(k for r in fr for k in r["fire"]["occ_kinds"]))))
print("- 장면이 없는 사건 n=%d 중 r_t 있음 %d (참값은 비었으나 조건이 안 섬), r_t 없음 %d." % (len(ev) - len(fr), sum(1 for r in ev if not r["fire"] and r["status"] == "clear"), sum(1 for r in ev if not r["fire"] and r["status"] != "clear")))
for nm, sub in (("cut_this", [r for r in ev if r["cut_this"]]), ("쌍", [r for r in ev if r["pair"]])):
    s2 = [r for r in sub if r["fire"]]
    print("- 모집단 %s: 사건 n=%d, 장면 n=%d(판 %d), 참값도 맞음 n=%d." % (nm, len(sub), len(s2), ngames(s2), sum(1 for r in s2 if r["fire"]["truth_spike"] == 0 and r["fire"]["truth_occ"] == 0)))
print()
# why no fire among truth-clear events
nf = [r for r in ev if r["status"] == "clear" and not r["fire"]]
print("- r_t는 있으나 장면이 없는 사건 n=%d의 덮개 분류: %s\n" % (len(nf), dict(Counter(r["cov_cat"] for r in nf))))

# ---------- 5 k and W
print("## 5. 묶음 크기 k = |M|, 창 W = 2k + 4 + 4 (P = 4)\n")


def kd(xs):
    c = Counter(xs)
    return " ".join("%d:%d" % (k, c[k]) for k in sorted(c))


A = [r for r in ev if r["status"] != "no_path_at_cut"]
rows = []
for nm, rs, key in (("모든 사건(rc+1의 M0)", A, "k0"), ("r_t 있는 사건(r_t의 M)", [r for r in ev if r["status"] == "clear"], "k_ref"), ("장면(r_f의 M)", [r for r in ev if r["fire"]], None)):
    ks = [r["fire"]["k"] for r in rs] if key is None else [r[key] for r in rs]
    W = [2 * k + 8 for k in ks]
    rows.append([nm, len(ks), med(ks), "%s–%s" % (q(ks, .25), q(ks, .75)), max(ks) if ks else "-", med(W), "%s–%s" % (q(W, .25), q(W, .75)), max(W) if W else "-", kd(ks)])
table(["집합", "n", "k 중앙", "k 사분위", "k 최대", "W 중앙", "W 사분위", "W 최대", "k 분포(k:개수)"], rows)
print("상대별 k (장면, n):\n")
rows = []
d = by([r for r in ev if r["fire"]])
for o in OPP:
    ks = [r["fire"]["k"] for r in d.get(o, [])]
    rows.append([o, len(ks), med(ks), max(ks) if ks else "-", kd(ks)])
table(["상대", "장면 n", "k 중앙", "k 최대", "k 분포"], rows)
print("상대별 k (r_t 있는 사건, n):\n")
rows = []
d = by([r for r in ev if r["status"] == "clear"])
for o in OPP:
    ks = [r["k_ref"] for r in d.get(o, [])]
    rows.append([o, len(ks), med(ks), max(ks) if ks else "-", kd(ks)])
table(["상대", "사건 n", "k 중앙", "k 최대", "k 분포"], rows)

# ---------- 6 end guard
print("## 6. 판 끝 가까이 막음: 남은 라운드 × 2.5 < 3·k\n")
print("남은 라운드 = (판 라운드 수 − 1) − 기준 라운드. 기준 라운드 = 장면은 r_f, r_t 있는 사건은 r_t. k = 그 라운드의 |M|. 3·k = 바탕 컨베이어 값(k칸 × 3).\n")
rows = []
for nm, rs, rk, kk in (("장면(r_f, k = r_f의 M)", [r for r in ev if r["fire"]], lambda r: r["fire"]["r"], lambda r: r["fire"]["k"]),
                       ("r_t 있는 사건(r_t, k = r_t의 M)", [r for r in ev if r["status"] == "clear"], lambda r: r["r_t"], lambda r: r["k_ref"])):
    rem = [r["n_rounds"] - 1 - rk(r) for r in rs]
    g = sum(1 for r, x in zip(rs, rem) if x * 2.5 < 3 * kk(r))
    rows.append([nm, len(rs), pct(g, len(rs)), med(rem), min(rem) if rem else "-", sorted(rem)[:6]])
table(["집합", "n", "막힘(남은×2.5 < 3k) 몫", "남은 라운드 중앙", "최소", "남은 라운드 가장 작은 6"], rows)
d = by([r for r in ev if r["fire"]])
rows = []
for o in OPP + ["합"]:
    rs = d.get(o, []) if o != "합" else [r for r in ev if r["fire"]]
    g = sum(1 for r in rs if (r["n_rounds"] - 1 - r["fire"]["r"]) * 2.5 < 3 * r["fire"]["k"])
    rows.append([o, len(rs), pct(g, len(rs))])
table(["상대", "장면 n", "막힘 몫"], rows)
print("- n_rounds(판 길이) 분포, 사건 n=%d: %s" % (len(ev), dist([r["n_rounds"] for r in ev])))
