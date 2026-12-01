"""Clankers mine/spike placement census from server replays (docs/build-v95-clankers-mines-2026-12-01.md).

Usage: python3 -I mines95.py GAMES.json OUT.jsonl
GAMES.json: [[gid, map, our_seat, result, version, replay_path], ...] (Clankers games; held-out games removed here).
One JSON line per enemy mine/spike: tile, round, placer (thrown or walked), context at placement (our half / their
half, distance to our core, ore under/adjacent, our belts/harvesters adjacent, our builder stood on the tile in the
40 rounds before, landing tile of our thrown builders, passable orthogonal neighbours), fate (triggered: victim
kind/team/round; removed: round; alive at end), our builder steps onto it while alive.  Plus one 'game' line per game.
Standard library only."""
import json
import os
import sys
from collections import defaultdict
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402

BELTS = ("conveyor", "splitter")
N8 = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
N4 = [(0, -1), (-1, 0), (1, 0), (0, 1)]


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def analyze(g):
    gid, mapn, us, result, ver, path = g
    them = "B" if us == "A" else "A"
    rp = D.read_replay(path)
    mp = rp.get("map", {})
    W, H = mp.get("width", 0), mp.get("height", 0)
    rows = [r.get("tiles", []) for r in mp.get("rows", [])]

    def env(x, y):
        try:
            return rows[y][x]
        except IndexError:
            return 0
    cen = {}
    for c in mp.get("cores", []):
        x, y = D._pos(c.get("position"))
        cen[D.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)

    def half(x, y):
        du = (x - cen[us][0]) ** 2 + (y - cen[us][1]) ** 2
        dt = (x - cen[them][0]) ** 2 + (y - cen[them][1]) ** 2
        return "us" if du < dt else ("them" if du > dt else "mid")

    def passable(x, y):
        return 0 <= x < W and 0 <= y < H and env(x, y) not in (1, 5)
    ents = {}
    occ = {}
    walked = defaultdict(list)
    landed = set()
    recs = {}
    fired = {}
    our_dead = []
    nT = len(rp.get("turns", []))
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = D._kind_of(e)
                if kind is None or kind == "core":
                    continue
                t = D.team_name(e.get("team", 0))
                x, y = D._pos(e.get("position"))
                new = e["id"] not in ents
                old = ents.get(e["id"], {})
                ents[e["id"]] = {"team": t, "kind": kind, "x": x, "y": y, "r0": old.get("r0", r), "thrown": old.get("thrown", False),
                                 "hp": e.get("hp", 0)}
                if kind != "builder_bot":
                    occ[(x, y)] = e["id"]
                elif t == us:
                    walked[(x, y)].append(r)
                if new and t == them and kind in ("mine", "spike"):
                    nb = [ents[occ[(x + dx, y + dy)]] for dx, dy in N8
                          if (x + dx, y + dy) in occ and occ[(x + dx, y + dy)] in ents]
                    placer = None
                    for o in ents.values():
                        if o["kind"] == "builder_bot" and o["team"] == them and abs(o["x"] - x) + abs(o["y"] - y) == 1:
                            placer = o
                            break
                    recs[e["id"]] = {
                        "gid": gid, "map": mapn, "us": us, "ver": ver, "res": result, "kind": kind, "id": e["id"],
                        "x": x, "y": y, "r": r, "half": half(x, y),
                        "d_our": round(max(abs(x + 0.5 - cen[us][0]), abs(y + 0.5 - cen[us][1])), 1),
                        "d_their": round(max(abs(x + 0.5 - cen[them][0]), abs(y + 0.5 - cen[them][1])), 1),
                        "env": env(x, y),
                        "ore_adj": sum(1 for dx, dy in N8 if 0 <= x + dx < W and 0 <= y + dy < H and env(x + dx, y + dy) in (2, 4)),
                        "our_belt_adj": sum(1 for o in nb if o["team"] == us and o["kind"] in BELTS),
                        "our_harv_adj": sum(1 for o in nb if o["team"] == us and o["kind"] == "harvester"),
                        "our_any_adj": sum(1 for o in nb if o["team"] == us),
                        "their_harv_adj": sum(1 for o in nb if o["team"] == them and o["kind"] == "harvester"),
                        "their_belt_adj": sum(1 for o in nb if o["team"] == them and o["kind"] in BELTS),
                        "walked40": sum(1 for q in walked.get((x, y), []) if r - 40 <= q <= r),
                        "walked_ever": len(walked.get((x, y), [])),
                        "landing": (x, y) in landed,
                        "pass4": sum(1 for dx, dy in N4 if passable(x + dx, y + dy)),
                        "placer_thrown": placer.get("thrown", False) if placer else None,
                        "placer_born": placer["r0"] if placer else None,
                        "fate": "alive", "fate_r": None, "victim": None, "kills": {}, "first_kill_r": None}
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                e = ents.get(m.get("id", 0))
                if e:
                    nx, ny = D._pos(m.get("to"))
                    if cheb((e["x"], e["y"]), (nx, ny)) >= 2:
                        e["thrown"] = True
                        if e["team"] == us:
                            landed.add((nx, ny))
                    e["x"], e["y"] = nx, ny
                    if e["team"] == us:
                        walked[(nx, ny)].append(r)
            elif "update_hp" in u:
                h = u["update_hp"]
                e = ents.get(h.get("id", 0))
                if e:
                    e["hp"] += h.get("delta", 0)
            elif "fire_turret" in u:
                fx, fy = D._pos(u["fire_turret"].get("from"))
                i = occ.get((fx, fy))
                if i in recs and recs[i]["kind"] == "spike":
                    fired[(fx, fy)] = r
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                if e and e["team"] == us and e["kind"] != "core" and e["hp"] <= 0:
                    for dx, dy in N8:
                        j = occ.get((e["x"] + dx, e["y"] + dy))
                        if j in recs and recs[j]["kind"] == "spike" and fired.get((e["x"] + dx, e["y"] + dy)) == r:
                            k = recs[j]["kills"]
                            k[e["kind"]] = k.get(e["kind"], 0) + 1
                            if recs[j]["first_kill_r"] is None:
                                recs[j]["first_kill_r"] = r
                            break
                if e and e["kind"] != "builder_bot" and occ.get((e["x"], e["y"])) == i:
                    del occ[(e["x"], e["y"])]
                if i in recs and recs[i]["fate"] == "alive":
                    recs[i]["fate"] = "removed"
                    recs[i]["fate_r"] = r
            elif "mine_triggered" in u:
                mt = u["mine_triggered"]
                mid, vid = mt.get("mine_id", 0), mt.get("victim_id", 0)
                v = ents.get(vid)
                if mid in recs:
                    recs[mid]["fate"] = "triggered"
                    recs[mid]["fate_r"] = r
                    recs[mid]["victim"] = (v["team"] + ":" + v["kind"] + (":thrown" if v.get("thrown") else "")) if v else None
                if v and v["team"] == us:
                    our_dead.append(r)
    out = list(recs.values())
    out.append({"gid": gid, "map": mapn, "us": us, "ver": ver, "res": result, "kind": "game", "rounds": nT,
                "our_bb_killed_by_mine": len(our_dead), "mine_kill_rounds": our_dead,
                "n_mines": sum(1 for o in recs.values() if o["kind"] == "mine"),
                "n_spikes": sum(1 for o in recs.values() if o["kind"] == "spike")})
    return out


def main():
    games = json.load(open(sys.argv[1]))
    ho = Holdout()
    rows = {}
    for line in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl")):
        o = json.loads(line)
        rows[o["gid"]] = o
    keep = [g for g in games if not ho.why(rows.get(g[0], {}).get("match_id"), g[1], rows.get(g[0], {}).get("opp_id"))]
    print("games", len(games), "kept", len(keep), file=sys.stderr)
    with Pool(8) as p:
        res = p.map(analyze, keep, chunksize=4)
    with open(sys.argv[2], "w") as f:
        for lst in res:
            for o in lst:
                f.write(json.dumps(o) + "\n")


if __name__ == "__main__":
    main()
