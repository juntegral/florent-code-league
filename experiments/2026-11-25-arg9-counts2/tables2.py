"""Tables for counts #7 and #8 from out/per_game2.jsonl, out/spikes.jsonl, out/kills.jsonl. python3 -I tables2.py > tables2.md
n everywhere; n < 10 marked with *. Bands from the 2026-11-25 ladder snapshot (as the old counts)."""
import json, os, collections, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.join(HERE, "out")
games = [json.loads(l) for l in open(os.path.join(O, "per_game2.jsonl"))]
spikes = [json.loads(l) for l in open(os.path.join(O, "spikes.jsonl"))]
kills = [json.loads(l) for l in open(os.path.join(O, "kills.jsonl"))]
BANDS = ["r1-8", "r9-25", "r26+"]
MAPS = sorted({g["map"] for g in games})


def q(v, k):
    v = sorted(v)
    if not v:
        return None
    i = (len(v) - 1) * k
    lo = int(i)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


def med(v, nd=0):
    if not v:
        return "-"
    f = "%." + str(nd) + "f"
    return "%s (%s–%s)" % (f % q(v, .5), f % q(v, .25), f % q(v, .75))


def fl(n):
    return "%d%s" % (n, "*" if n < 10 else "")


def pct(a, b):
    return "%d (%.0f%%)" % (a, 100.0 * a / b) if b else "0"


def grp(rows, key):
    d = collections.defaultdict(list)
    for r in rows:
        d[key(r)].append(r)
    return d


print("# 논증 9 세기 #7·#8 표 (기계 일, 판정 없음)\n")
print("생성: `python3 -I tables2.py > tables2.md`. n < 10은 `*`. 띠는 2026-11-25 래더 표 시각의 순위.\n")
print("판 %d, 적 가시 %d개, 우리 컨베이어가 가시에 맞아 죽은 건 %d건(%d판에서 가시를 한 번이라도 지음).\n" % (
    len(games), len(spikes), len(kills), len({s['gid'] for s in spikes})))

# ---------------- #7a
print("## #7a 적 가시의 곁 분류 (가시가 지어진 라운드 b의 스냅숏에 서 있는 우리 건물 기준, 체비셰프 1)\n")
print("컨베이어에는 분배기도 넣었다(우리 봇은 분배기 0건). '곁'은 지어진 라운드 b에 이미 서 있는(b에 놓은 것 포함) 건물 중 체비셰프 1에 있는 것. 가시가 지어진 뒤에 놓인 줄은 #7b에서 다룬다.\n")
CL = ["harvester", "conveyor_only", "both", "neither"]


def classtable(rows, keyf, keys, title):
    print("| %s | 가시 n | 하베스터 곁(컨베이어 없음) | 컨베이어만 곁 | 둘 다 | 어느 쪽도 아님 |" % title)
    print("|---|---|---|---|---|---|")
    for k in keys:
        L = [r for r in rows if keyf(r) == k]
        c = collections.Counter(r["beside_class"] for r in L)
        print("| %s | %s | %s |" % (k, fl(len(L)), " | ".join(pct(c[x], len(L)) for x in CL)))
    L = rows
    c = collections.Counter(r["beside_class"] for r in L)
    print("| 전체 | %s | %s |" % (fl(len(L)), " | ".join(pct(c[x], len(L)) for x in CL)))
    print()


classtable(spikes, lambda r: r["band"], BANDS, "상대 띠")
classtable(spikes, lambda r: r["map"], MAPS, "맵")
print("(분류 열의 '하베스터 곁'은 하베스터 곁에 있고 컨베이어는 곁에 없는 가시)\n")

# ---------------- #7b
print("## #7b 컨베이어 곁 가시: 줄이 먼저인가, 가시가 먼저인가\n")
print("가시마다, 그 가시와 같은 스냅숏에 함께 서 있던(체비셰프 1) 우리 컨베이어 중 가장 이른 놓임으로 가른다. `before` = 가시가 지어지기 전에 이미 선 컨베이어가 곁에 있었음(가시가 줄로 옴). `same` = 같은 턴. `after` = 지어질 때는 곁에 컨베이어가 없었고 나중에 놓인 줄이 곁에 옴(우리가 가시의 사거리에 줄을 놓음). 우선순위 before > same > after.\n")
cv = [r for r in spikes if r["conveyor_rel"] != "none"]


def reltable(rows, keyf, keys, title, relk="conveyor_rel"):
    print("| %s | 곁에 컨베이어가 한 번이라도 선 가시 n | before(가시가 줄로 옴) | same | after(줄이 가시에 놓임) |" % title)
    print("|---|---|---|---|---|")
    for k in keys:
        L = [r for r in rows if keyf(r) == k and r[relk] != "none"]
        c = collections.Counter(r[relk] for r in L)
        print("| %s | %s | %s | %s | %s |" % (k, fl(len(L)), pct(c["before"], len(L)), pct(c["same"], len(L)), pct(c["after"], len(L))))
    L = [r for r in rows if r[relk] != "none"]
    c = collections.Counter(r[relk] for r in L)
    print("| 전체 | %s | %s | %s | %s |" % (fl(len(L)), pct(c["before"], len(L)), pct(c["same"], len(L)), pct(c["after"], len(L))))
    print()


reltable(spikes, lambda r: r["band"], BANDS, "상대 띠")
reltable(spikes, lambda r: r["map"], MAPS, "맵")
print("같은 분해를 하베스터에 대해(하베스터 곁에 한 번이라도 선 가시):\n")
reltable(spikes, lambda r: r["band"], BANDS, "상대 띠 (하베스터)", "harvester_rel")
reltable(spikes, lambda r: r["map"], MAPS, "맵 (하베스터)", "harvester_rel")

# ---------------- #7c
print("## #7c after 가시(줄이 가시에 놓인 경우): 줄을 놓기 전에 시야에 들어왔나\n")
print("대상 = `conveyor_rel == after`인 가시. 시야 근사는 세기 2의 '봇이 아는' 열과 같음(빌더 r²20, 코어 r²36, 가림 없음). 가시가 지어진 스냅숏 b부터 줄 놓임 직전 스냅숏까지 한 번이라도 우리 시야에 들어왔으면 `봇이 알 수 있었음`. 가장 이른 after 컨베이어 기준.\n")
af = [r for r in spikes if r["conveyor_rel"] == "after"]


def seentable(rows, keyf, keys, title):
    print("| %s | after 가시 n | 놓기 전에 시야에 들어옴 | 못 봄 | 본 경우 시야에 든 라운드→줄 놓임 간격 중앙(Q1–Q3) |" % title)
    print("|---|---|---|---|---|")
    for k in keys + ["전체"]:
        L = rows if k == "전체" else [r for r in rows if keyf(r) == k]
        s = [r for r in L if r["conveyor_after_seen"]]
        lead = [r["conveyor_after_cb"] - r["conveyor_after_first_seen"] for r in s]
        print("| %s | %s | %s | %s | %s |" % (k, fl(len(L)), pct(len(s), len(L)), pct(len(L) - len(s), len(L)), med(lead, 0)))
    print()


seentable(af, lambda r: r["band"], BANDS, "상대 띠")
seentable(af, lambda r: r["map"], MAPS, "맵")
leads = [r["conveyor_after_cb"] - r["conveyor_after_first_seen"] for r in af if r["conveyor_after_seen"]]
print("시야에 든 라운드부터 줄을 놓기까지 간격 분포(after 가시 n %s): 1라운드(놓기 바로 앞 스냅숏에서야 처음 봄) %s, 2–4 %s, 5–9 %s, 10+ %s. 놓는 빌더가 바로 곁에 있으면 가시가 시야에 드는 것은 거의 자동이므로, 이 분포가 '미리 알았나'를 더 잘 말해 준다.\n" % (
    fl(len(leads)), pct(sum(1 for x in leads if x == 1), len(leads)), pct(sum(1 for x in leads if 2 <= x <= 4), len(leads)),
    pct(sum(1 for x in leads if 5 <= x <= 9), len(leads)), pct(sum(1 for x in leads if x >= 10), len(leads))))
print("같은 것을 하베스터의 after 가시(하베스터가 가시 곁에 지어진 경우)에 대해:\n")
afh = [r for r in spikes if r["harvester_rel"] == "after"]
print("| 대상 | n | 놓기 전에 시야에 들어옴 | 못 봄 |\n|---|---|---|---|")
s = [r for r in afh if r["harvester_after_seen"]]
print("| harvester after 가시 | %s | %s | %s |\n" % (fl(len(afh)), pct(len(s), len(afh)), pct(len(afh) - len(s), len(afh))))

# ---------------- #7d
print("## #7d 가시의 거리 (체비셰프, 가장 가까운 코어 칸까지)\n")
print("중앙(Q1–Q3).\n")
print("| 묶음 | n | 우리 코어까지 | 적 코어까지 |\n|---|---|---|---|")
sets = [("전체", spikes)]
for c_ in CL:
    sets.append(("분류 " + c_, [r for r in spikes if r["beside_class"] == c_]))
for rel in ("before", "same", "after"):
    sets.append(("컨베이어 " + rel, [r for r in spikes if r["conveyor_rel"] == rel]))
for b in BANDS:
    sets.append(("띠 " + b, [r for r in spikes if r["band"] == b]))
for nm, L in sets:
    print("| %s | %s | %s | %s |" % (nm, fl(len(L)), med([r["d_our_core"] for r in L]), med([r["d_enemy_core"] for r in L])))
print()
print("가시가 지어진 라운드 b 중앙(Q1–Q3): 전체 %s; 분류별:\n" % med([r["b"] for r in spikes]))
print("| 묶음 | n | b |\n|---|---|---|")
for nm, L in sets[1:5] + sets[5:8]:
    print("| %s | %s | %s |" % (nm, fl(len(L)), med([r["b"] for r in L])))
print()

# ---------------- #7e map x band
print("## #7e 맵 × 상대 띠 (가시 n / 그 가운데 컨베이어 곁(b 시점) / 컨베이어 곁이 after인 것)\n")
print("| 맵 | " + " | ".join(BANDS) + " |\n|---|---|---|---|")
for m in MAPS:
    cells = []
    for b in BANDS:
        L = [r for r in spikes if r["map"] == m and r["band"] == b]
        cc = [r for r in L if r["conveyor_rel"] != "none"]
        a = [r for r in cc if r["conveyor_rel"] == "after"]
        cells.append("%s / %d / %d" % (fl(len(L)), len(cc), len(a)))
    print("| %s | %s |" % (m, " | ".join(cells)))
print()
gn = collections.Counter((g["map"], g["band"]) for g in games)
print("판 수(맵×띠): " + "; ".join("%s %s %d" % (m, b, gn[(m, b)]) for m in MAPS for b in BANDS) + "\n")

# ---------------- #7f kills
print("## #7f 우리 컨베이어가 가시에 맞아 죽은 건: 죽인 가시가 줄보다 먼저인가\n")
print("대상 = 우리 컨베이어(분배기)가 죽은 턴에 체력이 깎였고 그 턴에 적 가시 발사가 그 칸을 겨눈 건(빌더 공격이 겹친 것 포함, 세기 2의 가시 죽음과 정의가 같되 노출 구간 조건은 따로 안 붙임). `spike_before_conv` = 죽인 가시가 그 컨베이어보다 먼저 지어짐(줄이 가시 사거리로 들어감). `spike_after_conv` = 컨베이어가 먼저(가시가 줄로 옴). 한 턴에 가시 여럿이 겨눴고 갈리면 `|`로 이어 씀. '놓기 전에 봄' = 먼저 지어진 가시가 컨베이어 놓임 전에 시야에 들어온 적 있음(근사).\n")


def killtable(rows, keyf, keys, title):
    print("| %s | n | spike_before_conv | spike_after_conv | same_turn | 혼합 | before 중 놓기 전에 시야에 들어옴 |" % title)
    print("|---|---|---|---|---|---|---|")
    for k in keys + ["전체"]:
        L = rows if k == "전체" else [r for r in rows if keyf(r) == k]
        c = collections.Counter(r["rel"] for r in L)
        mixed = sum(v for kk, v in c.items() if "|" in kk)
        b = [r for r in L if r["rel"] == "spike_before_conv"]
        sn = sum(1 for r in b if r["seen_before_placed"])
        print("| %s | %s | %s | %s | %s | %s | %s |" % (k, fl(len(L)), pct(c["spike_before_conv"], len(L)), pct(c["spike_after_conv"], len(L)),
                                                       pct(c["same_turn"], len(L)), pct(mixed, len(L)), pct(sn, len(b))))
    print()


killtable(kills, lambda r: r["band"], BANDS, "상대 띠")
killtable(kills, lambda r: r["map"], MAPS, "맵")
print("건 단위 합계 rel 분포: " + ", ".join("%s %d" % kv for kv in collections.Counter(r["rel"] for r in kills).most_common()) + "\n")
z = [r for r in kills if r["cb"] == r["cd"]]
print("놓인 턴에 바로 죽은 컨베이어(cb == cd) %d건이 위에 들어 있다(세기 2의 노출 구간 정의는 놓인 다음 라운드부터라 이 건들을 가시 죽음으로 세지 않았다; 세기 2의 18,402 + 이 59 = 18,461). 그 59건의 rel: %s.\n" % (
    len(z), ", ".join("%s %d" % kv for kv in collections.Counter(r["rel"] for r in z).most_common())))
print("빌더 공격이 같은 턴에 겹친 건: %d / %d\n" % (sum(1 for r in kills if r["builder_also"]), len(kills)))
print("같은 컨베이어(칸) 단위가 아니라 **컨베이어 개체 단위**다(같은 칸에 다시 놓은 것은 다른 개체).\n")

# ---------------- #8
print("## #8 B1 바탕: 첫 티타늄 하베스터 H1 곁 가시와 H1의 첫 컨베이어 곁 가시\n")
print("H1 = 세기 5의 정의(우리 티타늄 하베스터 중 태어난 라운드가 가장 이른 것, 같으면 id 작은 것). **첫 컨베이어** = H1이 처음 코어까지 이어진 변화 턴의 물리 벨트 걷기에서 H1에 닿는 줄 칸(`first_tile_walk`, 최단 경로; 하베스터가 코어에 바로 붙은 경우는 '없음'). 곁 = 체비셰프 1. `H1곁` = 세기 5의 값(H1 곁 가시가 처음 같은 스냅숏에 있는 라운드; 옛 세기 5와 766판 모두 같음, `verify2_log.txt`). `줄1곁` = 첫 컨베이어 칸 곁(체비셰프 1)에 적 가시가 처음 같은 스냅숏에 있는 라운드이되 그 가시가 H1 곁(체비셰프 1)에는 없음; 칸은 처음 이어진 때의 칸으로 고정하고 그 칸에 선 우리 컨베이어(다시 놓은 것 포함)와 H1의 생존 구간에서 센다. `줄1곁(동적)`은 이어짐이 바뀔 때마다 첫 컨베이어를 다시 골라 그 구간의 값. 라운드는 판 전체에서 처음 값(상한 없음), `≤150`은 150라운드 안.\n")
HG = [g for g in games if g["res"]["h1"]]
print("H1이 있는 판 %d / %d (티타늄 하베스터가 없는 판 %d). 처음 이어진 적이 있는 판 %d, 이어진 적이 없는 판 %d, 하베스터가 코어에 바로 붙은 판 %d.\n" % (
    len(HG), len(games), len(games) - len(HG), sum(1 for g in HG if g["res"]["h1"]["first_connected"] is not None),
    sum(1 for g in HG if g["res"]["h1"]["first_connected"] is None), sum(1 for g in HG if g["res"]["h1"]["adj_core_direct"])))


def b8row(L):
    n = len(L)
    hs = [g["res"]["h1"] for g in L]
    ch = [h for h in hs if h["first_conv_tile"] is not None]
    a = [h["first_beside_h1"] for h in hs if h["first_beside_h1"] is not None]
    b = [h["first_beside_conv1_fixed"] for h in ch if h["first_beside_conv1_fixed"] is not None]
    d = [h["first_beside_conv1_dynamic"] for h in ch if h["first_beside_conv1_dynamic"] is not None]
    a150 = sum(1 for x in a if x <= 150)
    b150 = sum(1 for x in b if x <= 150)
    d150 = sum(1 for x in d if x <= 150)
    # both / only
    onlyc = onlyh = both = nei = 0
    for h in ch:
        x = h["first_beside_h1"] is not None and h["first_beside_h1"] <= 150
        y = h["first_beside_conv1_fixed"] is not None and h["first_beside_conv1_fixed"] <= 150
        both += x and y; onlyh += x and not y; onlyc += y and not x; nei += (not x) and (not y)
    return [fl(n), len(ch), "%d (%d)" % (len(a), a150), med(a), "%d (%d)" % (len(b), b150), med(b),
            "%d (%d)" % (len(d), d150), "%d/%d/%d/%d" % (both, onlyh, onlyc, nei)]


hdr = "| %s | H1 있는 판 n | 첫 컨베이어 있는 판 | H1곁 판(≤150) | H1곁 라운드 중앙(Q1–Q3) | 줄1곁 판(≤150) | 줄1곁 라운드 | 줄1곁(동적) 판(≤150) | ≤150, 줄 있는 판 중 둘 다/H1만/줄만/둘 다 아님 |\n|---|---|---|---|---|---|---|---|---|"
print("### #8a 맵별\n")
print(hdr % "맵")
for m in MAPS:
    print("| %s | %s |" % (m, " | ".join(map(str, b8row([g for g in HG if g["map"] == m])))))
print("| 전체 | %s |\n" % " | ".join(map(str, b8row(HG))))
print("### #8b 상대 띠별\n")
print(hdr % "띠")
for b in BANDS:
    print("| %s | %s |" % (b, " | ".join(map(str, b8row([g for g in HG if g["band"] == b])))))
print()
print("### #8c 상대별 (H1 있는 판 n ≥ 5인 팀; 나머지는 끝에 합침)\n")
print(hdr % "상대")
byo = grp(HG, lambda g: g["opp"])
rest = []
for o, L in sorted(byo.items(), key=lambda kv: -len(kv[1])):
    if len(L) < 5:
        rest += L
        continue
    print("| %s | %s |" % (o, " | ".join(map(str, b8row(L)))))
if rest:
    print("| (판 n<5인 팀 %d팀 합침) | %s |" % (len({g['opp'] for g in rest}), " | ".join(map(str, b8row(rest)))))
print()
print("### #8d 맵 × 띠 (H1곁≤150 / 줄1곁≤150 / n)\n")
print("| 맵 | " + " | ".join(BANDS) + " |\n|---|---|---|---|")
for m in MAPS:
    cells = []
    for b in BANDS:
        L = [g for g in HG if g["map"] == m and g["band"] == b]
        hs = [g["res"]["h1"] for g in L]
        x = sum(1 for h in hs if h["first_beside_h1"] is not None and h["first_beside_h1"] <= 150)
        y = sum(1 for h in hs if h["first_beside_conv1_fixed"] is not None and h["first_beside_conv1_fixed"] <= 150)
        cells.append("%d / %d / n %s" % (x, y, fl(len(L))))
    print("| %s | %s |" % (m, " | ".join(cells)))
print()
# order of conv1 spike
fo = collections.Counter(g["res"]["h1"]["conv1_fixed_order"] for g in HG if g["res"]["h1"]["first_beside_conv1_fixed"] is not None)
print("줄1곁이 난 판에서 순서(그 가시와 컨베이어 가운데 어느 쪽이 먼저 지어졌나): " + ", ".join("%s %d" % kv for kv in fo.most_common()) + " (spike_first = 가시가 컨베이어보다 먼저).\n")
dk = [g["res"]["h1"]["n_distinct_first_tiles"] for g in HG if g["res"]["h1"]["first_conv_tile"] is not None]
print("H1의 첫 컨베이어 칸이 판 안에서 바뀐 정도(서로 다른 칸 수): " + ", ".join("%d칸 %d판" % kv for kv in sorted(collections.Counter(dk).items())) + ".\n")
# H1 first beside vs spike earlier than first connected
print("H1이 처음 이어진 라운드 중앙(Q1–Q3): %s; H1 태어난 라운드: %s.\n" % (
    med([g["res"]["h1"]["first_connected"] for g in HG if g["res"]["h1"]["first_connected"] is not None]),
    med([g["res"]["h1"]["birth"] for g in HG])))

# ---------------- #8e dovre
D = [g for g in games if g["map"] == "dovre"]
DH = [g for g in D if g["res"]["h1"]]
print("### #8e dovre 판 하나씩 (n %d판, H1 있는 판 %d)\n" % (len(D), len(DH)))
print("열: 상대(띠), 자리, 판 길이(라운드), 버전, H1 태어남, 처음 이어짐, H1곁 가시(라운드), 줄1곁(고정), 줄1곁(동적), 첫 적 가시(어디든), 첫 컨베이어 칸, 우리 H1 칸. `-` = 없음.\n")
print("| 판 | 상대(띠) | 자리 | 라운드 | 버전 | H1 태어남 | 이어짐 | H1곁 | 줄1곁 | 줄1곁(동) | 적 가시 첫 | 컨베이어1 칸 | H1 칸 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def f(x):
    return "-" if x is None else str(x)


for g in sorted(D, key=lambda g: (g["seat"], g["opp"], g["gid"])):
    h = g["res"]["h1"]
    if not h:
        print("| %s | %s (%s) | %s | %d | v%d | (티타늄 하베스터 없음) | | | | | | | |" % (g["gid"][:8] + "_" + g["gid"].split("_")[-1], g["opp"], g["band"], g["seat"], g["rounds"], g["version"]))
        continue
    print("| %s | %s (%s) | %s | %d | v%d | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        g["gid"][:8] + "_" + g["gid"].split("_")[-1], g["opp"], g["band"], g["seat"], g["rounds"], g["version"], f(h["birth"]),
        f(h["first_connected"]), f(h["first_beside_h1"]), f(h["first_beside_conv1_fixed"]), f(h["first_beside_conv1_dynamic"]),
        f(h["first_enemy_spike_any"]), f(tuple(h["first_conv_tile"]) if h["first_conv_tile"] else None), tuple(h["xy"])))
print()
print("#### dovre 요약 (자리별, H1곁/줄1곁은 판 전체와 ≤150)\n")
print("| 자리 | 판 n | H1 있는 판 | 첫 컨베이어 있는 판 | H1곁(≤150) | 줄1곁(≤150) | H1곁 라운드 | 줄1곁 라운드 |\n|---|---|---|---|---|---|---|---|")
for seat in ("A", "B", None):
    L = [g for g in D if seat is None or g["seat"] == seat]
    LH = [g for g in L if g["res"]["h1"]]
    hs = [g["res"]["h1"] for g in LH]
    ch = [h for h in hs if h["first_conv_tile"] is not None]
    a = [h["first_beside_h1"] for h in hs if h["first_beside_h1"] is not None]
    b = [h["first_beside_conv1_fixed"] for h in ch if h["first_beside_conv1_fixed"] is not None]
    print("| %s | %s | %d | %d | %d (%d) | %d (%d) | %s | %s |" % (seat or "전체", fl(len(L)), len(LH), len(ch), len(a), sum(1 for x in a if x <= 150),
                                                                  len(b), sum(1 for x in b if x <= 150), med(a), med(b)))
print()
print("#### dovre 상대별 (판 n, H1곁≤150, 줄1곁≤150)\n")
print("| 상대(띠) | 자리 A n | 자리 B n | H1곁≤150 / H1 있는 판 | 줄1곁≤150 / 첫 컨베이어 있는 판 |\n|---|---|---|---|---|")
for o, L in sorted(grp(D, lambda g: g["opp"]).items(), key=lambda kv: -len(kv[1])):
    hs = [g["res"]["h1"] for g in L if g["res"]["h1"]]
    ch = [h for h in hs if h["first_conv_tile"] is not None]
    x = sum(1 for h in hs if h["first_beside_h1"] is not None and h["first_beside_h1"] <= 150)
    y = sum(1 for h in ch if h["first_beside_conv1_fixed"] is not None and h["first_beside_conv1_fixed"] <= 150)
    print("| %s (%s) | %s | %s | %d / %d | %d / %d |" % (o, L[0]["band"], fl(sum(1 for g in L if g["seat"] == "A")), fl(sum(1 for g in L if g["seat"] == "B")), x, len(hs), y, len(ch)))
print()

# ---------------- #8f buildable tiles
print("### #8f dovre: H1에서 체비셰프 2이고 첫 컨베이어에 붙은(체비셰프 1) 칸 — 가시를 지을 수 있나\n")
print("R-SPK-02: 적의 가시는 **우리** 코어 4×4 블록(코어 2×2 + 한 칸 두른 칸) 위에는 못 짓는다. `벽/허공 아님·블록 밖` = 지형이 벽(1)·허공(5)이 아니고 우리 코어 4×4 블록 밖(R-SPK-02 기준의 '지을 수 있음'). 광석 칸은 지을 수 있다고 봤다(미확인: 광석 칸 가시 짓기는 엔진 탐침 안 함). (아래 열 '비어 있음@이어짐' = 그 칸에 건물이 없음(첫 이어진 스냅숏), `@20` = 라운드 20 스냅숏에서 비어 있음(고리 완성 ≤ r20, §8.1). 가시를 지을 빌더가 갈 수 있는지(도달)는 안 봄.\n")
print("| 자리 | 첫 컨베이어 있는 판 n | 칸 수 중앙(최소–최대) | 칸 ≥1 인 판 | 벽/허공이라 못 짓는 칸 합 | 우리 코어 블록이라 못 짓는 칸 합 | 지을 수 있는 칸(R-SPK-02) ≥1인 판 | 같은 칸 합 / 칸 합 | 비어 있음@이어짐 ≥1인 판 | 비어 있음@20 ≥1인 판 |\n|---|---|---|---|---|---|---|---|---|---|")
for seat in ("A", "B", None):
    L = [g for g in DH if (seat is None or g["seat"] == seat) and g["res"]["h1"].get("t2_tiles") is not None]
    nT = [len(g["res"]["h1"]["t2_tiles"]) for g in L]
    wv = sum(1 for g in L for t in g["res"]["h1"]["t2_tiles"] if t["wall_void"])
    cb = sum(1 for g in L for t in g["res"]["h1"]["t2_tiles"] if t["our_core_block"])
    bu = sum(1 for g in L for t in g["res"]["h1"]["t2_tiles"] if t["buildable_R_SPK_02"])
    g1 = sum(1 for g in L if any(t["buildable_R_SPK_02"] for t in g["res"]["h1"]["t2_tiles"]))
    f1 = sum(1 for g in L if any(t["buildable_R_SPK_02"] and not t["occupied_tc"] for t in g["res"]["h1"]["t2_tiles"]))
    f2 = sum(1 for g in L if any(t["buildable_R_SPK_02"] and not t["occupied_r20"] for t in g["res"]["h1"]["t2_tiles"]))
    print("| %s | %s | %s (%d–%d) | %d | %d | %d | %d | %d / %d | %d | %d |" % (seat or "전체", fl(len(L)), "%.0f" % q(nT, .5) if nT else "-", min(nT or [0]), max(nT or [0]),
                                                                                  sum(1 for x in nT if x >= 1), wv, cb, g1, bu, sum(nT), f1, f2))
print()
print("판마다 H1 칸·첫 컨베이어 칸 배치가 다르므로(위 #8e), 자리별 요약은 판 단위 센 것이고 맵 고정 배치가 아니다. 서로 다른 (H1 칸, 첫 컨베이어 칸) 쌍:\n")
pairs = collections.defaultdict(lambda: collections.Counter())
for g in DH:
    h = g["res"]["h1"]
    if h["first_conv_tile"]:
        pairs[(g["seat"], tuple(h["xy"]), tuple(h["first_conv_tile"]))][len([t for t in h["t2_tiles"] if t["buildable_R_SPK_02"]])] += 1
print("| 자리 | H1 칸 | 첫 컨베이어 칸 | 판 n | 지을 수 있는 칸 수(R-SPK-02) 분포 |\n|---|---|---|---|---|")
for k, c in sorted(pairs.items(), key=lambda kv: -sum(kv[1].values())):
    print("| %s | %s | %s | %s | %s |" % (k[0], k[1], k[2], fl(sum(c.values())), ", ".join("%d칸 %d판" % kv for kv in sorted(c.items()))))
print()

print("칸별(지형·코어 블록은 쌍마다 같은 값; 점유는 그 쌍의 판 가운데 점유였던 판 수):\n")
print("| 자리 | H1 칸 | 컨베이어1 칸 | 칸 | 지형(0 빈·2 티타늄 광석·4 볼티움 광석) | 벽/허공 | 우리 코어 4×4 블록 | R-SPK-02 지을 수 있음 | 점유@이어짐(판 수/n) | 점유@20(판 수/n) |\n|---|---|---|---|---|---|---|---|---|---|")
tiles = collections.defaultdict(lambda: collections.defaultdict(list))
for g in DH:
    h = g["res"]["h1"]
    if h["first_conv_tile"]:
        for t in h["t2_tiles"]:
            tiles[(g["seat"], tuple(h["xy"]), tuple(h["first_conv_tile"]))][tuple(t["xy"])].append(t)
for k in sorted(tiles, key=lambda k: -len(next(iter(tiles[k].values())))):
    for xy, L in sorted(tiles[k].items()):
        t = L[0]
        same = all((u["env"], u["wall_void"], u["our_core_block"]) == (t["env"], t["wall_void"], t["our_core_block"]) for u in L)
        print("| %s | %s | %s | %s | %s | %s | %s | %s | %d/%s | %d/%s |" % (k[0], k[1], k[2], xy, t["env"], t["wall_void"], t["our_core_block"],
              t["buildable_R_SPK_02"], sum(1 for u in L if u["occupied_tc"]), fl(len(L)), sum(1 for u in L if u["occupied_r20"]), fl(len(L))))
print()
