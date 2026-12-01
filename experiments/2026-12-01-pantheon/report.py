"""Tables for docs/pantheon-center-2026-12-01.md from feats.jsonl -> tables.md, timeline_us_pantheon.md.
python3 -I report.py"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import load, med, OPEN  # noqa: E402
G = load()
TOP = ("Merch Trader", "Fable Maximus", "Clankers")
out = []
P = out.append


def cen_first(g, X):
    return min((h[0] for h in g["sides"][X]["harv"] if h[3] == "center"), default=None)


def first_struct(f, kinds, zone=None, before=10 ** 9):
    s = [x for x in f["structs"] if x[1] in kinds and (zone is None or x[4] == zone) and x[0] < before]
    return s[0] if s else None


def n_struct(f, kinds, zone=None, before=10 ** 9):
    return sum(1 for x in f["structs"] if x[1] in kinds and (zone is None or x[4] == zone) and x[0] < before)


def seatlab(g, X):
    return "A" if X == "A" else "B"


def pan_rows(g):
    X = "A" if g["A"] == "Pantheon" else "B"
    return X, ("B" if X == "A" else "A")


# ---------------------------------------------------------------- 1. Pantheon profile per map
P("## 1. Pantheon 행동 윤곽 (지도별 중앙값, Pantheon 쪽, 해독된 모든 열린 지도 판)\n")
P("| map | 판 | W-L | 빌더 지음 / r100 살아 있음 | 첫 하베스터 r | 첫 가시 r | 상대 구역 가시 r150까지 | 첫 거너·센티넬 r | 거너+센티넬 수 (상대 구역 몫) | 빌더 상대 구역 몫 r50-150 | 중앙 광석 첫 하베스터 r (r100 전 비율) | 첫 피해 준 r | 상대 코어 첫 피해 r | 컨베이어 죽인 수 | Ti 모음 r200 / 끝 | 코어 파괴 승 (중앙 r) |")
P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for m in OPEN:
    gs = [g for g in G if g["map"] == m and "Pantheon" in (g["A"], g["B"])]
    if not gs:
        continue
    acc = collections.defaultdict(list)
    w = l = 0
    for g in gs:
        X, Y = pan_rows(g)
        f = g["sides"][X]
        won = g["ws"] == X.lower()
        w += won; l += not won
        acc["bb"].append(f["builders_built"]); acc["b100"].append(f["builders_alive"]["100"])
        acc["h1"].append(min((h[0] for h in f["harv"]), default=None))
        s = first_struct(f, ("spike",)); acc["sp1"].append(s[0] if s else None)
        acc["spE"].append(n_struct(f, ("spike",), "enemy", 150))
        s = first_struct(f, ("gunner", "sentinel")); acc["t1"].append(s[0] if s else None)
        nt = n_struct(f, ("gunner", "sentinel")); ne = n_struct(f, ("gunner", "sentinel"), "enemy")
        acc["nt"].append(nt); acc["ntE"].append(ne / nt if nt else None)
        acc["bz"].append(f["builder_zone"]["50-150"]["enemy"])
        c = cen_first(g, X); acc["c1"].append(c); acc["c100"].append(1 if c is not None and c < 100 else 0)
        acc["d1"].append(f["dealt_first"]); acc["cd"].append(f["enemy_core_first_dmg"])
        acc["kc"].append(f["kills"].get("conveyor", 0))
        acc["ti200"].append(f["ti_col"]["200"]); acc["tiE"].append(f["ti_col"]["999"])
        if won and g["wc"] == "core_destroyed":
            acc["kr"].append(g["turns"])
    has_c = any(abs(o[3] - o[4]) <= 2 for o in gs[0]["ores"])
    P("| %s | %d | %d-%d | %s / %s | %s | %s | %s | %s | %s (%s) | %s | %s | %s | %s | %s | %s / %s | %d판 (%s) |" % (
        m, len(gs), w, l, med(acc["bb"]), med(acc["b100"]), med(acc["h1"]), med(acc["sp1"]), med(acc["spE"]), med(acc["t1"]),
        med(acc["nt"]), med(acc["ntE"]), med(acc["bz"]),
        ("%s (%d%%)" % (med(acc["c1"]), round(100 * sum(acc["c100"]) / len(gs)))) if has_c else "중앙 광석 없음",
        med(acc["d1"]), med(acc["cd"]), med(acc["kc"]), med(acc["ti200"]), med(acc["tiE"]), len(acc["kr"]), med(acc["kr"])))

# ---------------------------------------------------------------- 2. Pantheon record by opponent
P("\n## 2. Pantheon 전적 (열린 지도, 상대별; 해독 판)\n")
rec = collections.defaultdict(lambda: [0, 0, 0])
for g in G:
    if "Pantheon" not in (g["A"], g["B"]):
        continue
    X, Y = pan_rows(g)
    k = g[Y]
    rec[k][0] += g["ws"] == X.lower(); rec[k][1] += 1; rec[k][2] += (g["ws"] != X.lower() and g["wc"] == "core_destroyed")
P("| 상대 | Pantheon W / 판 | 상대가 Pantheon 코어를 깬 판 |")
P("|---|---|---|")
for k, v in sorted(rec.items(), key=lambda kv: -kv[1][1]):
    P("| %s | %d / %d | %d |" % (k, v[0], v[1], v[2]))

# ---------------------------------------------------------------- 3. teams that beat Pantheon: what they did
P("\n## 3. Pantheon을 이긴 판의 상대 (이긴 쪽 특징, 중앙값)\n")
P("| 이긴 팀 | 판 | 지도 | 끝 꼴 | 이긴 쪽 Ti r200 / 끝 | Pantheon Ti 끝 | 이긴 쪽 빌더 지음 | 이긴 쪽 자기 구역 가시+지뢰+거너+센티넬 r150까지 | Pantheon 빌더 죽인 수 | Pantheon 가시 죽인 수 | Pantheon이 죽인 이긴 쪽 컨베이어 |")
P("|---|---|---|---|---|---|---|---|---|---|---|")
bw = collections.defaultdict(list)
for g in G:
    if "Pantheon" not in (g["A"], g["B"]):
        continue
    X, Y = pan_rows(g)
    if g["ws"] == X.lower():
        continue
    bw[g[Y]].append(g)
for k, gs in sorted(bw.items(), key=lambda kv: -len(kv[1])):
    a = collections.defaultdict(list)
    for g in gs:
        X, Y = pan_rows(g)
        f, o = g["sides"][Y], g["sides"][X]
        a["t200"].append(f["ti_col"]["200"]); a["tE"].append(f["ti_col"]["999"]); a["pE"].append(o["ti_col"]["999"])
        a["bb"].append(f["builders_built"])
        a["def"].append(n_struct(f, ("spike", "mine", "gunner", "sentinel"), "own", 150))
        a["kb"].append(f["kills"].get("builder_bot", 0)); a["ks"].append(f["kills"].get("spike", 0))
        a["lc"].append(o["kills"].get("conveyor", 0))
    P("| %s | %d | %s | %s | %s / %s | %s | %s | %s | %s | %s | %s |" % (
        k, len(gs), ",".join(sorted({g["map"] for g in gs})), dict(collections.Counter(g["wc"][:4] for g in gs)),
        med(a["t200"]), med(a["tE"]), med(a["pE"]), med(a["bb"]), med(a["def"]), med(a["kb"]), med(a["ks"]), med(a["lc"])))

# ---------------------------------------------------------------- 4. centre first vs win
P("\n## 4. 중앙 광석을 먼저 잡은 쪽이 이겼나 (중앙 광석 = 두 코어 걷기 거리 차 2 이하, 첫 하베스터 라운드 기준)\n")
P("| 묶음 | 지도 | 판 | 중앙 하베스터 없음(양쪽) | 먼저 잡은 쪽 승 / 판 | 늦게 잡거나 안 잡은 쪽 승 | 참고: r200 Ti 모음이 큰 쪽 승 / 판 |")
P("|---|---|---|---|---|---|---|")


def grp(g):
    if "Pantheon" in (g["A"], g["B"]) and (g["Aus"] or g["Bus"]):
        return "우리 vs Pantheon"
    if "Pantheon" in (g["A"], g["B"]):
        return "Pantheon vs 다른 팀"
    return "우리 vs " + (g["B"] if g["Aus"] else g["A"])


cf = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])
for g in G:
    if not any(abs(o[3] - o[4]) <= 2 for o in g["ores"]):
        continue
    k = (grp(g), g["map"])
    a, b = cen_first(g, "A"), cen_first(g, "B")
    c = cf[k]; c[0] += 1
    ta, tb = g["sides"]["A"]["ti_col"]["200"], g["sides"]["B"]["ti_col"]["200"]
    if ta != tb:
        c[4] += 1; c[5] += (g["ws"] == ("a" if ta > tb else "b"))
    if a is None and b is None:
        c[1] += 1; continue
    first = "a" if (b is None or (a is not None and a < b)) else "b" if (a is None or b < a) else None
    if first is None:
        continue
    c[2] += 1; c[3] += g["ws"] == first
for k in sorted(cf):
    c = cf[k]
    P("| %s | %s | %d | %d | %d / %d | %d | %d / %d |" % (k[0], k[1], c[0], c[1], c[3], c[2], c[2] - c[3], c[5], c[4]))

# ---------------------------------------------------------------- 5. us vs Pantheon timeline
L = ["# 우리 vs Pantheon, 열린 지도 판별 시간표 (report.py)\n",
     "칸: 날짜, 지도, 우리 자리(코어), 우리 판, 결과, 우리/그들 Ti 모음(끝), 우리 첫 하베스터 r, 중앙 광석 첫 하베스터 우리/그들 (r,x,y), "
     "그들 빌더 지음·r100 살아 있음, 그들이 우리 구역에 처음 세운 것 셋 (r,종류,x,y), 그들이 r200까지 죽인 우리 컨베이어·하베스터, 우리 코어 첫 피해 r, "
     "우리가 죽인 그들 빌더·가시\n",
     "| 날짜 | 지도 | 자리 | 판 | 결과 | Ti 우리/그들 | 첫 H | 중앙 우리 | 중앙 그들 | 그들 빌더 | 우리 구역 첫 셋 | r200까지 잃은 C/H | 코어 첫 피해 | 우리가 죽인 B/가시 |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for g in sorted([g for g in G if "Pantheon" in (g["A"], g["B"]) and (g["Aus"] or g["Bus"])], key=lambda g: (g["map"], g["done"] or "")):
    U = "A" if g["Aus"] else "B"; T = "B" if U == "A" else "A"
    f, o = g["sides"][U], g["sides"][T]
    won = g["ws"] == U.lower()
    core = tuple(g["coreA"]) if U == "A" else "B"
    lost = [k for k in o["kill_list"] if k[0] <= 200]
    L.append("| %s | %s | %s | v%s | %s %s r%d | %d/%d | %s | %s | %s | %d/%d | %s | %d/%d | %s | %d/%d |" % (
        (g["done"] or "")[5:10], g["map"], "A" + str(list(core)) if U == "A" else "B", g[U.lower() + "v"] if U.lower() + "v" in g else g[U + "v"],
        "W" if won else "L", g["wc"][:4], g["turns"], f["ti_col"]["999"], o["ti_col"]["999"],
        min((h[0] for h in f["harv"]), default="-"),
        [(h[0], h[1], h[2]) for h in f["harv"] if h[3] == "center"][:3], [(h[0], h[1], h[2]) for h in o["harv"] if h[3] == "center"][:3],
        o["builders_built"], o["builders_alive"]["100"],
        [(s[0], s[1], s[2], s[3]) for s in o["structs"] if s[4] == "enemy"][:3],
        sum(1 for k in lost if k[1] == "conveyor"), sum(1 for k in lost if k[1] == "harvester"),
        o["enemy_core_first_dmg"], f["kills"].get("builder_bot", 0), f["kills"].get("spike", 0)))
open(os.path.join(HERE, "timeline_us_pantheon.md"), "w").write("\n".join(L) + "\n")
open(os.path.join(HERE, "tables.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
