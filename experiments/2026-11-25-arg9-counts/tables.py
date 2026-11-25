"""Aggregates out/per_game.jsonl into markdown tables (stdout). python3 -I tables.py > tables.md"""
import json, collections, statistics

rows = [json.loads(l) for l in open("out/per_game.jsonl")]
rows = [r for r in rows if "res" in r]


def q(v, p):
    v = sorted(v)
    if not v:
        return None
    k = (len(v) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def f(x, d=2):
    return "-" if x is None else ("%.*f" % (d, x))


def small(n, th=10):
    return "%d%s" % (n, "*" if n < th else "")


def vgroup(v):
    return "v12" if v == 12 else ("v15-18 arms" if v >= 15 else "v13-14")


def dist(v, d=2):
    if not v:
        return "0 | - | - | -"
    return "%s | %s | %s | %s" % (small(len(v)), f(q(v, .5), d), f(q(v, .25), d), f(q(v, .75), d))


print("# 논증 9 셈 표 (자동 생성: `python3 -I tables.py > tables.md`)\n")
print("표본: 서버 판 %d개(우리 버전 12-18, 보류·금지 맵 거름 뒤). `*` = n < 10(작은 표본)." % len(rows))
print("버전별: %s\n" % dict(collections.Counter(vgroup(r["version"]) for r in rows)))

# ---------------- count 1
print("## 1. 첫 줄이 이어진 뒤의 배달 티타늄(라운드당)\n")
print("정의: r0 = 그 팀의 `titanium_collected`가 처음 0보다 커진 라운드(R-TIE-01: 코어로 배달된 양만). 창 N = 라운드 r0+1..r0+N 동안 배달된 양 / N (첫 스택 자체 제외). 판이 r0+N 전에 끝나면 그 N에서는 뺀다(오른쪽 끊김). 열: n | 중앙값 | Q1 | Q3 (Ti/라운드).\n")


def c1(side, key, groupf, title):
    print("### %s\n" % title)
    print("| 묶음 | r0 n | r0 중앙(Q1-Q3) | 배달 없음 판 | d20 n·중앙·Q1·Q3 | d50 n·중앙·Q1·Q3 | d100 n·중앙·Q1·Q3 |")
    print("|---|---|---|---|---|---|---|")
    G = collections.defaultdict(list)
    for r in rows:
        G[groupf(r)].append(r["res"][key])
    for k in sorted(G, key=str) if not isinstance(next(iter(G)), int) else sorted(G):
        L = G[k]
        r0 = [x["r0"] for x in L if x.get("r0") is not None]
        none = sum(1 for x in L if x.get("r0") is None)
        cells = []
        for N in (20, 50, 100):
            v = [x["d%d" % N] for x in L if x.get("d%d" % N) is not None]
            cells.append(dist(v).replace(" | ", " · "))
        print("| %s | %s | %s (%s-%s) | %d | %s |" % (k, small(len(r0)), f(q(r0, .5), 0), f(q(r0, .25), 0), f(q(r0, .75), 0), none, " | ".join(cells)))
    print()


for side, key in (("우리", "inflow_us"), ("상대(리플레이만: 봇은 못 봄)", "inflow_them")):
    c1(side, key, lambda r: "전체", "%s: 전체" % side)
    c1(side, key, lambda r: r["map"], "%s: 맵별" % side)
    c1(side, key, lambda r: r["band"], "%s: 상대 순위 띠별(최신 래더 표의 순위 r1-8 / r9-25 / r26+)" % side)
    c1(side, key, lambda r: vgroup(r["version"]), "%s: 우리 버전 묶음별" % side)

# ---------------- count 2
print("## 2. 줄 칸(컨베이어·분배기)과 하베스터의 위험: 적 가시 곁(8칸) 노출\n")
print("정의: 노출 라운드 r = 우리 건물이 스냅숏 r-1에 있고 같은 스냅숏에 적 가시가 8이웃 안에 있는 라운드(R-SPK-01·05: 가시는 지어진 다음 라운드부터 침; 건물이 죽은 라운드 포함). 한 건물의 노출은 여러 가시를 합집합으로 센다. 죽음 = 그 건물이 죽은 라운드에 적 가시의 발사가 그 칸을 겨눴고 건물 체력이 깎임(`spike+builder`도 포함: 그 라운드 같은 칸에 빌더 공격이 있었음). 타격 = 건물 체력이 깎인 라운드 중 적 가시 발사가 그 칸을 겨눈 라운드(R-SPK-03: 봇이 선 칸은 건물을 지킴). '봇이 아는' 열은 우리 빌더(r²20)·코어(r²36)의 시야에 그 가시가 한 번이라도 들어온 뒤의 노출만 센다(근사).\n")
print("열: n건물 | 노출 라운드 | 가시 죽음 | 죽음/노출(1000라운드당) | 타격 수 | 죽음/타격 | 아는 노출 | 아는 죽음 | 아는 죽음/아는 노출(1000라운드당)\n")
X = []
for r in rows:
    for b in r["res"]["expo_rows"]:
        X.append(dict(b, opp=r["opp"], band=r["band"], map=r["map"], version=r["version"], gid=r["gid"]))


def isspike(b):
    return b["cause"] in ("spike", "spike+builder")


def line(name, S):
    n = len(S)
    ex = sum(b["expo"] for b in S)
    dd = sum(1 for b in S if isspike(b))
    h = sum(b["hits"] for b in S)
    exk = sum(b["expo_known"] for b in S)
    dk = sum(1 for b in S if isspike(b) and b["spike_death_known"])
    print("| %s | %s | %d | %d | %s | %d | %s | %d | %d | %s |" % (name, small(n), ex, dd, f(1000.0 * dd / ex if ex else None, 1), h, f(dd / float(h) if h else None, 3), exk, dk, f(1000.0 * dk / exk if exk else None, 1)))


H = "| 묶음 | n건물 | 노출 라운드 | 가시 죽음 | 죽음/1000라운드 | 타격 | 죽음/타격 | 아는 노출 | 아는 죽음 | 아는 죽음/1000라운드 |\n|---|---|---|---|---|---|---|---|---|---|"
chain = [b for b in X if b["kind"] in ("conveyor", "splitter")]
harv = [b for b in X if b["kind"] == "harvester"]
print("### 전체\n")
print(H)
line("컨베이어+분배기", chain)
line("  컨베이어", [b for b in chain if b["kind"] == "conveyor"])
line("  분배기", [b for b in chain if b["kind"] == "splitter"])
line("하베스터(전체)", harv)
line("  티타늄 광석(2)", [b for b in harv if b["ore"] == 2])
line("  볼티움 광석(4)", [b for b in harv if b["ore"] == 4])
print()
for title, S in (("컨베이어+분배기", chain), ("하베스터", harv)):
    print("### %s: 상대 순위 띠별\n" % title)
    print(H)
    for k in ("r1-8", "r9-25", "r26+"):
        line(k, [b for b in S if b["band"] == k])
    print()
    print("### %s: 우리 버전 묶음별\n" % title)
    print(H)
    for k in ("v12", "v15-18 arms", "v13-14"):
        line(k, [b for b in S if vgroup(b["version"]) == k])
    print()
    print("### %s: 상대별(노출 건물이 있는 상대 전부; n < 10 건물은 `*`)\n" % title)
    print(H)
    for k, _ in sorted(collections.Counter(b["opp"] for b in S).items(), key=lambda kv: -kv[1]):
        line(k, [b for b in S if b["opp"] == k])
    print()
print("### 죽음 원인 구성(노출 건물 전체, 컨베이어+분배기 / 하베스터)\n")
for title, S in (("컨베이어+분배기", chain), ("하베스터", harv)):
    print("- %s: %s" % (title, dict(collections.Counter(b["cause"] for b in S))))
print()

# ---------------- count 3
print("## 3. 곁에 적 가시가 선 하베스터의 줄 이어짐과 끊김\n")
print("정의: 대상 = 우리 하베스터 중 적 가시가 8이웃에 선 적이 있는 것. t0 = 둘이 처음 같은 스냅숏에 있는 라운드. 줄 이어짐 = `scene.chain_connected`(하베스터에서 컨베이어·분배기 방향을 따라 코어 칸까지 걷기, 코어 곁은 0칸). 이후 줄이 끊김 = 하베스터가 살아 있는 채 우리 줄 건물이 바뀐 라운드에서 처음 '이어짐 아님'. 손실 = 끊김 또는 하베스터 죽음 중 먼저. 판 끝은 오른쪽 끊김.\n")
C3 = []
for r in rows:
    for c in r["res"]["c3"]:
        C3.append(dict(c, opp=r["opp"], band=r["band"], version=r["version"]))


def c3block(name, S):
    n = len(S)
    yes = [c for c in S if c["conn_t0"] is True]
    no = [c for c in S if c["conn_t0"] is False]
    print("**%s** n=%s: t0에 이어짐 %d (%.0f%%), 안 이어짐 %d, 모름 %d." % (name, small(n), len(yes), 100.0 * len(yes) / n if n else 0, len(no), n - len(yes) - len(no)))
    if no:
        rc = [c for c in no if c["reconnect"] is not None]
        print("  - 안 이어진 것 중 이후 이어진 적 있음 %d/%d" % (len(rc), len(no)))
    print("  - 이어져 있던 %s개: 줄 끊김(하베스터 산 채) %d, 하베스터 죽음 %d(가시 원인 %d), 판 끝까지 둘 다 없음 %d." % (
        small(len(yes)),
        sum(1 for c in yes if c["cut_t"] is not None and (c["death"] is None or c["cut_t"] < c["death"])),
        sum(1 for c in yes if c["death"] is not None and (c["cut_t"] is None or c["death"] <= c["cut_t"])),
        sum(1 for c in yes if c["death"] is not None and (c["cut_t"] is None or c["death"] <= c["cut_t"]) and c["death_cause"] in ("spike", "spike+builder")),
        sum(1 for c in yes if c["cut_t"] is None and c["death"] is None)))
    times = []
    for c in yes:
        ts = []
        if c["cut_t"] is not None:
            ts.append(c["cut_t"] - c["t0"])
        if c["death"] is not None:
            ts.append(c["death"] - c["t0"])
        times.append((min(ts) if ts else None, (c["n"] - 1 - c["t0"])))
    ev = [t for t, e in times if t is not None]
    print("  - 손실까지 걸린 라운드(손실이 난 것만) n=%s: 중앙 %s, Q1 %s, Q3 %s, 최소 %s" % (small(len(ev)), f(q(ev, .5), 0), f(q(ev, .25), 0), f(q(ev, .75), 0), min(ev) if ev else "-"))
    s = []
    for Hh in (5, 10, 25, 50, 100):
        el = [(t, e) for t, e in times if (t is not None and t <= Hh) or (t is None and e >= Hh) or (t is not None and t > Hh and e >= Hh)]
        lost = sum(1 for t, e in el if t is not None and t <= Hh)
        s.append("H=%d: %d/%d (%.0f%%)" % (Hh, lost, len(el), 100.0 * lost / len(el) if el else 0))
    print("  - 손실 비율(추적 길이 ≥H 이거나 H 안에 손실 난 것만 분모): " + "; ".join(s))
    print()


c3block("하베스터 전체", C3)
c3block("티타늄 광석", [c for c in C3 if c["ore"] == 2])
c3block("볼티움 광석", [c for c in C3 if c["ore"] == 4])
for k in ("r1-8", "r9-25", "r26+"):
    c3block("상대 띠 " + k + "(전체 하베스터)", [c for c in C3 if c["band"] == k])

# ---------------- count 4
print("## 4. 줄이 끊길 때 우리 배달의 하락 크기\n")
print("정의: 사건 = 우리 티타늄 하베스터 하나가 이어짐→안 이어짐으로 바뀐 라운드 k(`cut`: 하베스터는 산 채 줄 건물이 바뀜/사라짐, `lost`: 이어져 있던 하베스터가 죽음). 앞 = (tic[k-1]-tic[k-13])/12, 뒤 = (tic[k+12]-tic[k])/12 (Ti/라운드), 하락 = 앞 - 뒤. 앞뒤 창이 판 안에 다 들어야 센다. k_앞 = k-1에 이어져 있던 우리 티타늄 하베스터 수. '고립' = 앞뒤 12라운드 안에 다른 하베스터의 이어짐 변화가 없음. 대조 = 이어짐 변화가 ±12라운드 안에 없는 라운드(첫 배달 13라운드 뒤부터 12라운드 간격)의 같은 통계. 하베스터 하나의 정상 출력 = 10 Ti/4라운드 = 2.5 Ti/라운드(R-HAR-02).\n")
C4 = []
for r in rows:
    for c in r["res"]["c4"]:
        if c["win"]:
            b, a = c["win"]
            C4.append(dict(c, drop=b - a, before=b, after=a, opp=r["opp"], band=r["band"]))
print("| 묶음 | n | 하락 중앙 | Q1 | Q3 | 5% | 95% | 앞 중앙 | k_앞 중앙 | 하락<=0 비율 |")
print("|---|---|---|---|---|---|---|---|---|---|")


def c4line(name, S):
    d = [c["drop"] for c in S]
    if not d:
        print("| %s | 0 | - | - | - | - | - | - | - | - |" % name)
        return
    print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %.0f%% |" % (name, small(len(d)), f(q(d, .5)), f(q(d, .25)), f(q(d, .75)), f(q(d, .05)), f(q(d, .95)), f(q([c["before"] for c in S], .5)), f(q([c["k_before"] for c in S], .5), 0), 100.0 * sum(1 for x in d if x <= 0) / len(d)))


self_ev = collections.Counter()
for r in rows:
    for c in r["res"]["c4"]:
        self_ev[(c["kind"], c.get("cause"))] += 1
cut = [c for c in C4 if c["kind"] == "cut"]
lost = [c for c in C4 if c["kind"] == "lost"]
for name, S in (("cut 전체(원인 불문)", cut),
                ("cut, 적 가시가 원인", [c for c in cut if c["cause"] == "spike"]),
                ("cut, 그 밖의 피해", [c for c in cut if c["cause"] == "other_damage"]),
                ("cut, 우리 손(피해 없이 사라지거나 바뀜)", [c for c in cut if c["cause"] == "own"]),
                ("cut 가시, 고립", [c for c in cut if c["cause"] == "spike" and c["isolated"]]),
                ("cut 가시, 고립, k_앞=1", [c for c in cut if c["cause"] == "spike" and c["isolated"] and c["k_before"] == 1]),
                ("cut 가시, 고립, k_앞=2", [c for c in cut if c["cause"] == "spike" and c["isolated"] and c["k_before"] == 2]),
                ("cut 가시, 고립, k_앞>=3", [c for c in cut if c["cause"] == "spike" and c["isolated"] and c["k_before"] >= 3]),
                ("cut 가시, 고립 아님", [c for c in cut if c["cause"] == "spike" and not c["isolated"]]),
                ("lost(이어져 있던 하베스터가 피해로 죽음) 전체", lost),
                ("lost, 적 가시", [c for c in lost if c["cause"] == "spike"]),
                ("lost, 적 가시, 고립", [c for c in lost if c["cause"] == "spike" and c["isolated"]])):
    c4line(name, S)
print()
print()
print("전체 사건 수(앞뒤 창이 판 안에 드는지와 무관): %s" % dict(self_ev))
print("  - `lost_self` = 이어져 있던 하베스터를 우리가 피해 없이 스스로 없앰(부수고 다시 짓기 등). 하락 표에서 뺐다.")
ctl = []
for r in rows:
    for (b, a) in r["res"]["ctl"]:
        ctl.append(b - a)
print("대조(이어짐 변화 없음, 12라운드 간격 창) n=%s: 하락 중앙 %s, Q1 %s, Q3 %s, 5%% %s, 95%% %s, |하락|>=2.5의 비율 %.0f%%, |하락|>=1.25의 비율 %.0f%%." % (
    small(len(ctl)), f(q(ctl, .5)), f(q(ctl, .25)), f(q(ctl, .75)), f(q(ctl, .05)), f(q(ctl, .95)),
    100.0 * sum(1 for x in ctl if abs(x) >= 2.5) / len(ctl), 100.0 * sum(1 for x in ctl if abs(x) >= 1.25) / len(ctl)))
print()

# ---------------- count 5
print("## 5. 우리 첫 티타늄 하베스터 곁의 이른 적 가시\n")
print("정의: 첫 티타늄 하베스터 = 우리 티타늄 광석(환경 2) 하베스터 중 태어난 라운드가 가장 이른 것(같으면 id 작은 것). t_가시 = 적 가시와 그 하베스터가 처음 같은 스냅숏에 있고 체이비셰프 거리 1인 라운드(스냅숏 r = 라운드 r 뒤 상태). 'r150 안' = t_가시 <= 150. 가시로 죽음 = 그 하베스터가 죽은 라운드에 적 가시 발사가 그 칸을 겨눔(`spike`/`spike+builder`).\n")
C5 = []
for r in rows:
    c = r["res"]["c5"]
    if c:
        C5.append(dict(c, opp=r["opp"], band=r["band"], version=r["version"], gid=r["gid"], map=r["map"]))
nogame = sum(1 for r in rows if not r["res"]["c5"])


def c5line(name, S):
    n = len(S)
    by = [c for c in S if c["first_beside"] is not None and c["first_beside"] <= 150]
    late = [c for c in S if c["first_beside"] is not None and c["first_beside"] > 150]
    t = [c["first_beside"] for c in by]
    dl = [c["first_beside"] - c["birth"] for c in by]
    d = [c for c in S if c["died_spike"]]
    d150 = [c for c in by if c["died_spike"] and c["death"] is not None and c["death"] <= 150]
    print("| %s | %s | %d (%.0f%%) | %s | %s | %s | %d | %d | %d |" % (name, small(n), len(by), 100.0 * len(by) / n if n else 0, f(q(t, .5), 0), "%s-%s" % (f(q(t, .25), 0), f(q(t, .75), 0)), "%s" % f(q(dl, .5), 0), len(late), len(d), len(d150)))


H5 = "| 묶음 | n판 | r150 안에 가시 곁 | t_가시 중앙 | Q1-Q3 | 하베스터 태어난 뒤 걸린 라운드 중앙 | r150 뒤에 처음 곁 | 가시로 죽음(전 구간) | 가시로 죽음(r150 안에 곁이고 r150 안에 죽음) |\n|---|---|---|---|---|---|---|---|---|"
print(H5)
c5line("전체", C5)
for k in ("r1-8", "r9-25", "r26+"):
    c5line("띠 " + k, [c for c in C5 if c["band"] == k])
for k in ("v12", "v15-18 arms", "v13-14"):
    c5line("우리 " + k, [c for c in C5 if vgroup(c["version"]) == k])
print()
print("티타늄 하베스터가 없는 판: %d\n" % nogame)
print("### 상대별\n")
print(H5)
for k, _ in sorted(collections.Counter(c["opp"] for c in C5).items(), key=lambda kv: -kv[1]):
    c5line(k, [c for c in C5 if c["opp"] == k])
print()
print("### 맵별\n")
print(H5)
for k in sorted(set(c["map"] for c in C5)):
    c5line(k, [c for c in C5 if c["map"] == k])
print()
