"""Per-game, per-side mechanism metrics for the top-7 study.

Usage: python3 -I experiments/2026-11-29-top7-study/extract.py > experiments/2026-11-29-top7-study/sides.jsonl
Reads games_index.jsonl (fetch.py); every game is re-checked by common.blocked() before its replay is opened.
One output row per (game, side) for sides that are a top-7 team or us.  Definitions:
  half s  = (d_own - d_enemy) / D, Manhattan to the core centres, D = core-to-core Manhattan; s > 0.25 = enemy half.
  conn_ti = Ti harvesters whose tile reaches the own core in graphfeat.flow_graph (state after that round).
  spike class at birth: own_core (r2 <= 64 to own core tile), enemy_core (r2 <= 64 to enemy core tile),
          on_enemy (Chebyshev <= 1 of an enemy belt/harvester alive then), guard (Chebyshev <= 2 of an own belt/harvester), other.
  kill cause of an enemy entity: the damage in its death round (or the round before): spike = a spike of ours within
          Chebyshev 1 fired that round; turret = one of our gunner/sentinel fired at its tile; builder = our builder attacked its tile.
Standard library only."""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import ROOT, TOP7, US, blocked  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402

CHECK = (50, 100, 150, 200, 300, 400, 600, 800)
SERIES = tuple(range(10, 401, 10))
BELTS = ("conveyor", "splitter")
TUR = ("gunner", "sentinel", "launcher")


def CORE_ADJ(st, t, p):
    ct = st.core_tiles(t)
    return any((p[0] + dx, p[1] + dy) in ct for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))


def recover(series):
    """drops of connected Ti harvesters in the 10-round series up to r400 and rounds until the previous level is back."""
    drops, rec, peak = 0, [], 0
    i = 0
    while i < len(series):
        r, v = series[i]
        if i and v < series[i - 1][1]:
            drops += 1
            lvl = series[i - 1][1]
            j = next((j for j in range(i, len(series)) if series[j][1] >= lvl), None)
            rec.append(series[j][0] - series[i - 1][0] if j is not None else None)
        i += 1
    return drops, rec


def oth(t):
    return "B" if t == "A" else "A"


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def core_tiles(c):
    return [(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)]


def r2_core(p, ct):
    return min((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 for q in ct)


def analyze(path):
    D = decode.decode(path, True)
    h = D["header"]
    rows = h["rows"]
    env = lambda x, y: rows[y][x] if 0 <= y < len(rows) and 0 <= x < len(rows[y]) else "1"  # noqa: E731
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    cc = {t: (cores[t][0] + 0.5, cores[t][1] + 0.5) for t in cores}
    ctiles = {t: core_tiles(cores[t]) for t in cores}
    Dcc = abs(cc["A"][0] - cc["B"][0]) + abs(cc["A"][1] - cc["B"][1]) or 1

    def side_s(p, t):
        o = oth(t)
        do = abs(p[0] - cc[t][0]) + abs(p[1] - cc[t][1])
        de = abs(p[0] - cc[o][0]) + abs(p[1] - cc[o][1])
        return (do - de) / Dcc

    life = D["lifetimes"]
    rd = D["rounds"]
    N = len(rd)
    ev = D["events"]
    # per-round indexes
    fires = {}
    for e in ev:
        if e[1] == "fire":
            fires.setdefault(e[0], []).append(e)
    attacks = {}
    for e in ev:
        if e[1] == "attack":
            attacks.setdefault(e[0], []).append(e)
    dmg_by_id = {}
    for e in ev:
        if e[1] == "damage":
            dmg_by_id.setdefault(e[2], []).append(e)
    spike_tiles = {(l["x"], l["y"]): l for l in life if l["kind"] == "spike"}

    def cause(l):
        """who killed entity l (team of l = victim)."""
        if l["died"] is None:
            return None
        killer = oth(l["team"])
        for e in reversed(dmg_by_id.get(l["id"], [])):
            if e[0] not in (l["died"], l["died"] - 1):
                continue
            r, x, y = e[0], e[5], e[6]
            for f in fires.get(r, []):
                if f[2] != killer:
                    continue
                if f[3] == "spike" and cheb((f[4], f[5]), (x, y)) <= 1:
                    return "spike"
                if f[3] in ("gunner", "sentinel") and (f[6], f[7]) == (x, y):
                    return "turret"
            for a in attacks.get(r, []):
                if a[3] == killer and (a[6], a[7]) == (x, y):
                    return "builder"
            return "other_dmg"
        return "no_dmg"

    # states at checkpoints
    flow = {}
    want = {min(c, N - 1) for c in CHECK + SERIES}
    ser = {"A": [], "B": []}
    prot = {}
    for st in G.iter_states(path):
        if st.r in want:
            for t in "AB":
                ff, conn = G.flow_features(st, t)
                ser[t].append((st.r, sum(1 for p in conn if st.env(*p) == G.ORE_TI)))
                if st.r == min(200, N - 1):
                    g0 = G.flow_graph(st, t)
                    reach = G._reach_core(g0)
                    dl = [p for p, k in g0["nodes"].items() if k in BELTS and p in reach]
                    near = {}
                    for p in dl:
                        for dx in (-1, 0, 1):
                            for dy in (-1, 0, 1):
                                b = st.bld.get((p[0] + dx, p[1] + dy))
                                if b is not None and b["team"] == t and b["kind"] in ("barrier", "spike", "gunner", "sentinel", "launcher"):
                                    near[(b["x"], b["y"])] = b["kind"]
                    entries = set()
                    for ch in ff["chains"]:
                        for e in ch["entries"]:
                            entries.add(tuple(e))
                    core_adj = sum(1 for p in conn if CORE_ADJ(st, t, p))
                    prot[t] = {"deliv_belts": len(dl), "guards_near_deliv": dict(Counter(near.values())),
                               "core_entries": len(entries), "core_adj_harv": core_adj}
                ti = [p for p in conn if st.env(*p) == G.ORE_TI]
                flow[(st.r, t)] = {"conn_ti": len(ti), "conn": ff["connected"], "harv": ff["harvesters"],
                                   "n_chains": ff["n_chains"], "deliv": ff["delivering_tiles"], "belts": ff["belts_total"],
                                   "max_chain_tiles": max(ff["tiles_per_chain"] or [0]),
                                   "cut_tiles": len(ff["cuts"]), "top_cut_w": ff["cuts"][0]["weight"] if ff["cuts"] else 0}
        if st.r >= max(want):
            break
    for t in "AB":
        ser[t] = sorted(set(ser[t]))
    out = {}
    for t in "AB":
        o = oth(t)
        mine = [l for l in life if l["team"] == t]
        theirs = [l for l in life if l["team"] == o]
        g = lambda k, f, T=t: rd[min(k, N - 1)][T][f]  # noqa: E731
        m = {}
        bots = sorted([l for l in mine if l["kind"] == "builder_bot"], key=lambda l: l["born"])
        m["bot_spawn_r"] = [l["born"] for l in bots[:10]]
        m["bots_at"] = {k: sum(1 for l in bots if l["born"] <= k and (l["died"] is None or l["died"] > k)) for k in (25, 50, 100, 200)}
        m["bots_lost_150"] = sum(1 for l in bots if l["died"] is not None and l["died"] <= 150)
        m["bots_lost_300"] = sum(1 for l in bots if l["died"] is not None and l["died"] <= 300)
        hv = [l for l in mine if l["kind"] == "harvester"]
        for l in hv:
            l["_ore"] = "Ti" if env(l["x"], l["y"]) == "2" else ("V" if env(l["x"], l["y"]) == "4" else "?")
        tih = sorted([l for l in hv if l["_ore"] == "Ti"], key=lambda l: l["born"])
        vh = sorted([l for l in hv if l["_ore"] == "V"], key=lambda l: l["born"])
        m["first_ti_harv_r"] = tih[0]["born"] if tih else None
        m["first_v_harv_r"] = vh[0]["born"] if vh else None
        m["ti_harv_born_r"] = [l["born"] for l in tih[:8]]
        alive = lambda L, k: sum(1 for l in L if l["born"] <= k and (l["died"] is None or l["died"] > k))  # noqa: E731
        m["ti_harv_at"] = {k: alive(tih, k) for k in CHECK}
        m["v_harv_at"] = {k: alive(vh, k) for k in CHECK}
        m["ti_harv_built"] = len(tih)
        m["ti_harv_lost"] = sum(1 for l in tih if l["died"] is not None and l["died"] < N - 1)
        e_harv_tiles = {}
        for q in theirs:
            if q["kind"] == "harvester":
                e_harv_tiles.setdefault((q["x"], q["y"]), q["born"])
        hs_all = [(l, side_s((l["x"], l["y"]), t)) for l in tih]
        m["harv_zone"] = {"own": sum(1 for l, s_ in hs_all if s_ < -0.25), "mid": sum(1 for l, s_ in hs_all if -0.25 <= s_ <= 0.25),
                          "enemy": sum(1 for l, s_ in hs_all if s_ > 0.25)}
        m["harv_zone_rounds"] = {z: sum(((l["died"] if l["died"] is not None else N) - l["born"]) for l, s_ in hs_all
                                        if (z == "own" and s_ < -0.25) or (z == "mid" and -0.25 <= s_ <= 0.25) or (z == "enemy" and s_ > 0.25))
                                 for z in ("own", "mid", "enemy")}
        m["first_nonown_harv_r"] = min([l["born"] for l, s_ in hs_all if s_ >= -0.25], default=None)
        m["harv_retaken"] = sum(1 for l in tih if (l["x"], l["y"]) in e_harv_tiles and e_harv_tiles[(l["x"], l["y"])] < l["born"])
        m["harv_s_by200"] = sorted(round(side_s((l["x"], l["y"]), t), 2) for l in tih if l["born"] <= 200)
        m["harv_core_dist_by200"] = sorted(round(abs(l["x"] - cc[t][0]) + abs(l["y"] - cc[t][1]), 1) for l in tih if l["born"] <= 200)
        m["ti_coll_at"] = {k: g(k, "titanium_collected") for k in (50, 100, 150, 200, 300, 400, 600, 800)}
        m["ti_coll_end"] = g(N - 1, "titanium_collected")
        m["ti_bank_at"] = {k: g(k, "titanium") for k in (50, 100, 200, 400)}
        m["volt_coll_end"] = g(N - 1, "voltium_collected")
        m["first_volt_r"] = next((x["r"] for x in rd if x[t]["voltium_collected"] > 0), None)
        m["ammo_max"] = max(x[t]["ammo"] for x in rd)
        m["flow"] = {k: flow.get((min(k, N - 1), t)) for k in CHECK}
        m["conn_ti_series"] = [v for r, v in ser[t] if r in SERIES]
        dr, rc = recover([x for x in ser[t] if x[0] in SERIES])
        m["conn_drops_400"] = dr
        m["conn_recover"] = rc
        m["prot200"] = prot.get(t)
        # buildings
        built = Counter(l["kind"] for l in mine)
        m["built"] = dict(built)
        m["first_builds"] = [[l["born"], l["kind"]] for l in sorted([l for l in mine if l["kind"] not in ("builder_bot", "core")],
                                                                    key=lambda l: (l["born"], l["id"]))[:15]]
        # spikes
        sp = sorted([l for l in mine if l["kind"] == "spike"], key=lambda l: l["born"])

        def klass(l, kind):
            p = (l["x"], l["y"])
            r = l["born"]
            if r2_core(p, ctiles[t]) <= 64:
                return "own_core"
            if r2_core(p, ctiles[o]) <= 64:
                return "enemy_core"
            live_e = [q for q in theirs if q["kind"] in BELTS + ("harvester",) and q["born"] <= r and (q["died"] is None or q["died"] > r)]
            if any(cheb(p, (q["x"], q["y"])) <= 1 for q in live_e):
                return "on_enemy"
            live_o = [q for q in mine if q["kind"] in BELTS + ("harvester",) and q["born"] <= r and (q["died"] is None or q["died"] > r)]
            if any(cheb(p, (q["x"], q["y"])) <= 2 for q in live_o):
                return "guard"
            return "other"
        m["spikes_built"] = len(sp)
        m["spikes_by"] = {k: sum(1 for l in sp if l["born"] <= k) for k in (100, 200, 400)}
        m["spike_first_r"] = sp[0]["born"] if sp else None
        m["spike_class"] = dict(Counter(klass(l, "spike") for l in sp))
        m["spike_class_by200"] = dict(Counter(klass(l, "spike") for l in sp if l["born"] <= 200))
        m["spike_s_mean"] = round(sum(side_s((l["x"], l["y"]), t) for l in sp) / len(sp), 2) if sp else None
        m["spike_life_med"] = sorted(((l["died"] if l["died"] is not None else N) - l["born"]) for l in sp)[len(sp) // 2] if sp else None
        # turrets
        for kind in TUR:
            L = sorted([l for l in mine if l["kind"] == kind], key=lambda l: l["born"])
            m[kind] = {"n": len(L), "first_r": L[0]["born"] if L else None,
                       "class": dict(Counter(klass(l, kind) for l in L)),
                       "by200": sum(1 for l in L if l["born"] <= 200)}
        m["shots"] = Counter(f[3] for r in fires for f in fires[r] if f[2] == t)
        m["barriers"] = built.get("barrier", 0)
        m["mines"] = built.get("mine", 0)
        # what this side killed
        kills = Counter()
        kills150 = Counter()
        for l in theirs:
            if l["died"] is None or l["kind"] == "core" or l["died"] >= N - 1:
                continue
            c = cause(l)
            grp = "bot" if l["kind"] == "builder_bot" else ("belt" if l["kind"] in BELTS else
                                                            ("harv" if l["kind"] == "harvester" else "other"))
            if c in ("spike", "turret", "builder"):
                kills[c + "_" + grp] += 1
                if l["died"] <= 150:
                    kills150[c + "_" + grp] += 1
        m["kills"] = dict(kills)
        m["kills150"] = dict(kills150)
        # raids
        bot_paths = [l for l in bots]
        first_enemy_half = None
        for l in bot_paths:
            for r, x, y in l.get("path", []):
                if side_s((x, y), t) > 0.25:
                    first_enemy_half = r if first_enemy_half is None else min(first_enemy_half, r)
                    break
        m["first_bot_enemy_half_r"] = first_enemy_half
        m["first_builder_attack_r"] = next((e[0] for e in ev if e[1] == "attack" and e[3] == t), None)
        m["builder_attacks"] = sum(1 for e in ev if e[1] == "attack" and e[3] == t)
        m["first_dmg_enemy_core_r"] = next((x["r"] for x in rd if x[o]["core_hp"] < 500), None)
        m["enemy_core_hp_min"] = min(x[o]["core_hp"] for x in rd)
        out[t] = m
    return D["result"], N, out


def main():
    idx = [json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl"))]
    for g in idx:
        if not g.get("replay") or not os.path.isfile(g["replay"]):
            continue
        if blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
            continue
        try:
            res, N, sides = analyze(g["replay"])
        except Exception as e:  # noqa: BLE001
            sys.stderr.write("FAIL %s_%s %s\n" % (g["match_id"], g["game"], e))
            continue
        if res["winner"] != g["winner_side"] or res["turns"] != g["rounds"]:
            sys.stderr.write("MISMATCH %s_%s\n" % (g["match_id"], g["game"]))
            continue
        for t in "AB":
            me, op = g[t], g[oth(t)]
            if me["id"] not in TOP7 and me["id"] != US:
                continue
            row = {"gid": "%s_%s" % (g["match_id"], g["game"]), "map": g["map"], "seat": t,
                   "team": TOP7.get(me["id"], "us"), "v": me["v"], "opp": TOP7.get(op["id"], "us" if op["id"] == US else op["name"]),
                   "opp_v": op["v"], "won": res["winner"] == t, "cond": res["win_condition"], "rounds": N,
                   "completed_at": g["completed_at"]}
            row.update(sides[t])
            row["opp_ti_coll_at"] = sides[oth(t)]["ti_coll_at"]
            row["opp_flow150_conn_ti"] = (sides[oth(t)]["flow"][150] or {}).get("conn_ti")
            row["opp_ti_harv_at"] = sides[oth(t)]["ti_harv_at"]
            print(json.dumps(row, sort_keys=True))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
