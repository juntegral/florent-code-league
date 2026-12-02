#!/usr/bin/env python3
"""v141 server read (docs/build-v141-raider-side-2026-12-02.md 1): how often would `throw.raid` "side" arm against the
top teams, and in time?

  python3 -I srv141.py REPLAYDIR OUT.jsonl [--min-ver 80]
Games: ops/scoreboard_rows.jsonl rows on sognefjord (both seats) and hallands seat B (the live raider seats), held-out
games skipped (tools/replay/holdout.py); never reads ops/cache/match_info*.
Per counter pair (R = our spike on the enemy half, S = an enemy spike within r2 2 of R born while R stood):
  posted  the first round (R and S alive) on which an enemy builder stands on an orthogonal neighbour of S (a heal tile)
          and stood there the round before (the option's trigger), and its delay after S's birth;
  near    a builder of ours within Chebyshev 4 of S that round (the raider sees it: vision r2 20);
  tile    a T exists that round: Chebyshev 1 from B and S, EMPTY map tile, no building alive on it, off the enemy core
          collar (Chebyshev >= 2 from its block), with a stand (orthogonal neighbour of T, not S / B, not wall / pit, no
          non-conveyor building) out of every live enemy spike's reach;
  heals   enemy heals on S while R stood; R's and S's deaths."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v132-raider-heal"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402
from srv132 import cheb_block, d2  # noqa: E402

N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))


def pos_at(l, r):
    if r < l["born"] or (l["died"] is not None and r > l["died"]):
        return None
    p = (l["x"], l["y"])
    for q in l.get("path", []):
        if q[0] > r:
            break
        p = (q[1], q[2])
    return p


def alive(l, r):
    return l["born"] <= r and (l["died"] is None or l["died"] > r)


def game(path, seat):
    d = D.decode(path, with_entities=True)
    T = d["result"]["turns"]
    rows = d["header"]["rows"]
    W, H = len(rows[0]), len(rows)
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    en = "B" if seat == "A" else "A"
    M, E = cores[seat], cores[en]
    life = d["lifetimes"]
    ours = [l for l in life if l["team"] == seat and l["kind"] == "spike" and
            cheb_block(l["x"], l["y"], E) < cheb_block(l["x"], l["y"], M)]
    esp = [l for l in life if l["team"] == en and l["kind"] == "spike"]
    ebs = [l for l in life if l["team"] == en and l["kind"] == "builder_bot"]
    obs = [l for l in life if l["team"] == seat and l["kind"] == "builder_bot"]
    blds = [l for l in life if l["kind"] not in ("builder_bot",)]
    heals = {}
    for e in d["events"]:
        if e[1] == "heal" and e[3] == en:
            heals.setdefault((e[6], e[7]), []).append(e[0])
    out = []
    for R in ours:
        Rend = R["died"] if R["died"] is not None else T
        for S in esp:
            St = (S["x"], S["y"])
            if d2(St, (R["x"], R["y"])) > 2 or not (R["born"] <= S["born"] < Rend):
                continue
            Send = S["died"] if S["died"] is not None else T
            o = {"R": (R["x"], R["y"]), "S": St, "r_born": R["born"], "s_born": S["born"], "r_died": R["died"],
                 "s_died": S["died"], "heals": sum(1 for r in heals.get(St, []) if S["born"] <= r <= min(Rend, Send))}
            hts = {(St[0] + a, St[1] + b) for a, b in N4}
            for r in range(S["born"] + 1, min(Rend, Send)):
                Bs = [pos_at(b, r) for b in ebs if pos_at(b, r) in hts and pos_at(b, r - 1) == pos_at(b, r)]
                if not Bs:
                    continue
                B = Bs[0]
                o["posted"] = r
                o["delay"] = r - S["born"]
                o["near"] = any(p is not None and max(abs(p[0] - St[0]), abs(p[1] - St[1])) <= 4
                                for p in (pos_at(b, r) for b in obs))
                occ = {(l["x"], l["y"]): l["kind"] for l in blds if alive(l, r)}
                live_sp = [(l["x"], l["y"]) for l in esp if alive(l, r)]
                ok = False
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        t = (B[0] + dx, B[1] + dy)
                        if not (dx or dy) or t == St or max(abs(t[0] - St[0]), abs(t[1] - St[1])) > 1:
                            continue
                        if not (0 <= t[0] < W and 0 <= t[1] < H) or rows[t[1]][t[0]] != "0" or t in occ or \
                                cheb_block(t[0], t[1], E) < 2:
                            continue
                        for a, b in N4:
                            st = (t[0] + a, t[1] + b)
                            if st in (St, B) or not (0 <= st[0] < W and 0 <= st[1] < H) or rows[st[1]][st[0]] in "15":
                                continue
                            if occ.get(st) not in (None, "conveyor", "splitter"):
                                continue
                            if any(max(abs(st[0] - e[0]), abs(st[1] - e[1])) <= 1 for e in live_sp):
                                continue
                            ok = True
                            break
                        if ok:
                            break
                    if ok:
                        break
                o["tile"] = ok
                break
            out.append(o)
    return out, d["result"]


def main():
    REP, OUT = sys.argv[1], sys.argv[2]
    MINV = int(sys.argv[sys.argv.index("--min-ver") + 1]) if "--min-ver" in sys.argv else 80
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
    have = {n[:-9] for n in os.listdir(REP) if n.endswith(".replay26")}
    ho = Holdout()
    n = 0
    with open(OUT, "w") as f:
        for r in rows:
            if (r.get("version") or 0) < MINV or r["gid"] not in have:
                continue
            if not (r.get("map") == "sognefjord" or (r.get("map") == "hallands" and r["seat"] == "B")):
                continue
            if ho.why(r.get("match_id"), r.get("map"), r.get("opp_id")):
                continue
            n += 1
            try:
                pr, res = game(os.path.join(REP, r["gid"] + ".replay26"), r["seat"])
            except Exception as ex:  # noqa: BLE001
                f.write(json.dumps({"gid": r["gid"], "err": str(ex)[:100]}) + "\n")
                continue
            f.write(json.dumps({"gid": r["gid"], "map": r["map"], "seat": r["seat"], "opp": r.get("opp"),
                                "ver": r.get("version"), "result": r.get("result"), "turns": res["turns"],
                                "pairs": pr}) + "\n")
    print("games", n)


if __name__ == "__main__":
    main()
