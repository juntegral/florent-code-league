#!/usr/bin/env python3
"""v130 pattern count (docs/build-v130-side-spike-2026-12-02.md 1): the "sacrifice post" of the user's review (docs/RULINGS.md
2026-12-02 00:2x UTC): an enemy builder standing next to (Chebyshev 1) its own spike on our side of the map, for >= MINLEN
rounds in a row, usually healing that spike.

  python3 -I pattern.py REPLAYDIR OUT.jsonl [--min-ver 75] [--opp TF] [--minlen 5] [--gid PREFIX]

Reads ops/scoreboard_rows.jsonl (gid, seat, opp, result, version, map); never reads ops/cache/match_info*.
One output row per episode: game, map, our seat, opp, result (1.0 = our win), builder id, spike tile, rounds [r0, r1],
tiles the builder stood on, heals of that spike by that builder, our spikes built during the episode within Chebyshev 1 of
the enemy spike only / the builder only / both (the user's "side" tile), our buildings / builders that died within
Chebyshev 1 of the spike during the episode, our heals on our spikes beside it, and how it ended (builder dead / spike dead /
builder left / game over)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402

MINLEN = 5


def cheb_block(x, y, c):
    """Chebyshev distance from (x, y) to the 2x2 core block with top-left c."""
    dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
    dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
    return max(dx, dy)


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def game(path, seat, d=None):
    d = d or D.decode(path, with_entities=True)
    T = d["result"]["turns"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    en = "B" if seat == "A" else "A"
    M, E = cores[seat], cores[en]
    life = d["lifetimes"]
    spikes = [l for l in life if l["team"] == en and l["kind"] == "spike"]
    ours = [l for l in life if l["team"] == seat and l["kind"] not in ("core",)]
    heals = {}
    for e in d["events"]:
        if e[1] == "heal":
            heals.setdefault((e[2], e[6], e[7]), []).append(e[0])
    our_heal = [e for e in d["events"] if e[1] == "heal" and e[3] == seat]
    eps = []
    for b in life:
        if b["team"] != en or b["kind"] != "builder_bot":
            continue
        end = b["died"] if b["died"] is not None else T
        pts = [(b["born"], b["x"], b["y"])] + [tuple(p) for p in b.get("path", [])]
        pos = {}
        k = 0
        cur = (b["x"], b["y"])
        for r in range(b["born"], end):
            while k < len(pts) and pts[k][0] <= r:
                cur = (pts[k][1], pts[k][2])
                k += 1
            pos[r] = cur
        cur_ep = None
        for r in range(b["born"], end):
            B = pos[r]
            mine_side = cheb_block(B[0], B[1], M) < cheb_block(B[0], B[1], E)
            adj = [s for s in spikes if s["born"] <= r and (s["died"] is None or s["died"] > r)
                   and ch(B, (s["x"], s["y"])) == 1] if mine_side else []
            if cur_ep is not None and any(s["id"] == cur_ep["S"]["id"] for s in adj):
                cur_ep["r1"] = r
                cur_ep["tiles"].add(B)
                continue
            if cur_ep is not None:
                eps.append(cur_ep)
                cur_ep = None
            if adj:
                cur_ep = {"b": b, "S": adj[0], "r0": r, "r1": r, "tiles": {B}}
        if cur_ep is not None:
            eps.append(cur_ep)
    out = []
    for ep in eps:
        if ep["r1"] - ep["r0"] + 1 < MINLEN:
            continue
        b, S, r0, r1 = ep["b"], ep["S"], ep["r0"], ep["r1"]
        St = (S["x"], S["y"])
        nh = len([r for r in heals.get((b["id"], S["x"], S["y"]), []) if r0 <= r <= r1 + 1])
        side = {"S": 0, "B": 0, "both": 0}
        side_r = []
        my_sp = set()
        for o in ours:
            if o["kind"] == "spike" and r0 - 2 <= o["born"] <= r1 + 1:
                t = (o["x"], o["y"])
                nS = ch(t, St) == 1
                nB = any(ch(t, bt) == 1 for bt in ep["tiles"])
                if nS or nB:
                    side["both" if nS and nB else ("S" if nS else "B")] += 1
                    side_r.append([o["born"], t, "both" if nS and nB else ("S" if nS else "B")])
                    my_sp.add(t)
        lost = {}
        for o in ours:
            if o["died"] is not None and r0 <= o["died"] <= r1 + 1 and ch((o["last_x"], o["last_y"]), St) <= 1:
                lost[o["kind"]] = lost.get(o["kind"], 0) + 1
        threat = sum(1 for o in ours if o["kind"] in ("conveyor", "splitter", "harvester") and o["born"] <= r0 and
                     (o["died"] is None or o["died"] > r0) and ch((o["x"], o["y"]), St) <= 1)
        mh = sum(1 for e in our_heal if r0 <= e[0] <= r1 + 1 and (e[6], e[7]) in my_sp)
        if b["died"] is not None and b["died"] <= r1 + 2:
            why = "builder_dead"
        elif S["died"] is not None and S["died"] <= r1 + 2:
            why = "spike_dead"
        elif r1 >= T - 1:
            why = "game_over"
        else:
            why = "left"
        out.append({"r0": r0, "r1": r1, "len": r1 - r0 + 1, "bid": b["id"], "S": St, "tiles": sorted(ep["tiles"]),
                    "heals": nh, "cS": cheb_block(St[0], St[1], M), "threat": threat, "our_spikes": side,
                    "our_spikes_r": side_r, "our_heals": mh, "lost": lost, "end": why, "turns": T,
                    "winner": d["result"]["winner"], "cond": d["result"]["win_condition"]})
    return out


def held(ho, r):
    """tools/replay/holdout.py: a held-out (opponent, map) pair, match or sealed map is never decoded."""
    return (r.get("opp_id"), r.get("map")) in ho.pairs or r.get("match_id") in ho.matches or r.get("map") in ho.sealed


def main():
    global MINLEN
    REP, OUT = sys.argv[1], sys.argv[2]
    MINV = int(sys.argv[sys.argv.index("--min-ver") + 1]) if "--min-ver" in sys.argv else 75
    OPP = sys.argv[sys.argv.index("--opp") + 1] if "--opp" in sys.argv else None
    MINLEN = int(sys.argv[sys.argv.index("--minlen") + 1]) if "--minlen" in sys.argv else 5
    GID = sys.argv[sys.argv.index("--gid") + 1] if "--gid" in sys.argv else None
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    have = {n[:-9] for n in os.listdir(REP) if n.endswith(".replay26")}
    ho = Holdout()
    n = 0
    with open(OUT, "w") as f:
        for r in rows:
            if (r.get("version") or 0) < MINV or r["gid"] not in have or (OPP and r.get("opp") != OPP) or \
                    (GID and not r["gid"].startswith(GID)) or held(ho, r):
                continue
            n += 1
            try:
                eps = game(os.path.join(REP, r["gid"] + ".replay26"), r["seat"])
            except Exception as ex:  # noqa: BLE001
                f.write(json.dumps({"gid": r["gid"], "err": str(ex)[:100]}) + "\n")
                continue
            base = {"gid": r["gid"], "map": r.get("map"), "seat": r["seat"], "opp": r.get("opp"), "result": r.get("result"),
                    "ver": r.get("version")}
            if not eps:
                f.write(json.dumps(dict(base, none=True)) + "\n")
            for e in eps:
                f.write(json.dumps(dict(base, **e)) + "\n")
    print("games", n)


if __name__ == "__main__":
    main()
