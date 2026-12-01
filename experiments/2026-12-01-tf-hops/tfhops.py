#!/usr/bin/env python3
"""Did TF hop (launcher-throw) its ECONOMY builders? docs/tf-hops-economy-2026-12-01.md
Usage: python3 -I tfhops.py SEL_JSON REPLAY_DIR OUT_JSON
SEL_JSON: list of scoreboard rows (gid, map, seat = OUR seat). TF seat = the other one.
Per game, first 150 rounds: per TF builder launchers built / throws (jump > 1 tile in the lifetime path) /
landing tiles / builds within 10 rounds after landing. Throws within GAP rounds of each other form a chain;
the chain is classified by its last landing: RAID (lands nearer our core than TF's, or builds spike/sentinel/
gunner/barrier/mine) else ECON (builds harvester/conveyor) else OTHER.
Counterfactual: each TF harvester built by a builder that had been thrown is moved to
t_start + BFS(terrain only, 1 tile/round = lower bound on walking time) from where the builder stood when it
started the chain, to a tile orthogonally next to the ore (never earlier than the real round)."""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

UPTO = 150
GAP = 4
MIL = {"spike", "sentinel", "gunner", "barrier", "mine"}


def bfs(rows, W, H, src):
    dist = {src: 0}
    q = deque([src])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in dist and rows[ny][nx] not in "15":
                dist[(nx, ny)] = dist[(x, y)] + 1
                q.append((nx, ny))
    return dist


def nth(lst, n):
    return lst[n - 1] if len(lst) >= n else None


def analyse(path, row):
    d = D.decode(path, with_entities=True)
    h = d["header"]
    W, H, rows = h["width"], h["height"], h["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in h["cores"]}
    us = row["seat"]
    tf = "B" if us == "A" else "A"
    cc = lambda p, c: max(abs(p[0] - c[0]), abs(p[1] - c[1]))  # noqa: E731
    place = {}
    for e in d["events"]:
        if e[1] == "place":
            place.setdefault((e[5], e[6]), []).append((e[0], e[3], e[4]))
    acts = {}
    for e in d["events"]:
        if e[1] == "build_action":
            t = (e[6], e[7])
            k = [p for p in place.get(t, []) if p[0] in (e[0], e[0] + 1) and p[1] == e[3]]
            if k:
                acts.setdefault(e[2], []).append((e[0], k[0][2], t))
    res = {"gid": row["gid"], "map": row["map"], "us": us, "tf": tf, "result_us": row.get("result"), "builders": [],
           "W": W, "H": H}
    builders = {}
    for l in d["lifetimes"]:
        if l["team"] == tf and l["kind"] == "builder_bot" and l["born"] <= UPTO:
            builders[l["id"]] = l
    chains = []
    harv_by = {}   # tile -> (round, builder id)
    for bid, l in sorted(builders.items(), key=lambda kv: kv[1]["born"]):
        path_ = [(l["born"], l["x"], l["y"])] + [tuple(p) for p in l.get("path", [])]
        throws = []
        for (r0, x0, y0), (r1, x1, y1) in zip(path_, path_[1:]):
            if abs(x1 - x0) + abs(y1 - y0) > 1 and r1 <= UPTO:
                throws.append({"r": r1, "from": [x0, y0], "to": [x1, y1]})
        A = [a for a in acts.get(bid, []) if a[0] <= UPTO + 12]
        launchers = [a for a in A if a[1] == "launcher" and a[0] <= UPTO]

        def pos_at(r):
            p = path_[0]
            for q in path_:
                if q[0] <= r:
                    p = q
            return (p[1], p[2])
        # chains
        ch = []
        for t in throws:
            if ch and t["r"] - ch[-1][-1]["r"] <= GAP:
                ch[-1].append(t)
            else:
                ch.append([t])
        bch = []
        for c in ch:
            first, last = c[0], c[-1]
            ls = [a for a in launchers if a[0] < first["r"] and a[0] >= first["r"] - GAP - 2]
            t_start = ls[0][0] if ls else first["r"] - 1
            land = tuple(last["to"])
            after = [a for a in A if last["r"] <= a[0] <= last["r"] + 10 and a[1] != "launcher"]
            kinds = sorted(set(a[1] for a in after))
            d_tf, d_us = cc(land, cores[tf]), cc(land, cores[us])
            if d_us < d_tf or any(a[1] in MIL for a in after):
                cls = "RAID"
            elif any(a[1] in ("harvester", "conveyor") for a in after):
                cls = "ECON"
            else:
                cls = "OTHER"
            bch.append({"n_throws": len(c), "t_start": t_start, "from": list(pos_at(t_start)), "land": list(land),
                        "land_r": last["r"], "cls": cls, "builds10": ["%s@%d" % (a[1][:4], a[0]) for a in after],
                        "d_tf": d_tf, "d_us": d_us, "t_last": last["r"]})
        res["builders"].append({"id": bid, "born": l["born"], "birth": [l["x"], l["y"]], "launchers": len(launchers),
                                "throws": len(throws), "chains": bch, "died": l["died"]})
        chains.append((bid, bch))
    # harvesters of both teams
    hv = {}
    for t, plist in place.items():
        for (r, tm, k) in plist:
            if k == "harvester":
                hv.setdefault(tm, []).append((r, t))
    for tm in hv:
        hv[tm].sort()
    # attribute TF harvesters
    attr = []
    cache = {}
    for (r, t) in hv.get(tf, []):
        who = None
        for bid, A in acts.items():
            if bid in builders:
                for a in A:
                    if a[1] == "harvester" and a[2] == t and a[0] in (r, r - 1):
                        who = bid
        info = {"r": r, "tile": list(t), "builder": who, "thrown": False, "cf_r": r, "gain": 0}
        if who is not None:
            for bch in dict(chains)[who]:
                if bch["t_last"] <= r:   # latest chain landed before this build
                    info["thrown"] = True
                    info["chain_cls"] = bch["cls"]
                    src = tuple(bch["from"])
                    if src not in cache:
                        cache[src] = bfs(rows, W, H, src)
                    dm = cache[src]
                    nb = [dm[(t[0] + dx, t[1] + dy)] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                          if (t[0] + dx, t[1] + dy) in dm]
                    if nb:
                        walk = bch["t_start"] + min(nb)
                        info["walk_arrive"] = walk
                        info["cf_r"] = max(r, walk)
                        info["gain"] = max(0, walk - r)
                        info["walk_dist"] = min(nb)
                        info["d_tf_core"] = cc(t, cores[tf])
        attr.append(info)
    res["tf_h"] = attr
    res["tf_h5"] = nth([a["r"] for a in attr], 5)
    res["tf_h10"] = nth([a["r"] for a in attr], 10)
    cf = sorted(a["cf_r"] for a in attr)
    res["tf_h5_cf"] = nth(cf, 5)
    res["tf_h10_cf"] = nth(cf, 10)
    res["us_h5"] = nth([r for r, _ in hv.get(us, [])], 5)
    res["us_h10"] = nth([r for r, _ in hv.get(us, [])], 10)
    res["tf_harv150"] = sum(1 for a in attr if a["r"] <= UPTO)
    res["us_harv150"] = sum(1 for r, _ in hv.get(us, []) if r <= UPTO)
    res["thrown_harv150"] = sum(1 for a in attr if a["thrown"] and a["r"] <= UPTO)
    return res


def main():
    sel = json.load(open(sys.argv[1]))
    rd = sys.argv[2]
    out = []
    for row in sel:
        p = os.path.join(rd, row["gid"] + ".replay26")
        try:
            out.append(analyse(p, row))
        except Exception as ex:  # noqa: BLE001
            import traceback
            out.append({"gid": row["gid"], "map": row["map"], "error": traceback.format_exc()[-400:]})
    json.dump(out, open(sys.argv[3], "w"))
    print("games", len(out), "errors", sum(1 for o in out if "error" in o))


if __name__ == "__main__":
    main()
