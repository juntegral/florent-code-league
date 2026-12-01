"""How Clankers times its reactive mines (docs/build-v99-reactive-mines-2026-12-01.md, section 1).

Usage: python3 -I study99.py OUT.jsonl [N_GAMES]
Reads ops/scoreboard_rows.jsonl (opp Clankers, version >= 60, not held out) and the scout replay cache; for every Clankers
mine one JSON line: lay round, the trigger (victim, round), and for the victim (or, for an untriggered mine, the nearest
of our builders) at the lay round: Manhattan distance to the mine, its last move direction, whether the mine lies on its
straight heading (pos + k*dir), the rounds and moves it took to reach the tile, whether that walk was a shortest path,
rounds since it entered their half, whether it had been thrown. Standard library only; prints a summary."""
import json
import os
import sys
from collections import Counter, defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402

REPS = ["/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays",
        "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/top7/replays",
        "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays",
        "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"]  # the scout caches


def analyze(g):
    gid, mapn, us, path = g
    them = "B" if us == "A" else "A"
    try:
        rp = D.read_replay(path)
    except Exception:  # noqa: BLE001
        return []
    mp = rp.get("map", {})
    cen = {}
    for c in mp.get("cores", []):
        x, y = D._pos(c.get("position"))
        cen[D.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)

    def half(x, y):
        du = (x - cen[us][0]) ** 2 + (y - cen[us][1]) ** 2
        dt = (x - cen[them][0]) ** 2 + (y - cen[them][1]) ** 2
        return "us" if du < dt else "them"
    rows_ = [rr.get("tiles", []) for rr in mp.get("rows", [])]
    W, H = mp.get("width", 0), mp.get("height", 0)
    occ = {}   # tile -> (team, kind) of a building

    def exits(x, y, me):
        """Orthogonal neighbours a builder of team `me` could step onto (wall/pit: no; building: only conveyor/splitter)."""
        out = []
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if not (0 <= q[0] < W and 0 <= q[1] < H) or rows_[q[1]][q[0]] in (1, 5):
                continue
            b = occ.get(q)
            if b is None or b[1] in ("conveyor", "splitter"):
                out.append((q, b is None))
        return out
    ents, hist, thrown, enter = {}, defaultdict(list), {}, {}
    mines = {}
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = D._kind_of(e)
                if kind is None or kind == "core":
                    continue
                t = D.team_name(e.get("team", 0))
                x, y = D._pos(e.get("position"))
                if kind == "builder_bot" and (e["id"] not in ents or ents[e["id"]][2:] != (x, y)):
                    hist[e["id"]].append((r, x, y))   # a builder's step can come as a re-placement
                ents[e["id"]] = (t, kind, x, y)
                if kind != "builder_bot":
                    occ[(x, y)] = (t, kind, e["id"])
                if kind == "mine" and t == them and e["id"] not in mines:
                    mines[e["id"]] = {"x": x, "y": y, "r": r, "half": half(x, y), "exits": None, "snap": {
                        i: v for i, v in ents.items() if v[0] == us and v[1] == "builder_bot"}, "plc": [
                        i for i, v in ents.items() if v[0] == them and v[1] == "builder_bot" and abs(v[2] - x) + abs(v[3] - y) == 1]}
                    ex = {}
                    for i, v in mines[e["id"]]["snap"].items():
                        if abs(v[2] - x) + abs(v[3] - y) == 1:
                            occ.pop((x, y), None)
                            ee = exits(v[2], v[3], us)
                            occ[(x, y)] = (t, kind, e["id"])
                            ex[i] = (len(ee), sum(1 for q in ee if q[1]))
                    mines[e["id"]]["exits"] = ex
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                i = m.get("id", 0)
                if i in ents:
                    t, k, x0, y0 = ents[i]
                    nx, ny = D._pos(m.get("to"))
                    if max(abs(nx - x0), abs(ny - y0)) >= 2:
                        thrown[i] = r
                    ents[i] = (t, k, nx, ny)
                    hist[i].append((r, nx, ny))
                    if t == us and half(nx, ny) == "them" and i not in enter:
                        enter[i] = r
            elif "remove_entity" in u:
                e = ents.pop(u["remove_entity"].get("id", 0), None)
                if e and occ.get((e[2], e[3]), (0, 0, None))[2] == u["remove_entity"].get("id", 0):
                    del occ[(e[2], e[3])]
            elif "mine_triggered" in u:
                mt = u["mine_triggered"]
                if mt.get("mine_id") in mines:
                    mines[mt["mine_id"]]["trig"] = (r, mt.get("victim_id"))
    out = []
    for mid, m in mines.items():
        tr = m.get("trig")
        v = tr[1] if tr and m["snap"].get(tr[1]) else None
        if v is None:   # untriggered (or victim not ours): the nearest of our builders at the lay round
            c = sorted(m["snap"].items(), key=lambda kv: abs(kv[1][2] - m["x"]) + abs(kv[1][3] - m["y"]))
            v = c[0][0] if c else None
        o = {"gid": gid, "map": mapn, "r": m["r"], "half": m["half"], "trig": bool(tr),
             "kill_ours": bool(tr and m["snap"].get(tr[1])), "trig_dr": (tr[0] - m["r"]) if tr else None, "n_plc": len(m["plc"])}
        if v is not None:
            _, _, vx, vy = m["snap"][v]
            h = [p for p in hist[v] if p[0] <= m["r"]]
            o["d"] = abs(vx - m["x"]) + abs(vy - m["y"])
            o["exits"] = (m["exits"] or {}).get(v)   # (steppable neighbours, of them empty) incl. the mine tile
            if o["d"] == 1:
                # rank of the mine tile among the victim's 4 neighbours by distance to their core / our core (0 = nearest)
                nb = [(vx + 1, vy), (vx - 1, vy), (vx, vy + 1), (vx, vy - 1)]
                for nm, cc in (("rk_them", cen[them]), ("rk_us", cen[us])):
                    ds = sorted(nb, key=lambda q: (q[0] + 0.5 - cc[0]) ** 2 + (q[1] + 0.5 - cc[1]) ** 2)
                    o[nm] = ds.index((m["x"], m["y"]))
            mv = [(h[j][1] - h[j - 1][1], h[j][2] - h[j - 1][2], h[j][0]) for j in range(1, len(h))
                  if abs(h[j][1] - h[j - 1][1]) + abs(h[j][2] - h[j - 1][2]) == 1]
            o["moved_recent"] = bool(mv and m["r"] - mv[-1][2] <= 2)
            o["head"] = None
            if mv:
                dx, dy = mv[-1][0], mv[-1][1]
                o["head"] = any((vx + k * dx, vy + k * dy) == (m["x"], m["y"]) for k in range(1, 8))
                ddx, ddy = m["x"] - vx, m["y"] - vy
                o["ahead"] = ddx * dx + ddy * dy > 0
            o["thrown_ago"] = (m["r"] - thrown[v]) if v in thrown and thrown[v] <= m["r"] else None
            o["in_half"] = (m["r"] - enter[v]) if v in enter and enter[v] <= m["r"] else None
            if tr and o["kill_ours"]:
                path = [p for p in hist[v] if m["r"] <= p[0] <= tr[0]]
                o["moves_to"] = sum(1 for j in range(1, len(path)) if (path[j][1], path[j][2]) != (path[j - 1][1], path[j - 1][2]))
                o["shortest"] = o["moves_to"] == o["d"]
        out.append(o)
    return out


def main():
    ho = Holdout()
    games = []
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        o = json.loads(line)
        try:
            ver = int(str(o.get("version", 0)).lstrip("v"))
        except ValueError:
            continue
        if o.get("opp") != "Clankers" or ver < 60:
            continue
        p = [os.path.join(d, "%s_game_%s.replay26" % (o.get("match_id"), o.get("game"))) for d in REPS]
        p = ([q for q in p if os.path.exists(q)] or [""])[0]
        if os.path.exists(p) and not ho.why(o.get("match_id"), o.get("map"), o.get("opp_id")):
            games.append((o["gid"], o["map"], o["seat"], p))
    games = games[-int(sys.argv[2]):] if len(sys.argv) > 2 else games
    with Pool(3) as p:
        res = p.map(analyze, games, chunksize=4)
    rows = [x for lst in res for x in lst]
    with open(sys.argv[1], "w") as f:
        for x in rows:
            f.write(json.dumps(x) + "\n")
    k = [x for x in rows if x["kill_ours"]]
    print("games", len(games), "mines", len(rows), "their-half", sum(x["half"] == "them" for x in rows), "killed ours", len(k))

    def q(xs):
        xs = sorted(xs)
        return "n=%d p25=%s med=%s p75=%s" % (len(xs), xs[len(xs) // 4], xs[len(xs) // 2], xs[3 * len(xs) // 4]) if xs else "n=0"
    print("lay->trigger rounds", q([x["trig_dr"] for x in k]))
    print("Manhattan victim->mine at lay", sorted(Counter(x.get("d") for x in k).items(), key=lambda t: (t[0] is None, t[0] or 0)))
    print("moves victim made to reach it", sorted(Counter(x.get("moves_to") for x in k).items(), key=lambda t: (t[0] is None, t[0] or 0)))
    print("shortest walk", Counter(x.get("shortest") for x in k))
    print("on straight heading", Counter(x.get("head") for x in k), "ahead (dot>0)", Counter(x.get("ahead") for x in k))
    print("victim moved in last 2 rounds", Counter(x.get("moved_recent") for x in k))
    print("rounds since victim entered their half", q([x["in_half"] for x in k if x.get("in_half") is not None]))
    print("victim thrown: rounds since landing", q([x["thrown_ago"] for x in k if x.get("thrown_ago") is not None]),
          "not thrown", sum(1 for x in k if x.get("thrown_ago") is None))
    print("d=1 kills: (steppable exits, empty exits) of the victim's tile at lay",
          Counter(tuple(x["exits"]) for x in k if x.get("d") == 1 and x.get("exits")).most_common(12))
    print("d=1 untriggered: exits", Counter(tuple(x["exits"]) for x in rows if not x["kill_ours"] and x.get("d") == 1
                                         and x.get("exits")).most_common(8))
    print("d=1 kills: rank of the mine tile among the victim's 4 neighbours by distance to THEIR core (0 nearest)",
          sorted(Counter(x.get("rk_them") for x in k if x.get("d") == 1).items()),
          "to OUR core", sorted(Counter(x.get("rk_us") for x in k if x.get("d") == 1).items()))
    print("placers adjacent", Counter(x["n_plc"] for x in k))
    nk = [x for x in rows if not x["kill_ours"] and x["half"] == "them"]
    print("not killing ours, their half:", len(nk), "nearest ours Manhattan",
          sorted(Counter(x.get("d") for x in nk).items(), key=lambda t: (t[0] is None, t[0] or 0))[:10])


if __name__ == "__main__":
    main()
