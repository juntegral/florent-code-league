"""Tables for counts #9 from out/timeline.jsonl(.gz). python3 -I tables3.py > tables3.md  (no verdicts)."""
import json, os, gzip, collections, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "out", "timeline.jsonl")
rows = [json.loads(l) for l in (open(P) if os.path.exists(P) else gzip.open(P + ".gz", "rt"))]
G = [json.loads(l) for l in (open(os.path.join(HERE, "out", "games3.jsonl")) if os.path.exists(os.path.join(HERE, "out", "games3.jsonl")) else gzip.open(os.path.join(HERE, "out", "games3.jsonl.gz"), "rt"))]


def q(v):
    v = sorted(v)
    n = len(v)
    if n == 0:
        return "-"
    def pct(p):
        k = (n - 1) * p
        lo = int(k)
        hi = min(lo + 1, n - 1)
        return v[lo] + (v[hi] - v[lo]) * (k - lo)
    f = lambda x: ("%d" % x) if abs(x - round(x)) < 1e-9 else ("%.1f" % x)
    return "%s (%s–%s)" % (f(pct(.5)), f(pct(.25)), f(pct(.75)))


def star(n):
    return "*" if n < 10 else ""


def km_median(pairs):
    """pairs (time, event 1/0). Kaplan-Meier median (None if the curve stays above 0.5)."""
    pairs = sorted(pairs)
    atrisk = len(pairs)
    s = 1.0
    i = 0
    while i < len(pairs):
        t = pairs[i][0]
        d = c = 0
        while i < len(pairs) and pairs[i][0] == t:
            d += pairs[i][1]
            c += 1 - pairs[i][1]
            i += 1
        if d:
            s *= 1 - d / atrisk
            if s <= 0.5:
                return t
        atrisk -= d + c
    return None


def delay(r, key):
    return (r[key] - r["b"]) if r.get(key) is not None else None


def S(rs, label):
    n = len(rs)
    arr = [delay(r, "arrive") for r in rs if r["arrive"] is not None]
    fa = [delay(r, "first_attack") for r in rs if r["first_attack"] is not None]
    ft = [delay(r, "first_turret_hit") for r in rs if r["first_turret_hit"] is not None]
    died = [r["d"] - r["b"] for r in rs if r["d"] is not None]
    km = km_median([((r["d"] - r["b"]) if r["d"] is not None else (r["n"] - 1 - r["b"]), 1 if r["d"] is not None else 0) for r in rs])
    # death before first adjacent building (damage) death
    sf = sum(1 for r in rs if r["d"] is not None and (r["adj_death_dmg"] is None or r["d"] < r["adj_death_dmg"]))
    sm = sum(1 for r in rs if r["d"] is not None and r["adj_death_dmg"] is not None and r["d"] == r["adj_death_dmg"])
    bf = sum(1 for r in rs if r["adj_death_dmg"] is not None and (r["d"] is None or r["adj_death_dmg"] < r["d"]))
    nn = sum(1 for r in rs if r["d"] is None and r["adj_death_dmg"] is None)
    ti = [r["ti"] for r in rs]
    return {"label": label, "n": n, "arr": arr, "fa": fa, "ft": ft, "died": died, "km": km, "sf": sf, "sm": sm, "bf": bf, "nn": nn, "ti": ti,
            "adjd": [r["adj_death_dmg"] - r["b"] for r in rs if r["adj_death_dmg"] is not None]}


def pr(s):
    n = s["n"]
    pc = lambda a: ("%d%%" % round(100.0 * a / n)) if n else "-"
    return "| %s | %d%s | %d (%s) · %s | %d (%s) · %s | %d (%s) · %s | %d (%s) · %s / KM %s | %s %s %s %s | %s | %s |" % (
        s["label"], n, star(n), len(s["arr"]), pc(len(s["arr"])), q(s["arr"]), len(s["fa"]), pc(len(s["fa"])), q(s["fa"]),
        len(s["ft"]), pc(len(s["ft"])), q(s["ft"]), len(s["died"]), pc(len(s["died"])), q(s["died"]),
        s["km"] if s["km"] is not None else ">max",
        "S첫 %s" % pc(s["sf"]), "같은 %s" % pc(s["sm"]), "건물첫 %s" % pc(s["bf"]), "둘다없음 %s" % pc(s["nn"]),
        q(s["adjd"]) + " n=%d" % len(s["adjd"]), q(s["ti"]))


HDR = ("| 묶음 | n | 빌더 도착(Cheb≤2) 지연 b→: 관측 n(비율) · 중앙(Q1–Q3) | 첫 빌더 공격 지연 | 첫 거너/센티넬 타격 지연 | 수명 b→d: 죽은 n(비율) · 중앙(Q1–Q3) / KM중앙 "
       "| 가시 죽음 vs 첫 인접 건물 피해죽음 | 첫 인접 건물 피해죽음 b→ | Ti(기준값, 중앙 Q1–Q3) |\n|---|---|---|---|---|---|---|---|---|")


def table(rs, groups):
    print(HDR)
    for lab, f in groups:
        sub = [r for r in rs if f(r)]
        print(pr(S(sub, lab)))
    print()


p1 = [r for r in rows if r["part"] == "part1"]
p4 = [r for r in rows if r["part"] == "part4"]
print("# 세기 #9: 가시가 줄로 온 뒤의 우리 응답 (판정 없음)\n")
print("판 %d, 행: part1(적 가시, 이미 서 있던 우리 컨베이어·하베스터 곁) %d, part4(우리 가시/센티넬/거너, 이미 서 있던 적 줄 곁) %d\n" % (len(G), len(p1), len(p4)))
print("## 1. 전체 (part1)\n")
table(p1, [("전체", lambda r: True)])
cs = collections.Counter(r["cause"] for r in p1)
print("가시 죽음 원인(마지막 타격 턴 기준, n=%d): %s\n" % (len(p1), ", ".join("%s %d" % kv for kv in cs.most_common())))
nb = collections.Counter(r["rec"]["status"] for r in p1)
print("재이어짐(첫 인접 건물 피해죽음 턴 기준; 그 턴에 이어짐→끊김이 된 살아 있는 하베스터 기준) 상태: %s\n" % ", ".join("%s %d" % kv for kv in nb.most_common()))
dl = [r["rec"]["delay"] for r in p1 if r["rec"]["status"] == "reconnected"]
print("재이어짐 지연(인접 건물 죽은 턴 → 이어진 턴, reconnected n=%d): %s; 끊긴 하베스터 수 중앙 %s\n" % (len(dl), q(dl), q([r["rec"]["n_cut"] for r in p1 if r["rec"]["n_cut"]])))
# response in time
t1 = [r for r in p1 if r["adj_death_dmg"] is not None]
print("첫 인접 건물 피해죽음이 있는 가시 n=%d: 그 죽음 이전(≤ 죽음 턴) 빌더 도착 있음 %d, 도착이 죽음 뒤 %d, 도착 없음(가시 수명 안) %d; 첫 빌더 공격이 죽음 이전 %d; 첫 거너/센티넬 타격이 죽음 이전 %d\n" % (
    len(t1), sum(1 for r in t1 if r["arrive"] is not None and r["arrive"] <= r["adj_death_dmg"]),
    sum(1 for r in t1 if r["arrive"] is not None and r["arrive"] > r["adj_death_dmg"]), sum(1 for r in t1 if r["arrive"] is None),
    sum(1 for r in t1 if r["first_attack"] is not None and r["first_attack"] <= r["adj_death_dmg"]),
    sum(1 for r in t1 if r["first_turret_hit"] is not None and r["first_turret_hit"] <= r["adj_death_dmg"])))
print("Ti 구성(합, 기준값): 공격 %d회×2, 치유 %d회×1, 거너 지음 %d×20, 센티넬 지음 %d×30; Ti=0인 가시 %d (%d%%)\n" % (
    sum(r["attacks_b1"] for r in p1), sum(r["heals"] for r in p1), sum(r["gunner_builds"] for r in p1), sum(r["sentinel_builds"] for r in p1),
    sum(1 for r in p1 if r["ti"] == 0), round(100.0 * sum(1 for r in p1 if r["ti"] == 0) / max(1, len(p1)))))
print("## 2. 우리 코어 거리별\n")
table(p1, [("코어 Cheb ≤5", lambda r: r["d_Y_core"] <= 5), ("6–10", lambda r: 6 <= r["d_Y_core"] <= 10), (">10", lambda r: r["d_Y_core"] > 10)])
print("## 3. 상대 띠별\n")
table(p1, [(b, lambda r, b=b: r["band"] == b) for b in ("r1-8", "r9-25", "r26+")])
print("## 4. 우리 버전별\n")
table(p1, [("v12", lambda r: r["version"] == 12), ("v13–14", lambda r: r["version"] in (13, 14)), ("v15–18", lambda r: 15 <= r["version"] <= 18)])
print("## 5. 맵별 (참고)\n")
maps = sorted({r["map"] for r in p1})
table(p1, [(m, lambda r, m=m: r["map"] == m) for m in maps])
print("## 6. 곁에 하베스터가 있던 가시 / 컨베이어만 (참고)\n")
table(p1, [("곁에 하베스터 포함", lambda r: r["rel_h"]), ("컨베이어만", lambda r: not r["rel_h"])])
print("## 7. 띠 × 코어 거리 (참고)\n")
table(p1, [("%s · %s" % (b, lab), lambda r, b=b, f=f: r["band"] == b and f(r)) for b in ("r1-8", "r9-25") for lab, f in
           (("≤5", lambda r: r["d_Y_core"] <= 5), ("6–10", lambda r: 6 <= r["d_Y_core"] <= 10), (">10", lambda r: r["d_Y_core"] > 10))])

print("## 8. 재이어짐 지연을 묶음별로\n")
print("| 묶음 | 첫 인접 피해죽음 n | 끊긴 하베스터 있음 | 재이어짐 n | 못 이어짐 n | 지연 중앙(Q1–Q3) |\n|---|---|---|---|---|---|")
for lab, f in (("전체", lambda r: True), ("코어 ≤5", lambda r: r["d_Y_core"] <= 5), ("6–10", lambda r: 6 <= r["d_Y_core"] <= 10), (">10", lambda r: r["d_Y_core"] > 10),
               ("r1-8", lambda r: r["band"] == "r1-8"), ("r9-25", lambda r: r["band"] == "r9-25"),
               ("v12", lambda r: r["version"] == 12), ("v15–18", lambda r: 15 <= r["version"] <= 18)):
    sub = [r for r in p1 if f(r) and r["adj_death_dmg"] is not None]
    cut = [r for r in sub if r["rec"]["n_cut"]]
    rc = [r for r in cut if r["rec"]["status"] == "reconnected"]
    nr = [r for r in cut if r["rec"]["status"] == "not_reconnected"]
    print("| %s | %d%s | %d | %d | %d | %s |" % (lab, len(sub), star(len(sub)), len(cut), len(rc), len(nr), q([r["rec"]["delay"] for r in rc])))
print()
print("## 9. 상대편 쪽: 우리 가시·센티넬·거너가 이미 서 있던 적 컨베이어·하베스터 곁에 지어진 경우 (적 빌더의 응답)\n")
print("| 종류 | n | 적 빌더 도착(Cheb≤2) 관측 n · 지연 중앙(Q1–Q3) | 첫 적 빌더 공격 n · 지연 | 죽은 n · 수명 중앙(Q1–Q3) | 살아남음(판 끝까지) | 원인(마지막 타격) |\n|---|---|---|---|---|---|---|")
for k in ("spike", "sentinel", "gunner"):
    sub = [r for r in p4 if r["kind"] == k]
    a = [delay(r, "arrive") for r in sub if r["arrive"] is not None]
    f = [delay(r, "first_attack") for r in sub if r["first_attack"] is not None]
    dd = [r["d"] - r["b"] for r in sub if r["d"] is not None]
    cs = collections.Counter(r["cause"] for r in sub)
    print("| %s | %d%s | %d · %s | %d · %s | %d · %s | %d | %s |" % (k, len(sub), star(len(sub)), len(a), q(a), len(f), q(f), len(dd), q(dd),
          sum(1 for r in sub if r["d"] is None), ", ".join("%s %d" % kv for kv in cs.most_common())))
print()
print("같은 표를 빌더 도착이 b(지은 라운드)에 이미 있었던 경우를 빼고 보려면 위 part1 표의 지연 0 비율을 본다. 참고: part1 지연 0 비율 %d/%d (%d%%); part4 지연 0 비율 %d/%d.\n" % (
    sum(1 for r in p1 if r["arrive"] == r["b"]), len(p1), round(100.0 * sum(1 for r in p1 if r["arrive"] == r["b"]) / max(1, len(p1))),
    sum(1 for r in p4 if r["arrive"] == r["b"]), len(p4)))
print("## 10. 개별 지연 분포 (part1 전체, 도착 지연 히스토그램)\n")
c = collections.Counter(min(delay(r, "arrive"), 30) for r in p1 if r["arrive"] is not None)
print(" ".join("%s:%d" % (("30+" if k == 30 else k), c[k]) for k in sorted(c)))

print("\n## 11. 가시가 어떻게 사라졌나 (part1; 원인은 가시가 죽은 턴의 마지막 타격 기준)\n")
print("| 원인 | n | 비율 | 수명 b→d 중앙(Q1–Q3) | 첫 인접 건물 피해죽음 이전 사망 | 수명 안에 죽은 인접 건물(피해죽음) 개수 중앙(Q1–Q3) |\n|---|---|---|---|---|---|")
def grp(r):
    c = r["cause"]
    if c == "survived":
        return "판 끝까지 생존"
    if c == "removed_no_damage":
        return "피해 없이 사라짐(적 스스로 철거로 추정; 체력 40/40에서 제거)"
    if c == "spike":
        return "우리 쪽 가시에 맞아 죽음"
    if "gunner" in c or "sentinel" in c:
        return "우리 거너/센티넬(+가시) 타격 죽음"
    return c
cg = collections.defaultdict(list)
for r in p1:
    cg[grp(r)].append(r)
for k, v in sorted(cg.items(), key=lambda kv: -len(kv[1])):
    lt = [r["d"] - r["b"] for r in v if r["d"] is not None]
    pre = sum(1 for r in v if r["d"] is not None and (r["adj_death_dmg"] is None or r["d"] < r["adj_death_dmg"]))
    print("| %s | %d | %d%% | %s | %d | %s |" % (k, len(v), round(100.0 * len(v) / len(p1)), q(lt), pre, q([r["n_adj_dmg_dead_alive"] for r in v])))
print()
print("'우리 쪽 가시에 맞아 죽음'은 상대 가시를 우리 가시가 친 경우다(우리 거너 지음 등 위에 따로). 이름 주의: 원인 칸 'spike'는 가시 발사가 그 칸을 겨눈 것(우리 가시).\n")
print("## 12. 늦은 응답 구분 (part1)\n")
a0 = [r for r in p1 if r["arrive"] is not None and r["arrive"] > r["b"]]
print("도착 지연 > 0 인 가시 n=%d: 지연 %s; 도착 지연 0(지은 라운드에 이미 빌더가 Cheb≤2) n=%d; 도착 없음 n=%d\n" % (
    len(a0), q([delay(r, "arrive") for r in a0]), sum(1 for r in p1 if r["arrive"] == r["b"]), sum(1 for r in p1 if r["arrive"] is None)))
print("| 수명 안에 죽은 인접 건물(피해죽음) 수 | 가시 n | 비율 |\n|---|---|---|")
cc = collections.Counter(min(r["n_adj_dmg_dead_alive"], 4) for r in p1)
for k in sorted(cc):
    print("| %s | %d | %d%% |" % ("4+" if k == 4 else k, cc[k], round(100.0 * cc[k] / len(p1))))
print()
print("## 13. 거너/센티넬 지음 지연 (part1; 가시 b 이후 가시에서 거너 r²≤13 / 센티넬 r²≤32 안에 우리가 지은 첫 것)\n")
gb = [r["first_gunner_build"] - r["b"] for r in p1 if r["first_gunner_build"] is not None]
sb = [r["first_sentinel_build"] - r["b"] for r in p1 if r["first_sentinel_build"] is not None]
print("거너 지음 있음 n=%d (%d%%) 지연 %s; 센티넬 지음 있음 n=%d (%d%%) 지연 %s" % (len(gb), round(100.0 * len(gb) / len(p1)), q(gb), len(sb), round(100.0 * len(sb) / len(p1)), q(sb)))
gh = [r["first_gunner_hit"] - r["first_gunner_build"] for r in p1 if r["first_gunner_build"] is not None and r["first_gunner_hit"] is not None]
print("거너를 지은 가시 중 그 가시를 거너가 친 것 n=%d, 지음→첫 타격 %s\n" % (len(gh), q(gh)))
print("## 14. 거리별 · 원인 (part1; 코어 거리 × 사라짐 원인)\n")
print("| 코어 거리 | n | 판 끝까지 생존 | 피해 없이 사라짐 | 우리 가시 | 우리 거너/센티넬 |\n|---|---|---|---|---|---|")
for lab, f in (("≤5", lambda r: r["d_Y_core"] <= 5), ("6–10", lambda r: 6 <= r["d_Y_core"] <= 10), (">10", lambda r: r["d_Y_core"] > 10)):
    sub = [r for r in p1 if f(r)]
    cn = collections.Counter(grp(r) for r in sub)
    ks = sorted(cn)
    print("| %s | %d | %d | %d | %d | %d |" % (lab, len(sub), sum(v for k, v in cn.items() if k.startswith("판 끝")), sum(v for k, v in cn.items() if k.startswith("피해 없이")),
          sum(v for k, v in cn.items() if k.startswith("우리 쪽 가시")), sum(v for k, v in cn.items() if k.startswith("우리 거너"))))

print("\n## 15. 우리 가시를 가시 곁에 짓는 응답 (part1; 가시 b 이후 우리 가시가 그 가시에 Cheb≤1로 지어진 것)\n")
sb2 = [r for r in p1 if r["first_spike_build"] is not None]
print("가시 지음 있음 n=%d (%d%%); b→첫 가시 지음 %s; 그 가시를 우리 가시가 친 n=%d, 지음→첫 타격 %s; 가시 지음 개수 중앙 %s" % (
    len(sb2), round(100.0 * len(sb2) / len(p1)), q([r["first_spike_build"] - r["b"] for r in sb2]),
    sum(1 for r in sb2 if r["first_spike_hit"] is not None), q([r["first_spike_hit"] - r["first_spike_build"] for r in sb2 if r["first_spike_hit"] is not None]),
    q([r["spike_builds"] for r in sb2])))
print("우리 가시 타격이 있었던 가시(지음 여부 무관) n=%d, b→첫 가시 타격 %s\n" % (sum(1 for r in p1 if r["first_spike_hit"] is not None), q([delay(r, "first_spike_hit") for r in p1 if r["first_spike_hit"] is not None])))
anyhit = [min(x for x in (r["first_spike_hit"], r["first_gunner_hit"], r["first_sentinel_hit"]) if x is not None) - r["b"] for r in p1 if any(x is not None for x in (r["first_spike_hit"], r["first_gunner_hit"], r["first_sentinel_hit"]))]
print("우리 가시·거너·센티넬 중 어느 것이든 처음 친 지연: n=%d (%d%%) %s\n" % (len(anyhit), round(100.0 * len(anyhit) / len(p1)), q(anyhit)))
print("| 묶음 | n | 어느 우리 포탑이든 처음 침 관측 n(비율) · b→ 중앙(Q1–Q3) | Ti 가시 지음 포함(기준값) 중앙(Q1–Q3) |\n|---|---|---|---|")
for lab, f in (("전체", lambda r: True), ("코어 ≤5", lambda r: r["d_Y_core"] <= 5), ("6–10", lambda r: 6 <= r["d_Y_core"] <= 10), (">10", lambda r: r["d_Y_core"] > 10),
               ("r1-8", lambda r: r["band"] == "r1-8"), ("r9-25", lambda r: r["band"] == "r9-25"), ("v12", lambda r: r["version"] == 12), ("v13–14", lambda r: r["version"] in (13, 14)), ("v15–18", lambda r: 15 <= r["version"] <= 18)):
    sub = [r for r in p1 if f(r)]
    ah = [min(x for x in (r["first_spike_hit"], r["first_gunner_hit"], r["first_sentinel_hit"]) if x is not None) - r["b"] for r in sub if any(x is not None for x in (r["first_spike_hit"], r["first_gunner_hit"], r["first_sentinel_hit"]))]
    print("| %s | %d%s | %d (%d%%) · %s | %s |" % (lab, len(sub), star(len(sub)), len(ah), round(100.0 * len(ah) / max(1, len(sub))), q(ah), q([r["ti_with_spikes"] for r in sub])))
