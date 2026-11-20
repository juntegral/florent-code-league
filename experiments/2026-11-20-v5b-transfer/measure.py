"""Per-game spike/economy/strike metrics for v3 (version 3) and v5b (version 6) games, server set "top5" and the local
spike_raider reference games. Reuses tools/replay/losstag.py (analyze) and tools/replay/graphfeat.py (series, every 5
rounds; refuse_holdout guard) and adds the spike placement / heal / spike-loss counts from tools/replay/decode.py events.

Usage:
  python3 -I experiments/2026-11-20-v5b-transfer/measure.py server REPLAY_DIR OUT.jsonl
  python3 -I experiments/2026-11-20-v5b-transfer/measure.py local LOCAL_GAMES.jsonl OUT.jsonl

Server games: only ops/challenges.jsonl rows with set "top5" and our_version_at_send 3 or 6 (the seven dissectable maps).
Rows of set top5_holdout are never read; graphfeat.refuse_holdout runs on every replay before it is opened.

Definitions (choices of this script, not game rules):
  near our core     Chebyshev distance from the tile to our 2x2 core block <= 4 (v5b config spike.home_r = 4,
                    bots/v5b/config.py:45); "wide" = <= 8.
  hc_like spike     our spike placed Chebyshev 1 from a live enemy spike or mine that is near our core or touches
                    (Chebyshev 1) one of our chain tiles: the placement rule of spikes.home_clear (bots/v5b/spikes.py:79-160).
  fw_like spike     not hc_like, and Chebyshev 1 from >= 2 enemy chain tiles (harvester, conveyor, splitter): the
                    placement rule of spikes.forward (bots/v5b/spikes.py:168-235, forward_min 2).
  other spike       the rest (v3's defend.py anti-turret spikes fall here or in hc_like when the turret is a spike).
  spike removal cause  as losstag.py cause(): damage in that round or the one before, and then an enemy spike within
                    Chebyshev 1 fired ("spike"), an enemy turret fired at the tile ("turret:<kind>"), an enemy builder
                    attacked the tile ("builder"), else "other"; no damage = "self_removed".
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat  # noqa: E402
import losstag  # noqa: E402

TOP5_MAPS = ("senja", "oresund", "fano", "dovre", "hallands", "tjorn", "heimaey")
CHAIN = ("harvester", "conveyor", "splitter")
TURRETS = ("gunner", "sentinel", "launcher", "spike")
HOME_R = 4
WIDE_R = 8
OURS = "meowsaurus"


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(x, y, c):
    return max(max(c[0] - x, 0, x - (c[0] + 1)), max(c[1] - y, 0, y - (c[1] + 1)))


def spike_events(path, us):
    D = decode.decode(path, False)
    ev = D["events"]
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    bld = {}              # (x, y) -> (team, kind, id) of the live non-builder building there
    pos_of = {}           # id -> (x, y, team, kind)
    fires, attacks, dmg = {}, {}, set()
    for e in ev:
        if e[1] == "fire" and e[2]:
            fires.setdefault(e[0], []).append((e[2], e[3], e[4], e[5], e[6], e[7]))
        elif e[1] == "attack":
            attacks.setdefault(e[0], []).append((e[3], e[6], e[7]))
        elif e[1] == "damage":
            dmg.add((e[0], e[2]))

    def cause(r, i, team, x, y):
        hit = [rr for rr in (r, r - 1) if (rr, i) in dmg]
        if not hit:
            return "self_removed"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk == "spike" and abs(fx - x) <= 1 and abs(fy - y) <= 1:
                    return "spike"
        for rr in hit:
            for (ft, fk, fx, fy, tx, ty) in fires.get(rr, []):
                if ft != team and fk in TURRETS and (tx, ty) == (x, y):
                    return "turret:" + fk
        for rr in hit:
            for (at, tx, ty) in attacks.get(rr, []):
                if at != team and (tx, ty) == (x, y):
                    return "builder"
        return "other"

    side = {}
    for t in "AB":
        side[t] = {"spikes_built": 0, "spike_first_round": None, "spike_class": {"hc_like": 0, "fw_like": 0, "other": 0},
                   "spikes_near_enemy_core": 0, "spikes_near_enemy_core_wide": 0, "spikes_touching_enemy_chain": 0,
                   "spike_tiles": [], "heals_total": 0, "heals_on_own_spike": 0,
                   "heals_on_own_spike_near_enemy_core": 0, "heals_on_own_spike_near_enemy_core_wide": 0,
                   "heals_on_own_core": 0, "heals_on_own_chain": 0,
                   "spikes_lost": {}, "spikes_alive_end": 0, "mines_built": 0, "turrets_built": {},
                   "builders_spawned": 0, "killed_by_my_spikes": {}}
    for e in ev:
        r, k = e[0], e[1]
        if k == "place":
            i, t, kind, x, y = e[2], e[3], e[4], e[5], e[6]
            s = side[t]
            if kind == "builder_bot":
                s["builders_spawned"] += 1
                continue
            if kind == "mine":
                s["mines_built"] += 1
            if kind in TURRETS:
                s["turrets_built"][kind] = s["turrets_built"].get(kind, 0) + 1
            if kind == "spike":
                en = other(t)
                s["spikes_built"] += 1
                if s["spike_first_round"] is None:
                    s["spike_first_round"] = r
                ce, cm = cores.get(en), cores.get(t)
                dn = cheb_block(x, y, ce) if ce else None
                if dn is not None and dn <= HOME_R:
                    s["spikes_near_enemy_core"] += 1
                if dn is not None and dn <= WIDE_R:
                    s["spikes_near_enemy_core_wide"] += 1
                nb = [bld.get((x + dx, y + dy)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
                n_en_chain = sum(1 for b in nb if b and b[0] == en and b[1] in CHAIN)
                if n_en_chain:
                    s["spikes_touching_enemy_chain"] += 1
                my_chain = {p for p, b in bld.items() if b[0] == t and b[1] in CHAIN}
                hc = False
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        b = bld.get((x + dx, y + dy))
                        if not (dx or dy) or not b or b[0] != en or b[1] not in ("spike", "mine"):
                            continue
                        tx, ty = x + dx, y + dy
                        near = cm is not None and cheb_block(tx, ty, cm) <= HOME_R
                        touch = any((tx + a, ty + c) in my_chain for a in (-1, 0, 1) for c in (-1, 0, 1))
                        if near or touch:
                            hc = True
                cls = "hc_like" if hc else ("fw_like" if n_en_chain >= 2 else "other")
                s["spike_class"][cls] += 1
                s["spike_tiles"].append([r, x, y, cls, dn, cheb_block(x, y, cm) if cm else None])
            bld[(x, y)] = (t, kind, i)
            pos_of[i] = (x, y, t, kind)
        elif k == "remove":
            i, t, kind, x, y = e[2], e[3], e[4], e[5], e[6]
            if kind == "builder_bot" or kind == "core":
                if kind == "builder_bot":
                    c = cause(r, i, t, x, y)
                    if c == "spike":
                        km = side[other(t)]["killed_by_my_spikes"]
                        km["builder_bot"] = km.get("builder_bot", 0) + 1
                continue
            c = cause(r, i, t, x, y)
            if kind == "spike":
                sl = side[t]["spikes_lost"]
                sl[c] = sl.get(c, 0) + 1
            if c == "spike":
                km = side[other(t)]["killed_by_my_spikes"]
                km[kind] = km.get(kind, 0) + 1
            if bld.get((x, y), (None, None, None))[2] == i:
                del bld[(x, y)]
        elif k == "heal":
            t, tx, ty = e[3], e[6], e[7]
            s = side[t]
            s["heals_total"] += 1
            b = bld.get((tx, ty))
            ce = cores.get(other(t))
            cm = cores.get(t)
            if cm and cheb_block(tx, ty, cm) == 0 and (tx - cm[0]) in (0, 1) and (ty - cm[1]) in (0, 1):
                s["heals_on_own_core"] += 1
            elif b and b[0] == t and b[1] == "spike":
                s["heals_on_own_spike"] += 1
                if ce and cheb_block(tx, ty, ce) <= HOME_R:
                    s["heals_on_own_spike_near_enemy_core"] += 1
                if ce and cheb_block(tx, ty, ce) <= WIDE_R:
                    s["heals_on_own_spike_near_enemy_core_wide"] += 1
            elif b and b[0] == t and b[1] in CHAIN:
                s["heals_on_own_chain"] += 1
    for (x, y), b in bld.items():
        if b[1] == "spike":
            side[b[0]]["spikes_alive_end"] += 1
    for t in "AB":
        side[t]["spike_tiles"] = side[t]["spike_tiles"][:80]
    return {"us": side[us], "them": side[other(us)], "turns": D["result"]["turns"], "winner": D["result"]["winner"],
            "win_condition": D["result"]["win_condition"]}


def at_round(rows, key, r):
    for row in rows:
        if row["r"] == r:
            return row[key]
    return None


def measure(job):
    path, us = job["replay"], job["us"]
    graphfeat.refuse_holdout(path)
    lt = losstag.analyze(path, us)["metrics"]
    gu = graphfeat.series(graphfeat.iter_states(path), us, 5)
    sp = spike_events(path, us)
    S = lt["sides"]
    st = lt["strike"] or {}
    out = dict(job)
    out.update({
        "won": lt["winner"] == us, "end_round": lt["end_round"], "win_condition": lt["win_condition"],
        "strike_go": st.get("go"), "strike_fire": st.get("fire"), "strike_mode": st.get("mode"),
        "comms_layout": lt["comms_layout"],
        "enemy_core_first_hit": lt["enemy_core_first_hit"], "our_core_first_hit": S["us"]["core_first_hit"],
        "enemy_core_hp_min": S["them"]["core_hp_min"], "our_core_hp_min": S["us"]["core_hp_min"],
        "ti": {nm: {r: S[nm]["ti_collected"][r] for r in ("100", "200")} for nm in ("us", "them")},
        "ended_before": lt["ended_before"],
        "builders_lost": {nm: S[nm]["builders_lost"] for nm in ("us", "them")},
        "killed_by_spike_losstag": {nm: S[nm]["killed_by_spike"] for nm in ("us", "them")},
        "conn": {"us": {r: at_round(gu["rows"], "conn", r) for r in (100, 200)},
                 "them": {r: at_round(gu["rows"], "them_conn", r) for r in (100, 200)}},
        "graph_firsts": gu["firsts"],
        "series": [[row["r"], row["conn"], row["them_conn"], row["cut_cov_spike"], row["harv_cov"], row["ring_cov"]]
                   for row in gu["rows"]],
        "spikes": sp,
    })
    return out


def server_jobs(rdir):
    jobs = []
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "challenges.jsonl"))]
    run_no = {}
    for r in rows:
        if r.get("set") != "top5" or r.get("our_version_at_send") not in (3, 6):
            continue
        if sorted(r["maps"]) != sorted(TOP5_MAPS):
            raise SystemExit("unexpected map list in %s" % r["match_id"])
        v = r["our_version_at_send"]
        run_no[(v, r["team"])] = run_no.get((v, r["team"]), 0) + 1
        info = json.load(open(os.path.join(ROOT, "ops", "cache", "match_info", r["match_id"] + ".json")))
        m = info["match"]
        us = "A" if m["teamAName"] == OURS else "B"
        if m["team%sVersion" % us] != v:
            raise SystemExit("version mismatch in %s" % r["match_id"])
        for g in info["games"]:
            if g["mapName"] not in TOP5_MAPS:
                raise SystemExit("map outside top5 in %s" % r["match_id"])
            p = os.path.join(rdir, "%s_game_%d.replay26" % (r["match_id"], g["gameNumber"]))
            won = g.get("winnerSide") == us.lower()
            jobs.append({"src": "server", "version": v, "run": run_no[(v, r["team"])], "opponent": r["team"],
                         "pin_match": r["pin_match"], "match_id": r["match_id"], "game": g["gameNumber"],
                         "map": g["mapName"], "map_seed": g.get("mapSeed"), "us": us, "replay": p,
                         "server_won": won, "server_turns": g.get("turnsPlayed")})
    return jobs


def local_jobs(path):
    jobs = []
    for l in open(path):
        o = json.loads(l)
        if o["exit"] != 0 or o["result"] is None:
            continue
        g = o["game"]
        jobs.append({"src": "local", "version": 6 if o["bot"] == "bots/v5b" else 3, "bot": o["bot"],
                     "opponent": "spike_raider", "map": g["map"], "seed": g["seed"], "us": o["us"],
                     "replay": o["replay"], "run": 1})
    return jobs


def main():
    mode, src, out = sys.argv[1:4]
    jobs = server_jobs(src) if mode == "server" else local_jobs(src)
    missing = [j["replay"] for j in jobs if not os.path.isfile(j["replay"])]
    if missing:
        raise SystemExit("missing replays: %d, e.g. %s" % (len(missing), missing[0]))
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(measure, jobs))
    with open(out, "w") as f:
        for r in res:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print("measured %d games -> %s" % (len(res), out))


if __name__ == "__main__":
    main()
