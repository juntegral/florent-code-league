#!/usr/bin/env python3
"""Round-by-round reading of the falsifier candidates found by scenes_server.py in version-11 games (the H1 third shots
and the D1 'again' pairs), before any of them is called a miss (docs/selection-argument-3.md 7; scene definitions in
scenes_server.py). Prints what the replay holds around each candidate; the judgement is written in verdict.md.

  python3 -I experiments/2026-11-22-v12-server/inspect_hits.py > experiments/2026-11-22-v12-server/inspect_hits.txt

H1: for rounds s-3 .. s+4 of a third shot (s = first of the three rounds): shots of our gunner at the target, every HP
update of the building on the target tile (round, delta, HP after), heals on that tile (team, healer id), enemy builders
on the tile, the building's id.
D1: for each 'again' pair: all spikes of ours placed beside that enemy spike (round, tile, id, removal), the enemy
spike's HP updates and heals, our builders within Chebyshev 1 of the build tile in the build round (the possible
builders), the home alert tile carried in our store slot 11 and the responder number of slot 0 (bits 29-31, 7 = none)
for rounds r-25 .. r+3 of each placement, and enemy turrets (gunner/sentinel/launcher) within Chebyshev 2 of the build
tile that are alive in the build round (a defend target there would explain a spike from another path)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scenes_server as S  # noqa: E402
lr = S.lr
rr = S.rr
decode = rr.decode


def slot(path, us, k):
    rp = decode.read_replay(path)
    key = "a" if us == "A" else "b"
    out = []
    cur = None
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            if "update_players" in u:
                p = u["update_players"].get("players", {}).get(key)
                if p and p.get("communication") and len(p["communication"]) > k:
                    cur = p["communication"][k] & 0xFFFFFFFF
        out.append(cur)
    return out


def main():
    print("$ python3 -I experiments/2026-11-22-v12-server/inspect_hits.py")
    rows = [json.loads(l) for l in open(os.path.join(HERE, "scenes_v11.jsonl"))]
    for row in rows:
        hv = row["h1_viol"]
        ag = [d for d in row["d1"] if d["again"]]
        if not hv and not ag:
            continue
        g = row
        path = rr.open_game(g)
        G = lr.read(path)
        us = g["us"]
        them = "B" if us == "A" else "A"
        print("\n#### %s %s %s seat %s (won %s)" % (g["gid"], g["opponent"], g["map"], us, g["won"]))
        for v in hv:
            s, gun, t = v[0], tuple(v[1]), tuple(v[2])
            print("H1 third shot: gunner %s target %s kind %s HP end s-1 %s, end s+1 %s (s = r%d)" % (gun, t, v[3], v[4], v[5], s))
            ids = [i for i, e in G["ents"].items() if (e["x"], e["y"]) == t and e["kind"] != "builder_bot"]
            for i in ids:
                e = G["ents"][i]
                print("   building id %s %s team %s born %s died %s max %s" % (i, e["kind"], e["team"], e["born"], e["died"], e["max_hp"]))
                print("   HP updates: %s" % [x for x in G["hp"].get(i, []) if s - 4 <= x[0] <= s + 5])
            print("   our gunner shots at it: %s" % [f[0] for f in G["fires"] if f[1] == us and (f[3], f[4]) == gun and (f[5], f[6]) == t and s - 6 <= f[0] <= s + 8])
            print("   other fire at the tile: %s" % [(f[0], f[1], f[2], (f[3], f[4])) for f in G["fires"] if (f[5], f[6]) == t and (f[3], f[4]) != gun and s - 4 <= f[0] <= s + 5])
            print("   heals on the tile: %s" % [(h[0], h[2], h[1]) for h in G["heals"] if (h[3], h[4]) == t and s - 4 <= h[0] <= s + 5])
            bots = [i for i, e in G["ents"].items() if e["kind"] == "builder_bot"]
            for r in range(s - 2, s + 4):
                on = [(i, G["ents"][i]["team"]) for i in bots if lr.alive(G["ents"][i], r) and lr.bot_at(G, i, r) == t]
                print("   r%d builders on the tile at round end: %s" % (r, on))
        if ag:
            sq = slot(path, us, 11)
            hd = slot(path, us, 0)
            for d in ag:
                t = tuple(d["enemy"])
                print("D1 again: enemy spike %s (id %s)" % (t, d["enemy_id"]))
                es = G["ents"][d["enemy_id"]]
                print("   enemy spike born %s died %s; HP updates %s" % (es["born"], es["died"], G["hp"].get(d["enemy_id"], [])[:40]))
                print("   enemy heals on it: %s" % [h[0] for h in G["heals"] if h[2] == them and (h[3], h[4]) == t][:40])
                mine = [(i, e) for i, e in G["ents"].items() if e["team"] == us and e["kind"] == "spike" and lr.cheb1((e["x"], e["y"]), t)
                        and e["born"] >= es["born"] and (es["died"] is None or e["born"] < es["died"])]
                for i, e in sorted(mine, key=lambda x: x[1]["born"]):
                    r = e["born"]
                    gt = (e["x"], e["y"])
                    bs = [(b, lr.bot_at(G, b, r)) for b, f in G["ents"].items() if f["team"] == us and f["kind"] == "builder_bot"
                          and lr.alive(f, r) and lr.bot_at(G, b, r) is not None and max(abs(lr.bot_at(G, b, r)[0] - gt[0]), abs(lr.bot_at(G, b, r)[1] - gt[1])) <= 1]
                    tur = [(f["kind"], (f["x"], f["y"]), f["born"], f["died"]) for f in G["ents"].values() if f["team"] == them and f["kind"] in ("gunner", "sentinel", "launcher")
                           and lr.alive(f, r) and max(abs(f["x"] - gt[0]), abs(f["y"] - gt[1])) <= 2]
                    print("   our spike id %s at %s born r%s died %s | our builders within 1 at r%d: %s | enemy turrets within 2: %s" % (
                        i, gt, r, e["died"], r, bs, tur))
                    print("     our heals on it: %s" % [h[0] for h in G["heals"] if h[2] == us and (h[3], h[4]) == gt and r <= h[0] <= r + 20])
                    al = []
                    for q in range(max(0, r - 25), min(len(sq), r + 4)):
                        v = sq[q]
                        a = None if v is None or not (v >> 31) & 1 else ((v >> 19) & 63, (v >> 25) & 63)
                        h = hd[q]
                        resp = None if h is None else (h >> 29) & 7
                        cls = None if h is None else (h >> 27) & 3
                        al.append("r%d:%s/%s/%s" % (q, a, resp, cls))
                    print("     alert tile / responder / cls by round: %s" % " ".join(al))
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
