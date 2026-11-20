#!/usr/bin/env python3
"""S3's two conditions (predictions.md, "S3의 두 조건") per game of the OFF arm (bots/v9/c_report_off.py = v4d) in c_off.jsonl,
from its kept replay (tools/replay/graphfeat.py state, flow, cut and threat logic; local games only, no held-out data).

  contact r_c  first round an enemy spike / gunner / sentinel reach (graphfeat.threat_cover) covers one of our cut tiles
               (graphfeat.flow_features cuts), or an enemy builder stands orthogonally next to one
  (a)          at r_c: max cut weight >= 2 and max >= 1.5 x mean cut weight
  kill         first round >= r_c in which a conveyor / splitter / harvester of ours is removed after taking damage in
               that round or the one before
  reaction     at r_c: fewest builder steps (graphfeat bot_passable) from any of our builders to a passable tile
               orthogonally next to the heaviest contacted cut tile
  (b)          kill exists and reaction > kill - r_c
  class        both / neither / one / none (no contact)
  python3 -I experiments/2026-11-20-v9-local/s3cond.py > experiments/2026-11-20-v9-local/s3cond.txt   (writes s3cond.jsonl)"""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402

OFF = "bots/v9/c_report_off.py"
CHAIN = ("conveyor", "splitter", "harvester")
N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))


def classify(path, us):
    them = G.other(us)
    D = decode.decode(path)
    dmg = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[2], set()).add(e[0])
    kills = sorted(e[0] for e in D["events"] if e[1] == "remove" and e[3] == us and e[4] in CHAIN
                   and (e[0] in dmg.get(e[2], ()) or e[0] - 1 in dmg.get(e[2], ())))
    for st in G.iter_states(path):
        mine = [p for p, b in st.bld.items() if b["team"] == us and b["kind"] in CHAIN]
        if not mine:
            continue
        cov = G.threat_cover(st, them)
        foes = set((b["x"], b["y"]) for b in st.bots[them])
        adjfoe = set((x + dx, y + dy) for (x, y) in foes for dx, dy in N4)
        if not any(p in cov or p in adjfoe for p in mine):
            continue                       # cheap pre-check: nothing of ours is touched or covered
        flow, _ = G.flow_features(st, us)
        cuts = flow["cuts"]
        hit = [c for c in cuts if (c["x"], c["y"]) in cov or (c["x"], c["y"]) in adjfoe]
        if not hit:
            continue
        r = st.r
        ws = [c["weight"] for c in cuts]
        wmax = max(ws)
        wmean = sum(ws) / float(len(ws))
        a = wmax >= 2 and wmax >= 1.5 * wmean
        T = max(hit, key=lambda c: (c["weight"], -abs(c["x"]) - abs(c["y"])))
        tgt = [(T["x"] + dx, T["y"] + dy) for dx, dy in N4 if st.bot_passable(T["x"] + dx, T["y"] + dy)]
        src = [(b["x"], b["y"]) for b in st.bots[us]]
        reaction = None
        if tgt and src:
            dist = G._bfs(st, src, st.bot_passable)
            ds = [dist[p] for p in tgt if p in dist]
            reaction = min(ds) if ds else None
        kill = next((k for k in kills if k >= r), None)
        c2k = None if kill is None else kill - r
        b = kill is not None and reaction is not None and reaction > c2k
        cls = "both" if (a and b) else ("neither" if not (a or b) else "one")
        return {"contact": r, "wmax": wmax, "wmean": round(wmean, 2), "n_cuts": len(ws), "a": a, "hit_weight": T["weight"],
                "kill": kill, "c2k": c2k, "reaction": reaction, "b": b, "class": cls}
    return {"contact": None, "a": False, "b": False, "class": "none"}


def one(row):
    us = "A" if row["a"] == OFF else "B"
    opp = row["b"] if us == "A" else row["a"]
    out = {"opp": opp, "map": row["map"], "seat": us, "seed": row["seed"]}
    try:
        out.update(classify(row["replay_path"], us))
    except Exception as e:  # noqa: BLE001
        out["error"] = "%s: %s" % (type(e).__name__, str(e)[:120])
    return out


def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "c_off.jsonl"))]
    rows = [r for r in rows if r.get("replay_path")]
    print("$ python3 -I experiments/2026-11-20-v9-local/s3cond.py   (%d off-arm games)" % len(rows))
    with mp.Pool(4) as pool:
        res = pool.map(one, rows)
    res.sort(key=lambda d: (d["opp"], d["map"], d["seat"], d["seed"]))
    with open(os.path.join(HERE, "s3cond.jsonl"), "w") as fh:
        for d in res:
            fh.write(json.dumps(d, sort_keys=True) + "\n")
    cnt = {}
    for d in res:
        if "error" in d:
            print("ERROR", d)
        k = (d["opp"].split("/")[-1], d["class"])
        cnt[k] = cnt.get(k, 0) + 1
        print("%-24s %-9s %s s%d contact %4s wmax %s wmean %s a=%d | kill %4s c2k %4s reaction %4s b=%d -> %s" % (
            d["opp"].split("/")[-1], d["map"], d["seat"], d["seed"], d.get("contact"), d.get("wmax"), d.get("wmean"),
            d["a"], d.get("kill"), d.get("c2k"), d.get("reaction"), d["b"], d["class"]))
    print("classes by opponent: " + "; ".join("%s %s %d" % (k[0], k[1], v) for k, v in sorted(cnt.items())))


if __name__ == "__main__":
    main()
