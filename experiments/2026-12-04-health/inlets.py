"""Core inlets in a replay: for each team at the given rounds, the 8 inlets (tiles orthogonally beside the 2x2 core) as
fed (own conveyor facing the core), blocked (any building on it), sealed (free, but every chain route from it is closed:
the free tiles reachable from it, over tiles with no building and no ore / wall, touch no free ore tile and no tile of
the map more than 6 from the core), or open. Also Ti harvesters, income per round over the last 50 rounds.
  python3 inlets.py REPLAY [R1,R2,...]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
from render import Game  # noqa: E402

DV = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def main():
    g = Game(sys.argv[1])
    rounds = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [100, 200, 300, 500]
    W, H = g.w, g.h
    cores = {c["team"]: tuple(c["pos"]) for c in g.d["header"]["cores"]}
    terr = {(x, y): g.rows[y][x] for y in range(H) for x in range(W)}
    for r in rounds:
        if r >= len(g._snap):
            continue
        ents = g.entities(r)
        bld = {}
        for e in ents:
            if e["kind"] not in ("builder_bot",):
                bld[(e["x"], e["y"])] = e
        for tm, (cx, cy) in sorted(cores.items()):
            foot = {(cx + a, cy + b) for a in (0, 1) for b in (0, 1)}
            inl = []
            for (fx, fy) in foot:
                for dx, dy in DV.values():
                    t = (fx + dx, fy + dy)
                    if t not in foot and 0 <= t[0] < W and 0 <= t[1] < H:
                        inl.append(t)
            res = {}
            for t in sorted(set(inl)):
                if terr[t] in "1":
                    res[t] = "wall"
                    continue
                e = bld.get(t)
                if e is not None:
                    if e["team"] == tm and e["kind"] == "conveyor" and e["dir"] in DV and \
                            (t[0] + DV[e["dir"]][0], t[1] + DV[e["dir"]][1]) in foot:
                        res[t] = "fed"
                    else:
                        res[t] = "blk:%s%s" % ("own-" if e["team"] == tm else "en-", e["kind"])
                    continue
                if terr[t] in "24":
                    res[t] = "ore"
                    continue
                # flood over free non-ore tiles
                seen = {t}
                st = [t]
                ok = False
                while st and not ok:
                    u = st.pop()
                    for dx, dy in DV.values():
                        v = (u[0] + dx, u[1] + dy)
                        if not (0 <= v[0] < W and 0 <= v[1] < H) or v in seen or v in foot:
                            continue
                        if terr[v] in "1~" or terr[v] == "5":
                            continue
                        if v in bld:
                            continue
                        if terr[v] in "24":
                            ok = True       # a free ore tile touches the region
                            break
                        if max(abs(v[0] - cx), abs(v[1] - cy)) > 6:
                            ok = True
                            break
                        seen.add(v)
                        st.append(v)
                res[t] = "open" if ok else "SEALED"
            nh = sum(1 for e in ents if e["team"] == tm and e["kind"] == "harvester" and terr[(e["x"], e["y"])] == "2")
            rr = g.d["rounds"]
            inc = (rr[r][tm]["titanium_collected"] - rr[max(0, r - 50)][tm]["titanium_collected"]) / 50.0
            fed = sum(1 for v in res.values() if v == "fed")
            sealed = sum(1 for v in res.values() if v == "SEALED")
            sb = [k for k, v in res.items() if v.startswith("blk")]
            print("r%d %s core %s: fed %d sealed %d blocked %d open %d | Ti harv %d | income/r %.1f | %s" % (
                r, tm, (cx, cy), fed, sealed, len(sb), sum(1 for v in res.values() if v == "open"), nh, inc,
                " ".join("%d,%d=%s" % (k[0], k[1], v) for k, v in sorted(res.items()) if v not in ("fed", "open"))))


main()
