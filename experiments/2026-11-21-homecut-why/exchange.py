#!/usr/bin/env python3
"""(b) Exchange accounting of the pressure on our home, per pressure type, over our version-5 band combat games
(set "band" only; every game through rr.open_game = tools/replay/holdout.py Holdout.why + graphfeat.refuse_holdout;
oresund excluded: our attack is off there). Definitions fixed before the first run (this docstring):

Rounds are replay rounds (decode.py: state after turns[0..r]). "line tile" (as experiments/2026-11-20-replay-reading/
detect.py): a conveyor/splitter of ours from which our core is reachable in the previous round's flow graph, or a
harvester of ours connected in the previous round. "home" = Chebyshev distance <= 8 from our core block. Only events
before our first FIRE round (whole game when FIRE never comes) are counted.

Pressure types (one episode each):
  HIT      enemy builder attacks (decode "attack", 2 Ti and 2 damage each: doc:1016, R-SCALE-03) on one line tile of
           ours; hits on the same tile with gaps <= 5 rounds are one episode.
  SPIKE    an enemy spike placed with a line tile of ours among its 8 neighbours (reach R-SPK-01, doc:1119).
  BARRIER  enemy barriers placed on the 12 ring tiles of our core block (Chebyshev 1; the 8 orthogonal ones are the
           entrance tiles, bots/v4d/comms.py entrance_tiles); one episode per game (all such barriers).
  SENTINEL an enemy sentinel that fires at a building of ours at home.
Per episode:
  enemy spend  HIT: hits x 2 Ti, builder-rounds = hits (one action per round, R-ACT-01), distinct attackers, the most
               attackers on the tile in one round. SPIKE / SENTINEL / BARRIER: base cost x the enemy's scale at
               placement (scale = 1 + increments of the enemy's standing entities, doc:1334/1395: belt/barrier/mine
               +1 %, harvester +5 %, launcher/spike +10 %, builder/gunner/sentinel +20 %) [모형: R-SCALE-01 is
               'ambiguous' about removals by the enemy]; sentinel shots x 10 ammo (doc:1090).
  our loss     our entities removed after damage from this pressure (HIT: the tile; SPIKE: tiles hit by that spike's
               fire; SENTINEL: tiles hit by its fire): count, base value (judge.BASE_COST), connected harvesters lost
               at the kill (conn(r-1) - conn(r)), rounds until conn is back to conn(r-1) ("restore"; None = never
               before FIRE/end), and the 모형 income loss = drop x restore rounds x 2.5 per round (10 per 4 rounds,
               doc:1219) [upper bound: later kills overlap].
  answer room  at the episode's first round: whether an enemy unit of the episode is inside the vision of a unit of
               ours (builder r2 20 doc:958, core r2 36 from its footprint doc:897, gunner 13, sentinel 32, launcher
               26, spike 8: doc:1366-1370); the walking distance (cardinal steps, R-MOV-01, over bot-passable tiles
               doc:960-984, other bots ignored) of our nearest builder to a tile from which it can act on the target
               (HIT: heal the line tile, orthogonally adjacent, R-HEAL-01; SPIKE: attack the spike, orthogonally
               adjacent; BARRIER: attack a ring barrier); our Ti and ammo then; time available = kill round - first
               round (HIT) or rounds until the first loss (SPIKE / SENTINEL).
  sensing      (HIT, added after the branch runs) a builder of ours sees the hit tile (r2 20) at the first hit / in any
               round up to the kill; the core sees it (r2 36).
  our answer   inside the episode (first round .. kill/loss round, or + 20 rounds when nothing is lost): our heals on
               the target (HIT) or on any line tile next to the spike (SPIKE); our attacks on the spike / barriers /
               sentinel; our spike or gunner placed beside / on a line to it; our rebuild of the killed tile (a
               building of ours placed on it later, rounds until then).
Output: episodes.jsonl (one row per episode), printed by tables.py.
Usage: python3 -I experiments/2026-11-21-homecut-why/exchange.py"""
import json
import multiprocessing as mp
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-20-replay-reading"))
import rr  # noqa: E402

G = rr.G
decode = rr.decode
BELTS = ("conveyor", "splitter")
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}
VIS = {"builder_bot": 20, "gunner": 13, "sentinel": 32, "launcher": 26, "spike": 8}
N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
N8 = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))
RESTORE_CAP = 300


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def scale(st, team):
    return 1.0 + 0.01 * sum(INC.get(e["kind"], 0) for e in st.ents if e["team"] == team)


def seen_by(st, team, p):
    """Is tile p inside the vision of some unit of `team` in state st?"""
    for e in st.ents:
        if e["team"] != team:
            continue
        k = e["kind"]
        if k == "core":
            for dx in (0, 1):
                for dy in (0, 1):
                    if (p[0] - e["x"] - dx) ** 2 + (p[1] - e["y"] - dy) ** 2 <= 36:
                        return True
        elif k in VIS and (p[0] - e["x"]) ** 2 + (p[1] - e["y"]) ** 2 <= VIS[k]:
            return True
    return False


def walk_to(st, team, goals):
    """Fewest cardinal steps of a builder of `team` to any tile in goals (bot-passable tiles, other bots ignored)."""
    goals = set(goals)
    if not goals:
        return None
    starts = [(b["x"], b["y"]) for b in st.bots[team]]
    if not starts:
        return None
    dist = {s: 0 for s in starts}
    dq = deque(starts)
    while dq:
        u = dq.popleft()
        if u in goals:
            return dist[u]
        for dx, dy in N4:
            v = (u[0] + dx, u[1] + dy)
            if v not in dist and st.bot_passable(*v):
                dist[v] = dist[u] + 1
                dq.append(v)
    return None


def stand_n4(st, t):
    return [(t[0] + dx, t[1] + dy) for dx, dy in N4 if st.bot_passable(t[0] + dx, t[1] + dy)]


def restore(conn, r, fire):
    """Rounds after a kill at r until conn is back to conn[r-1] (None = not before fire/end or the cap)."""
    want = conn[r - 1]
    for k in range(r, min(len(conn), fire, r + RESTORE_CAP)):
        if conn[k] >= want:
            return k - r
    return None


def one(g):
    try:
        path = rr.open_game(g)
    except rr.Refused as e:
        return {"gid": g["gid"], "refused": str(e)}
    us, them = g["us"], rr.other(g["us"])
    s = rr.cached_series(g)
    ms = rr.milestones(s)
    fire = ms["fire"] if ms["fire"] is not None else 10 ** 9
    D = decode.decode(path)
    core = tuple(s["cores"][us])
    ring = set()
    for x in range(core[0] - 1, core[0] + 3):
        for y in range(core[1] - 1, core[1] + 3):
            if cheb_block((x, y), core) == 1:
                ring.add((x, y))
    ent = {(core[0], core[1] - 1), (core[0] + 1, core[1] - 1), (core[0] + 2, core[1]), (core[0] + 2, core[1] + 1),
           (core[0], core[1] + 2), (core[0] + 1, core[1] + 2), (core[0] - 1, core[1]), (core[0] - 1, core[1] + 1)}
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    rows = s["rows"]
    conn = [o["us"]["conn"] for o in rows]
    N = len(conn)
    states = {}
    line_at = {}           # round -> set of line tiles (from the previous round's graph)
    line_prev = set()
    hit_eps = {}           # tile -> open episode
    eps = []
    spikes = {}            # enemy spike id -> episode
    sentinels = {}         # enemy sentinel tile -> episode
    barrier = None
    killed_by = {}         # (our entity id) -> list of (round, means, src)
    dmg_prev = set()
    our_place = []         # (r, kind, x, y)
    our_heal = []          # (r, tx, ty)
    our_att = []           # (r, tx, ty)
    removes = []           # our removals after damage: (r, id, kind, x, y)
    for st in G.iter_states(path):
        r = st.r
        if r >= fire:
            break
        states[r] = st
        line_at[r] = line_prev
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "attack" and e[3] == them:
                t = (e[6], e[7])
                if t in line_prev:
                    ep = hit_eps.get(t)
                    if ep is None or r - ep["last"] > 5 or ep.get("closed"):
                        prev = states.get(r - 1, st)
                        b = prev.bld.get(t)
                        ep = {"type": "HIT", "tile": list(t), "first": r, "last": r, "hits": 0, "attackers": set(),
                              "per_round": {}, "kind": b["kind"] if b else None, "d_core": cheb_block(t, core),
                              "target_id": b["id"] if b else None}
                        hit_eps[t] = ep
                        eps.append(ep)
                    ep["last"] = r
                    ep["hits"] += 1
                    ep["attackers"].add(e[2])
                    ep["per_round"][r] = ep["per_round"].get(r, 0) + 1
                    ep.setdefault("att_pos", (e[4], e[5]))
            elif k == "attack" and e[3] == us:
                our_att.append((r, e[6], e[7]))
            elif k == "heal" and e[3] == us:
                our_heal.append((r, e[6], e[7]))
            elif k == "place":
                p = (e[5], e[6])
                if e[3] == us:
                    our_place.append((r, e[4], p[0], p[1]))
                elif e[4] == "spike":
                    nb = [q for q in line_prev if max(abs(q[0] - p[0]), abs(q[1] - p[1])) == 1]
                    if nb:
                        prev = states.get(r - 1, st)
                        ep = {"type": "SPIKE", "tile": list(p), "first": r, "id": e[2], "line_nbrs": len(nb),
                              "d_core": cheb_block(p, core), "cost": round(20 * scale(prev, them), 1), "nbrs": nb}
                        spikes[e[2]] = ep
                        eps.append(ep)
                elif e[4] == "barrier" and p in ring:
                    prev = states.get(r - 1, st)
                    if barrier is None:
                        barrier = {"type": "BARRIER", "first": r, "n": 0, "cost": 0.0, "on_entrance": 0, "tiles": []}
                        eps.append(barrier)
                    barrier["n"] += 1
                    barrier["cost"] += 3 * scale(prev, them)
                    barrier["on_entrance"] += 1 if p in ent else 0
                    barrier["tiles"].append([r, p[0], p[1], e[2]])
                elif e[4] == "sentinel":
                    sentinels.setdefault(p, {"type": "SENTINEL", "tile": list(p), "first": None, "placed": r, "shots": 0,
                                             "id": e[2], "cost": round(30 * scale(states.get(r - 1, st), them), 1)})
            elif k == "fire" and e[2] == them:
                src, t = (e[4], e[5]), (e[6], e[7])
                b = st.bld.get(t)
                if e[3] == "sentinel" and src in sentinels:
                    sp = sentinels[src]
                    if b is not None and b["team"] == us and cheb_block(t, core) <= 8:
                        if sp["first"] is None:
                            sp["first"] = r
                            eps.append(sp)
                        sp["shots"] += 1
                        if b["kind"] != "core":
                            killed_by.setdefault(b["id"], []).append((r, "sentinel", src))
                elif e[3] == "spike":
                    if b is not None and b["team"] == us:
                        for sid, sp in spikes.items():
                            if tuple(sp["tile"]) == src:
                                killed_by.setdefault(b["id"], []).append((r, "spike", sid))
            elif k == "remove" and e[3] == us and e[4] not in ("builder_bot", "core") and (e[2] in dmg or e[2] in dmg_prev):
                removes.append((r, e[2], e[4], e[5], e[6]))
        dmg_prev = dmg
        g_ = G.flow_graph(st, us)
        reach = G._reach_core(g_)
        line_prev = set(p for p, kk in g_["nodes"].items() if (kk in BELTS or kk == "harvester") and p in reach)
    last_r = max(states) if states else 0

    def loss_row(r, kind, x, y):
        drop = conn[r - 1] - conn[r] if r >= 1 else 0
        rs = restore(conn, r, fire) if drop > 0 else 0
        reb = next((pr - r for (pr, kk, px, py) in our_place if pr >= r and (px, py) == (x, y)), None)
        return {"r": r, "kind": kind, "tile": [x, y], "value": rr.BASE_COST.get(kind, 0), "drop": max(drop, 0),
                "restore": rs, "income_model": None if rs is None else max(drop, 0) * rs * 2.5,
                "rebuilt_after": reb}

    out = []
    for ep in eps:
        st0 = states.get(ep["first"])
        prev = states.get(ep["first"] - 1, st0)
        o = {"gid": g["gid"], "opponent": g["opponent"], "map": g["map"], "won": g["won"], "type": ep["type"],
             "first": ep["first"], "phase": rows[ep["first"]]["phase"], "our_ti": rows[ep["first"]]["us"]["ti"],
             "our_ammo": rows[ep["first"]]["us"]["ammo"], "our_scale": round(scale(prev, us), 2),
             "our_builders": len(prev.bots[us]), "conn_before": conn[ep["first"] - 1] if ep["first"] else conn[0],
             "milestones": ms}
        if ep["type"] == "HIT":
            t = tuple(ep["tile"])
            kill = next((x for x in removes if x[1] == ep["target_id"] and ep["first"] <= x[0] <= ep["last"] + 2), None)
            o.update({"tile": ep["tile"], "kind": ep["kind"], "d_core": ep["d_core"], "hits": ep["hits"],
                      "enemy_ti": 2 * ep["hits"], "attackers": len(ep["attackers"]),
                      "max_per_round": max(ep["per_round"].values()), "span": ep["last"] - ep["first"] + 1,
                      "killed": kill is not None})
            end = kill[0] if kill else min(ep["last"] + 20, last_r)
            o["seen"] = seen_by(prev, us, ep.get("att_pos", t))
            # who can see the damage on the tile itself (added after the branch runs: local_guard acts only on damage a
            # builder senses, bots/_judge/chainguard.py _damaged): a builder of ours with the tile within r2 20 (doc:958)
            # in the first round, or in any round up to the kill; the core (r2 36 from its footprint, doc:897)
            near_b = lambda S: any((t[0] - b["x"]) ** 2 + (t[1] - b["y"]) ** 2 <= 20 for b in S.bots[us])  # noqa: E731
            o["builder_sees_first"] = near_b(prev)
            o["builder_sees_before_kill"] = any(near_b(states[x]) for x in range(ep["first"], end + 1) if x in states)
            c0 = prev.core[us]
            o["core_sees"] = bool(c0) and any((t[0] - c0["x"] - dx) ** 2 + (t[1] - c0["y"] - dy) ** 2 <= 36
                                              for dx in (0, 1) for dy in (0, 1))
            o["walk"] = walk_to(prev, us, stand_n4(prev, t))
            o["time_avail"] = (kill[0] - ep["first"]) if kill else None
            o["heals"] = sum(1 for (hr, x, y) in our_heal if ep["first"] <= hr <= end and (x, y) == t)
            o["our_spikes_near"] = sum(1 for (pr, kk, x, y) in our_place if ep["first"] <= pr <= end and kk == "spike"
                                       and max(abs(x - t[0]), abs(y - t[1])) <= 2)
            o["loss"] = loss_row(kill[0], kill[2], kill[3], kill[4]) if kill else None
        elif ep["type"] == "SPIKE":
            p = tuple(ep["tile"])
            lost = [x for x in removes if x[1] in killed_by and any(m == "spike" and sid == ep["id"] and x[0] - 5 <= rr_ <= x[0]
                                                                    for (rr_, m, sid) in killed_by[x[1]])]
            first_loss = min((x[0] for x in lost), default=None)
            end = first_loss if first_loss is not None else min(ep["first"] + 20, last_r)
            died = next((x[0] for x in [e for e in D["events"] if e[1] == "remove" and e[2] == ep["id"]]), None)
            o.update({"tile": ep["tile"], "d_core": ep["d_core"], "line_nbrs": ep["line_nbrs"], "enemy_ti": ep["cost"],
                      "lost": len(lost), "lost_value": sum(rr.BASE_COST.get(x[2], 0) for x in lost),
                      "losses": [loss_row(x[0], x[2], x[3], x[4]) for x in lost], "spike_removed": died})
            o["seen"] = seen_by(prev, us, p)
            o["walk"] = walk_to(prev, us, stand_n4(prev, p))
            o["time_avail"] = (first_loss - ep["first"]) if first_loss is not None else None
            nb = set(ep["nbrs"])
            o["heals"] = sum(1 for (hr, x, y) in our_heal if ep["first"] <= hr <= end and (x, y) in nb)
            o["attacks"] = sum(1 for (ar, x, y) in our_att if ar >= ep["first"] and (x, y) == p)
            o["our_spike_beside"] = sum(1 for (pr, kk, x, y) in our_place if pr >= ep["first"] and kk == "spike"
                                        and max(abs(x - p[0]), abs(y - p[1])) == 1 and (died is None or pr <= died))
            o["our_gunner_on"] = sum(1 for (pr, kk, x, y) in our_place if pr >= ep["first"] and kk in ("gunner", "sentinel")
                                     and (x == p[0] or y == p[1] or abs(x - p[0]) == abs(y - p[1]))
                                     and max(abs(x - p[0]), abs(y - p[1])) <= 3 and (died is None or pr <= died))
        elif ep["type"] == "BARRIER":
            tiles = set((x, y) for (_, x, y, _) in ep["tiles"])
            o.update({"n": ep["n"], "enemy_ti": round(ep["cost"], 1), "on_entrance": ep["on_entrance"],
                      "last": max(x[0] for x in ep["tiles"])})
            o["seen"] = seen_by(prev, us, tuple(ep["tiles"][0][1:3]))
            o["walk"] = walk_to(prev, us, [q for t in tiles for q in stand_n4(prev, t)])
            o["our_attacks"] = sum(1 for (ar, x, y) in our_att if ar >= ep["first"] and (x, y) in tiles)
            bid = set(x[3] for x in ep["tiles"])
            o["barriers_removed"] = sum(1 for e in D["events"] if e[1] == "remove" and e[2] in bid and e[0] < fire)
            o["our_spike_touching"] = sum(1 for (pr, kk, x, y) in our_place if pr >= ep["first"] and kk == "spike"
                                          and any(max(abs(x - a), abs(y - b)) == 1 for (a, b) in tiles))
            mx = 0
            for r, st in states.items():
                if r >= ep["first"]:
                    mx = max(mx, sum(1 for t in ent if t in st.bld and st.bld[t]["team"] == them))
            o["entrance_max"] = mx
        else:
            p = tuple(ep["tile"])
            lost = [x for x in removes if x[1] in killed_by and any(m == "sentinel" and src == p and x[0] - 3 <= rr_ <= x[0]
                                                                    for (rr_, m, src) in killed_by[x[1]])]
            died = next((x[0] for x in [e for e in D["events"] if e[1] == "remove" and e[2] == ep["id"]]), None)
            o.update({"tile": ep["tile"], "d_core": cheb_block(p, core), "enemy_ti": ep["cost"], "shots": ep["shots"],
                      "enemy_ammo": 10 * ep["shots"], "lost": len(lost), "lost_value": sum(rr.BASE_COST.get(x[2], 0) for x in lost),
                      "losses": [loss_row(x[0], x[2], x[3], x[4]) for x in lost], "sentinel_removed": died})
            o["seen"] = seen_by(prev, us, p)
            o["walk"] = walk_to(prev, us, stand_n4(prev, p))
            o["attacks"] = sum(1 for (ar, x, y) in our_att if ar >= ep["first"] and (x, y) == p)
            o["our_gunner_on"] = sum(1 for (pr, kk, x, y) in our_place if pr >= ep["placed"] and kk in ("gunner", "sentinel", "spike")
                                     and max(abs(x - p[0]), abs(y - p[1])) <= 3 and (died is None or pr <= died))
        out.append(o)
    return {"gid": g["gid"], "episodes": out}


def main():
    games = [g for g in rr.band_games() if g["map"] != rr.ECO_MAP and not g["held_out"]]
    with mp.Pool(2) as pool:
        res = pool.map(one, games, chunksize=2)
    bad = [x for x in res if "refused" in x]
    n = 0
    with open(os.path.join(HERE, "episodes.jsonl"), "w") as fh:
        for x in res:
            for o in x.get("episodes", []):
                fh.write(json.dumps(o, sort_keys=True) + "\n")
                n += 1
    print("games %d, refused %d %s, episodes %d" % (len(games), len(bad), [b["refused"] for b in bad][:3], n))


if __name__ == "__main__":
    main()
