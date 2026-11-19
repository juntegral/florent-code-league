"""Game dissection (docs/operations-v1.md card K3 and section 7): where did a game first go differently?

Usage:
  python3 -I tools/replay/dissect.py --out-dir DIR [--us A|B] --target SPEC [--target SPEC ...] --ref SPEC [--ref SPEC ...]
  python3 -I tools/replay/dissect.py --out-dir DIR SPEC SPEC ...      (auto split: games `us` won are references, the rest targets)
SPEC = REPLAY.replay26[:A|B] or decoded.json[:A|B]; the suffix says which side is "us" (default --us, default A).
Writes DIR/dissection.json and DIR/report.md.

Rule (section 7): for every piece, a metric of one team is compared with the normal spread = the range (min..max, per round for
time series) of the same metric in the REFERENCE games = games of the same opponent on the SAME MAP that `us` won. The "first
deviation" of a time series is the first round from which the target stays outside that range for PERSIST rounds in a row.
With fewer than MIN_REF reference games the piece is "판정 불가" (not judged). Results are hypotheses, not facts: one game does not
open a ledger entry (K3 rule). Choices made here and not given by the document: MIN_REF=3, PERSIST=10, END_RUN=3 (a run reaching the target's last round), the zone and contact
radii below, and the direction ("better when higher/lower") of each metric; they are printed in the report.
Standard library only."""
import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import decode  # noqa: E402

MIN_REF = 3
PERSIST = 10
SMALL_GAP = 0.05        # a deviation whose largest distance outside the range (over the run) is at most 5% of the range's upper edge is flagged "small"
END_RUN = 3             # a deviation that lasts until the target's last round counts when it is at least this long (the game's end cuts the run)
ZONE_MARGIN = 0.25      # harvester zone: s=(d_own-d_enemy)/D (Manhattan to core centres): s<-0.25 own half, s>0.25 enemy half, else centre
CONTACT_R2 = 25         # a unit is "in contact" when an enemy unit (builder bot or turret) is within squared distance 25
THREAT_R2 = 25          # an enemy unit is "near the core" within squared distance 25 of the core centre
NEAR_FIRST_R2 = 16      # first round an enemy unit comes this close (r2) to the core centre
REACT_WINDOW = 20       # rounds after the first enemy near the core in which our reaction is counted
TURRETS = decode.TURRETS
PIECES = ["경제 시작", "광석 차지", "운반 손실", "군사 시작", "교전", "코어 위협", "동률 규칙", "실행"]
INF = 10 ** 6


# ---------------------------------------------------------------- loading and per-game derived series

def parse_spec(spec, default_us):
    if len(spec) > 2 and spec[-2] == ":" and spec[-1] in "AB":
        return spec[:-2], spec[-1]
    return spec, default_us


def load(spec, default_us):
    path, us = parse_spec(spec, default_us)
    if path.endswith(".json"):
        with open(path) as f:
            D = json.load(f)
        if "lifetimes" not in D:
            raise SystemExit("%s: decoded JSON lacks lifetimes (decode with --entities)" % path)
    else:
        D = decode.decode(path, True)
    g = {"path": path, "us": us, "opp": "B" if us == "A" else "A", "D": D}
    h = D["header"]
    g["map_id"] = hashlib.sha1(json.dumps([h["width"], h["height"], h["rows"], h["cores"]]).encode()).hexdigest()[:10]
    res = D["result"]
    g["outcome"] = "draw" if res["winner"] is None else ("win" if res["winner"] == us else "loss")
    derive(g)
    return g


def core_center(h, team):
    for c in h["cores"]:
        if c["team"] == team:
            return c["pos"][0] + 0.5, c["pos"][1] + 0.5   # 2x2 footprint, position = top-left (rush.py, visualiser tileSpan 2)
    return None


def bfs_len(h, start_tiles, goal):
    """Shortest 4-neighbour walking distance over non-wall, non-void tiles (map only; buildings ignored)."""
    W, H, rows = h["width"], h["height"], h["rows"]
    seen = {t: 0 for t in start_tiles}
    q = list(start_tiles)
    i = 0
    while i < len(q):
        x, y = q[i]
        i += 1
        if (x, y) == goal:
            return seen[(x, y)]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen and rows[ny][nx] not in "15":
                seen[(nx, ny)] = seen[(x, y)] + 1
                q.append((nx, ny))
    return None


def derive(g):
    D = g["D"]
    h, rounds, life = D["header"], D["rounds"], D["lifetimes"]
    N = len(rounds)
    g["N"] = N
    cen = {t: core_center(h, t) for t in "AB"}
    g["cen"] = cen
    Dcc = abs(cen["A"][0] - cen["B"][0]) + abs(cen["A"][1] - cen["B"][1])
    # alive intervals and positions per round for units (builder bots, turrets)
    units = {r: [] for r in range(N)}      # r -> [(team, x, y)]
    harv_fwd = {"A": [0] * N, "B": [0] * N}
    harv_total = {"A": [0] * N, "B": [0] * N}
    first_harv = {"A": None, "B": None}
    first_fwd = {"A": None, "B": None}
    first_turret = {"A": None, "B": None}
    lost_cum = {"A": {"conveyor": [0] * N, "harvester": [0] * N}, "B": {"conveyor": [0] * N, "harvester": [0] * N}}
    vanish = {"A": 0, "B": 0}
    for lf in life:
        t, k = lf["team"], lf["kind"]
        b = max(lf["born"], 0)
        d = lf["died"] if lf["died"] is not None else N
        if k in ("builder_bot",) + TURRETS:
            path = lf.get("path", [])
            seq = [(b, lf["x"], lf["y"])] + [(p[0], p[1], p[2]) for p in path]
            for i, (r0, x, y) in enumerate(seq):
                r1 = seq[i + 1][0] if i + 1 < len(seq) else d
                for r in range(max(r0, b), min(r1, d, N)):
                    units[r].append((t, x, y))
            if lf["died"] is not None and lf["hp_last"] > 0:
                vanish[t] += 1
        if k in ("conveyor", "harvester") and lf["died"] is not None and lf["died"] < N:
            for r in range(lf["died"], N):
                lost_cum[t][k][r] += 1
        if k == "harvester":
            d_own = abs(lf["x"] + 0.5 - cen[t][0]) + abs(lf["y"] + 0.5 - cen[t][1])
            o = "B" if t == "A" else "A"
            d_en = abs(lf["x"] + 0.5 - cen[o][0]) + abs(lf["y"] + 0.5 - cen[o][1])
            s = (d_own - d_en) / Dcc if Dcc else 0
            lf["zone"] = "own" if s < -ZONE_MARGIN else ("enemy" if s > ZONE_MARGIN else "centre")
            if first_harv[t] is None or b < first_harv[t][0]:
                first_harv[t] = (b, lf)
            fwd = lf["zone"] != "own"
            if fwd and (first_fwd[t] is None or b < first_fwd[t]):
                first_fwd[t] = b
            for r in range(b, min(d, N)):
                harv_total[t][r] += 1
                if fwd:
                    harv_fwd[t][r] += 1
        if k in TURRETS:
            if first_turret[t] is None or b < first_turret[t][0]:
                first_turret[t] = (b, lf)
    g["vanish"] = vanish
    # contact and near-core threat (every 2 rounds, forward-filled)
    contact = {"A": [0] * N, "B": [0] * N}
    near = {"A": [0] * N, "B": [0] * N}     # enemy units within THREAT_R2 of this team's core centre
    first_near = {"A": None, "B": None}     # first round an enemy unit is within NEAR_FIRST_R2 of this team's core centre
    for r in range(N):
        if r % 2 == 0 or r == N - 1:
            us_ = {"A": [], "B": []}
            for (t, x, y) in units[r]:
                us_[t].append((x, y))
            for t in "AB":
                o = "B" if t == "A" else "A"
                c = cen[t]
                n_near = 0
                for (x, y) in us_[o]:
                    d2 = (x + 0.5 - c[0]) ** 2 + (y + 0.5 - c[1]) ** 2
                    if d2 <= THREAT_R2:
                        n_near += 1
                    if d2 <= NEAR_FIRST_R2 and first_near[t] is None:
                        first_near[t] = r
                near[t][r] = n_near
                cnt = 0
                for (x, y) in us_[t]:
                    for (x2, y2) in us_[o]:
                        if (x - x2) ** 2 + (y - y2) ** 2 <= CONTACT_R2:
                            cnt += 1
                            break
                contact[t][r] = cnt
        else:
            for t in "AB":
                near[t][r] = near[t][r - 1]
                contact[t][r] = contact[t][r - 1]
    # series per team
    S = {}
    cum_dealt = {"A": 0, "B": 0}
    ser = {t: {k: [] for k in ("builders", "harvesters", "harvesters_fwd", "conveyors", "conveyors_lost", "harvesters_lost",
                              "flow_in_cross", "collected", "stock", "turrets", "ammo", "units", "core_hp", "dmg_taken_cum",
                              "dmg_dealt_cum", "shots_cum", "attacks_cum", "heals_cum", "contact", "enemy_near_core")} for t in "AB"}
    cum = {"A": {"dt": 0, "sh": 0, "at": 0, "he": 0}, "B": {"dt": 0, "sh": 0, "at": 0, "he": 0}}
    for r, row in enumerate(rounds):
        for t in "AB":
            o = "B" if t == "A" else "A"
            x = row[t]
            cum[t]["dt"] += x["dmg_taken"]
            cum[t]["sh"] += x["shots"]
            cum[t]["at"] += x["attacks"]
            cum[t]["he"] += x["heals"]
        for t in "AB":
            o = "B" if t == "A" else "A"
            x = row[t]
            s_ = ser[t]
            s_["builders"].append(x["kinds"].get("builder_bot", 0))
            s_["harvesters"].append(harv_total[t][r])
            s_["harvesters_fwd"].append(harv_fwd[t][r])
            s_["conveyors"].append(x["kinds"].get("conveyor", 0))
            s_["conveyors_lost"].append(lost_cum[t]["conveyor"][r])
            s_["harvesters_lost"].append(lost_cum[t]["harvester"][r])
            s_["flow_in_cross"].append(x["flow_in_cross_total"])
            s_["collected"].append(x["titanium_collected"])
            s_["stock"].append(x["titanium"])
            s_["turrets"].append(sum(x["kinds"].get(k, 0) for k in TURRETS))
            s_["ammo"].append(x["ammo"])
            s_["units"].append(x["units"])
            s_["core_hp"].append(x["core_hp"])
            s_["dmg_taken_cum"].append(cum[t]["dt"])
            s_["dmg_dealt_cum"].append(cum[o]["dt"])
            s_["shots_cum"].append(cum[t]["sh"])
            s_["attacks_cum"].append(cum[t]["at"])
            s_["heals_cum"].append(cum[t]["he"])
            s_["contact"].append(contact[t][r])
            s_["enemy_near_core"].append(near[t][r])
    g["series"] = ser
    us, opp = g["us"], g["opp"]
    g["diff"] = {"collected_diff": [a - b for a, b in zip(ser[us]["collected"], ser[opp]["collected"])],
                 "harvesters_diff": [a - b for a, b in zip(ser[us]["harvesters"], ser[opp]["harvesters"])],
                 "stock_diff": [a - b for a, b in zip(ser[us]["stock"], ser[opp]["stock"])]}
    # scalars per team
    first_deliv = {}
    for t in "AB":
        first_deliv[t] = next((r for r, v in enumerate(ser[t]["collected"]) if v > 0), None)
    sc = {t: {} for t in "AB"}
    ev = D["events"]
    for t in "AB":
        o = "B" if t == "A" else "A"
        fh = first_harv[t]
        sc[t]["first_harvester_round"] = fh[0] if fh else None
        if fh:
            lf = fh[1]
            tiles = [(int(cen[t][0] - 0.5) + dx, int(cen[t][1] - 0.5) + dy) for dx in (0, 1) for dy in (0, 1)]
            sc[t]["ore_path_len"] = bfs_len(h, tiles, (lf["x"], lf["y"]))
        else:
            sc[t]["ore_path_len"] = None
        sc[t]["first_delivery_round"] = first_deliv[t]
        sc[t]["first_forward_harvester_round"] = first_fwd[t]
        ft = first_turret[t]
        sc[t]["first_turret_round"] = ft[0] if ft else None
        sc[t]["first_turret_kind"] = ft[1]["kind"] if ft else None
        sc[t]["first_turret_dist_own_core"] = round(((ft[1]["x"] + .5 - cen[t][0]) ** 2 + (ft[1]["y"] + .5 - cen[t][1]) ** 2) ** .5, 1) if ft else None
        sc[t]["first_enemy_near_core_round"] = first_near[t]
        # reaction in the window after the first enemy near the core: turrets we place, damage we deal
        fn = first_near[t]
        if fn is not None:
            sc[t]["turrets_placed_in_window"] = sum(1 for e in ev if e[1] == "place" and e[3] == t and e[4] in TURRETS and fn <= e[0] < fn + REACT_WINDOW)
            sc[t]["damage_dealt_in_window"] = sum(-e[7] for e in ev if e[1] == "damage" and e[3] == o and fn <= e[0] < fn + REACT_WINDOW)
        else:
            sc[t]["turrets_placed_in_window"] = None
            sc[t]["damage_dealt_in_window"] = None
        dt = ser[t]["dmg_taken_cum"][-1]
        dd = ser[t]["dmg_dealt_cum"][-1]
        sc[t]["exchange_ratio"] = round(dd / dt, 3) if dt else None
        sc[t]["core_hp_min"] = min(ser[t]["core_hp"])
        sc[t]["tle_turns"] = D["result"]["tle_turns"][t]
        sc[t]["slow_turns_5ms"] = D["result"]["slow_turns_5ms"][t]
        sc[t]["max_exec_us"] = D["result"]["max_exec_us"][t]
        sc[t]["units_vanished_unexplained"] = vanish[t]
        sc[t]["stdout_error_lines"] = sum(1 for e in ev if e[1] == "stdout_error" and e[3] == t)
    g["scalars"] = sc


# ---------------------------------------------------------------- metric tables
# name -> (piece, better) ; better: "high" = higher is good for its owner, "low" = lower is good, "n" = no direction
SERIES = {
    "builders": ("경제 시작", "high"),
    "harvesters": ("광석 차지", "high"),
    "harvesters_fwd": ("광석 차지", "n"),
    "conveyors": ("운반 손실", "n"),
    "conveyors_lost": ("운반 손실", "low"),
    "harvesters_lost": ("운반 손실", "low"),
    "flow_in_cross": ("운반 손실", "n"),
    "turrets": ("군사 시작", "n"),
    "ammo": ("군사 시작", "n"),
    "contact": ("교전", "n"),
    "dmg_taken_cum": ("교전", "low"),
    "dmg_dealt_cum": ("교전", "high"),
    "shots_cum": ("교전", "n"),
    "attacks_cum": ("교전", "n"),
    "heals_cum": ("코어 위협", "high"),
    "core_hp": ("코어 위협", "high"),
    "enemy_near_core": ("코어 위협", "low"),
}
DIFFS = {"collected_diff": ("동률 규칙", "high"), "harvesters_diff": ("동률 규칙", "high"), "stock_diff": ("동률 규칙", "high")}
SCALARS = {
    # name: (piece, better, is_round)  is_round: value is a round number (None = never)
    "first_harvester_round": ("경제 시작", "low", True),
    "ore_path_len": ("경제 시작", "low", False),
    "first_delivery_round": ("경제 시작", "low", True),
    "first_forward_harvester_round": ("광석 차지", "low", True),
    "first_turret_round": ("군사 시작", "n", True),
    "first_turret_dist_own_core": ("군사 시작", "n", False),
    "exchange_ratio": ("교전", "high", False),
    "first_enemy_near_core_round": ("코어 위협", "high", True),
    "turrets_placed_in_window": ("코어 위협", "high", False),
    "damage_dealt_in_window": ("코어 위협", "high", False),
    "core_hp_min": ("코어 위협", "high", False),
    "tle_turns": ("실행", "low", False),
    "slow_turns_5ms": ("실행", "low", False),
    "max_exec_us": ("실행", "low", False),
    "units_vanished_unexplained": ("실행", "low", False),
    "stdout_error_lines": ("실행", "low", False),
}
UNMEASURABLE = [
    ("운반 손실", "컨베이어 사슬이 끊겼는지(사슬 연결 판정)", "잴 수 없음: 컨베이어가 무엇을 받는지(앞·옆·뒤 규칙)를 모형으로 세워야 하는데 규칙 문서에 없고 리플레이에도 없다. 대리량: 파괴된 컨베이어·하베스터 수(conveyors_lost, harvesters_lost)와 모은 티타늄 곡선."),
    ("운반 손실", "상대 하베스터가 우리 사슬로 넣는 양(코어로 들어간 것 포함)", "일부만 잼: 이동 기록(DistributeResources)에서 코어가 아닌 건물로 들어간 팀 간 이동만 센다(flow_in_cross). 코어 칸으로 들어간 이동은 코어 칸 해석이 미확인이라 세지 않는다. 이동 한 번의 티타늄 양은 미확인(쌓음 크기 10은 규칙 문서 GameConstants)."),
    ("실행", "예외로 사라진 유닛", "추정만: 리플레이에는 예외 기록이 없다. 체력이 0 이하가 되지 않고 사라진 유닛 수(자폭·자기 철거와 구분 불가)와 봇 출력 글에 Traceback/Error가 있는 줄만 센다."),
    ("실행", "시간 끊김의 서버 기준", "일부만 잼: 리플레이의 bot_output.tled와 실행 마이크로초는 로컬 실행(--tle)의 값이다. 서버 기계의 값이 아니다."),
    ("경제 시작", "처음 잇는 광석까지의 길이", "대리량: 코어에서 첫 하베스터 칸까지 지도 위 걷는 거리(벽·구덩이 제외, 건물 무시). 실제 컨베이어 사슬 길이가 아니다."),
]


# ---------------------------------------------------------------- comparison against the normal spread

def worse_for_us(team_role, direction, better):
    """team_role: 'us' | 'opp' | 'diff' ; direction 'high'|'low' (target vs reference range)."""
    if better == "n":
        return None
    good_when_high = better == "high"
    if team_role == "opp":
        good_when_high = not good_when_high   # the opponent doing better is worse for us
    return (direction == "low") if good_when_high else (direction == "high")


def series_first_dev(target, refs, persist):
    N = len(target)
    run_start = None
    run_dir = None
    for r in range(N):
        vs = [x[r] for x in refs if r < len(x)]
        if len(vs) < MIN_REF:
            run_start = None
            continue
        lo, hi = min(vs), max(vs)
        v = target[r]
        d = "low" if v < lo else ("high" if v > hi else None)
        if d is None or d != run_dir:
            run_start = r if d else None
            run_dir = d
        if d and (r - run_start + 1 >= persist or (r == N - 1 and r - run_start + 1 >= END_RUN)):
            vs0 = [x[run_start] for x in refs if run_start < len(x)]
            gmax = 0
            for q in range(run_start, N):   # largest distance outside the range while the deviation lasts (same direction)
                vq = [x[q] for x in refs if q < len(x)]
                if len(vq) < MIN_REF:
                    break
                lo_q, hi_q = min(vq), max(vq)
                gq = (lo_q - target[q]) if d == "low" else (target[q] - hi_q)
                if gq <= 0:
                    break
                gmax = max(gmax, gq)
            return run_start, d, target[run_start], min(vs0), max(vs0), gmax
    return None


def dissect(target, refs):
    """Compare one target game with its reference games (all of `us` winning, same map)."""
    out = {"file": target["path"], "us": target["us"], "outcome": target["outcome"], "map_id": target["map_id"],
           "result": {k: target["D"]["result"][k] for k in ("winner", "win_condition", "turns", "a_titanium_collected",
                                                            "b_titanium_collected", "a_titanium", "b_titanium")},
           "n_ref": len(refs), "refs": [r["path"] for r in refs], "series": [], "scalars": [], "pieces": {}, "judged": len(refs) >= MIN_REF}
    us, opp = target["us"], target["opp"]
    items = []   # (piece, name, role, better, target series, [ref series])
    for name, (piece, better) in SERIES.items():
        for role, t in (("us", us), ("opp", opp)):
            items.append((piece, name, role, better, target["series"][t][name], [r["series"][r["us"] if role == "us" else r["opp"]][name] for r in refs]))
    for name, (piece, better) in DIFFS.items():
        items.append((piece, name, "diff", better, target["diff"][name], [r["diff"][name] for r in refs]))
    if out["judged"]:
        for piece, name, role, better, tv, rv in items:
            fd = series_first_dev(tv, rv, PERSIST)
            row = {"piece": piece, "metric": name, "role": role, "first_deviation": None}
            if fd:
                r0, d, v, lo, hi, gmax = fd
                gap = (lo - v) if d == "low" else (v - hi)
                row["first_deviation"] = {"round": r0, "direction": d, "target_value": v, "ref_min": lo, "ref_max": hi,
                                          "worse_for_us": worse_for_us(role, d, better), "gap_at_start": gap,
                                          "gap_max": gmax, "small": gmax <= SMALL_GAP * max(1, abs(lo), abs(hi))}
            out["series"].append(row)
        for name, (piece, better, is_round) in SCALARS.items():
            for role, t in (("us", us), ("opp", opp)):
                v = target["scalars"][t][name]
                rv = [r["scalars"][r["us"] if role == "us" else r["opp"]][name] for r in refs]
                row = {"piece": piece, "metric": name, "role": role, "target": v, "ref_values": rv, "status": "inside"}
                key = lambda x: INF if x is None else x
                lo, hi = min(rv, key=key), max(rv, key=key)
                row["ref_min"], row["ref_max"] = lo, hi
                if key(v) < key(lo):
                    d = "low"
                elif key(v) > key(hi):
                    d = "high"
                else:
                    d = None
                if d:
                    row["status"] = "outside"
                    row["direction"] = d
                    row["worse_for_us"] = worse_for_us(role, d, better)
                    if is_round:
                        row["round"] = (key(hi) + 1 if key(hi) < INF else None) if d == "high" else v
                out["scalars"].append(row)
    # pieces: first round with a deviation that is worse for us (or undirected), per piece
    for piece in PIECES:
        info = {"status": "판정 불가" if not out["judged"] else "judged", "first_round": None, "metric": None, "note": None, "deviations": []}
        if out["judged"]:
            cands = []
            for row in out["series"]:
                if row["piece"] == piece and row["first_deviation"]:
                    fd = row["first_deviation"]
                    cands.append((fd["round"], row["metric"], row["role"], fd["worse_for_us"], "series", fd))
            for row in out["scalars"]:
                if row["piece"] == piece and row["status"] == "outside" and row.get("round") is not None:
                    cands.append((row["round"], row["metric"], row["role"], row["worse_for_us"], "scalar", row))
            cands.sort(key=lambda c: (c[0], c[1]))
            info["deviations"] = [{"round": c[0], "metric": c[1], "role": c[2], "worse_for_us": c[3], "kind": c[4],
                                   "small": bool(c[5].get("small"))} for c in cands]
            worse = [c for c in cands if c[3] is True]
            if worse:
                info["first_round"], info["metric"] = worse[0][0], "%s (%s)" % (worse[0][1], worse[0][2])
                info["first_is_small"] = bool(worse[0][5].get("small"))
            elif cands:
                info["note"] = "벗어난 지표는 있으나 우리에게 나쁜 방향이 아니거나 방향 없음"
            else:
                info["note"] = "정상 흩어짐 안"
        out["pieces"][piece] = info
    ordered = sorted(((v["first_round"], p, v["metric"], v.get("first_is_small", False)) for p, v in out["pieces"].items() if v["first_round"] is not None))
    out["first_where"] = [{"round": r, "piece": p, "metric": m, "small": sm} for r, p, m, sm in ordered]
    return out


# ---------------------------------------------------------------- report

def fmt(v):
    return "없음" if v is None else (str(round(v, 2)) if isinstance(v, float) else str(v))


def report(results, params):
    L = []
    L.append("# 판 해부 보고 (가설)")
    L.append("")
    L.append("도구: `tools/replay/dissect.py`. 규칙: `docs/operations-v1.md` 7절. 이 보고의 해석은 모두 **가설**이다. 판 하나로 장부에 열지 않는다(K3 규칙).")
    L.append("스스로 정한 값(문서에 없음): 기준 판 최소 %d, 벗어남 지속 %d라운드(판 끝까지 이어지면 %d), 하베스터 구역 경계 %.2f, 접촉 반지름² %d, 코어 근처 반지름² %d, 첫 접근 반지름² %d, 반응 창 %d라운드, 작은 벗어남 경계 %d%%." % (
        params["min_ref"], params["persist"], END_RUN, ZONE_MARGIN, CONTACT_R2, THREAT_R2, NEAR_FIRST_R2, REACT_WINDOW, int(SMALL_GAP * 100)))
    L.append("")
    for res in results:
        r = res["result"]
        L.append("## 대상 판: `%s` (우리=%s, 결과=%s)" % (os.path.basename(res["file"]), res["us"], res["outcome"]))
        L.append("")
        L.append("- 끝난 방식: %s, 라운드 %d, 승자 %s. 모은 티타늄 A=%d B=%d, 쌓인 티타늄 A=%d B=%d." % (
            r["win_condition"], r["turns"], r["winner"], r["a_titanium_collected"], r["b_titanium_collected"], r["a_titanium"], r["b_titanium"]))
        L.append("- 같은 맵·같은 상대에서 우리가 이긴 기준 판: %d개 (%s)" % (res["n_ref"], ", ".join(os.path.basename(x) for x in res["refs"]) or "없음"))
        if not res["judged"]:
            L.append("- **기준 판이 %d개 미만이라 모든 조각이 판정 불가**다. 같은 짝·같은 맵의 이긴 판을 더 모아야 한다." % params["min_ref"])
        L.append("")
        L.append("### 처음 벌어진 곳 (우리에게 나쁜 방향, 이른 순)")
        L.append("")
        if res["first_where"]:
            L.append("| 라운드 | 조각 | 지표 | 크기 |")
            L.append("|---|---|---|---|")
            for x in res["first_where"]:
                L.append("| %d | %s | %s | %s |" % (x["round"], x["piece"], x["metric"], "작음(범위 밖 최대 거리가 5% 이하: 잡음일 수 있음)" if x["small"] else "-"))
        else:
            L.append("없음 (판정 불가이거나, 정상 흩어짐을 나쁜 쪽으로 벗어난 지표가 없음)")
        L.append("")
        L.append("### 조각별")
        L.append("")
        L.append("| 조각 | 상태 | 처음 벌어진 곳 | 비고 |")
        L.append("|---|---|---|---|")
        for p in PIECES:
            v = res["pieces"][p]
            if v["status"] == "판정 불가":
                L.append("| %s | 판정 불가 | - | 기준 판 부족 |" % p)
            elif v["first_round"] is not None:
                extra = "; ".join("r%d %s(%s)%s%s" % (d["round"], d["metric"], d["role"], "" if d["worse_for_us"] is True else " [나쁘지 않음/방향 없음]", " [작음]" if d.get("small") else "") for d in v["deviations"][:4])
                L.append("| %s | 벗어남 | r%d %s | %s |" % (p, v["first_round"], v["metric"], extra))
            else:
                L.append("| %s | 정상 | - | %s |" % (p, v["note"] or ""))
        L.append("")
        if res["judged"]:
            L.append("### 스칼라 지표: 대상 값 대 기준 판의 범위")
            L.append("")
            L.append("| 조각 | 지표 | 팀 | 대상 | 기준 최소..최대 | 판정 |")
            L.append("|---|---|---|---|---|---|")
            for row in res["scalars"]:
                st = "안" if row["status"] == "inside" else ("밖(%s)%s" % (row["direction"], "" if row.get("worse_for_us") is not False else " 나쁘지 않음"))
                if row["status"] == "outside" and row.get("worse_for_us") is True:
                    st += " 나쁨"
                L.append("| %s | %s | %s | %s | %s..%s | %s |" % (row["piece"], row["metric"], row["role"], fmt(row["target"]), fmt(row["ref_min"]), fmt(row["ref_max"]), st))
            L.append("")
            L.append("### 시계열에서 벗어난 첫 라운드")
            L.append("")
            L.append("| 조각 | 지표 | 팀 | 첫 라운드 | 방향 | 대상 값 | 기준 범위 | 우리에게 | 크기 |")
            L.append("|---|---|---|---|---|---|---|---|---|")
            for row in res["series"]:
                fd = row["first_deviation"]
                if fd:
                    w = {True: "나쁨", False: "좋음", None: "방향 없음"}[fd["worse_for_us"]]
                    L.append("| %s | %s | %s | %d | %s | %s | %s..%s | %s | %s |" % (row["piece"], row["metric"], row["role"], fd["round"], fd["direction"], fmt(fd["target_value"]), fmt(fd["ref_min"]), fmt(fd["ref_max"]), w, "작음" if fd["small"] else "-"))
            L.append("")
    L.append("## 잴 수 없는 것 (7절의 지표 가운데)")
    L.append("")
    L.append("| 조각 | 지표 | 사유와 대리량 |")
    L.append("|---|---|---|")
    for p, m, why in UNMEASURABLE:
        L.append("| %s | %s | %s |" % (p, m, why))
    L.append("")
    return "\n".join(L) + "\n"


def main():
    global MIN_REF, PERSIST
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("specs", nargs="*", help="games (auto split by outcome when --target/--ref are not given)")
    ap.add_argument("--target", action="append", default=[])
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--us", default="A", choices=["A", "B"])
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--min-ref", type=int, default=MIN_REF)
    ap.add_argument("--persist", type=int, default=PERSIST)
    a = ap.parse_args()
    MIN_REF, PERSIST = a.min_ref, a.persist
    games = {}

    def get(spec):
        path, us = parse_spec(spec, a.us)
        key = (path, us)
        if key not in games:
            games[key] = load(spec, a.us)
        return games[key]

    if a.target or a.ref:
        targets = [get(s) for s in a.target]
        refs = [get(s) for s in a.ref]
    else:
        allg = [get(s) for s in a.specs]
        refs = [g for g in allg if g["outcome"] == "win"]
        targets = [g for g in allg if g["outcome"] != "win"]
    if not targets:
        raise SystemExit("no target game (give --target, or a game that `us` did not win)")
    results = []
    for t in targets:
        rs = [r for r in refs if r["map_id"] == t["map_id"] and r["outcome"] == "win" and r["path"] != t["path"]]
        results.append(dissect(t, rs))
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, "dissection.json"), "w") as f:
        json.dump({"params": {"min_ref": MIN_REF, "persist": PERSIST}, "results": results}, f, indent=1, ensure_ascii=False)
    with open(os.path.join(a.out_dir, "report.md"), "w") as f:
        f.write(report(results, {"min_ref": MIN_REF, "persist": PERSIST}))
    print("wrote %s/dissection.json and report.md; targets=%d, reference games=%d" % (a.out_dir, len(targets), len(refs)))


if __name__ == "__main__":
    main()
