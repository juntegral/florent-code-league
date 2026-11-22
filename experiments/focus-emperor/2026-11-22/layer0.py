#!/usr/bin/env python3
"""Focus team layer 0: every non-refused game of EMPEROR Tung (team id 8b5932b1-007f-483e-94e8-a2692f4b8207, earlier
named "we eat rocks") in ops/features, measured by script. Counts only; no game is read in depth here.
Standard library only; parsing tools/replay/decode.py, boards tools/replay/graphfeat.py. No server call.
At most 2 worker processes.

Refusal (before any decode, for BOTH team ids of the game):
  - map in lofoten, samso, inari                       -> refused (instruction for this work; never decoded)
  - map sealed (harness/pool_split.json "score")       -> refused
  - holdout.Holdout.why(match, map, team id)           -> refused
  - graphfeat.refuse_holdout(path, map, team id)       -> refused
  - replay file missing                                -> refused
  Refused games are counted from the feature file's top-level result only (winner side, win condition, rounds).
  ops/cache/match_info is not read.

Seats: F = focus team (EMPEROR Tung), O = its opponent. Opponent rank = latest ladder file
loop/ladder/20261122T114638Z-ladder.json (rank 1 = EMPEROR Tung itself).

Rounds: decode row r = state after turns[0..r]; "rN" in the output = row N-1. Distances are Chebyshev from a team's
2x2 core block (top-left = header core pos, R-CORE-01), as in experiments/deep-reads/2026-11-22/wer-dissect/read_wer.py.

Per seat (F and O) measures
  builders      builder_bot count (rows kinds) at r10/r25/r50/r100/r250; builders placed per phase.
  first_*       first round (row+1) a kind is placed: harvester (split titanium / voltium by the tile's env digit,
                2 = titanium, 4 = voltium; schema.md TileRow), spike, launcher, sentinel, gunner, barrier, mine, splitter.
  first3        the first three harvesters: (round, ore, d_own, d_enemy, rank of its d_own among ores of that type, 0 =
                the nearest ore of that type to the own core).
  corner        spikes on the four corner tiles of the own 4x4 block (core + (-1,-1), (2,-1), (-1,2), (2,2)) placed at
                r <= 20: count; ring = spikes with d_own <= 2 placed at r <= 50.
  spikes        spikes placed per zone over the game: own (d_own <= 2), mid, enemy (d_enemy <= 3).
  launch20      launchers placed at r <= 20 and how many of them were removed within 3 rounds without damage (the
                "launcher ladder": build, throw, destroy; R-LAU-02, R-DES-01 - removal reason is inferred).
  conn          connected harvesters (flow reaches the core: graphfeat.flow_graph + _reach_core, the scene_table "conn")
                every round for r <= 300, every 10 rounds after; reported at r50/100/250/500/end, and max over r <= 250.
  tc, ti        titanium_collected and stored titanium at r100/250/500/end (R-TIE-01: collected = delivered only).
  volt          voltium_collected at r100/250/end, ammo max.
  spend         modelled titanium paid per phase and category (cost model of
                experiments/scout/2026-11-22-S3-layer01/ti_table.py: floor(base * scale), scale from living entities;
                doc:1688, doc:1699-1709, R-SCALE-01, R-DES-01; a damage removal assumed to stop counting, not probed).
                Phases p1 r1-100, p2 r101-250, p3 r251-500, p4 r501-end. Categories eco (harvester, conveyor, splitter),
                builder, spike, turret (gunner, sentinel, launcher), mine, barrier, action (attacks 2 Ti, heals 1 Ti).
  reach         first round a builder of the seat stands within d <= 8 / <= 4 of the other core block.
  hurt          first round an entity (non-bot) of the seat takes damage; first round the seat's core takes damage.
  cut1          first round a line building (harvester, conveyor, splitter) of the seat is removed with damage in that or
                the previous row ("line loss"); conn drop = first sampled round with conn below the running max of the
                previous 20 rounds by >= 1 at r <= 300; recover = rounds until conn is back at that max (None = never).
  strike        first round the seat places a sentinel within d <= 4 of the other core block (sentinel radius covers it,
                doc:1706), stored titanium and ammo at that row, sentinels placed within d <= 4 over the game.
  lost_bots     own builders removed with damage in that or the previous row, or killed by a mine, per phase.
  heals         heal actions per phase; attacks per phase.
  late_harv     harvesters placed in r >= 900 (an end "pump", R-CLM-05 partly).
Game: winner, win condition, rounds; the decoded result is checked against the feature file.
Usage: python3 -I experiments/focus-emperor/2026-11-22/layer0.py > experiments/focus-emperor/2026-11-22/layer0_run.txt
Writes layer0_games.jsonl (one row per decoded game) and layer0_pool.json (every game with its refusal reason)."""
import collections
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402

FOCUS = "8b5932b1-007f-483e-94e8-a2692f4b8207"
REPLAYS = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
LADDER = os.path.join(ROOT, "loop", "ladder", "20261122T114638Z-ladder.json")
EXCLUDED_MAPS = ("lofoten", "samso", "inari")
OUT = os.path.join(HERE, "layer0_games.jsonl")
POOL = os.path.join(HERE, "layer0_pool.json")
PHASES = (("p1", 0, 99), ("p2", 100, 249), ("p3", 250, 499), ("p4", 500, 10 ** 6))
BASE = {"builder_bot": 30, "conveyor": 3, "splitter": 6, "harvester": 20, "barrier": 3, "gunner": 20, "sentinel": 30,
        "launcher": 20, "spike": 20, "mine": 6}
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}
CAT = {"harvester": "eco", "conveyor": "eco", "splitter": "eco", "gunner": "turret", "sentinel": "turret",
       "launcher": "turret", "spike": "spike", "mine": "mine", "builder_bot": "builder", "barrier": "barrier"}
CATS = ("eco", "builder", "spike", "turret", "mine", "barrier", "action")
LINE = ("harvester", "conveyor", "splitter")
FIRSTK = ("spike", "launcher", "sentinel", "gunner", "barrier", "mine", "splitter")


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def phase_of(r):
    for nm, a, b in PHASES:
        if a <= r <= b:
            return nm
    return None


def ladder_rank():
    d = json.load(open(LADDER))
    return {t["team_id"]: t["rank"] for t in d["teams"]}


def pool():
    H = holdout.Holdout(ROOT)
    games = []
    for fn in sorted(os.listdir(os.path.join(ROOT, "ops", "features"))):
        if not fn.endswith(".json"):
            continue
        d = json.load(open(os.path.join(ROOT, "ops", "features", fn)))
        tm = d.get("teams", {})
        if FOCUS not in (tm.get("A", {}).get("team_id"), tm.get("B", {}).get("team_id")):
            continue
        mid, n, mp_ = d["match_id"], d["game"], d["map"]
        path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n))
        why = None
        if mp_ in EXCLUDED_MAPS:
            why = "excluded map (instruction): " + mp_
        elif mp_ in H.sealed:
            why = "sealed scoring map"
        for s in "AB":
            if why:
                break
            tid = tm[s]["team_id"]
            why = H.why(mid, mp_, tid)
            if not why:
                try:
                    G.refuse_holdout(path, mp_, tid)
                except SystemExit as e:
                    why = str(e)
        if not why and not os.path.isfile(path):
            why = "missing replay"
        F = "A" if tm["A"]["team_id"] == FOCUS else "B"
        games.append({"gid": "%s_%s" % (mid, n), "match_id": mid, "n": n, "map": mp_, "kind": d.get("kind"),
                      "completed_at": d.get("completed_at"), "winner": d.get("winner_side"),
                      "win_condition": d.get("win_condition"), "rounds": d.get("rounds"), "teams": tm, "F": F,
                      "path": path, "refused": why})
    return games


def one(g):
    path = g["path"]
    D = decode.decode(path, with_entities=True)
    R = D["rounds"]
    N = len(R)
    h = D["header"]
    rows = h["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    core_ids = {c["id"]: c["team"] for c in h["cores"]}

    def env(x, y):
        if 0 <= y < len(rows) and 0 <= x < len(rows[y]):
            return rows[y][x]
        return None

    ores = {"ti": [], "volt": []}
    for y, rw in enumerate(rows):
        for x, c in enumerate(rw):
            if c == "2":
                ores["ti"].append((x, y))
            elif c == "4":
                ores["volt"].append((x, y))
    ore_d = {t: {k: sorted(cheb_block(p, cores[t]) for p in ores[k]) for k in ores} for t in "AB"}

    S = {}
    for t in "AB":
        S[t] = {"first": {}, "harv": [], "corner": 0, "ring": 0, "spike_zone": collections.Counter(),
                "launch20": [], "spend": {p[0]: dict.fromkeys(CATS, 0) for p in PHASES},
                "builders_placed": collections.Counter(), "lost_bots": collections.Counter(),
                "heals": collections.Counter(), "attacks": collections.Counter(), "late_harv": 0,
                "strike_place": None, "strike_ti": None, "strike_ammo": None, "sent_near": 0,
                "hurt": None, "core_hurt": None, "cut1": None, "harv_built": 0, "lost_line": collections.Counter()}
    live = {}
    contrib = {"A": 0, "B": 0}
    dmg_row = {}
    mine_victims = set()
    launch_birth = {}
    for e in D["events"]:
        r, k = e[0], e[1]
        ph = phase_of(r)
        if k == "place":
            i, t, kind, x, y = e[2], e[3], e[4], e[5], e[6]
            if kind not in BASE:
                continue
            o = other(t)
            cost = BASE[kind] * (100 + contrib[t]) // 100
            contrib[t] += INC[kind]
            live[i] = (t, kind, cost, (x, y))
            s = S[t]
            s["spend"][ph][CAT[kind]] += cost
            if kind == "builder_bot":
                s["builders_placed"][ph] += 1
            if kind == "harvester":
                s["harv_built"] += 1
                c = env(x, y)
                ore = "ti" if c == "2" else ("volt" if c == "4" else "?")
                key = "harvester_" + ore
                if key not in s["first"]:
                    s["first"][key] = r + 1
                if len(s["harv"]) < 3:
                    do = cheb_block((x, y), cores[t])
                    rank = sum(1 for dd in ore_d[t].get(ore, []) if dd < do)
                    s["harv"].append([r + 1, ore, do, cheb_block((x, y), cores[o]), rank])
                if r >= 899:
                    s["late_harv"] += 1
            if kind in FIRSTK and kind not in s["first"]:
                s["first"][kind] = r + 1
            if kind == "spike":
                do, de = cheb_block((x, y), cores[t]), cheb_block((x, y), cores[o])
                cx, cy = cores[t]
                if r <= 19 and (x, y) in ((cx - 1, cy - 1), (cx + 2, cy - 1), (cx - 1, cy + 2), (cx + 2, cy + 2)):
                    s["corner"] += 1
                if r <= 49 and do <= 2:
                    s["ring"] += 1
                s["spike_zone"]["own" if do <= 2 else ("enemy" if de <= 3 else "mid")] += 1
            if kind == "launcher" and r <= 19:
                launch_birth[i] = r
            if kind == "sentinel":
                if cheb_block((x, y), cores[o]) <= 4:
                    s["sent_near"] += 1
                    if s["strike_place"] is None:
                        s["strike_place"] = r + 1
                        s["strike_ti"] = R[r][t]["titanium"]
                        s["strike_ammo"] = R[r][t]["ammo"]
        elif k == "remove":
            i = e[2]
            x = live.pop(i, None)
            if x is None:
                continue
            t, kind, cost, pos = x
            contrib[t] -= INC[kind]
            d = dmg_row.get(i)
            damaged = (d is not None and r - d <= 1)
            if kind == "builder_bot" and (damaged or i in mine_victims):
                S[t]["lost_bots"][phase_of(r)] += 1
            if kind in LINE and damaged:
                S[t]["lost_line"][phase_of(r)] += 1
                if S[t]["cut1"] is None:
                    S[t]["cut1"] = r + 1
            if i in launch_birth:
                S[t]["launch20"].append(1 if (r - launch_birth[i] <= 3 and not damaged) else 0)
        elif k == "damage":
            i, t, kind = e[2], e[3], e[4]
            dmg_row[i] = r
            if i in core_ids:
                if S[core_ids[i]]["core_hurt"] is None:
                    S[core_ids[i]]["core_hurt"] = r + 1
            elif kind != "builder_bot" and t in S and S[t]["hurt"] is None:
                S[t]["hurt"] = r + 1
        elif k == "mine":
            mine_victims.add(e[3])
        elif k == "attack":
            S[e[3]]["spend"][ph]["action"] += 2
            S[e[3]]["attacks"][ph] += 1
        elif k == "heal":
            S[e[3]]["spend"][ph]["action"] += 1
            S[e[3]]["heals"][ph] += 1
    # launchers placed at r<=20 never removed: counted as 0 (not a ladder)
    for i, r0 in launch_birth.items():
        if i in live:
            S[live[i][0]]["launch20"].append(0)

    conn = {"A": {}, "B": {}}
    reach = {t: {8: None, 4: None} for t in "AB"}
    for st in G.iter_states(path):
        r = st.r
        for t in "AB":
            o = other(t)
            if reach[t][4] is None:
                dmin = min((cheb_block((b["x"], b["y"]), cores[o]) for b in st.bots[t]), default=99)
                for dd in (8, 4):
                    if reach[t][dd] is None and dmin <= dd:
                        reach[t][dd] = r + 1
            if r <= 300 or r % 10 == 0 or r == N - 1:
                gg = G.flow_graph(st, t)
                rc = G._reach_core(gg)
                conn[t][r] = sum(1 for p, kd in gg["nodes"].items() if kd == "harvester" and p in rc)

    def at(series, c):
        r = min(c - 1, N - 1)
        while r not in series and r > 0:
            r -= 1
        return series.get(r)

    res = D["result"]
    out = {"gid": g["gid"], "winner": res["winner"], "win_condition": res["win_condition"], "rounds": res["turns"],
           "check": [res["winner"] == g["winner"], res["win_condition"] == g["win_condition"], res["turns"] == g["rounds"]],
           "size": [h["width"], h["height"]], "core_dist": max(abs(cores["A"][0] - cores["B"][0]), abs(cores["A"][1] - cores["B"][1])),
           "ores": {k: len(v) for k, v in ores.items()},
           "near_ti": {t: ore_d[t]["ti"][:4] for t in "AB"}, "near_volt": {t: ore_d[t]["volt"][:2] for t in "AB"},
           "seats": {}}
    for t in "AB":
        s = S[t]
        cs = conn[t]
        # conn drop / recovery (r <= 300, every round sampled)
        drop = recover = None
        for r in range(1, min(N, 301)):
            if r not in cs:
                continue
            prev = [cs[q] for q in range(max(0, r - 20), r) if q in cs]
            mx = max(prev) if prev else 0
            if mx >= 1 and cs[r] <= mx - 1:
                drop = r + 1
                for q in range(r + 1, N):
                    if q in cs and cs[q] >= mx:
                        recover = q - r
                        break
                break
        out["seats"][t] = {
            "builders": {str(c): R[min(c - 1, N - 1)][t]["kinds"].get("builder_bot", 0) for c in (10, 25, 50, 100, 250)},
            "builders_placed": dict(s["builders_placed"]), "first": s["first"], "first3": s["harv"],
            "corner": s["corner"], "ring": s["ring"], "spike_zone": dict(s["spike_zone"]),
            "launch20": [len(s["launch20"]), sum(s["launch20"])],
            "conn": {str(c): at(cs, c) for c in (50, 100, 250, 500)}, "conn_end": cs.get(N - 1),
            "conn_max250": max((v for r, v in cs.items() if r <= 249), default=0),
            "tc": {str(c): R[min(c - 1, N - 1)][t]["titanium_collected"] for c in (100, 250, 500)},
            "tc_end": R[-1][t]["titanium_collected"],
            "ti": {str(c): R[min(c - 1, N - 1)][t]["titanium"] for c in (100, 250, 500)}, "ti_end": R[-1][t]["titanium"],
            "volt": {str(c): R[min(c - 1, N - 1)][t]["voltium_collected"] for c in (100, 250)},
            "volt_end": R[-1][t]["voltium_collected"], "ammo_max": max(R[r][t]["ammo"] for r in range(N)),
            "spend": s["spend"], "reach": {str(k): v for k, v in reach[t].items()}, "hurt": s["hurt"],
            "core_hurt": s["core_hurt"], "cut1": s["cut1"], "drop": drop, "recover": recover,
            "lost_line": dict(s["lost_line"]),
            "strike_place": s["strike_place"], "strike_ti": s["strike_ti"], "strike_ammo": s["strike_ammo"],
            "sent_near": s["sent_near"], "lost_bots": dict(s["lost_bots"]), "heals": dict(s["heals"]),
            "attacks": dict(s["attacks"]), "late_harv": s["late_harv"], "harv_built": s["harv_built"],
            "harv_alive": {str(c): R[min(c - 1, N - 1)][t]["kinds"].get("harvester", 0) for c in (100, 250, 500)},
        }
    return out


def main():
    games = pool()
    rank = ladder_rank()
    ok = [g for g in games if not g["refused"]]
    print("command: python3 -I experiments/focus-emperor/2026-11-22/layer0.py")
    print("focus games in ops/features: %d; refused %d; to decode %d" % (len(games), len(games) - len(ok), len(ok)))
    why = collections.Counter((g["refused"] or "").split(":")[0] if g["refused"] else "ok" for g in games)
    for k, v in sorted(why.items()):
        print("  refusal %-60s %d" % (k, v))
    done = {}
    if os.path.isfile(OUT) and "--recompute" not in sys.argv:
        for line in open(OUT):
            x = json.loads(line)
            done[x["gid"]] = x
    todo = [g for g in ok if g["gid"] not in done]
    if todo:
        with mp.Pool(2) as P:
            with open(OUT, "a") as fo:
                for x in P.imap_unordered(one, todo, chunksize=2):
                    fo.write(json.dumps(x) + "\n")
                    done[x["gid"]] = x
    bad = [x["gid"] for x in done.values() if not all(x["check"])]
    print("decoded %d; result mismatches vs feature file: %d %s" % (len(done), len(bad), bad[:5]))
    slim = [{k: g[k] for k in ("gid", "match_id", "n", "map", "kind", "completed_at", "winner", "win_condition", "rounds",
                               "F", "refused")} | {"F_version": g["teams"][g["F"]]["version"],
                                                   "O_name": g["teams"][other(g["F"])]["team_name"],
                                                   "O_id": g["teams"][other(g["F"])]["team_id"],
                                                   "O_rank": rank.get(g["teams"][other(g["F"])]["team_id"], 99)}
            for g in games]
    json.dump(slim, open(POOL, "w"), indent=0)
    print("wrote %s, %s" % (os.path.relpath(OUT, ROOT), os.path.relpath(POOL, ROOT)))


if __name__ == "__main__":
    main()
