"""R3 shadow counts on the 69 reproducing v15 server games (run69.py --tag r3s; the shadow bot's own `R3S` stderr lines
+ the local replay, which equals the server game when fidelity is null). Machine counts, no verdict.
Line format (dec_line._r3log): R3S r<round> u<unit id> n<number> p<x>,<y> <event> key=value ...
  lost  h= t= d= f1= k=        a lost conveyor of mine joined H's bundle (direction d 1..4 = N,E,S,W; F1 = spike beside)
  fire  h= k= walk= W= vis= tiles=x,y:d:f1 ...   would fire (once per H and builder)
  near  h= fail=c1,c2.. k= vis= tiles=...        the failing conditions changed (first one first)
  tile  h= t= done|other d= now=                  a bundle tile holds my conveyor (old direction = done)
  reopen h= k=                                    the base reopen_check sent R_REOPEN for an H with a bundle (F10)
  end   h= why=hgone|deliv|alldone k=             the bundle ended
Truth (snapshot r-1 = the state the builder acts on in turn r; scene.track): at a fire, H alive (an own harvester on H),
live enemy spike within Chebyshev 1 of a bundle tile or of H, a non-builder building on a bundle tile (misfire
candidates); and whether H would be connected at r-1 with the bundle tiles laid as own conveyors in their directions
(scenes.restored_connected). Simultaneous = same game and H, >= 2 builders fire within 4 rounds.
Comparison with experiments/2026-11-25-r3-counts (out/events.jsonl.gz `fire`, the 14.5 memory scenes: 57, 38 truth-correct).
  python3 -I experiments/2026-11-25-build-r3shadow/count.py [--tag r3s] > experiments/2026-11-25-build-r3shadow/counts.md"""
import gzip, json, multiprocessing as mp, os, re, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-r1-counts"))
import scenes  # noqa: E402  (puts arg8-cf on the path; chdirs to the repo root)
import scene  # noqa: E402
import meas3b  # noqa: E402  (walk_path)

TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else "r3s"
SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3shadow"
RUNS = os.path.join(HERE, "runs_" + TAG)
R3C = os.path.join(HERE, "..", "2026-11-25-r3-counts", "out", "events.jsonl.gz")
EXCL70 = "8b59d180-7c76-4f8a-82d4-b423eafff352_game_4"
RX = re.compile(r"^R3S r(\d+) u(\d+) n(\S+) p(\d+),(\d+) (\S+) ?(.*)$")
DIRV = {1: 1, 2: 3, 3: 5, 4: 7}          # bot direction 1..4 (N,E,S,W) -> replay direction (scene.VEC)
OPPS = ["Cookie SE", "EMPEROR Tung", "Erebus", "Pantheon", "Torsko"]
cheb = scenes.cheb


def xy(s):
    a, b = s.split(",")
    return (int(a), int(b))


def parse(path):
    out = []
    for ln in open(path):
        m = RX.match(ln.rstrip("\n"))
        if not m:
            continue
        r, u, n, px, py, ev, rest = m.groups()
        kv = {}
        toks = rest.split(" ")
        i = 0
        while i < len(toks):
            t = toks[i]
            if t.startswith("tiles="):
                tl = [t[6:]] + toks[i + 1:] if t[6:] else toks[i + 1:]
                kv["tiles"] = [(xy(a.split(":")[0]), int(a.split(":")[1]), int(a.split(":")[2])) for a in tl if a]
                break
            if "=" in t:
                k, v = t.split("=", 1)
                kv[k] = v
            elif t:
                kv.setdefault("flags", []).append(t)
            i += 1
        out.append({"r": int(r), "u": int(u), "n": n, "pos": (int(px), int(py)), "ev": ev, **kv})
    return out


def one(run):
    gid = run["gid"]
    work = os.path.join(SCR, "work", gid)
    L = parse(os.path.join(work, TAG + ".err"))
    ours = run["seat"]
    opp = scene.other(ours)
    G = scene.track(os.path.join(work, TAG + ".replay26"), ours, with_acts=False)
    fires = []
    for e in L:
        if e["ev"] != "fire":
            continue
        r = e["r"]
        h = xy(e["h"])
        snap = scene.at(G, r - 1)
        halive = any(s[0] == "harvester" and s[4] == ours and (s[1], s[2]) == h for s in snap.values())
        sp = [(s[1], s[2]) for s in snap.values() if s[0] == "spike" and s[4] == opp]
        tiles = [t[0] for t in e["tiles"]]
        sp_t = [t for t in tiles if any(cheb(s, t) <= 1 for s in sp)]
        sp_h = any(cheb(s, h) <= 1 for s in sp)
        occ = [(t, scenes.occupant(G, r - 1, t)) for t in tiles]
        occ = [(t, o) for t, o in occ if o is not None]
        rest = [(t, "conveyor", DIRV[d]) for t, d, f in e["tiles"]]
        recon = scenes.restored_connected(G, r - 1, h, ours, rest) if halive else False
        # the old path: one shortest harvester -> core belt path at the last snapshot before r-1 where H was connected
        rl = next((q for q in range(r - 2, -1, -1) if scene.chain_connected(G, q, h, ours)[0]), None)
        path = meas3b.walk_path(G, rl, h, ours) if rl is not None else None
        own = {(s[1], s[2]) for s in snap.values() if s[0] in ("conveyor", "splitter") and s[4] == ours}
        miss_truth = [t for t in (path or []) if t not in own]
        unb = [t for t in miss_truth if t not in tiles]
        fires.append({"gid": gid, "team": run["team"], "map": run["map"], "r": r, "u": e["u"], "h": h, "k": int(e["k"]),
                      "walk": int(e["walk"]), "W": int(e["W"]), "vis": int(e["vis"]), "rem": (G.n - 1) - r,
                      "h_alive": halive, "spike_tile": len(sp_t), "spike_h": sp_h,
                      "occ": [[list(t), o[0], o[1] == ours] for t, o in occ], "recon": recon,
                      "truth_ok": halive and not sp_t and not sp_h and not occ,
                      "r_conn": rl, "path_len": len(path) if path else None, "miss_truth": len(miss_truth),
                      "unbundled": [[list(t), (scenes.occupant(G, r - 1, t) or ("-",))[0]] for t in unb],
                      "off_path": sum(1 for t in tiles if path is not None and t not in path)})
    nears = [e for e in L if e["ev"] == "near"]
    tiles = [e for e in L if e["ev"] == "tile"]
    reopen = [e for e in L if e["ev"] == "reopen"]
    ends = [e for e in L if e["ev"] == "end"]
    lost = [e for e in L if e["ev"] == "lost"]
    convs = defaultdict(list)          # own conveyor tile -> [(died round, id)]
    for i, b in G.born.items():
        if b[1] == "conveyor" and b[4] == ours and i in G.died:
            convs[(b[2], b[3])].append((G.died[i], i))
    for e in lost:
        t = xy(e["t"])
        c = [x for x in convs.get(t, []) if x[0] <= e["r"]]
        if not c:
            e["cause"] = "no own conveyor removed there"
            continue
        dr, i = max(c)
        cause = scene.removal_cause(G, i, dr, ours)
        e["cause"] = ("spike" if "spike shot" in cause else "gunner" if "gunner shot" in cause else
                      "sentinel" if "sentinel shot" in cause else "builder" if "builder_attack" in cause else
                      "destroy" if "without damage" in cause else "damage, other/unknown")
        if e["cause"] == "damage, other/unknown" and any(s[0] == "spike" and s[4] == opp and cheb((s[1], s[2]), t) <= 1
                                                         for s in scene.at(G, dr - 1).values()):
            e["cause"] = "spike"       # a spike strike is not a turret shot event: an enemy spike stood within Chebyshev 1
        e["seen_lag"] = e["r"] - dr
    return {"gid": gid, "team": run["team"], "map": run["map"], "n_rounds": G.n, "fires": fires,
            "near": [{"r": e["r"], "u": e["u"], "h": e["h"], "fail": e["fail"].split(","), "k": int(e["k"])} for e in nears],
            "tile": [{"r": e["r"], "u": e["u"], "h": e["h"], "t": e["t"], "st": (e.get("flags") or ["?"])[0]} for e in tiles],
            "reopen": [{"r": e["r"], "u": e["u"], "h": e["h"], "k": int(e["k"])} for e in reopen],
            "end": [{"r": e["r"], "u": e["u"], "h": e["h"], "why": e["why"]} for e in ends],
            "lost": [{"r": e["r"], "u": e["u"], "h": e["h"], "t": e["t"], "f1": int(e["f1"]), "cause": e.get("cause"),
                      "lag": e.get("seen_lag")} for e in lost],
            "capped": sum(1 for e in L if e["ev"] == "capped")}


def med(v):
    v = sorted(v)
    if not v:
        return "-"
    q = lambda p: v[min(len(v) - 1, int(p * (len(v) - 1) + 0.5))]  # noqa: E731
    return "%s / %s–%s / %s (n=%d)" % (q(0.5), q(0.25), q(0.75), v[-1], len(v))


def main():
    runs = [json.load(open(os.path.join(RUNS, f))) for f in sorted(os.listdir(RUNS))]
    bad = [r for r in runs if r["fidelity_first_divergence"] is not None or r["exit"] != 0]
    print("# R3 그림자 세기 (기계 일, 판정 없음)\n")
    print("명령: `python3 -I experiments/2026-11-25-build-r3shadow/count.py --tag %s`. 판 %d, fidelity null %d, 갈린 판 %d, 트레이스백 합 %d." % (
        TAG, len(runs), len(runs) - len(bad), len(bad), sum(r.get("tracebacks", 0) for r in runs)))
    for r in bad:
        print("- 갈림/실패: %s %s %s seat %s: %s %s" % (r["gid"], r["team"], r["map"], r["seat"], r["fidelity_first_divergence"], r.get("diff")))
    ok = [r for r in runs if r not in bad and r["gid"] != EXCL70]
    with mp.Pool(4) as pool:
        G = list(pool.imap_unordered(one, ok))
    G.sort(key=lambda g: g["gid"])
    json.dump(G, gzip.open(os.path.join(HERE, "out_%s.json.gz" % TAG), "wt"))
    per = defaultdict(list)
    for g in G:
        per[g["team"]].append(g)
    teams = [t for t in OPPS if t in per] + sorted(t for t in per if t not in OPPS)

    def row(name, gs):
        F = [f for g in gs for f in g["fires"]]
        scenes_ = {(f["gid"], tuple(f["h"])) for f in F}
        T = [f for f in F if f["truth_ok"]]
        return name, gs, F, scenes_, T
    print("\n## 1. 켜질 장면 (fire: 빌더·H마다 한 번)\n")
    print("| 상대 | 판 | fire 줄 | 장면(판, H) | fire 있는 판 | 참값도 맞음 fire | 그 판 | H 죽음(기억엔 있음) | 곁에 산 가시(칸) | 곁에 산 가시(H) | 칸 점유 | 놓으면 이어짐(참값) | 맞고 이어짐: fire / 장면 / 판 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    allg = []
    for t in teams + ["합"]:
        gs = per[t] if t != "합" else G
        _, gs, F, sc, T = row(t, gs)
        TR = [f for f in T if f["recon"]]
        print("| %s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (
            t, len(gs), len(F), len(sc), len({f["gid"] for f in F}), len(T), len({f["gid"] for f in T}),
            sum(not f["h_alive"] for f in F), sum(f["spike_tile"] > 0 for f in F), sum(f["spike_h"] for f in F),
            sum(bool(f["occ"]) for f in F), sum(f["recon"] for f in F),
            len(TR), len({(f["gid"], tuple(f["h"])) for f in TR}), len({f["gid"] for f in TR})))
    F = [f for g in G for f in g["fires"]]
    print("\n- 참값도 맞음 = H가 r−1에 살아 있고, 묶음 칸과 H의 체비쇼프 1에 산 적 가시가 없고, 묶음 칸에 건물(빌더 제외)이 없음. 놓으면 이어짐 = 묶음 칸에 옛 방향 컨베이어를 놓은 r−1 상태에서 H가 코어까지 흐름(H가 살아 있을 때만).")
    occk = Counter((o[1], "own" if o[2] else "enemy") for f in F for o in f["occ"])
    print("- 점유한 건물(칸 수): %s" % dict(occk))
    print("- 참값도 맞는 fire 가운데 놓으면 이어짐: %d/%d" % (sum(f["recon"] for f in F if f["truth_ok"]), sum(f["truth_ok"] for f in F)))
    print("- k(놓을 칸 수): %s; 걸음: %s; W = 걸음 + k + 8: %s" % (med([f["k"] for f in F]), med([f["walk"] for f in F if f["walk"] >= 0]), med([f["W"] for f in F if f["W"] >= 0])))
    nr = [f for f in F if f["truth_ok"] and not f["recon"]]
    print("- 참값도 맞는데 놓아도 이어지지 않는 fire %d: 옛 길(마지막으로 이어졌던 스냅숏의 최단 경로)에서 r−1에 빠진 칸 가운데 묶음 밖 칸 수 %s, 그 칸의 차지 %s; 묶음 칸이 옛 길 밖 %s" % (
        len(nr), dict(Counter(len(f["unbundled"]) for f in nr)), dict(Counter(u[1] for f in nr for u in f["unbundled"])),
        dict(Counter(f["off_path"] for f in nr))))
    ok_r = [f for f in F if f["truth_ok"] and f["recon"]]
    print("- (견줌) 이어지는 fire %d의 묶음 밖 빠진 칸 수 %s" % (len(ok_r), dict(Counter(len(f["unbundled"]) for f in ok_r))))
    print("- 걸음 길 없음(walk=-1): %d; fire 때 묶음 칸 하나 이상이 시야 안(vis=1): %d/%d" % (sum(f["walk"] < 0 for f in F), sum(f["vis"] for f in F), len(F)))
    print("- 남은 라운드(판 길이−1−r): %s" % med([f["rem"] for f in F]))
    print("- k 분포: %s" % dict(sorted(Counter(f["k"] for f in F).items())))
    # simultaneous
    byh = defaultdict(list)
    for f in F:
        byh[(f["gid"], tuple(f["h"]))].append(f)
    sim = []
    for key, fs in byh.items():
        fs.sort(key=lambda f: f["r"])
        for i, f in enumerate(fs):
            others = {g["u"] for g in fs if g["u"] != f["u"] and abs(g["r"] - f["r"]) <= 4}
            if others:
                sim.append(key)
                break
    print("- 동시 fire(같은 판·H, 4라운드 안에 빌더 둘 이상): 장면 %d/%d; 장면당 fire 빌더 수 분포 %s" % (
        len(sim), len(byh), dict(sorted(Counter(len({f['u'] for f in fs}) for fs in byh.values()).items()))))
    print("\n### 1b. fire 줄 (판, 라운드, 빌더, H, k, 걸음, W, 참값)\n")
    print("| 상대 | 맵 | 판 | r | u | H | k | 걸음 | W | H 삶 | 가시 칸/H | 점유 | 이어짐 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for f in sorted(F, key=lambda f: (f["team"], f["gid"], f["r"])):
        print("| %s | %s | %s | %d | %d | %s | %d | %d | %d | %d | %d/%d | %s | %d |" % (
            f["team"], f["map"], f["gid"][:8] + f["gid"][-2:], f["r"], f["u"] % 100000, tuple(f["h"]), f["k"], f["walk"], f["W"],
            f["h_alive"], f["spike_tile"], f["spike_h"], ";".join("%s:%s" % (tuple(o[0]), o[1]) for o in f["occ"]) or "-", f["recon"]))
    # near scenes
    print("\n## 2. 가까운 장면: 실패한 조건 (near 줄, 그림자가 실패 목록이 바뀔 때마다 찍음)\n")
    print("조건 순서: used(이 H에 이미 켬, 찍지 않음) → busy:<갈래> → other(내 컨베이어가 다른 방향) → occ(기억에 다른 건물) → nof1(잃은 턴에 곁 가시 기억 없음) → tspike(놓을 칸 곁에 아는 가시) → hspike(H 곁에 아는 가시) → end(판 끝 막음).")
    print("한 조건만 실패한 줄 = '하나만 빠진 장면'. 에피소드 = (판, 빌더, H) 묶음이 사는 동안.\n")
    conds = ["busy", "other", "occ", "nof1", "tspike", "hspike", "end"]
    print("| 상대 | near 줄 | 에피소드 | " + " | ".join("하나만: %s (줄/에피소드)" % c for c in conds) + " |")
    print("|---|---|---|" + "---|" * len(conds))
    for t in teams + ["합"]:
        gs = per[t] if t != "합" else G
        N = [(g["gid"], n) for g in gs for n in g["near"]]
        ep = {(gid, n["u"], n["h"]) for gid, n in N}
        cells = []
        for c in conds:
            one_ = [(gid, n) for gid, n in N if len(n["fail"]) == 1 and n["fail"][0].split(":")[0] == c]
            cells.append("%d/%d" % (len(one_), len({(gid, n["u"], n["h"]) for gid, n in one_})))
        print("| %s | %d | %d | %s |" % (t, len(N), len(ep), " | ".join(cells)))
    N = [n for g in G for n in g["near"]]
    print("\n- 첫 실패 조건(모든 near 줄): %s" % dict(Counter(n["fail"][0].split(":")[0] for n in N).most_common()))
    print("- busy 갈래(모든 near 줄의 busy 항목): %s" % dict(Counter(c for n in N for c in n["fail"] if c.startswith("busy")).most_common()))
    print("- 조건이 하나라도 든 near 줄(겹침 포함): %s" % dict(Counter(c.split(":")[0] for n in N for c in n["fail"]).most_common()))
    print("- 판 끝 막음(end)이 든 near 줄: %d (판 %d)" % (sum("end" in n["fail"] for n in N), len({g["gid"] for g in G for n in g["near"] if "end" in n["fail"]})))
    # never-fired episodes: last failing list
    print("\n### 2b. 끝내 켜지지 않은 에피소드의 마지막 실패 목록 (판, 빌더, H; fire 한 번도 없음)\n")
    last = {}
    fired = {(g["gid"], f["u"], "%d,%d" % tuple(f["h"])) for g in G for f in g["fires"]}
    for g in G:
        for n in g["near"]:
            last[(g["gid"], n["u"], n["h"])] = ",".join(c.split(":")[0] for c in n["fail"])
    nf = Counter(v for k, v in last.items() if k not in fired)
    print("| 마지막 실패 목록 | 에피소드 |")
    print("|---|---|")
    for k, v in nf.most_common():
        print("| %s | %d |" % (k, v))
    # tiles, reopen, ends, lost
    print("\n## 3. 묶음 칸의 '끝남'·'다른 방향', 기본 reopen_check와의 겹침, 묶음 끝\n")
    print("| 상대 | 끝남 칸(판,빌더,H,칸) | 다른 방향 칸 | reopen 겹침 줄 | 그 (판, H) | lost 줄(F1=1/전체) | 끝: hgone | deliv | alldone |")
    print("|---|---|---|---|---|---|---|---|---|")
    for t in teams + ["합"]:
        gs = per[t] if t != "합" else G
        T_ = [(g["gid"], x) for g in gs for x in g["tile"]]
        done = {(gid, x["u"], x["h"], x["t"]) for gid, x in T_ if x["st"] == "done"}
        oth = {(gid, x["u"], x["h"], x["t"]) for gid, x in T_ if x["st"] == "other"}
        RO = [(g["gid"], x) for g in gs for x in g["reopen"]]
        LO = [x for g in gs for x in g["lost"]]
        EN = Counter(x["why"] for g in gs for x in g["end"])
        print("| %s | %d | %d | %d | %d | %d/%d | %d | %d | %d |" % (t, len(done), len(oth), len(RO), len({(gid, x["h"]) for gid, x in RO}),
                                                                 sum(x["f1"] for x in LO), len(LO), EN["hgone"], EN["deliv"], EN["alldone"]))
    print("\n- 로그가 상한에 걸린 빌더: %d" % sum(g["capped"] for g in G))
    LO = [x for g in G for x in g["lost"]]
    print("\n### 3b. F1 확인: 묶음에 든 잃은 칸(lost 줄)의 참값 죽은 까닭 (scene.removal_cause, 그 칸의 내 컨베이어가 마지막으로 사라진 턴)\n")
    print("| F1(잃은 턴에 기억 속 가시가 곁에) | 줄 | " + " | ".join(["spike", "gunner", "sentinel", "builder", "destroy", "damage, other/unknown", "no own conveyor removed there"]) + " |")
    print("|---|---|" + "---|" * 7)
    for f1 in (1, 0):
        c = Counter(x["cause"] for x in LO if x["f1"] == f1)
        print("| %d | %d | %s |" % (f1, sum(c.values()), " | ".join(str(c[k]) for k in ["spike", "gunner", "sentinel", "builder", "destroy", "damage, other/unknown", "no own conveyor removed there"])))
    print("\n- 본 지연(lost 줄 라운드 − 참값 사라진 턴): F1=1 %s; F1=0 %s" % (med([x["lag"] for x in LO if x["f1"] == 1 and x["lag"] is not None]),
                                                                  med([x["lag"] for x in LO if x["f1"] == 0 and x["lag"] is not None])))
    # comparison with r3-counts
    print("\n## 4. r3-counts(§14.6, 로그 어림 57장면)와 견줌\n")
    R = [json.loads(l) for l in gzip.open(R3C, "rt")]
    R = [e for e in R if e.get("fire") and e["gid"] != EXCL70]
    rk = defaultdict(list)
    for e in R:
        rk[(e["gid"], tuple(e["hxy"]))].append(e)
    mine = defaultdict(list)
    for f in F:
        mine[(f["gid"], tuple(f["h"]))].append(f)
    gset = {g["gid"] for g in G}
    both = [k for k in rk if k in mine]
    print("- r3-counts 장면 %d(참값도 맞음 %d), 그 (판, H) %d. 그림자 장면(판, H) %d." % (
        len(R), sum(1 for e in R if not e["fire"]["truth_spike"] and not e["fire"]["truth_occ"]), len(rk), len(mine)))
    print("- (판, H)가 둘 다 있음 %d; r3-counts에만 %d(그 가운데 이 표본에서 빠진 판 %d); 그림자에만 %d." % (
        len(both), sum(1 for k in rk if k not in mine), sum(1 for k in rk if k not in mine and k[0] not in gset), sum(1 for k in mine if k not in rk)))
    dr = [min(f["r"] for f in mine[k]) - min(e["fire"]["r"] for e in rk[k]) for k in both]
    print("- 둘 다 있는 (판, H)에서 그림자 첫 fire − r3-counts r_f: %s" % med(dr))
    # why r3-counts scenes have no shadow fire: last near state of that H in that game
    why = Counter()
    for k in rk:
        if k in mine or k[0] not in gset:
            continue
        g = next(x for x in G if x["gid"] == k[0])
        hs = "%d,%d" % k[1]
        ns = [n for n in g["near"] if n["h"] == hs]
        ls = [x for x in g["lost"] if x["h"] == hs]
        if not ls:
            why["그림자 묶음 없음(그 H로 귀속된 잃은 칸 없음)"] += 1
        elif not ns:
            why["묶음은 있으나 near 줄 없음"] += 1
        else:
            why["마지막 near: " + ",".join(c.split(":")[0] for c in ns[-1]["fail"])] += 1
    print("- r3-counts에만 있는 장면의 그림자 쪽 사정: %s" % dict(why.most_common()))
    print("\n### 4b. 상대별 장면 판 (r3-counts §14.6: Cookie 6/14, EMPEROR 7/13, Erebus 3/14, Pantheon 2/14, Torsko 8/14; 참값도 맞는 판 19/69)\n")
    print("| 상대 | 판 | 그림자 fire 판 | 참값도 맞는 fire 판 | r3-counts 장면 판 |")
    print("|---|---|---|---|---|")
    for t in teams + ["합"]:
        gs = per[t] if t != "합" else G
        ids = {g["gid"] for g in gs}
        print("| %s | %d | %d | %d | %d |" % (t, len(gs), len({f["gid"] for g in gs for f in g["fires"]}),
                                              len({f["gid"] for g in gs for f in g["fires"] if f["truth_ok"]}), len({e["gid"] for e in R if e["gid"] in ids})))


if __name__ == "__main__":
    main()
