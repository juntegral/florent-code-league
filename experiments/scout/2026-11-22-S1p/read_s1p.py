#!/usr/bin/env python3
"""Scout layer 2 for S1' (docs/scout-method.md sections 3 and 6): the numbers behind the four game notes. Read-only:
decodes four replays with tools/replay/decode.py and tools/replay/graphfeat.py, writes nothing but this folder's outputs.
No server call. The games are the four main games of experiments/scout/2026-11-22-layer01/selection.md section 2; the
expectation (hypotheses E0-E4) is expect.md in this folder, committed before this script was written (git log).

Per game, focus team F (the selected top team) and opponent O:
  series        every 10 rounds and at the cut: conn (harvesters whose flow reaches the core, scene_table.py definition),
                harvesters standing, titanium_collected, titanium stock, builders, live spikes / mines / barriers, F and O.
  cuts          every cut event of both teams (scene_table.py definition: a line tile removed after damage in r or r-1
                with conn(r) < conn(r-1)); means = the cutter's spike / builder attack / turret at the tile in r-5..r.
                E1: cuts F inflicted on O within +-30 rounds of F's first cut (HOME_CUT) and conn(F) - conn(O) around it.
  lines         E2: at round c-1 (just before F's HOME_CUT) F's connected harvesters grouped by the entrance tile (the last
                tile before the core on a shortest flow path) and the flow path length of each; the share of the cut line.
  mines         E3: every mine placed (round, tile, Chebyshev distance to own and to enemy core block, Manhattan distance to
                the nearest own line tile and to the nearest enemy line tile at placement, side = nearer core), every
                mine_triggered event (victim team), the builders each team lost by cause (mine, spike, turret, other).
                Also: F's cuts suffered after each of F's mine kills.
  spikes        every spike placed (round, tile, own/enemy core distance, enemy line tiles and own line tiles among its 8
                neighbours at placement, class: touches enemy line = "attack", touches own line or <= 3 from own core
                block = "home", else "field"), spike strikes that damaged something (by victim kind).
  E4            what F built before and after its HOME_CUT (by kind), the first round an F unit damaged O's core, the first
                round an F builder stood within Chebyshev 1 of O's core block, O's core HP at the end.
Usage: python3 -I experiments/scout/2026-11-22-S1p/read_s1p.py > experiments/scout/2026-11-22-S1p/read_s1p.txt
Writes read_s1p.json next to this file."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402

REPLAYS = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
GAMES = [  # (note id, focus team name, match id, game n) = selection.md section 2, main games, in table order
    ("G1", "we eat rocks", "d2c6731b-b856-4750-a9b3-ecafe3249bf8", 2),
    ("G2", "we eat rocks", "9e233b0c-a39f-4dd0-b3c2-ae33966efdec", 4),
    ("G3", "Merch Trader", "bfdb1de7-3336-49fd-99af-519b08658faf", 5),
    ("G4", "Merch Trader", "4ef95880-cbe2-4c57-9c21-3615a706d8f1", 3),
]
BELTS = ("conveyor", "splitter")
LINEK = BELTS + ("harvester",)
N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def refuse(mid, n, mp, teams):
    H = holdout.Holdout(ROOT)
    if mp in H.sealed:
        return "sealed scoring map"
    path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n))
    for t in "AB":
        w = H.why(mid, mp, teams[t]["team_id"])
        if w:
            return w
        try:
            G.refuse_holdout(path, mp, teams[t]["team_id"])
        except SystemExit as e:
            return str(e)
    return None


def paths_to_core(g):
    """Shortest flow distance to CORE and the entrance tile (last tile before CORE) for every tile reaching it."""
    rev = {}
    for p, outs in g["edges"].items():
        for q in outs:
            rev.setdefault(q, []).append(p)
    dist, entr = {}, {}
    dq = deque()
    for p in rev.get(G.CORE, ()):
        dist[p] = 1
        entr[p] = p
        dq.append(p)
    while dq:
        u = dq.popleft()
        for p in rev.get(u, ()):
            if p not in dist:
                dist[p] = dist[u] + 1
                entr[p] = entr[u]
                dq.append(p)
    return dist, entr


def analyse(nid, fname, mid, n):
    feat = json.load(open(os.path.join(ROOT, "ops", "features", "%s_%s.json" % (mid, n)))) \
        if os.path.isfile(os.path.join(ROOT, "ops", "features", "%s_%s.json" % (mid, n))) else None
    if feat is None:
        for fn in os.listdir(os.path.join(ROOT, "ops", "features")):
            if fn.startswith(mid):
                d = json.load(open(os.path.join(ROOT, "ops", "features", fn)))
                if d["game"] == n:
                    feat = d
    mp = feat["map"]
    why = refuse(mid, n, mp, feat["teams"])
    if why:
        print("%s REFUSED: %s" % (nid, why))
        return None
    F = "A" if feat["teams"]["A"]["team_name"] == fname else "B"
    O = other(F)
    path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n))
    D = decode.decode(path, with_entities=True)
    life = {lf["id"]: lf for lf in D["lifetimes"]}
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    rows = D["rounds"]
    N = len(rows)
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)

    conn = {"A": [], "B": []}
    line_tiles = {"A": [], "B": []}       # per round set of line tiles reaching the core (kept only for needed rounds)
    keep_lines = {}
    alive = {"A": [], "B": []}            # per round counts of spike / mine / barrier / harvester / builder
    cuts = {"A": [], "B": []}
    hits = {"A": {}, "B": {}}
    line_prev = {"A": set(), "B": set()}
    dmg_prev = set()
    graphs_at = {}
    builder_near_core = {"A": None, "B": None}
    spike_place = []
    mine_place = []
    states_prev_lines = {"A": set(), "B": set()}
    for st in G.iter_states(path):
        r = st.r
        g_ = {}
        for t in "AB":
            gg = G.flow_graph(st, t)
            reach = G._reach_core(gg)
            g_[t] = (gg, reach)
            ch = [p for p, k in gg["nodes"].items() if k == "harvester" and p in reach]
            conn[t].append(len(ch))
            kc = {"spike": 0, "mine": 0, "barrier": 0, "harvester": 0}
            for b in st.bld.values():
                if b["team"] == t and b["kind"] in kc:
                    kc[b["kind"]] += 1
            kc["builder"] = len(st.bots[t])
            alive[t].append(kc)
            if builder_near_core[t] is None:
                oc = cores[other(t)]
                if any(cheb_block((b["x"], b["y"]), oc) <= 1 for b in st.bots[t]):
                    builder_near_core[t] = r
        graphs_at[r] = {t: g_[t] for t in "AB"}
        if len(graphs_at) > 3:
            del graphs_at[min(graphs_at)]
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "attack":
                hits[other(e[3])].setdefault((e[6], e[7]), []).append((r, "builder"))
            elif k == "fire" and e[2]:
                hits[other(e[2])].setdefault((e[6], e[7]), []).append((r, "spike" if e[3] == "spike" else "turret"))
                if e[3] == "spike":
                    for dx, dy in N8:
                        hits[other(e[2])].setdefault((e[4] + dx, e[5] + dy), []).append((r, "spike"))
            elif k == "remove" and e[4] in LINEK:
                t = e[3]
                tile = (e[5], e[6])
                if (e[2] in dmg or e[2] in dmg_prev) and tile in line_prev[t] and r >= 1 and conn[t][r] < conn[t][r - 1]:
                    means = sorted(set(m for (rr_, m) in hits[t].get(tile, []) if r - 5 <= rr_ <= r))
                    cuts[t].append({"r": r, "tile": list(tile), "d_core": cheb_block(tile, cores[t]), "means": means,
                                    "kind": e[4], "conn_before": conn[t][r - 1], "conn_after": conn[t][r]})
            elif k == "place" and e[4] in ("spike", "mine"):
                t = e[3]
                p = (e[5], e[6])
                own_l = states_prev_lines[t]
                en_l = states_prev_lines[other(t)]
                rec = {"r": r, "team": t, "tile": list(p), "d_own": cheb_block(p, cores[t]), "d_enemy": cheb_block(p, cores[other(t)])}
                if e[4] == "spike":
                    nb = [(p[0] + dx, p[1] + dy) for dx, dy in N8]
                    rec["enemy_line_nb"] = sum(1 for q in nb if q in en_l)
                    rec["own_line_nb"] = sum(1 for q in nb if q in own_l)
                    rec["cls"] = "attack" if rec["enemy_line_nb"] else ("home" if rec["own_line_nb"] or rec["d_own"] <= 3 else "field")
                    spike_place.append(rec)
                else:
                    rec["md_own_line"] = min((abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in own_l), default=None)
                    rec["md_enemy_line"] = min((abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in en_l), default=None)
                    rec["side"] = "own" if rec["d_own"] < rec["d_enemy"] else ("enemy" if rec["d_enemy"] < rec["d_own"] else "middle")
                    rec["id"] = e[2]
                    mine_place.append(rec)
        for t in "AB":
            gg, reach = g_[t]
            line_prev[t] = set(p for p, k in gg["nodes"].items() if p in reach)
            states_prev_lines[t] = line_prev[t]
        dmg_prev = dmg
        # keep the graph of the round before each team's first cut for E2
        for t in "AB":
            if cuts[t] and t not in keep_lines:
                c = cuts[t][0]["r"]
                if c - 1 in graphs_at:
                    keep_lines[t] = graphs_at[c - 1][t]

    # ---- builder deaths by cause; mine triggers
    mine_ev = [e for e in D["events"] if e[1] == "mine"]
    mine_victims = {e[3]: e for e in mine_ev}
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
    mine_rows = []
    for e in mine_ev:
        vic = life.get(e[3])
        mine_rows.append({"r": e[0], "mine": e[2], "victim_team": vic["team"] if vic else None, "tile": [e[4], e[5]]})

    # ---- spike strike victims by kind
    spike_dmg = {"A": {}, "B": {}}
    for r, evs in ev.items():
        # one strike is written as one fire_turret row per target tile (window.py shows it), so count each damage row
        # once: a 12-damage row of the other team next to a spike that fired this round
        fires = set((f[2], f[4], f[5]) for f in evs if f[1] == "fire" and f[3] == "spike" and f[2])
        for j, d in enumerate(evs):
            if d[1] != "damage" or d[7] != -12:
                continue
            for t in "AB":
                if d[3] == other(t) and any(tt == t and max(abs(d[5] - fx), abs(d[6] - fy)) <= 1 for tt, fx, fy in fires):
                    spike_dmg[t][d[4]] = spike_dmg[t].get(d[4], 0) + 1
                    break

    # ---- E2: lines before each team's first cut (F is the question; O is the comparison)
    def e2_of(t):
        if not cuts[t] or t not in keep_lines:
            return None
        c0 = cuts[t][0]
        g, reach = keep_lines[t]
        dist, entr = paths_to_core(g)
        hv = [p for p, k in g["nodes"].items() if k == "harvester" and p in reach]
        groups = {}
        for p in hv:
            groups.setdefault(entr[p], []).append(dist[p])
        tile = tuple(c0["tile"])
        lost = [p for p in hv if p not in G._reach_core(g, removed=tile)]
        return {"round": c0["r"] - 1, "harvesters_connected": len(hv), "entrances": len(groups),
                "per_entrance": {"%d,%d" % k: sorted(v) for k, v in sorted(groups.items())},
                "lost_by_cut_tile": len(lost), "line_tiles": sum(1 for p in g["nodes"] if p in reach)}
    e2 = {"F": e2_of(F), "O": e2_of(O)}

    # ---- series
    def row(r):
        o = {"r": r}
        for t, nm in ((F, "F"), (O, "O")):
            x = rows[r][t]
            o[nm] = {"conn": conn[t][r], "harv": alive[t][r]["harvester"], "ti_col": x["titanium_collected"],
                     "ti": x["titanium"], "volt": x["voltium"], "ammo": x["ammo"], "bld": alive[t][r]["builder"],
                     "spk": alive[t][r]["spike"], "mine": alive[t][r]["mine"], "bar": alive[t][r]["barrier"],
                     "core_hp": x["core_hp"]}
        return o
    marks = set(range(0, N, 10)) | {N - 1}
    for c in cuts[F][:3]:
        marks |= {max(0, c["r"] - 1), c["r"], min(N - 1, c["r"] + 5), min(N - 1, c["r"] + 20)}
    series = [row(r) for r in sorted(marks)]

    # ---- E1
    e1 = None
    if cuts[F]:
        c = cuts[F][0]["r"]
        inflicted = [x for x in cuts[O] if abs(x["r"] - c) <= 30]
        diffs = [(r, conn[F][r] - conn[O][r]) for r in range(max(0, c - 30), min(N, c + 31), 5)]
        e1 = {"home_cut": c, "inflicted_pm30": len(inflicted), "inflicted_rounds": [x["r"] for x in inflicted],
              "suffered_pm30": sum(1 for x in cuts[F] if abs(x["r"] - c) <= 30), "conn_diff_F_minus_O": diffs}

    # ---- E3 extra: F's cuts after each F mine kill of an O builder
    f_mine_kills = [m["r"] for m in mine_rows if m["victim_team"] == O]
    e3 = {"f_mines_placed": sum(1 for m in mine_place if m["team"] == F),
          "o_mines_placed": sum(1 for m in mine_place if m["team"] == O),
          "f_mine_kills_of_O_builders": f_mine_kills,
          "o_mine_kills_of_F_builders": [m["r"] for m in mine_rows if m["victim_team"] == F],
          "f_cuts_rounds": [x["r"] for x in cuts[F]]}

    # ---- E4
    c = cuts[F][0]["r"] if cuts[F] else None
    built_before, built_after = {}, {}
    for e in D["events"]:
        if e[1] == "place" and e[3] == F and e[4] not in ("core",):
            dct = built_before if c is not None and e[0] < c else built_after
            dct[e[4]] = dct.get(e[4], 0) + 1
    first_core_dmg = next((e[0] for e in D["events"] if e[1] == "damage" and e[3] == O and e[4] == "core"), None)
    e4 = {"built_before_cut": built_before, "built_after_cut": built_after, "first_dmg_to_O_core": first_core_dmg,
          "first_F_builder_within1_of_O_core": builder_near_core[F], "first_O_builder_within1_of_F_core": builder_near_core[O],
          "O_core_hp_end": rows[-1][O]["core_hp"], "F_core_hp_end": rows[-1][F]["core_hp"]}

    return {"id": nid, "match_id": mid, "game": n, "map": mp, "focus": F, "focus_name": fname,
            "teams": {t: [feat["teams"][t]["team_name"], feat["teams"][t].get("version")] for t in "AB"},
            "winner": D["result"]["winner"], "win_condition": D["result"]["win_condition"], "rounds": N,
            "size": [D["header"]["width"], D["header"]["height"]], "cores": {t: list(v) for t, v in cores.items()},
            "cuts": cuts, "e1": e1, "e2": e2, "e3": e3, "e4": e4, "mines_placed": mine_place, "mine_triggers": mine_rows,
            "spikes_placed": spike_place, "spike_hits_by_kind": spike_dmg, "builder_deaths": deaths,
            "builder_death_rows": death_rows, "series": series}


def report(g):
    F, O = g["focus"], other(g["focus"])
    print("=" * 100)
    print("%s %s map %s %dx%d  F=%s %s (%s)  O=%s %s (%s)  winner %s %s rounds %d" % (
        g["id"], g["match_id"][:8], g["map"], g["size"][0], g["size"][1], F, g["teams"][F][0], g["teams"][F][1], O,
        g["teams"][O][0], g["teams"][O][1], g["winner"], g["win_condition"], g["rounds"]))
    print("cores", g["cores"])
    for t, nm in ((F, "F"), (O, "O")):
        print("cuts %s (%d):" % (nm, len(g["cuts"][t])))
        for c in g["cuts"][t]:
            print("   r%d tile %s kind %s d_core %d means %s conn %d->%d" % (c["r"], c["tile"], c["kind"], c["d_core"],
                                                                        ",".join(c["means"]), c["conn_before"], c["conn_after"]))
    print("E1", json.dumps(g["e1"]))
    print("E2", json.dumps(g["e2"]))
    print("E3", json.dumps(g["e3"]))
    print("E4", json.dumps(g["e4"], sort_keys=True))
    print("builder deaths by cause", json.dumps(g["builder_deaths"]))
    print("spike strike damage rows by victim kind (12-damage rows of the other team next to a spike of this team that fired that round, each row once)", json.dumps(g["spike_hits_by_kind"]))
    print("mines placed: [r, team, tile, d_own, d_enemy, side, md_own_line, md_enemy_line]")
    for m in g["mines_placed"]:
        print("   ", [m["r"], m["team"], m["tile"], m["d_own"], m["d_enemy"], m["side"], m["md_own_line"], m["md_enemy_line"]])
    print("mine triggers:", json.dumps(g["mine_triggers"]))
    print("spikes placed: [r, team, tile, d_own, d_enemy, enemy_line_nb, own_line_nb, cls]")
    for s in g["spikes_placed"]:
        print("   ", [s["r"], s["team"], s["tile"], s["d_own"], s["d_enemy"], s["enemy_line_nb"], s["own_line_nb"], s["cls"]])
    for t, nm in ((F, "F"), (O, "O")):
        cl = {}
        for s in g["spikes_placed"]:
            if s["team"] == t:
                cl[s["cls"]] = cl.get(s["cls"], 0) + 1
        ms = {}
        for m in g["mines_placed"]:
            if m["team"] == t:
                ms[m["side"]] = ms.get(m["side"], 0) + 1
        print("summary %s spikes by class %s, mines by side %s" % (nm, json.dumps(cl, sort_keys=True), json.dumps(ms, sort_keys=True)))
    print("builder deaths [r, team, cause, x, y, d_own_core, d_enemy_core]:")
    for d in g["builder_death_rows"]:
        print("   ", d)
    print("series (F | O): r conn harv ti_col ti volt ammo bld spk mine bar core_hp")
    for s in g["series"]:
        f, o = s["F"], s["O"]
        print("  r%4d | %2d %2d %5d %5d %4d %4d %2d %2d %2d %2d %3d | %2d %2d %5d %5d %4d %4d %2d %2d %2d %2d %3d" % (
            s["r"], f["conn"], f["harv"], f["ti_col"], f["ti"], f["volt"], f["ammo"], f["bld"], f["spk"], f["mine"], f["bar"], f["core_hp"],
            o["conn"], o["harv"], o["ti_col"], o["ti"], o["volt"], o["ammo"], o["bld"], o["spk"], o["mine"], o["bar"], o["core_hp"]))


def main():
    out = []
    for nid, fname, mid, n in GAMES:
        g = analyse(nid, fname, mid, n)
        if g is not None:
            report(g)
            out.append(g)
    json.dump(out, open(os.path.join(HERE, "read_s1p.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
