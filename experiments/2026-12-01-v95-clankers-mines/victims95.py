"""Our builders killed by Clankers mines: who they were (spawn round, thrown or walking, rounds since the last throw,
last stdout lines of that builder) and what they did before (spikes / attacks of theirs in the enemy half).
  python3 -I victims95.py GAMES.json [N]    (GAMES.json as for mines95.py; the newest N games, default all)"""
import json
import os
import sys
from collections import Counter
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def analyze(g):
    gid, mapn, us, result, ver, path = g
    them = "B" if us == "A" else "A"
    rp = D.read_replay(path)
    ents = {}
    out = []
    lastout = {}
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = D._kind_of(e)
                if kind is None:
                    continue
                if e["id"] not in ents:
                    x, y = D._pos(e.get("position"))
                    ents[e["id"]] = {"team": D.team_name(e.get("team", 0)), "kind": kind, "x": x, "y": y, "r0": r,
                                     "thr": None, "spk": 0, "builds": 0}
                    if kind == "spike":
                        # credit the adjacent builder of the same team
                        for o in ents.values():
                            if o["kind"] == "builder_bot" and o["team"] == ents[e["id"]]["team"] and abs(o["x"] - x) + abs(o["y"] - y) == 1:
                                o["spk"] += 1
                                break
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                e = ents.get(m.get("id", 0))
                if e:
                    nx, ny = D._pos(m.get("to"))
                    if max(abs(nx - e["x"]), abs(ny - e["y"])) >= 2:
                        e["thr"] = r
                    e["x"], e["y"] = nx, ny
            elif "bot_output" in u:
                bo = u["bot_output"]
                s = bo.get("stdout") or ""
                if s:
                    lastout.setdefault(bo.get("id", 0), []).append((r, s.strip().replace("\n", " | ")[:160]))
                    lastout[bo.get("id", 0)] = lastout[bo.get("id", 0)][-3:]
            elif "mine_triggered" in u:
                mt = u["mine_triggered"]
                v = ents.get(mt.get("victim_id", 0))
                mn = ents.get(mt.get("mine_id", 0))
                if v and v["team"] == us:
                    out.append({"gid": gid, "map": mapn, "us": us, "ver": ver, "r": r, "pos": [v["x"], v["y"]], "born": v["r0"],
                                "thrown_r": v["thr"], "spikes_before": v["spk"], "mine_r": mn["r0"] if mn else None,
                                "last": lastout.get(v.get("id", mt.get("victim_id")), [])})
    for i, e in ents.items():
        e["id"] = i
    return out


def main():
    games = json.load(open(sys.argv[1]))
    if len(sys.argv) > 2:
        games = sorted(games, key=lambda g: (g[4], g[0]))[-int(sys.argv[2]):]
    with Pool(4) as p:
        res = [o for lst in p.map(analyze, games, chunksize=2) for o in lst]
    for o in res:
        print(json.dumps(o))
    print("victims", len(res), "thrown", sum(1 for o in res if o["thrown_r"] is not None),
          "spikes before death (median)", sorted(o["spikes_before"] for o in res)[len(res) // 2] if res else None,
          "rounds since throw", sorted(o["r"] - o["thrown_r"] for o in res if o["thrown_r"] is not None), file=sys.stderr)
    tags = Counter()
    for o in res:
        t = " ".join(s for _, s in o["last"])
        for k in ("raid", "race", "claim", "chain", "walk", "explore", "land", "ferry", "unspike"):
            if k in t:
                tags[k] += 1
    print("stdout tags", dict(tags), file=sys.stderr)


if __name__ == "__main__":
    main()
