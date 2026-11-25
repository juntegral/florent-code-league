"""Tables for the _b follow-up from out/cut_b.jsonl(.gz), out/reloc_b.jsonl(.gz). python3 -I tables3b.py > tables3b.md (no verdicts)."""
import json, os, gzip, collections
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    p = os.path.join(HERE, "out", name)
    return [json.loads(l) for l in (open(p) if os.path.exists(p) else gzip.open(p + ".gz", "rt"))]


cut = load("cut_b.jsonl")
rel = load("reloc_b.jsonl")


def q(v):
    v = sorted(v)
    n = len(v)
    if n == 0:
        return "-"
    def pct(p):
        k = (n - 1) * p
        lo = int(k); hi = min(lo + 1, n - 1)
        return v[lo] + (v[hi] - v[lo]) * (k - lo)
    f = lambda x: ("%d" % x) if abs(x - round(x)) < 1e-9 else ("%.1f" % x)
    return "%s (%s–%s)" % (f(pct(.5)), f(pct(.25)), f(pct(.75)))


def pc(a, n):
    return "%d (%d%%)" % (a, round(100.0 * a / n)) if n else "0"


def star(n):
    return "*" if n < 10 else ""


uniq = {(r["gid"], r["hid"]) for r in cut}
print("# 세기 #9 후속(_b): 끊긴 하베스터의 그 뒤, 사라진 가시의 이사 (판정 없음)\n")
print("행 = (가시, 끊긴 하베스터) 쌍 %d개 (가시 행 %d개, 서로 다른 하베스터 %d개). 앞 보고의 '끊긴 하베스터 있는 가시 1,022 / 못 이어짐 909'와 같은 대상이다(가시 하나에 여러 하베스터가 끊기면 쌍이 더 많음).\n" % (
    len(cut), len({(r["gid"], r["sid"]) for r in cut}), len(uniq)))
nev = [r for r in cut if r["rec"] is None]
print("쌍 가운데 끝까지 다시 이어지지 않은 것(가시 사라짐 여부와 무관): %d (%d%%)\n" % (len(nev), round(100.0 * len(nev) / len(cut))))
print("## (a) 하베스터 자신의 죽음 vs 가시가 사라진 시각 (쌍 기준)\n")
cats = [("died_before_gone", "가시가 사라지기 전에 하베스터 죽음"), ("died_same_round", "같은 턴에 죽음"), ("died_after_gone", "가시가 사라진 뒤에 하베스터 죽음"),
        ("never_died", "하베스터는 판 끝까지 안 죽음"), ("died_spike_stood", "가시가 판 끝까지 서 있었고 하베스터가 죽음")]
print("| 범주 | 전체 쌍 | 그중 끝까지 재이어짐 없음 | 서로 다른 하베스터 |\n|---|---|---|---|")
for k, lab in cats:
    sub = [r for r in cut if r["cat"] == k]
    print("| %s | %s | %d | %d |" % (lab, pc(len(sub), len(cut)), sum(1 for r in sub if r["rec"] is None), len({(r["gid"], r["hid"]) for r in sub})))
nd = sum(1 for r in cut if r["d"] is None)
print("\n(가시가 판 끝까지 안 사라진 쌍 %d개는 '가시 사라진 뒤'가 없어 (b)에서 제외; 위 표에서 never_died 중 이런 것은 n=%d)\n" % (
    nd, sum(1 for r in cut if r["cat"] == "never_died" and r["d"] is None)))
print("재이어짐을 (가시가 사라지기 전 / 사라진 뒤 / 가시가 안 사라짐) 시각으로 나눔(재이어짐 있는 쌍만):\n")
rc = [r for r in cut if r["rec"] is not None]
b4 = sum(1 for r in rc if r["d"] is not None and r["rec"] < r["d"])
af = sum(1 for r in rc if r["d"] is not None and r["rec"] >= r["d"])
nn = sum(1 for r in rc if r["d"] is None)
print("재이어짐 쌍 %d: 가시 사라지기 전 %d, 사라진 뒤(≥ d) %d, 가시가 안 사라진 판 %d\n" % (len(rc), b4, af, nn))

print("## (b) 가시가 사라진 순간 하베스터가 살아 있고 아직 끊겨 있는 것\n")
B = [r for r in cut if r.get("alive_at_gone") and r.get("still_cut_at_d")]
print("대상(가시가 사라지고, 하베스터가 d에 살아 있고, d에 아직 끊김): n=%d (그 외 살아 있으나 d 전에 재이어짐: %d)\n" % (
    len(B), sum(1 for r in cut if r.get("alive_at_gone") and not r.get("still_cut_at_d"))))


def blk(sub, lab):
    n = len(sub)
    ra = [r["rounds_alive_after"] for r in sub]
    fb = [r["first_builder_near"] - r["d"] for r in sub if r["first_builder_near"] is not None]
    fp = [r["first_conv_on_old_path"] - r["d"] for r in sub if r["first_conv_on_old_path"] is not None]
    fs = [r["first_seen_tile"] - r["d"] for r in sub if r["first_seen_tile"] is not None]
    fe = [r["first_seen_empty"] - r["d"] for r in sub if r["first_seen_empty"] is not None]
    print("| %s | %d%s | %s | %s · %s | %s · %s | %s · %s | %s · %s | %d |" % (
        lab, n, star(n), q(ra), pc(len(fb), n), q(fb), pc(len(fp), n), q(fp), pc(len(fs), n), q(fs), pc(len(fe), n), q(fe),
        sum(1 for r in sub if r["rec"] is not None)))


print("| 묶음 | n | 가시 사라진 뒤 하베스터 생존 라운드 중앙(Q1–Q3) | 끊긴 자리 Cheb≤2에 우리 빌더 든 쌍 · 지연(d→) | 옛 줄 칸에 우리 컨베이어 놓임 · 지연 | 가시 칸이 우리 시야에 듦 · 지연 | 시야 안에서 빈 칸으로 봄 · 지연 | 그 뒤 재이어짐 있음 |\n|---|---|---|---|---|---|---|---|")
blk(B, "전체")
for lab, f in (("코어 거리 모름(생략)", None),):
    pass
for lab, ff in (("r1-8", lambda r: r["band"] == "r1-8"), ("r9-25", lambda r: r["band"] == "r9-25"), ("v12", lambda r: r["version"] == 12), ("v15–18", lambda r: 15 <= r["version"] <= 18)):
    blk([r for r in B if ff(r)], lab)
print()
print("(b) 대상 중 생존 라운드 0(사라진 턴에 이미 마지막 라운드): %d. 가시가 사라지기 전(턴 k+1…d−1)에 빌더가 끊긴 자리 Cheb≤2에 있었던 쌍: %s; 가시 존재 중 옛 줄 칸에 컨베이어가 놓인 쌍: %s\n" % (
    sum(1 for r in B if r["rounds_alive_after"] == 0), pc(sum(1 for r in B if r["builder_near_before_gone"]), len(B)), pc(sum(1 for r in B if r["conv_on_old_path_while_spike"] is not None), len(B))))
print("### 위 대상을 뺀 보조: 가시가 안 사라진 판(d 없음)의 끊긴 쌍 중 하베스터가 판 끝까지 산 것\n")
Z = [r for r in cut if r["d"] is None and r["cat"] == "never_died"]
print("n=%d; 끊긴 뒤(k) → 판 끝 라운드 중앙 %s\n" % (len(Z), q([r["n"] - 1 - r["k"] for r in Z])))
print("### 위 (b) 대상의 분포 조각 (생존 라운드)\n")
c = collections.Counter(min(r["rounds_alive_after"] // 10 * 10, 100) for r in B)
print(" ".join("%s:%d" % (("100+" if k == 100 else "%d-%d" % (k, k + 9)), c[k]) for k in sorted(c)))
print()

print("## (c) 피해 없이 사라진 가시: 근처(Cheb≤3)에 적이 새 가시를 5라운드 안에 짓는가\n")
print("대상 = part1 가시 중 d가 있는 것. 새 가시 b' 는 다른 가시 개체(같은 칸 재건축 포함)이고 b' ∈ [d, d+5](뒤) 또는 [d−5, d+5](앞뒤)이다. 판이 d+5 전에 끝난 것은 '관측 완전' 열에서 뺀다.\n")
print("| 사라진 방식 | n | 관측 완전(판이 d+5 이상 지속) n | 뒤 [d,d+5]에 새 가시 · 지연 d→b' 중앙(Q1–Q3) | 앞뒤 [d−5,d+5]에 새 가시 | 새 가시 개수 중앙(뒤 창, 있는 것) | 5라운드 밖(그 뒤라도) 근처 새 가시가 한 번이라도 | 가시 수명 중앙 |\n|---|---|---|---|---|---|---|---|")


def rb(sub, lab):
    n = len(sub)
    full = [r for r in sub if r["d"] + 5 <= r["n"] - 1]
    aft = [r for r in full if r["new_after"] is not None]
    win = [r for r in full if r["new_win"] is not None]
    print("| %s | %d%s | %d | %s · %s | %s | %s | %s | %s |" % (
        lab, n, star(n), len(full), pc(len(aft), len(full)), q([r["new_after"] for r in aft]), pc(len(win), len(full)),
        q([r["n_new_after"] for r in aft]), pc(sum(1 for r in sub if r["new_any_later"]), n), q([r["life"] for r in sub])))


rb([r for r in rel if r["nodmg"]], "피해 없이 사라짐(체력 이벤트 없음)")
rb([r for r in rel if not r["nodmg"]], "피해로 죽음(비교)")
rb(rel, "전체(d 있는 가시)")
print()
print("### 피해 없이 사라짐의 분할\n")
print("| 묶음 | n | 관측 완전 | 뒤 창에 새 가시 · 지연 | 앞뒤 창에 새 가시 | 새 가시 개수 | 그 뒤라도 | 수명 |\n|---|---|---|---|---|---|---|---|")
N = [r for r in rel if r["nodmg"]]
for lab, ff in (("수명 17–24", lambda r: 17 <= r["life"] <= 24), ("수명 <17", lambda r: r["life"] < 17), ("수명 >24", lambda r: r["life"] > 24),
                ("r1-8", lambda r: r["band"] == "r1-8"), ("r9-25", lambda r: r["band"] == "r9-25"),
                ("v12", lambda r: r["version"] == 12), ("v15–18", lambda r: 15 <= r["version"] <= 18)):
    rb([r for r in N if ff(r)], lab)
print()
print("지연 분포(뒤 창, 피해 없이 사라짐): " + str(sorted(collections.Counter(r["new_after"] for r in N if r["new_after"] is not None and r["d"] + 5 <= r["n"] - 1).items())))
