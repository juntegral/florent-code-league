#!/usr/bin/env python3
"""Every launcher throw in a set of replays, with who threw whom and what the landing tile was.

Usage: python3 -I throws.py PICKED_TXT INFO_DIR REPLAY_DIR OUT_JSONL
  PICKED_TXT  lines "match_id teamA teamB time" (team names with '_' for spaces)
  INFO_DIR    <match_id>.json from `fcode match info --json` (only games[].gameNumber/mapName are read)
  REPLAY_DIR  <match_id>_g<N>.replay26
One JSON row per throw, plus one row per game ("kind": "game") with map facts.

A throw = two consecutive positions of a builder bot's path (decode.py lifetimes) more than one tile apart
(builder bots walk one cardinal tile per round, docs/florent-docs.md:990). A throw of exactly one orthogonal tile
cannot be told from a step and is missed. Thrower = a launcher alive that round, adjacent (Chebyshev 1) to the
take-off tile and within r^2 26 of the landing tile (docs/florent-docs.md:1100). If launchers of both teams fit,
the row says "ambiguous".
"""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

PASS_BUILDINGS = {"conveyor", "splitter", "mine"}   # bot-passable buildings (docs/florent-docs.md:960-982; mines are walkable)
THROW_R2 = 26


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def d2(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def core_tiles(c):
    return [(c[0] + i, c[1] + j) for i in (0, 1) for j in (0, 1)]


def core_dist(p, c):
    """Chebyshev distance from p to the nearest tile of the 2x2 core whose top-left is c."""
    return min(cheb(p, t) for t in core_tiles(c))


def core_d2(p, c):
    return min(d2(p, t) for t in core_tiles(c))


def symmetries(rows, W, H):
    """Which symmetries the terrain has (ore and walls and voids)."""
    def at(x, y):
        return rows[y][x]
    out = []
    tests = {"rot180": lambda x, y: (W - 1 - x, H - 1 - y), "mirror_x": lambda x, y: (W - 1 - x, y),
             "mirror_y": lambda x, y: (x, H - 1 - y)}
    if W == H:
        tests["diag"] = lambda x, y: (y, x)
        tests["antidiag"] = lambda x, y: (W - 1 - y, H - 1 - x)
    for name, f in tests.items():
        if all(at(x, y) == at(*f(x, y)) for y in range(H) for x in range(W)):
            out.append(name)
    return out


def bfs(rows, W, H, srcs, blocked=frozenset()):
    dist = {}
    q = deque()
    for s in srcs:
        dist[s] = 0
        q.append(s)
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in dist and rows[ny][nx] not in "15" \
                    and (nx, ny) not in blocked:
                dist[(nx, ny)] = dist[(x, y)] + 1
                q.append((nx, ny))
    return dist


def pos_at(life, r):
    """Builder position at the end of round r (None if not alive)."""
    if life["born"] > r or (life["died"] is not None and life["died"] < r):
        return None
    p = (life["x"], life["y"])
    for rr, x, y in life.get("path", []):
        if rr > r:
            break
        p = (x, y)
    return p


def alive(life, r):
    return life["born"] <= r and (life["died"] is None or life["died"] >= r)


def analyse(path, mid, game, mapname, teams):
    d = D.decode(path, with_entities=True)
    h = d["header"]
    W, H, rows = h["width"], h["height"], h["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    other = {"A": "B", "B": "A"}
    ores = {"ti": [(x, y) for y in range(H) for x in range(W) if rows[y][x] == "2"],
            "vo": [(x, y) for y in range(H) for x in range(W) if rows[y][x] == "4"]}
    centre = ((W - 1) / 2, (H - 1) / 2)
    syms = symmetries(rows, W, H)
    core_block = {t: set(core_tiles(c)) for t, c in cores.items()}
    walk_to_core = {t: bfs(rows, W, H, [p for p in
                                         (( c[0] + i, c[1] + j) for i in (-1, 0, 1, 2) for j in (-1, 0, 1, 2))
                                         if 0 <= p[0] < W and 0 <= p[1] < H and p not in core_block[t]
                                         and rows[p[1]][p[0]] not in "15"],
                                blocked=frozenset(core_block["A"] | core_block["B"]))
                    for t, c in cores.items()}
    lifes = d["lifetimes"]
    by_id = {l["id"]: l for l in lifes}
    launchers = [l for l in lifes if l["kind"] == "launcher"]
    buildings = [l for l in lifes if l["kind"] not in ("builder_bot", "core")]
    builders = [l for l in lifes if l["kind"] == "builder_bot"]
    # spawn order per team
    order = {}
    for t in "AB":
        bs = sorted([l for l in builders if l["team"] == t], key=lambda l: (l["born"], l["id"]))
        for i, l in enumerate(bs):
            order[l["id"]] = i + 1
    # who built each building: a build_action of that team aimed at the tile in the birth round (or one before)
    acts = {}
    for e in d["events"]:
        if e[1] == "build_action":
            acts.setdefault((e[6], e[7]), []).append((e[0], e[2], e[3], (e[4], e[5])))
    builder_of = {}
    for l in buildings:
        c = [a for a in acts.get((l["x"], l["y"]), []) if a[2] == l["team"] and l["born"] - 1 <= a[0] <= l["born"]]
        if c:
            builder_of[l["id"]] = (c[-1][1], c[-1][3])
    mines_ev = {}
    for e in d["events"]:
        if e[1] == "mine":
            mines_ev.setdefault(e[3], []).append(e)
    falls = {e[2]: e[0] for e in d["events"] if e[1] == "pit_fall"}
    attacks = {}
    builds_by = {}
    for e in d["events"]:
        if e[1] == "attack":
            attacks.setdefault(e[2], []).append(e)
        elif e[1] == "build_action":
            builds_by.setdefault(e[2], []).append(e)
    removed_hp = {}
    for e in d["events"]:
        if e[1] == "remove":
            removed_hp[e[2]] = by_id.get(e[2], {}).get("hp_last")

    def occupied_buildings(r):
        occ = {}
        for l in buildings:
            if l["born"] <= r and (l["died"] is None or l["died"] > r):
                occ[(l["x"], l["y"])] = l
        return occ

    def candidates(lpos, r, mover_id, team):
        """Legal landing tiles for a throw from launcher lpos in round r (state at end of round r-1)."""
        occ = occupied_buildings(r - 1)
        bots = {pos_at(l, r - 1) for l in builders if l["id"] != mover_id and alive(l, r - 1)}
        out = []
        rad = 5
        for y in range(lpos[1] - rad, lpos[1] + rad + 1):
            for x in range(lpos[0] - rad, lpos[0] + rad + 1):
                if not (0 <= x < W and 0 <= y < H) or d2((x, y), lpos) > THROW_R2:
                    continue
                if rows[y][x] in "15" or (x, y) in core_block["A"] or (x, y) in core_block["B"]:
                    continue
                b = occ.get((x, y))
                if b and b["kind"] not in PASS_BUILDINGS:
                    continue
                if (x, y) in bots:
                    continue
                out.append((x, y))
        return out

    def nearest(p, kind):
        if not ores[kind]:
            return None, None
        o = min(ores[kind], key=lambda q: (cheb(p, q), d2(p, q)))
        return list(o), cheb(p, o)

    game_row = {"kind": "game", "match": mid, "game": game, "map": mapname, "W": W, "H": H, "sym": syms,
                "cores": {t: list(c) for t, c in cores.items()}, "teams": teams, "pit": h["pit"],
                "winner": d["result"].get("winner"), "turns": d["result"].get("turns") or len(d["rounds"])}
    rows_out = [game_row]
    throws_by_launcher = {}
    for b in builders:
        p = [(b["born"], b["x"], b["y"])] + [tuple(q) for q in b.get("path", [])]
        for (r0, x0, y0), (r1, x1, y1) in zip(p, p[1:]):
            if abs(x1 - x0) + abs(y1 - y0) <= 1:
                continue
            fr, to = (x0, y0), (x1, y1)
            cand_l = [l for l in launchers if alive(l, r1) and cheb((l["x"], l["y"]), fr) <= 1
                      and d2((l["x"], l["y"]), to) <= THROW_R2]
            tteams = sorted({l["team"] for l in cand_l})
            if not cand_l:
                thrower = None
                tteam = None
            elif len(tteams) > 1:
                thrower = None
                tteam = "ambiguous"
            else:
                tteam = tteams[0]
                # prefer the launcher not already used this round; else the oldest
                thrower = sorted(cand_l, key=lambda l: l["born"])[0]
            row = {"kind": "throw", "match": mid, "game": game, "map": mapname, "r": r1, "bot": b["id"],
                   "bot_team": b["team"], "bot_team_name": teams[b["team"]], "bot_born": b["born"],
                   "bot_order": order[b["id"]], "bot_died": b["died"], "from": list(fr), "to": list(to),
                   "thrower_team": tteam, "enemy": tteam in ("A", "B") and tteam != b["team"]}
            if thrower:
                lp = (thrower["x"], thrower["y"])
                tb = builder_of.get(thrower["id"])
                row.update({"launcher": thrower["id"], "launcher_pos": list(lp), "launcher_born": thrower["born"],
                            "launcher_died": thrower["died"], "launcher_removed_hp": removed_hp.get(thrower["id"]),
                            "launcher_builder": tb[0] if tb else None,
                            "launcher_builder_pos": list(tb[1]) if tb else None,
                            "launcher_builder_order": order.get(tb[0]) if tb else None,
                            "launcher_builder_born": by_id[tb[0]]["born"] if tb and tb[0] in by_id else None,
                            "launcher_core_dist": core_dist(lp, cores[tteam]),
                            "launcher_enemycore_dist": core_dist(lp, cores[other[tteam]]),
                            "throw_d2": d2(lp, to)})
                throws_by_launcher.setdefault(thrower["id"], []).append(row)
                row["self_launch"] = bool(tb) and tb[0] == b["id"]
                # where the launcher went among the builder's free orthogonal neighbours (state before it was built)
                if tb:
                    bp = tb[1]
                    occ0 = occupied_buildings(thrower["born"] - 1)
                    bots0 = {pos_at(l, thrower["born"] - 1) for l in builders if l["id"] != tb[0]}
                    opts = []
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        q = (bp[0] + dx, bp[1] + dy)
                        if 0 <= q[0] < W and 0 <= q[1] < H and rows[q[1]][q[0]] not in "15" \
                                and q not in core_block["A"] and q not in core_block["B"] \
                                and (q not in occ0 or occ0[q]["kind"] == "mine") and q not in bots0:
                            opts.append(q)
                    if lp not in opts:
                        opts.append(lp)
                    tm_ = thrower["team"]
                    rg = (W - 2 - cores[tm_][0], H - 2 - cores[tm_][1])
                    fm = lambda q: min(abs(q[0] - t[0]) + abs(q[1] - t[1]) for t in core_tiles(rg))  # noqa: E731
                    fw = lambda q: walk_to_core[other[tm_]].get(q, 999)  # noqa: E731
                    row["lpos_opts"] = len(opts)
                    row["lpos_rank_rot180_manh"] = [sum(1 for q in opts if fm(q) < fm(lp)), sum(1 for q in opts if fm(q) == fm(lp))]
                    row["lpos_rank_enemy_walk"] = [sum(1 for q in opts if fw(q) < fw(lp)), sum(1 for q in opts if fw(q) == fw(lp))]
                    row["lpos_rel_builder"] = [lp[0] - bp[0], lp[1] - bp[1]]
                # landing-choice features over all legal tiles
                cands = candidates(lp, r1, b["id"], b["team"])
                if to not in cands:
                    cands.append(to)
                my = b["team"]
                # enemy core guessed by point symmetry from our own core (what a bot can compute without scouting)
                rot_guess = (W - 2 - cores[my][0], H - 2 - cores[my][1])
                feats = {
                    "enemycore_d2": lambda q: core_d2(q, cores[other[my]]),
                    "enemycore_walk": lambda q: walk_to_core[other[my]].get(q, 999),
                    "centre_d2": lambda q: (q[0] - centre[0]) ** 2 + (q[1] - centre[1]) ** 2,
                    "neg_launcher_d2": lambda q: -d2(q, lp),
                    "neg_owncore_d2": lambda q: -core_d2(q, cores[my]),
                    "neg_owncore_walk": lambda q: -walk_to_core[my].get(q, 0),
                    "enemycore_manh": lambda q: min(abs(q[0] - t[0]) + abs(q[1] - t[1]) for t in core_tiles(cores[other[my]])),
                    "rot180core_manh": lambda q: min(abs(q[0] - t[0]) + abs(q[1] - t[1]) for t in core_tiles(rot_guess)),
                    "rot180core_d2": lambda q: core_d2(q, rot_guess),
                    "neg_enemycore_walk": lambda q: -walk_to_core[other[my]].get(q, 0),
                    "owncore_walk": lambda q: walk_to_core[my].get(q, 999),
                    "neg_enemycore_d2": lambda q: -core_d2(q, cores[other[my]]),
                    "ore_cheb": lambda q: min([cheb(q, o) for o in ores["ti"] + ores["vo"]] or [99]),
                    "volt_cheb": lambda q: min([cheb(q, o) for o in ores["vo"]] or [99]),
                }
                ranks = {}
                for k, f in feats.items():
                    v = f(to)
                    better = sum(1 for q in cands if f(q) < v)
                    tie = sum(1 for q in cands if f(q) == v)
                    ranks[k] = [better, tie, len(cands)]
                row["ranks"] = ranks
            # outcome
            row["landing_terrain"] = rows[to[1]][to[0]]
            row["to_owncore_dist"] = core_dist(to, cores[b["team"]])
            row["to_enemycore_dist"] = core_dist(to, cores[other[b["team"]]])
            row["from_owncore_dist"] = core_dist(fr, cores[b["team"]])
            row["from_enemycore_dist"] = core_dist(fr, cores[other[b["team"]]])
            row["to_owncore_walk"] = walk_to_core[b["team"]].get(to)
            row["from_owncore_walk"] = walk_to_core[b["team"]].get(fr)
            row["to_enemycore_walk"] = walk_to_core[other[b["team"]]].get(to)
            row["from_enemycore_walk"] = walk_to_core[other[b["team"]]].get(fr)
            row["centre_cheb_from"] = max(abs(fr[0] - centre[0]), abs(fr[1] - centre[1]))
            row["centre_cheb_to"] = max(abs(to[0] - centre[0]), abs(to[1] - centre[1]))
            row["near_ti"], row["near_ti_cheb"] = nearest(to, "ti")
            row["near_vo"], row["near_vo_cheb"] = nearest(to, "vo")
            mev = [e for e in mines_ev.get(b["id"], []) if e[0] == r1]
            row["mine_kill"] = bool(mev)
            if mev:
                mid_ = mev[0][2]
                ml = by_id.get(mid_)
                if ml:
                    mb = builder_of.get(mid_)
                    row["mine"] = {"id": mid_, "pos": [ml["x"], ml["y"]], "born": ml["born"], "team": ml["team"],
                                   "builder": mb[0] if mb else None, "builder_pos": list(mb[1]) if mb else None}
            row["attacks_before10"] = sum(1 for e in attacks.get(b["id"], []) if r1 - 10 <= e[0] <= r1)
            row["builds_before10"] = sum(1 for e in builds_by.get(b["id"], []) if r1 - 10 <= e[0] <= r1)
            row["pit_fall"] = falls.get(b["id"]) == r1
            row["died_within5"] = b["died"] is not None and b["died"] <= r1 + 5
            # enemy (relative to the thrown bot) turrets that reach the landing tile at that round
            occ = occupied_buildings(r1)
            sp = [list(q) for q, l in occ.items() if l["team"] != b["team"] and l["kind"] == "spike"
                  and cheb(q, to) <= 1]
            row["enemy_spikes_reach"] = sp
            row["enemy_mines_on_landing_alive"] = [l["id"] for q, l in occ.items() if q == to and l["kind"] == "mine"
                                                   and l["team"] != b["team"]]
            # arrival: first round of the bot's current stay within Chebyshev 1 of the thrower
            if thrower:
                lp = (thrower["x"], thrower["y"])
                arr = r1
                for rr in range(r1, max(b["born"], r1 - 60) - 1, -1):
                    q = pos_at(b, rr)
                    if q is None or cheb(q, lp) > 1:
                        break
                    arr = rr
                row["adjacent_since"] = arr
                near = None
                for rr in range(r1, max(b["born"], r1 - 60) - 1, -1):
                    q = pos_at(b, rr)
                    if q is None or cheb(q, lp) > 3:
                        break
                    near = rr
                row["within3_since"] = near
                row["bot_pos_at_launcher_birth"] = list(pos_at(b, thrower["born"])) if pos_at(b, thrower["born"]) else None
            rows_out.append(row)
    # launcher reuse
    for lid, rs in throws_by_launcher.items():
        for row in rs:
            row["launcher_n_throws"] = len(rs)
            row["launcher_n_own_throws"] = sum(1 for x in rs if not x["enemy"])
            row["launcher_n_enemy_throws"] = sum(1 for x in rs if x["enemy"])
    # per-round builder positions (end of round), for adjacency opportunities
    nr = len(d["rounds"])
    track = {}
    for b in builders:
        arr = [None] * nr
        p = (b["x"], b["y"])
        path_ = b.get("path", [])
        k = 0
        end = nr - 1 if b["died"] is None else min(nr - 1, b["died"] - 1)
        for r in range(b["born"], end + 1):
            while k < len(path_) and path_[k][0] <= r:
                p = (path_[k][1], path_[k][2])
                k += 1
            arr[r] = p
        track[b["id"]] = arr
    enemy_thrown = {}
    for lid, rs in throws_by_launcher.items():
        for row in rs:
            if row["enemy"]:
                enemy_thrown.setdefault(lid, set()).add((row["bot"], row["r"]))
    # launcher summary (all launchers, including never-used)
    for l in launchers:
        tb = builder_of.get(l["id"])
        lp = (l["x"], l["y"])
        opp_rounds = 0
        opp_bots = set()
        opp = {"mine": [0, 0], "nomine": [0, 0]}   # [opportunities, thrown next round]
        own_mines = [m for m in buildings if m["kind"] == "mine" and m["team"] == l["team"]
                     and d2((m["x"], m["y"]), lp) <= THROW_R2]
        thrown_set = enemy_thrown.get(l["id"], set())
        end = nr - 1 if l["died"] is None else min(nr - 1, l["died"])
        for r in range(l["born"] + 1, end + 1):
            adj = [b["id"] for b in builders if b["team"] != l["team"] and track[b["id"]][r - 1] is not None
                   and cheb(track[b["id"]][r - 1], lp) <= 1]
            if adj:
                opp_rounds += 1
                opp_bots.update(adj)
                has_mine = any(m["born"] <= r - 1 and (m["died"] is None or m["died"] >= r) for m in own_mines)
                for bid in adj:
                    k = "mine" if has_mine else "nomine"
                    opp[k][0] += 1
                    opp[k][1] += 1 if (bid, r) in thrown_set else 0
        rows_out.append({"kind": "launcher", "match": mid, "game": game, "map": mapname, "id": l["id"],
                         "team": l["team"], "team_name": teams[l["team"]], "pos": [l["x"], l["y"]], "born": l["born"],
                         "died": l["died"], "removed_hp": removed_hp.get(l["id"]),
                         "builder": tb[0] if tb else None, "builder_pos": list(tb[1]) if tb else None,
                         "builder_order": order.get(tb[0]) if tb else None,
                         "builder_born": by_id[tb[0]]["born"] if tb and tb[0] in by_id else None,
                         "core_dist": core_dist((l["x"], l["y"]), cores[l["team"]]),
                         "enemycore_dist": core_dist((l["x"], l["y"]), cores[other[l["team"]]]),
                         "n_throws": len(throws_by_launcher.get(l["id"], [])),
                         "n_own_throws": sum(1 for x in throws_by_launcher.get(l["id"], []) if not x["enemy"]),
                         "n_enemy_throws": len(enemy_thrown.get(l["id"], ())),
                         "enemy_adjacent_rounds": opp_rounds, "enemy_adjacent_bots": len(opp_bots), "opp": opp,
                         "near_ti": nearest((l["x"], l["y"]), "ti"), "near_vo": nearest((l["x"], l["y"]), "vo"),
                         "walls8": sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy)
                                       and 0 <= l["x"] + dx < W and 0 <= l["y"] + dy < H
                                       and rows[l["y"] + dy][l["x"] + dx] == "1")})
    # mines summary (for "is a mine near the launcher a habit?")
    for l in buildings:
        if l["kind"] == "mine":
            mb = builder_of.get(l["id"])
            rows_out.append({"kind": "mine", "match": mid, "game": game, "map": mapname, "id": l["id"],
                             "team": l["team"], "team_name": teams[l["team"]], "pos": [l["x"], l["y"]],
                             "born": l["born"], "died": l["died"],
                             "triggered": any(e[2] == l["id"] for ev in mines_ev.values() for e in ev),
                             "core_dist": core_dist((l["x"], l["y"]), cores[l["team"]]),
                             "builder": mb[0] if mb else None})
    return rows_out


def main():
    picked, info_dir, rep_dir, out = sys.argv[1:5]
    n = 0
    with open(out, "w") as fo:
        for line in open(picked):
            if not line.strip():
                continue
            mid, ta, tb = line.split()[:3]
            teams = {"A": ta.replace("_", " "), "B": tb.replace("_", " ")}
            ip = os.path.join(info_dir, mid + ".json")
            if not os.path.exists(ip):
                continue
            info = json.load(open(ip))
            maps = {g["gameNumber"]: g["mapName"] for g in info["games"]}
            for g in sorted(maps):
                p = os.path.join(rep_dir, "%s_g%d.replay26" % (mid, g))
                if not os.path.exists(p) or os.path.getsize(p) == 0:
                    continue
                try:
                    got = analyse(p, mid, g, maps[g], teams)
                except (IndexError, ValueError) as ex:   # truncated download
                    print("skip", os.path.basename(p), type(ex).__name__)
                    continue
                for row in got:
                    fo.write(json.dumps(row) + "\n")
                n += 1
    print("games", n)


if __name__ == "__main__":
    main()
