#!/usr/bin/env python3
"""pkg2-count (count-first stage, no verdict): where does the harvester-count gap come from?
Per game and per side, at rounds 50/100/150 (state after round r, like graphfeat.iter_states):
  builders alive / built / lost by cause, builder spawn rounds
  harvesters alive / built / lost by cause (all and Ti-ore)
  Ti spent by category (MODEL: floor(base x scale), scale from the team's own builds minus removals,
     rules/register.jsonl R-SCALE-01 (team-wide factor), R-SCALE-04/05 (enemy kills lower it), R-DES-01 (destroy lowers it);
     base costs and per-build scale shares from docs/florent-docs.md:1366-1376 and :1334; attack 2 Ti R-SCALE-03, heal 1 Ti R-HEAL-01)
  Ti balance (decode rounds) and the model residual: balance = 500 + 10*floor(r/4) [R-PASS-01] + collected - spent
  builder action budget: builds by kind, moves, other actions, idle share (per builder-round)
  Ti ore tiles: own harvester / enemy harvester / other building / free, split by territory owner
     (nearest-presence BFS like graphfeat.frontier_features; "known/visible" is NOT computed)
Cause of a removal = the rule of tools/replay/losstag.py analyze().cause (copied, same order: mine, pit, spike, turret, builder, other,
self_removed = removed without damage in that round or the one before).
Games: lever3_selected.json (holdout / verdict / sealed filters ran in lever3_select.py); graphfeat.refuse_holdout is called again
before each decode, and the map is asserted not to be sealed / verdict.
Usage: python3 -I experiments/2026-11-26-pkg2-count/count_gap.py   (writes count_rows.jsonl.gz)"""
import gzip
import json
import os
import sys
from collections import deque
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402

ROUNDS = (50, 100, 150)
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]
BASE = {"builder_bot": 30, "harvester": 20, "conveyor": 3, "splitter": 6, "barrier": 3, "gunner": 20, "sentinel": 30,
        "launcher": 20, "spike": 20, "mine": 6}
SHARE = {"builder_bot": 20, "gunner": 20, "sentinel": 20, "harvester": 5, "launcher": 10, "spike": 10,
         "conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1}
CAT = {"builder_bot": "builder", "harvester": "harvester", "conveyor": "conveyor", "splitter": "conveyor",
       "barrier": "barrier", "gunner": "gunner", "sentinel": "sentinel", "launcher": "launcher", "spike": "spike",
       "mine": "mine"}
CATS = ("harvester", "conveyor", "barrier", "gunner", "sentinel", "spike", "launcher", "builder", "mine", "attack", "heal")
TURRET_FIRE = ("gunner", "sentinel")
CAUSES = ("mine", "pit", "spike", "turret", "builder", "other", "self_removed")


def other(t):
    return "B" if t == "A" else "A"


def analyze(path, header_rows):
    D = decode.decode(path, True)
    ev, rows, life = D["events"], D["rounds"], D["lifetimes"]
    N = len(rows)
    fires, attacks, dmg, mine_v, pit = {}, {}, set(), {}, set()
    for e in ev:
        k = e[1]
        if k == "fire" and e[2]:
            fires.setdefault(e[0], []).append((e[2], e[3], e[4], e[5], e[6], e[7]))
        elif k == "attack":
            attacks.setdefault(e[0], []).append((e[3], e[6], e[7]))
        elif k == "damage":
            dmg.add((e[0], e[2]))
        elif k == "mine":
            mine_v[e[3]] = e[0]
        elif k == "pit_fall":
            pit.add(e[2])

    def cause(r, i, team, x, y):
        mr = mine_v.get(i)
        if mr is not None and r - 1 <= mr <= r:
            return "mine"
        if i in pit:
            return "pit"
        hit = [rr for rr in (r, r - 1) if (rr, i) in dmg]
        if not hit:
            return "self_removed"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk == "spike" and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    return "spike"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk in TURRET_FIRE and (tx, ty) == (x, y):
                    return "turret"
        for rr in hit:
            for (at, tx, ty) in attacks.get(rr, []):
                if at != team and (tx, ty) == (x, y):
                    return "builder"
        return "other"

    def env(x, y):
        if not (0 <= x < D["header"]["width"] and 0 <= y < D["header"]["height"]):
            return None
        rw = header_rows[y] if y < len(header_rows) else ""
        return rw[x] if x < len(rw) else "0"

    # ---- cost model: walk events in replay order, per team scale (percent)
    scale = {"A": 100, "B": 100}
    spent_at = {t: [] for t in "AB"}        # list of (round, category, cost, kind)
    cat_acc = {t: {c: 0 for c in CATS} for t in "AB"}
    snaps = {t: {} for t in "AB"}           # round -> cumulative copy at end of that round
    counts_built = {t: {} for t in "AB"}
    cur_r = -1
    n_act = {t: {"attack": 0, "heal": 0} for t in "AB"}
    builds_by_kind_r = {t: [] for t in "AB"}   # (round, kind) of build placements (not builders)
    spawn_rounds = {t: [] for t in "AB"}
    removed = []   # (r, id, team, kind, x, y)
    for e in ev:
        r = e[0]
        if r != cur_r:
            for t in "AB":
                if cur_r >= 0:
                    snaps[t][cur_r] = dict(cat_acc[t])
            cur_r = r
        k = e[1]
        if k == "place":
            _, _, i, t, kind, x, y, hp = e
            if kind == "core":
                continue
            cost = (BASE[kind] * scale[t]) // 100
            scale[t] += SHARE[kind]
            cat_acc[t][CAT[kind]] += cost
            if kind == "builder_bot":
                spawn_rounds[t].append(r)
            else:
                builds_by_kind_r[t].append((r, kind))
        elif k == "remove":
            _, _, i, t, kind, x, y = e
            if kind != "core":
                scale[t] -= SHARE[kind]
            removed.append((r, i, t, kind, x, y))
        elif k == "attack":
            cat_acc[e[3]]["attack"] += 2
            n_act[e[3]]["attack"] += 1
        elif k == "heal":
            cat_acc[e[3]]["heal"] += 1
            n_act[e[3]]["heal"] += 1
    for t in "AB":
        snaps[t][cur_r] = dict(cat_acc[t])

    def spent_upto(t, r):
        # snapshot at the last event round <= r
        rr = [q for q in snaps[t] if q <= r]
        return dict(snaps[t][max(rr)]) if rr else {c: 0 for c in CATS}

    # ---- per-side results at checkpoints
    life_by_team = {t: [l for l in life if l["team"] == t and l["kind"] != "core"] for t in "AB"}
    # removals with cause by team/kind
    rem = {t: {"builder_bot": [], "harvester": []} for t in "AB"}
    for (r, i, t, kind, x, y) in removed:
        if kind in ("builder_bot", "harvester"):
            rem[t][kind].append((r, cause(r, i, t, x, y), x, y))
    # builder-round action budget: builds by kind from build_action events (one per build), moves from paths
    out = {}
    for t in "AB":
        res = {"R": {}}
        bots = [l for l in life_by_team[t] if l["kind"] == "builder_bot"]
        harvs = [l for l in life_by_team[t] if l["kind"] == "harvester"]
        res["spawn_rounds_first12"] = spawn_rounds[t][:12]
        for R in ROUNDS:
            if R >= N:
                continue
            x = {}
            # builders
            x["builders_alive"] = sum(1 for l in bots if l["born"] <= R and (l["died"] is None or l["died"] > R))
            x["builders_built"] = sum(1 for l in bots if l["born"] <= R)
            lost = {c: 0 for c in CAUSES}
            for (rr, c, _, _) in rem[t]["builder_bot"]:
                if rr <= R:
                    lost[c] += 1
            x["builders_lost"] = lost
            # harvesters
            hv_alive = [l for l in harvs if l["born"] <= R and (l["died"] is None or l["died"] > R)]
            x["harv_alive"] = len(hv_alive)
            x["harv_alive_ti"] = sum(1 for l in hv_alive if env(l["x"], l["y"]) == G.ORE_TI)
            x["harv_built"] = sum(1 for l in harvs if l["born"] <= R)
            x["harv_built_ti"] = sum(1 for l in harvs if l["born"] <= R and env(l["x"], l["y"]) == G.ORE_TI)
            hl = {c: 0 for c in CAUSES}
            for (rr, c, _, _) in rem[t]["harvester"]:
                if rr <= R:
                    hl[c] += 1
            x["harv_lost"] = hl
            # spend
            sp = spent_upto(t, R)
            x["spent"] = sp
            x["spent_total"] = sum(sp.values())
            rw = rows[R][t]
            x["balance"] = rw["titanium"]
            x["collected"] = rw["titanium_collected"]
            x["model_balance"] = 500 + 10 * (R // 4) + rw["titanium_collected"] - sum(sp.values())
            # builder-round budget up to R: builder-rounds from born+1 to min(died-1, R)
            br = 0
            moves = 0
            for l in bots:
                lo, hi = l["born"] + 1, min((l["died"] - 1) if l["died"] is not None else R, R)
                if hi >= lo:
                    br += hi - lo + 1
                moves += sum(1 for p in l.get("path", []) if lo <= p[0] <= R)
            bk = {}
            for (rr, kind) in builds_by_kind_r[t]:
                if rr <= R:
                    bk[kind] = bk.get(kind, 0) + 1
            x["builder_rounds"] = br
            x["moves"] = moves
            x["builds"] = bk
            x["attacks"] = sum(1 for e in ev if e[1] == "attack" and e[3] == t and e[0] <= R)
            x["heals"] = sum(1 for e in ev if e[1] == "heal" and e[3] == t and e[0] <= R)
            # distinct harvester tiles ever built by R; rebuilds on a tile that held a harvester of this side before;
            # self_removed harvesters whose tile gets a harvester of the same side again within 5 rounds
            seen, rebuilt = set(), 0
            for l in sorted((l for l in harvs if l["born"] <= R), key=lambda l: l["born"]):
                p = (l["x"], l["y"])
                if p in seen:
                    rebuilt += 1
                seen.add(p)
            x["harv_distinct_tiles"] = len(seen)
            x["harv_rebuilds"] = rebuilt
            x["harv_distinct_ti_tiles"] = sum(1 for p in seen if env(*p) == G.ORE_TI)
            sr, srb = 0, 0
            for (rr, c, hx, hy) in rem[t]["harvester"]:
                if rr <= R and c == "self_removed":
                    sr += 1
                    if any(l["born"] >= rr and l["born"] <= rr + 5 and (l["x"], l["y"]) == (hx, hy) for l in harvs):
                        srb += 1
            x["harv_selfrem"] = sr
            x["harv_selfrem_rebuilt5"] = srb
            res["R"][str(R)] = x
        out[t] = res
    # ---- ore tiles at checkpoints (territory by nearest presence)
    h = D["header"]
    ore = [(x, y) for y in range(h["height"]) for x in range(h["width"]) if env(x, y) == G.ORE_TI]
    for R in ROUNDS:
        if R >= N:
            continue
        bld = {}
        bots = {"A": [], "B": []}
        for l in life:
            if l["born"] <= R and (l["died"] is None or l["died"] > R):
                if l["kind"] == "builder_bot":
                    pos = (l["x"], l["y"])
                    for p in l.get("path", []):
                        if p[0] <= R:
                            pos = (p[1], p[2])
                        else:
                            break
                    bots[l["team"]].append(pos)
                elif l["kind"] == "core":
                    for dx in (0, 1):
                        for dy in (0, 1):
                            bld[(l["x"] + dx, l["y"] + dy)] = (l["team"], "core")
                else:
                    bld[(l["x"], l["y"])] = (l["team"], l["kind"])
        src = {"A": set(), "B": set()}
        for p, (tm, _) in bld.items():
            src[tm].add(p)
        for tm in "AB":
            src[tm].update(bots[tm])

        def walk(x, y):
            v = env(x, y)
            return v is not None and v not in (G.WALL, G.VOID)
        dist = {}
        for tm in "AB":
            d = {}
            dq = deque()
            for p in src[tm]:
                d[p] = 0
                dq.append(p)
            while dq:
                px, py = dq.popleft()
                dd = d[(px, py)] + 1
                for dx, dy in G.N4:
                    q = (px + dx, py + dy)
                    if q not in d and walk(*q):
                        d[q] = dd
                        dq.append(q)
            dist[tm] = d
        for t in "AB":
            o = other(t)
            c = {"ti_ore": len(ore), "own_harv": 0, "enemy_harv": 0, "other_bld": 0, "free": 0,
                 "free_own_terr": 0, "free_tie": 0, "free_enemy_terr": 0, "free_unreached": 0}
            for p in ore:
                b = bld.get(p)
                if b is not None:
                    if b[1] == "harvester":
                        c["own_harv" if b[0] == t else "enemy_harv"] += 1
                    else:
                        c["other_bld"] += 1
                    continue
                c["free"] += 1
                a, bb = dist[t].get(p), dist[o].get(p)
                if a is None and bb is None:
                    c["free_unreached"] += 1
                elif bb is None or (a is not None and a < bb):
                    c["free_own_terr"] += 1
                elif a is None or bb < a:
                    c["free_enemy_terr"] += 1
                else:
                    c["free_tie"] += 1
            out[t]["R"][str(R)]["ore"] = c
    return out


def process(sel):
    path, d = sel["path"], json.load(open(sel["feat"]))
    ids = {s: d["teams"][s]["team_id"] for s in ("A", "B")}
    for s in ("A", "B"):
        G.refuse_holdout(path, d["map"], ids[s])
    assert d["map"] not in {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
    D0 = decode.read_replay(path).get("map", {})
    header_rows = ["".join(str(t) for t in r.get("tiles", [])) for r in D0.get("rows", [])]
    res = analyze(path, header_rows)
    out = []
    for s, o in (("A", "B"), ("B", "A")):
        out.append({"group": sel["group"], "match_id": sel["match_id"], "game": sel["game"], "map": d["map"],
                    "side": s, "team_id": ids[s], "opp_name": d["teams"][o]["team_name"],
                    "version": d["teams"][s]["version"], "is_us": ids[s] == OUR, "won": d["winner_side"] == s,
                    "rounds": d["rounds"], "spawn_rounds_first12": res[s]["spawn_rounds_first12"], "R": res[s]["R"]})
    return out


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse_holdout: %s" % e, "sel": sel["match_id"]}
    except Exception as e:  # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e), "sel": sel["match_id"], "game": sel["game"]}


def main():
    sels = json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-lever-count", "lever3_selected.json")))
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if lim:
        sels = sels[:lim]
    n_err = 0
    with Pool(2) as pool, gzip.open(os.path.join(HERE, "count_rows.jsonl.gz"), "wt") as fh:
        for res in pool.imap_unordered(safe, sels, chunksize=8):
            if isinstance(res, dict):
                n_err += 1
                print("error:", res)
                continue
            for row in res:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
    print("games selected:", len(sels), "errors:", n_err)


if __name__ == "__main__":
    main()
