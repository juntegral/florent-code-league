"""v76 decode: our server games v>=46 on hallands / samso (srv.py's games: holdout refused, cached decodes; match_info not
read). Per game: our harvesters (birth round, tile, death round, and the enemy spikes next to it when it went), the enemy
spikes at Chebyshev <= D of my core by r<=RMAX (round, tile, the stand tile of the builder that built it), and per enemy
builder the first tile at Chebyshev <= D (from build_action / attack positions). Then counts per (map, our seat).
  python3 -I dec76.py MAP[,MAP] [D] [RMAX] [LOSSONLY=1]
  python3 -I dec76.py rep:REPLAY:SEAT[,rep:...] [D] [RMAX] 0      (local replays; SEAT = our seat A / B)"""
import collections, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-30-v71-midmaps"))
MAPS = sys.argv[1]
D = int(sys.argv[2]) if len(sys.argv) > 2 else 8
RMAX = int(sys.argv[3]) if len(sys.argv) > 3 else 150
LO = (sys.argv[4] if len(sys.argv) > 4 else "1") == "1"
sys.argv = [sys.argv[0], MAPS, "46"]
import srv  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402


def source():
    if not MAPS.startswith("rep:"):
        yield from srv.games()
        return
    for it in MAPS.split(","):
        _, path, seat = it.split(":")
        d = decode.decode(path)
        yield {"seat": seat, "map": d["header"].get("map", "?"), "version": "L", "opp": os.path.basename(path)[:10],
               "gid": os.path.basename(path)}, path, d


agg = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
for r, p, d in source():
    us = r["seat"]
    th = "B" if us == "A" else "A"
    win = (d["result"] or {}).get("winner")
    if LO and win == us:
        continue
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    mc = cores[us]
    hv = {}
    sp = []
    spat = {}
    first = {}
    for e in d["events"]:
        k = e[1]
        if k == "place":
            t, kind, x, y = e[3], e[4], e[5], e[6]
            if t == us and kind == "harvester":
                hv[e[2]] = [e[0], (x, y), None, ""]
            if t == th and kind == "spike":
                spat[(x, y)] = e[0]
                if e[0] <= RMAX and srv.cheb((x, y), mc) <= D:
                    sp.append([e[0], (x, y), None])
        elif k == "remove" and e[3] == us and e[2] in hv and hv[e[2]][2] is None:
            hv[e[2]][2] = e[0]
            near = [t for t, rr in spat.items() if rr <= e[0] and srv.cheb(t, hv[e[2]][1]) <= 1]
            hv[e[2]][3] = "sp%s" % ("".join("%d,%d" % t for t in near[:2]),) if near else ""
        elif k in ("build_action", "attack") and e[3] == th:
            pos = (e[4], e[5])
            if srv.cheb(pos, mc) <= D and e[2] not in first:
                first[e[2]] = (e[0], pos)
            if k == "build_action":
                for s in sp:
                    if s[2] is None and s[0] == e[0] and (e[6], e[7]) == s[1]:
                        s[2] = pos
    key = "%s %s" % (r["map"], us)
    print("== %s v%s %-10s us=%s %s r%s core %s %s" % (r["map"], r["version"], r["opp"][:10], us, "W" if win == us else "L",
                                                      len(d["rounds"]), mc, r["gid"][:8]))
    h = sorted(hv.values())
    print("  harv", " ".join("%d,%d@%d-%s%s" % (v[1][0], v[1][1], v[0], v[2] if v[2] else "end",
                                               "(" + v[3] + ")" if v[3] else "") for v in h[:12]))
    print("  spikes", " ".join("%d,%d r%d<-%s" % (s[1][0], s[1][1], s[0], "%d,%d" % s[2] if s[2] else "?") for s in sp[:14]))
    print("  entry", " ".join("%d,%d r%d" % (v[1][0], v[1][1], v[0]) for v in sorted(first.values())[:8]))
    for v in h[:6]:
        agg[key]["firstharv"]["%d,%d" % v[1]] += 1
    for s in sp:
        agg[key]["spike"]["%d,%d" % s[1]] += 1
        if s[2]:
            agg[key]["stand"]["%d,%d" % s[2]] += 1
    for v in first.values():
        agg[key]["entry"]["%d,%d" % v[1]] += 1
    agg[key]["first_spike_r"][min([s[0] for s in sp] or [0])] += 1
for key, c in sorted(agg.items()):
    print("#", key)
    for f, cc in c.items():
        print("   ", f, " ".join("%s:%d" % (t, n) for t, n in cc.most_common(16)))
