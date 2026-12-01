"""Core-ring denial metrics, both directions: python3 -I cmp98.py LABEL:REPLAY:SIDE [...]
SIDE = the side whose play we study (X); the other side is K (e.g. Clankers).
Per game prints:
  ti      X / K titanium collected at r100, r200, r500, end
  deny    X structures that ever stood within Chebyshev 1..3 of K's 2x2 core (kind:first round, count), and the 8
          K entrance tiles (orthogonally touching the core): rounds r50-r500 on which K had a conveyor/splitter there
          ("fed"), X had something there ("blk"), r50-r500 = 451 rounds per tile, summed over the 8 tiles.
  kills   K conveyors/harvesters within Chebyshev 4 of K core killed by X shots (count, first round)
  guard   the same for X's own core: K structures within Cheb 1..3 of X core, X entrance-tile feed rounds,
          X conveyors/harvesters within Cheb 4 killed by K.
Kill attribution = a shot from the other team hit the tile in the death round."""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def cheb(x, y, c):
    cx, cy = c
    dx = 0 if cx <= x <= cx + 1 else (cx - x if x < cx else x - cx - 1)
    dy = 0 if cy <= y <= cy + 1 else (cy - y if y < cy else y - cy - 1)
    return max(dx, dy)


def entrances(c):
    cx, cy = c
    return [(cx - 1, cy), (cx - 1, cy + 1), (cx + 2, cy), (cx + 2, cy + 1), (cx, cy - 1), (cx + 1, cy - 1), (cx, cy + 2), (cx + 1, cy + 2)]


def side_view(d, X, K, core, shots):
    L = d["lifetimes"]; c = core[K]
    near = [l for l in L if l["team"] == X and l["kind"] not in ("builder_bot", "core") and 1 <= cheb(l["x"], l["y"], c) <= 3]
    kinds = collections.defaultdict(list)
    for l in near:
        kinds[l["kind"]].append(l["born"])
    nk = " ".join("%s:%d@r%d" % (k[:4], len(v), min(v)) for k, v in sorted(kinds.items()))
    fed = blk = 0
    E = set(entrances(c))
    occ = collections.defaultdict(list)
    for l in L:
        if (l["x"], l["y"]) in E and l["kind"] not in ("builder_bot", "core"):
            occ[(l["x"], l["y"])].append(l)
    for r in range(50, 501):
        for t in E:
            for l in occ[t]:
                if l["born"] <= r and (l["died"] is None or l["died"] > r):
                    if l["team"] == K and l["kind"] in ("conveyor", "splitter"):
                        fed += 1
                    elif l["team"] == X:
                        blk += 1
    kl = [l for l in L if l["team"] == K and l["kind"] in ("conveyor", "splitter", "harvester") and l["died"] is not None
          and cheb(l["x"], l["y"], c) <= 4 and any(s[0] == X for s in shots.get((l["died"], l["x"], l["y"]), []))]
    return nk, fed, blk, len(kl), (min(l["died"] for l in kl) if kl else None)


def main():
    for arg in sys.argv[1:]:
        lab, p, X = arg.rsplit(":", 2)
        K = "B" if X == "A" else "A"
        d = decode.decode(p, True)
        L = d["lifetimes"]
        core = {l["team"]: (l["x"], l["y"]) for l in L if l["kind"] == "core"}
        shots = collections.defaultdict(list)
        for e in d["events"]:
            if e[1] == "fire":
                shots[(e[0], e[6], e[7])].append((e[2], e[3], e[4], e[5]))
        n = len(d["rounds"]) - 1
        ti = lambda t: "/".join(str(d["rounds"][min(r, n)][t]["titanium_collected"]) for r in (100, 200, 500, n))
        win = d["result"].get("winner")
        print("## %s X=%s core %s K core %s  winner %s(%s) %s r%d" % (lab, X, core[X], core[K], win, "X" if win == X else "K", d["result"].get("win_condition"), n))
        print("   ti X %s | K %s" % (ti(X), ti(K)))
        nk, fed, blk, kn, kr = side_view(d, X, K, core, shots)
        print("   deny(X at K core) near: %s | K entrance fed %d blk-by-X %d (of 3608) | K belts/harv killed by X within4: %d first r%s" % (nk, fed, blk, kn, kr))
        nk, fed, blk, kn, kr = side_view(d, K, X, core, shots)
        print("   guard(K at X core) near: %s | X entrance fed %d blk-by-K %d | X belts/harv killed by K within4: %d first r%s" % (nk, fed, blk, kn, kr))


main()
