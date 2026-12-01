"""v89 puppet fidelity: each cell's local replay (REPDIR/<cell>_<bot>_s<seed>.replay26) against its server game (decoded in
S/dec): Ti collected us/them and alive Ti harvesters us/them at checkpoints, and the first checkpoint where the collected Ti
of either side differs by more than 15% (+50).
  python3 -I cmp89.py S REPDIR BOT SEED"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

S, REPDIR, BOT, SEED = sys.argv[1:5]
PTS = (50, 100, 150, 200, 250, 300, 400, 500, 700, 999)


def series(d, us):
    th = "B" if us == "A" else "A"
    rows = d["header"]["rows"]
    ti = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "2"}
    R, L = d["rounds"], d["lifetimes"]
    n = len(R) - 1
    out = {}
    for r in PTS:
        rr = min(r, n)
        hv = lambda t: sum(1 for e in L if e["team"] == t and e["kind"] == "harvester" and (e["x"], e["y"]) in ti
                           and e["born"] <= rr and (e["died"] is None or e["died"] > rr))
        out[r] = (R[rr][us]["titanium_collected"], R[rr][th]["titanium_collected"], hv(us), hv(th))
    return out, n


for fn in sorted(os.listdir(os.path.join(HERE, "puppets"))):
    cell = fn[:-8]
    sc = json.loads(gzip.open(os.path.join(HERE, "puppets", fn)).read())
    gid = [l.split() for l in open(os.path.join(HERE, "games.txt"))]
    m = next(g for g in gid if g[0].startswith(sc["src"][:8]) and g[1] == sc["src"][-1])
    srv, ns = series(json.load(open("%s/dec/%s_game_%s.json" % (S, m[0], m[1]))), sc["seat"])
    rep = os.path.join(REPDIR, "%s_%s_s%s.replay26" % (cell, BOT, SEED))
    loc, nl = series(decode.decode(rep, with_entities=True), sc["seat"])
    div = next((r for r in PTS if any(abs(srv[r][i] - loc[r][i]) > 0.15 * srv[r][i] + 50 for i in (0, 1))), None)
    print("%-15s end srv r%d loc r%d | first Ti divergence r%s" % (cell, ns, nl, div))
    print("   srv " + " ".join("r%d %d/%d h%d/%d" % ((r,) + srv[r]) for r in PTS))
    print("   loc " + " ".join("r%d %d/%d h%d/%d" % ((r,) + loc[r]) for r in PTS))
