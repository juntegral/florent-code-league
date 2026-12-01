"""What Pantheon's offensive structures sit next to when placed (Pantheon open-map games) -> spikes.jsonl.
For each Pantheon spike/gunner/sentinel/launcher: round, tile, zone (Pantheon view), enemy buildings within
Chebyshev 1 (spike reach r^2=2) and within r^2<=13/32 at placement, nearest enemy ore tile distance, enemy-core distance,
whether the tile is a choke the enemy belt runs through (an enemy conveyor within Chebyshev 1). Also first enemy loss nearby."""
import collections, json, multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
from feats import dists, zone_of  # noqa: E402
R2 = {"spike": 2, "gunner": 13, "sentinel": 32, "launcher": 26}


def one(g):
    d = decode.decode(g["path"], True)
    P = "A" if g["A"] == "Pantheon" else "B"
    O = "B" if P == "A" else "A"
    rows = d["header"]["rows"]
    dist = {c["team"]: dists(rows, [(c["pos"][0] + a, c["pos"][1] + b) for a in (0, 1) for b in (0, 1)]) for c in d["header"]["cores"]}
    ore = [(x, y) for y, r in enumerate(rows) for x, ch in enumerate(r) if ch in "24"]
    L = d["lifetimes"]
    enemy_b = [l for l in L if l["team"] == O and l["kind"] not in ("builder_bot",)]
    out = []
    for l in L:
        if l["team"] != P or l["kind"] not in R2:
            continue
        r0, x, y = l["born"], l["x"], l["y"]
        live = [e for e in enemy_b if e["born"] <= r0 and (e["died"] is None or e["died"] > r0)]
        adj = collections.Counter(e["kind"] for e in live if max(abs(e["x"] - x), abs(e["y"] - y)) <= 1)
        rng = collections.Counter(e["kind"] for e in live if (e["x"] - x) ** 2 + (e["y"] - y) ** 2 <= R2[l["kind"]])
        out.append(dict(map=g["map"], mid=g["mid"], n=g["n"], opp=g[O], opp_us=g[O.lower() + "us"] if False else (g["Aus"] if O == "A" else g["Bus"]),
                        P=P, won=g["ws"] == P.lower(), kind=l["kind"], r=r0, x=x, y=y, died=l["died"],
                        zone=zone_of(dist[P], dist[O], (x, y)), d_enemy_core=dist[O].get((x, y)), d_own_core=dist[P].get((x, y)),
                        d_ore=min(max(abs(a - x), abs(b - y)) for a, b in ore), adj=dict(adj), inrange=dict(rng)))
    return out


if __name__ == "__main__":
    G = [g for g in json.load(open(os.path.join(HERE, "games.json"))) if g["path"] and "Pantheon" in (g["A"], g["B"])]
    with mp.Pool(4) as p, open(os.path.join(HERE, "spikes.jsonl"), "w") as o:
        for rows in p.imap_unordered(one, G, chunksize=4):
            for r in rows:
                o.write(json.dumps(r) + "\n")
    print(len(G), "games")
