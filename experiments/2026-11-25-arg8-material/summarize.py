"""Tasks 2, 4, 5: tables from pairs.jsonl and fires/*.json. No verdicts.
  python3 -I experiments/2026-11-25-arg8-material/summarize.py > summary.md"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
MAPS = ["senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey"]
P = [json.loads(l) for l in open(os.path.join(HERE, "pairs.jsonl"))]
F = {(f["arm"], f["team"], f["map"]): f for f in map(lambda p: json.load(open(p)), glob.glob(os.path.join(HERE, "fires", "*.json")))}
teams = sorted({r["team"] for r in P})
ARMS = ["hold", "ring", "risk"]
print("$ python3 -I experiments/2026-11-25-arg8-material/summarize.py\n")

def f(x):
    return "-" if x is None else str(x)

# ---- placebo
print("## 위약 짝 (base1 대 base5, 35칸)\n")
pl = {(r["team"], r["map"]): r for r in P if r["arm"] == "base5"}
print("| 상대 | 맵 | 자리 b1/b5 | r_div(우리) | r_opp(상대) | 먼저 | 승(b5/b1) | 끝 라운드(b5/b1) |\n|---|---|---|---|---|---|---|---|")
for t in teams:
    for m in MAPS:
        r = pl[(t, m)]
        if r.get("seat_mismatch"):
            print("| %s | %s | %s/%s | 자리 다름: 비교 안 함 | | | %g/%g | %s/%s |" % (t, m, r["seat_b"], r["seat_a"], r["win_a"], r["win_b"], r["end_a"], r["end_b"]))
        else:
            print("| %s | %s | %s | %s | %s | %s | %g/%g%s | %s/%s |" % (t, m, r["seat_a"], f(r["r_div"]), f(r["r_opp"]), r["first"], r["win_a"], r["win_b"], " (다름)" if r["win_a"] != r["win_b"] else "", r["end_a"], r["end_b"]))
cmp_ = [r for r in pl.values() if not r.get("seat_mismatch")]
print("\n위약 요약: 35칸 중 자리가 같아 비교할 수 있는 칸 %d, 자리 다른 칸 %d(비교 안 함)." % (len(cmp_), 35 - len(cmp_)))
print("- 비교 가능 %d칸의 '먼저'(처음 갈린 쪽): %s" % (len(cmp_), dict(collections.Counter(r["first"] for r in cmp_))))
print("- 우리가 갈린 칸(r_div 있음) %d, 상대가 갈린 칸(r_opp 있음) %d, 둘 다 같음 %d" % (sum(r["r_div"] is not None for r in cmp_), sum(r["r_opp"] is not None for r in cmp_), sum(r["first"] == "none" for r in cmp_)))
for lim in (30,):
    a = sum(1 for r in cmp_ if (r["r_div"] is not None and r["r_div"] < lim) or (r["r_opp"] is not None and r["r_opp"] < lim))
    b = sum(1 for r in cmp_ if r["r_div"] is not None and r["r_div"] < lim)
    c = sum(1 for r in cmp_ if r["r_opp"] is not None and r["r_opp"] < lim)
    print("- r%d 전에 갈린 칸: 어느 쪽이든 %d/%d, 우리 %d, 상대 %d (35칸 전체 분모면 %d/35)" % (lim, a, len(cmp_), b, c, a))
print("- 승자가 다른 칸: 비교 가능 %d칸 중 %d, 자리 다른 칸 포함 35칸 중 %d" % (len(cmp_), sum(r["win_a"] != r["win_b"] for r in cmp_), sum(r["win_a"] != r["win_b"] for r in pl.values())))
print("- 모든 짝에서 mapSeed 같은 짝 수: %d / %d (경기마다 씨가 다름)" % (sum(1 for r in P if r.get("seed_equal")), sum(1 for r in P if "seed_equal" in r)))
print("- 위약에서 끝 라운드가 서로 다른 칸: %d" % sum(r["end_a"] != r["end_b"] for r in pl.values()))

# ---- fires
def kind_of_fire_pair(arm, r, fire_tiles):
    lines = r.get("our_only_arm") or []
    if not lines:
        return "arm has no action there (ref-only: %s)" % ((r.get("our_only_ref") or ["?"])[0])
    for ln in lines:
        m = re.match(r"(\w+)@\((\d+),(\d+)\)#\d+ (.*)", ln)
        kind, act = m.group(1), m.group(4).split()
        if arm == "hold" and kind == "builder_bot":
            if act[0] == "heal" and [int(act[1]), int(act[2])] in fire_tiles:
                return "hold: heal on H"
            if act[0] == "move":
                tx, ty = int(act[1]), int(act[2])
                if any(abs(tx - h[0]) + abs(ty - h[1]) == 1 for h in fire_tiles):
                    return "hold: move to orthogonal neighbour of H"
        if arm == "ring" and act[0] == "build" and act[1] == "barrier":
            if any(max(abs(int(act[2]) - o[0]), abs(int(act[3]) - o[1])) <= 2 for o in fire_tiles):
                return "ring: barrier near fire ore"
        if arm == "risk" and act[0] == "build" and act[1] in ("conveyor", "splitter"):
            return "risk: conveyor/splitter build in arm only"
    return "other: " + lines[0]

print("\n## 팔별 켜짐 (국지 따뜻한 다시 두기, 팔 업로드 폴더 + 상대 인형 + 서버 씨)\n")
print("fidelity: 105판 중 first_divergence null %d, 갈림 %d\n" % (sum(1 for f_ in F.values() if f_["fidelity"]["first_divergence"] is None), sum(1 for f_ in F.values() if f_["fidelity"]["first_divergence"] is not None)))
BANDS = {"hold": (20.4, 16, 25), "risk": (12.1, 8, 17), "ring": (6.7, 5, 8)}
print("| 팔 | " + " | ".join(t for t in teams) + " | 합(켜진 판) | 기대(5%..95%) |\n|---|" + "---|" * (len(teams) + 2))
for arm in ARMS:
    cells = []
    tot = 0
    for t in teams:
        n = sum(1 for m in MAPS if F[(arm, t, m)]["fires"])
        tot += n
        cells.append("%d/7" % n)
    e = BANDS[arm]
    print("| %s | %s | %d/35 | %.1f (%d..%d) |" % (arm, " | ".join(cells), tot, e[0], e[1], e[2]))
print("\n켜진 판 수 = 팔의 방법 DL 줄이 하나 이상인 판. hold의 DL 줄에는 heal(켬)과 keep(지킴)이 있다.\n")
print("| 팔 | 상대 | 맵 | 자리 | 줄 수 | heal/keep 또는 chosen | 첫 라운드 | 첫 켜짐 유닛·칸 |\n|---|---|---|---|---|---|---|---|")
for arm in ARMS:
    for t in teams:
        for m in MAPS:
            d = F[(arm, t, m)]
            if not d["fires"]:
                continue
            ch = collections.Counter(x[4] for x in d["fires"])
            x = d["fires"][0]
            print("| %s | %s | %s | %s | %d | %s | %d | %s %s |" % (arm, t, m, d["seat"], len(d["fires"]), dict(ch), x[0], x[1], tuple(x[3])))
print("\nB1(ring) dovre 상대 5팀 예측과 일어난 일(자리, 켜짐 라운드):")
for t in teams:
    d = F[("ring", t, "dovre")]
    print("- %s: 자리 %s, 켜짐 %s" % (t, d["seat"], [(x[0], x[4]) for x in d["fires"]] or "안 켜짐"))
print("ring이 dovre 밖에서 켜진 판: %s" % [(t, m, F[("ring", t, m)]["fires"][0][0]) for t in teams for m in MAPS if m != "dovre" and F[("ring", t, m)]["fires"]])

# ---- pairs
print("\n## 팔 대 바탕 짝\n")
print("자리가 같은 짝만 갈림을 센다(자리가 다르면 유닛 태어난 칸이 달라 맞출 수 없다). 씨(mapSeed)는 모든 짝에서 다르다.\n")
print("| 팔 | 기준 | 짝 수 | 같은 자리 | 팔 켜짐 & 같은 자리 | 그 중 r_div≥첫 켜짐 | r_opp≥r_div(또는 갈림 없음) | 끝까지 같음 |\n|---|---|---|---|---|---|---|---|")
rows = []
for r in P:
    if r["arm"] == "base5":
        continue
    d = F[(r["arm"], r["team"], r["map"])]
    r["fire1"] = d["fires"][0][0] if d["fires"] else None
    same = not r.get("seat_mismatch")
    r["same"] = same
    if same and r["r_div"] is not None and d["fires"]:
        tiles = [x[3] for x in d["fires"]]
        r["kind"] = kind_of_fire_pair(r["arm"], r, tiles)
    r["div_ge_fire"] = (same and r["r_div"] is not None and r["fire1"] is not None and r["r_div"] >= r["fire1"])
    r["opp_ok"] = same and (r["r_opp"] is None or (r["r_div"] is not None and r["r_opp"] >= r["r_div"]))
    rows.append(r)
for arm in ARMS:
    for ref in ("base1", "base5"):
        rs = [r for r in rows if r["arm"] == arm and r["ref"] == ref]
        same = [r for r in rs if r["same"]]
        fired = [r for r in same if r["fire1"] is not None]
        print("| %s | %s | %d | %d | %d | %d | %d | %d |" % (arm, ref, len(rs), len(same), len(fired), sum(1 for r in fired if r["div_ge_fire"]), sum(1 for r in fired if r["opp_ok"]), sum(1 for r in same if r["r_div"] is None)))
print("\n켜진 판(팔 DL 줄 있음)의 짝 상세. 열: r_div, r_opp = 같은 칸 기준 판과의 첫 갈림(우리/상대), 첫 켜짐 = 팔 DL 첫 줄 라운드, 승 = 팔/기준(1 이김), kind = 우리 첫 갈림 수의 종류(3.2 4(라) 맞대기, 판정 아님).\n")
print("| 팔 | 상대 | 맵 | 기준 | 자리 팔/기준 | 첫 켜짐 | r_div | r_opp | r_div≥켜짐 | r_opp≥r_div | 승 팔/기준 | 끝 팔/기준 | kind |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in sorted(rows, key=lambda r: (r["arm"], r["team"], MAPS.index(r["map"]), r["ref"])):
    if r["fire1"] is None:
        continue
    if not r["same"]:
        print("| %s | %s | %s | %s | %s/%s | %d | 자리 다름 | | | | %g/%g | %s/%s | |" % (r["arm"], r["team"], r["map"], r["ref"], r["seat_a"], r["seat_b"], r["fire1"], r["win_a"], r["win_b"], r["end_a"], r["end_b"]))
    else:
        print("| %s | %s | %s | %s | %s/%s | %d | %s | %s | %s | %s | %g/%g | %s/%s | %s |" % (r["arm"], r["team"], r["map"], r["ref"], r["seat_a"], r["seat_b"], r["fire1"], f(r["r_div"]), f(r["r_opp"]), "예" if r["div_ge_fire"] else "아니오", "예" if r["opp_ok"] else "아니오", r["win_a"], r["win_b"], r["end_a"], r["end_b"], r.get("kind", "(끝까지 같음)" if r["r_div"] is None else "")))
json.dump(rows, open(os.path.join(HERE, "pairs_flagged.json"), "w"), indent=0)
