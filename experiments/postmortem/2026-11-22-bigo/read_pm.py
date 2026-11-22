#!/usr/bin/env python3
"""Postmortem read (docs/postmortem-method.md steps 1-2) of the ladder_check match against Big O: match
3b57d336-c513-47ed-97f9-efbf655a8048 (unrated, Big O pinned to its submission of ladder match 2229ec7f = Big O version 25,
ops/challenges.jsonl:239 and ops/results.jsonl). Our side is seat A in every game = server version 12 = bots/v13 SHIP3.
Lost games 1 fano, 2 tjorn, 4 heimaey, 5 dovre, 6 hallands; won pair game 7 oresund (games.txt). Game 3 (senja, our
core kill) is not read: its replay was never downloaded and only one won game is taken as the pair.
Built on experiments/deep-reads/2026-11-22/wer-dissect/read_wer.py (same cut definition and refusal checks: a line tile
of the team removed after damage in r or r-1 while its connected harvesters drop). Focus team F is OURS (A), O is Big O.
Added here: per-round curves (conn, ti, ammo, builders, ti_collected for both), our store phase (bots/v13/comms.py
unpack_head), the lead in titanium_collected (the win condition of all six games) and its last reversal.
The map of every game is checked against the seven ladder_check map files first (verify_maps.py, verify_maps.txt).
Usage: python3 -I experiments/postmortem/2026-11-22-bigo/read_pm.py > experiments/postmortem/2026-11-22-bigo/read_pm.txt
Writes read_pm.json next to this file."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "bots", "v13"))
import comms  # noqa: E402  (pure layout functions, no fcode import)

REPLAYS = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
MID = "3b57d336-c513-47ed-97f9-efbf655a8048"
GAMES = [(1, "fano"), (2, "tjorn"), (4, "heimaey"), (5, "dovre"), (6, "hallands"), (7, "oresund")]
BIGO = "f3362833-2d7a-4636-9a3c-e4f10fcebdc1"
TEAMS = {"A": {"team_id": "58d68446-8985-42f0-bf52-362e697f0fbb", "team_name": "meowsaurus", "version": 12},
         "B": {"team_id": BIGO, "team_name": "Big O", "version": 25}}
OURS = "58d68446-8985-42f0-bf52-362e697f0fbb"
BELTS = ("conveyor", "splitter")
LINEK = BELTS + ("harvester",)
TURRETS = ("gunner", "sentinel", "launcher", "spike")
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def refuse(n, mp, teams):
    H = holdout.Holdout(ROOT)
    if mp in H.sealed:
        return "sealed scoring map"
    path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (MID, n))
    for t in "AB":
        w = H.why(MID, mp, teams[t]["team_id"])
        if w:
            return w
        try:
            G.refuse_holdout(path, mp, teams[t]["team_id"])
        except SystemExit as e:
            return str(e)
    return None


def analyse(n, mp_expected):
    feat = {"map": mp_expected, "teams": TEAMS}
    mp = feat["map"]
    line = [x for x in open(os.path.join(HERE, "verify_maps.txt")) if x.startswith("game %d: header" % n)]
    assert len(line) == 1 and ("matches ['%s'] (expected %s) -> OK" % (mp, mp)) in line[0], "map not verified"
    why = refuse(n, mp, feat["teams"])
    if why:
        print("game %d REFUSED: %s" % (n, why))
        return None
    F = "A" if feat["teams"]["A"]["team_id"] == OURS else "B"
    O = other(F)
    path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (MID, n))
    D = decode.decode(path, with_entities=True)
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    rows = D["rounds"]
    N = len(rows)
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)

    conn = {"A": [], "B": []}
    alive = {"A": [], "B": []}
    cuts = {"A": [], "B": []}
    hits = {"A": {}, "B": {}}          # victim team -> tile -> [(round, means, source tile or None)]
    line_prev = {"A": set(), "B": set()}
    dmg_prev = set()
    near = {8: None, 4: None, 2: None}  # first round an O builder stands within d of our core block
    o_bots_near = {}                    # O builder id -> {"r8": r, "r4": r}
    paths = {}                          # O builder id -> [(r, x, y)] every 5 rounds
    spike_place = []
    for st in G.iter_states(path):
        r = st.r
        for t in "AB":
            gg = G.flow_graph(st, t)
            reach = G._reach_core(gg)
            ch = [p for p, k in gg["nodes"].items() if k == "harvester" and p in reach]
            conn[t].append(len(ch))
            kc = {"spike": 0, "mine": 0, "barrier": 0, "harvester": 0, "gunner": 0, "sentinel": 0}
            for b in st.bld.values():
                if b["team"] == t and b["kind"] in kc:
                    kc[b["kind"]] += 1
            kc["builder"] = len(st.bots[t])
            alive[t].append(kc)
            st_lines = set(p for p, k in gg["nodes"].items() if p in reach)
            if t == F:
                f_lines_now = st_lines
            else:
                o_lines_now = st_lines
        for b in st.bots[O]:
            d = cheb_block((b["x"], b["y"]), cores[F])
            for k in (8, 4, 2):
                if d <= k and near[k] is None:
                    near[k] = r
            if d <= 8:
                rec = o_bots_near.setdefault(b["id"], {"r8": r, "r4": None})
                if d <= 4 and rec["r4"] is None:
                    rec["r4"] = r
            if r % 5 == 0:
                paths.setdefault(b["id"], []).append((r, b["x"], b["y"], d))
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "attack":
                hits[other(e[3])].setdefault((e[6], e[7]), []).append((r, "builder", (e[4], e[5])))
            elif k == "fire" and e[2]:
                if e[3] == "spike":
                    for dx, dy in N8:
                        hits[other(e[2])].setdefault((e[4] + dx, e[5] + dy), []).append((r, "spike", (e[4], e[5])))
                else:
                    hits[other(e[2])].setdefault((e[6], e[7]), []).append((r, "turret", (e[4], e[5])))
            elif k == "remove" and e[4] in LINEK:
                t = e[3]
                tile = (e[5], e[6])
                if (e[2] in dmg or e[2] in dmg_prev) and tile in line_prev[t] and r >= 1 and conn[t][r] < conn[t][r - 1]:
                    hh = [h for h in hits[t].get(tile, []) if r - 5 <= h[0] <= r]
                    means = sorted(set(h[1] for h in hh))
                    srcs = sorted(set(h[2] for h in hh if h[1] == "spike"))
                    sp = []
                    for s in srcs:
                        sid = next((lf for lf in D["lifetimes"] if lf["kind"] == "spike" and (lf["x"], lf["y"]) == s
                                    and lf["born"] <= r and (lf["died"] is None or lf["died"] >= r - 5)), None)
                        sp.append({"tile": list(s), "d_victim_core": cheb_block(s, cores[t]),
                                   "born": sid["born"] if sid else None, "team": sid["team"] if sid else None})
                    bsrc = sorted(set(h[2] for h in hh if h[1] == "builder"))
                    cuts[t].append({"r": r, "tile": list(tile), "d_core": cheb_block(tile, cores[t]), "means": means,
                                    "spikes": sp, "builders_at": [list(x) for x in bsrc], "kind": e[4],
                                    "conn_before": conn[t][r - 1], "conn_after": conn[t][r]})
            elif k == "place" and e[4] == "spike":
                t = e[3]
                p = (e[5], e[6])
                own_l = line_prev[t]
                en_l = line_prev[other(t)]
                nb = [(p[0] + dx, p[1] + dy) for dx, dy in N8]
                rec = {"r": r, "id": e[2], "team": t, "tile": list(p), "d_own": cheb_block(p, cores[t]),
                       "d_enemy": cheb_block(p, cores[other(t)]),
                       "enemy_line_nb": sum(1 for q in nb if q in en_l), "own_line_nb": sum(1 for q in nb if q in own_l)}
                rec["cls"] = "attack" if rec["enemy_line_nb"] else ("home" if rec["own_line_nb"] or rec["d_own"] <= 3 else "field")
                spike_place.append(rec)
        line_prev = {F: f_lines_now, O: o_lines_now}
        dmg_prev = dmg

    # ---- spikes: death round, heals received, damage taken
    heal_on = {}
    dmg_on = {}
    for e in D["events"]:
        if e[1] == "heal":
            heal_on.setdefault((e[3], e[6], e[7]), []).append(e[0])
        elif e[1] == "damage" and e[4] == "spike":
            dmg_on.setdefault(e[2], []).append((e[0], e[7]))
    for s in spike_place:
        lf = life[s["id"]]
        s["died"] = lf["died"]
        hs = [rr for rr in heal_on.get((s["team"], s["tile"][0], s["tile"][1]), []) if rr >= s["r"] and (lf["died"] is None or rr <= lf["died"])]
        s["heals"] = len(hs)
        s["heal_rounds"] = hs[:12]
        s["dmg"] = sum(-d for _, d in dmg_on.get(s["id"], []))
        s["dmg_rounds"] = [rr for rr, _ in dmg_on.get(s["id"], [])][:12]

    # ---- O corner spikes on its own 4x4 block corners
    oc = cores[O]
    corner_tiles = {(oc[0] - 1, oc[1] - 1), (oc[0] + 2, oc[1] - 1), (oc[0] - 1, oc[1] + 2), (oc[0] + 2, oc[1] + 2)}
    fc = cores[F]
    f_corner_tiles = {(fc[0] - 1, fc[1] - 1), (fc[0] + 2, fc[1] - 1), (fc[0] - 1, fc[1] + 2), (fc[0] + 2, fc[1] + 2)}
    corners = {"O": [(s["r"], s["tile"], s["died"], s["heals"]) for s in spike_place if s["team"] == O and tuple(s["tile"]) in corner_tiles],
               "F": [(s["r"], s["tile"], s["died"], s["heals"]) for s in spike_place if s["team"] == F and tuple(s["tile"]) in f_corner_tiles]}

    # ---- builder deaths by cause (read_s1p.py rule)
    mine_victims = {e[3] for e in D["events"] if e[1] == "mine"}
    deaths = {"A": {}, "B": {}}
    death_rows = []
    for e in D["events"]:
        if e[1] == "remove" and e[4] == "builder_bot":
            r, bid, t = e[0], e[2], e[3]
            lf = life[bid]
            if lf.get("hp_last", 1) > 0 and bid not in mine_victims:
                cause = "removed_hp>0"
            elif bid in mine_victims:
                cause = "mine"
            else:
                cause = "other"
                for rr in (r, r - 1):
                    for f in ev.get(rr, []):
                        if f[1] == "fire" and f[2] == other(t):
                            if f[3] == "spike" and max(abs(f[4] - e[5]), abs(f[5] - e[6])) <= 1:
                                cause = "spike"
                            elif f[3] != "spike" and (f[6], f[7]) == (e[5], e[6]):
                                cause = "turret"
                    if cause != "other":
                        break
            deaths[t][cause] = deaths[t].get(cause, 0) + 1
            death_rows.append([r, t, cause, e[5], e[6], cheb_block((e[5], e[6]), cores[t]), cheb_block((e[5], e[6]), cores[other(t)])])

    # ---- our actions per 10-round window (r<=150) and rebuilds
    acts = {}
    for e in D["events"]:
        if e[0] > 150 or e[1] not in ("heal", "attack", "build_action") or e[3] != F:
            continue
        w = e[0] // 10 * 10
        acts.setdefault(w, {}).setdefault(e[1], 0)
        acts[w][e[1]] += 1
    dead_line = {}
    rebuilds = []
    places = {"A": {}, "B": {}}
    for e in D["events"]:
        if e[1] == "remove" and e[3] == F and e[4] in LINEK:
            dead_line[(e[5], e[6])] = e[0]
        elif e[1] == "place":
            places[e[3]].setdefault(e[4], []).append(e[0])
            if e[3] == F and e[4] in LINEK and (e[5], e[6]) in dead_line:
                rebuilds.append([e[0], e[4], e[5], e[6], dead_line[(e[5], e[6])]])
    turrets = [[e[0], e[3], e[4], e[5], e[6], cheb_block((e[5], e[6]), cores[other(e[3])])] for e in D["events"]
               if e[1] == "place" and e[4] in ("gunner", "sentinel", "launcher")]
    first_fire = {t: next((e[0] for e in D["events"] if e[1] == "fire" and e[2] == t and e[3] != "spike"), None) for t in "AB"}

    def stock(t, r):
        return rows[r][t]["ammo"] // 2 + rows[r][t]["voltium"]
    st60 = {t: next((r for r in range(N) if stock(t, r) >= 60), None) for t in "AB"}
    st140 = {t: next((r for r in range(N) if stock(t, r) >= 140), None) for t in "AB"}
    first_core_dmg = {t: next((e[0] for e in D["events"] if e[1] == "damage" and e[3] == t and e[4] == "core"), None) for t in "AB"}

    def row(r):
        o = {"r": r}
        for t, nm in ((F, "F"), (O, "O")):
            x = rows[r][t]
            o[nm] = {"conn": conn[t][r], "harv": alive[t][r]["harvester"], "ti_col": x["titanium_collected"],
                     "ti": x["titanium"], "volt": x["voltium"], "ammo": x["ammo"], "stock": stock(t, r),
                     "bld": alive[t][r]["builder"], "spk": alive[t][r]["spike"], "mine": alive[t][r]["mine"],
                     "bar": alive[t][r]["barrier"], "gun": alive[t][r]["gunner"], "sen": alive[t][r]["sentinel"],
                     "core_hp": x["core_hp"]}
        return o
    marks = set(range(0, min(N, 151), 5)) | set(range(150, N, 50)) | {N - 1}
    series = [row(r) for r in sorted(marks)]
    cf = conn[F]
    first_pos = next((r for r in range(N) if cf[r] > 0), None)
    last_pos = max((r for r in range(N) if cf[r] > 0), default=None)
    zero_from = None if last_pos is None else (last_pos + 1 if last_pos + 1 < N else None)
    max_conn = max(cf[:151]) if cf else 0
    first_cut_r = cuts[F][0]["r"] if cuts[F] else None
    approach = []
    for bid, rec in sorted(o_bots_near.items(), key=lambda kv: kv[1]["r8"]):
        if rec["r4"] is None:
            continue
        lf = life[bid]
        pth = [p for p in paths.get(bid, []) if first_cut_r is None or p[0] <= first_cut_r + 5]
        approach.append({"id": bid, "born": lf["born"], "died": lf["died"], "r8": rec["r8"], "r4": rec["r4"], "path": pth})

    # ---- per-round curves and our store phase (bots/v13/comms.py unpack_head: alarm h[5], phase h[6], hurt h[8])
    rp = decode.read_replay(path)
    phase, alarm = [], []
    cm = None
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                a = u["update_players"].get("players", {}).get("a" if F == "A" else "b", {})
                if "communication" in a:
                    cm = list(a["communication"])
        if cm is None:
            phase.append(None)
            alarm.append(None)
            continue
        c = cm + [0] * (16 - len(cm))
        h = comms.unpack_head(c[comms.S_HEAD])
        phase.append(h[6])
        alarm.append(h[5])
    curves = {nm: {"conn": conn[t], "ti": [rows[r][t]["titanium"] for r in range(N)],
                   "ti_col": [rows[r][t]["titanium_collected"] for r in range(N)],
                   "ammo": [rows[r][t]["ammo"] for r in range(N)], "volt": [rows[r][t]["voltium"] for r in range(N)],
                   "bld": [alive[t][r]["builder"] for r in range(N)], "core": [rows[r][t]["core_hp"] for r in range(N)]}
              for t, nm in ((F, "F"), (O, "O"))}
    curves["phase"] = phase[:N]
    curves["alarm"] = alarm[:N]
    diff = [curves["F"]["ti_col"][r] - curves["O"]["ti_col"][r] for r in range(N)]
    last_ahead = max((r for r in range(N) if diff[r] >= 0 and (curves["F"]["ti_col"][r] or curves["O"]["ti_col"][r])), default=None)
    lead = {"last_round_we_not_behind": last_ahead, "behind_for_good_from": None if last_ahead is None or last_ahead + 1 >= N else last_ahead + 1,
            "final_diff": diff[-1],
            "first_phase": {k: next((r for r in range(N) if phase[r] is not None and phase[r] >= k), None) for k in (1, 2, 3)},
            "conn_zero_runs": [], "o_conn_zero_from": None}
    run = None
    for r in range(N):
        if conn[F][r] == 0 and r > 0 and max(conn[F][:r + 1]) > 0:
            if run is None:
                run = [r, r]
            run[1] = r
        elif run is not None:
            if run[1] - run[0] >= 9:
                lead["conn_zero_runs"].append(run)
            run = None
    if run is not None and run[1] - run[0] >= 9:
        lead["conn_zero_runs"].append(run)
    lo = max((r for r in range(N) if conn[O][r] > 0), default=None)
    lead["o_conn_zero_from"] = None if lo is None or lo + 1 >= N else lo + 1

    return {"curves": curves, "lead": lead, "game": n, "map": mp, "F": F, "O": O, "teams": {t: [feat["teams"][t]["team_name"], feat["teams"][t].get("version")] for t in "AB"},
            "winner": D["result"]["winner"], "win_condition": D["result"]["win_condition"], "rounds": N,
            "size": [D["header"]["width"], D["header"]["height"]], "cores": {t: list(v) for t, v in cores.items()},
            "cuts": cuts, "near": near, "approach": approach, "spikes": spike_place, "corners": corners,
            "deaths": deaths, "death_rows": death_rows, "acts": acts, "rebuilds": rebuilds, "turrets": turrets,
            "first_fire": first_fire, "stock60": st60, "stock140": st140, "first_core_dmg": first_core_dmg,
            "conn": {"first_pos": first_pos, "last_pos": last_pos, "zero_from": zero_from, "max_r150": max_conn,
                     "per_round_r0_150": cf[:151]},
            "places": {t: {k: len(v) for k, v in places[t].items()} for t in "AB"},
            "places_r100": {t: {k: sum(1 for x in v if x <= 100) for k, v in places[t].items()} for t in "AB"},
            "series": series}


def report(g):
    F, O = g["F"], g["O"]
    print("=" * 110)
    print("game %d map %s %dx%d  F=%s %s  O=%s %s  winner %s %s rounds %d" % (
        g["game"], g["map"], g["size"][0], g["size"][1], F, g["teams"][F], O, g["teams"][O], g["winner"], g["win_condition"], g["rounds"]))
    print("cores", g["cores"])
    L = g["lead"]
    print("lead in titanium_collected: last round we were not behind r%s; behind for good from r%s; final diff %+d" % (
        L["last_round_we_not_behind"], L["behind_for_good_from"], L["final_diff"]))
    print("our phase first >= GO/PLACE/FIRE:", L["first_phase"], " our conn=0 runs (>=10 rounds, after first >0):", L["conn_zero_runs"],
          " Big O conn 0 for good from:", L["o_conn_zero_from"])
    print("conn F: first>0 r%s, last>0 r%s, zero from r%s, max(r<=150) %s" % (g["conn"]["first_pos"], g["conn"]["last_pos"], g["conn"]["zero_from"], g["conn"]["max_r150"]))
    print("conn F r0-150:", "".join(str(min(c, 9)) for c in g["conn"]["per_round_r0_150"]))
    print("O builder first within d8/d4/d2 of F core block:", g["near"])
    for t, nm in ((F, "F"), (O, "O")):
        print("cuts suffered by %s (%d):" % (nm, len(g["cuts"][t])))
        for c in g["cuts"][t][:25]:
            print("   r%d tile %s kind %s d_core %d means %s conn %d->%d spikes %s builders_at %s" % (
                c["r"], c["tile"], c["kind"], c["d_core"], ",".join(c["means"]), c["conn_before"], c["conn_after"],
                json.dumps(c["spikes"]), c["builders_at"]))
    print("O builders that came within d4 of F core block (born, died, r8, r4, path every 5 rounds to first cut+5 [r,x,y,d]):")
    for a in g["approach"]:
        print("   id %d born %s died %s r8 %s r4 %s path %s" % (a["id"], a["born"], a["died"], a["r8"], a["r4"], a["path"]))
    print("spikes placed [r, team, tile, d_own, d_enemy, enemy_line_nb, own_line_nb, cls, died, heals, dmg, heal_rounds]:")
    for s in g["spikes"]:
        if s["r"] <= 300 or s["d_enemy"] <= 4:
            print("   ", [s["r"], s["team"], s["tile"], s["d_own"], s["d_enemy"], s["enemy_line_nb"], s["own_line_nb"], s["cls"], s["died"], s["heals"], s["dmg"], s["heal_rounds"]])
    print("spikes total by team:", {t: sum(1 for s in g["spikes"] if s["team"] == t) for t in "AB"})
    print("corner spikes [r, tile, died, heals]: O", g["corners"]["O"], " F", g["corners"]["F"])
    print("builder deaths by cause", json.dumps(g["deaths"]))
    print("builder deaths [r, team, cause, x, y, d_own_core, d_enemy_core]:")
    for d in g["death_rows"]:
        if d[0] <= 300:
            print("   ", d)
    print("F actions per 10-round window r<=150:", json.dumps(dict(sorted(g["acts"].items()))))
    print("F rebuilds [r, kind, x, y, died r] (first 30):", g["rebuilds"][:30], "total", len(g["rebuilds"]))
    print("turrets placed [r, team, kind, x, y, d_enemy_core] (first 30):", g["turrets"][:30])
    print("first non-spike fire:", g["first_fire"], " stock>=60:", g["stock60"], " stock>=140:", g["stock140"], " first core damage taken:", g["first_core_dmg"])
    print("placed by kind (all):", json.dumps(g["places"], sort_keys=True))
    print("placed by kind (r<=100):", json.dumps(g["places_r100"], sort_keys=True))
    print("series (F | O): r conn harv ti_col ti volt ammo stock bld spk mine bar gun sen core_hp")
    for s in g["series"]:
        f, o = s["F"], s["O"]
        fmt = "%2d %2d %5d %5d %4d %4d %4d %2d %2d %2d %2d %2d %2d %3d"
        print("  r%4d | " % s["r"] + fmt % tuple(f[k] for k in ("conn", "harv", "ti_col", "ti", "volt", "ammo", "stock", "bld", "spk", "mine", "bar", "gun", "sen", "core_hp"))
              + " | " + fmt % tuple(o[k] for k in ("conn", "harv", "ti_col", "ti", "volt", "ammo", "stock", "bld", "spk", "mine", "bar", "gun", "sen", "core_hp")))


def main():
    out = []
    for n, mp in GAMES:
        g = analyse(n, mp)
        if g is not None:
            report(g)
            out.append(g)
    json.dump(out, open(os.path.join(HERE, "read_pm.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
