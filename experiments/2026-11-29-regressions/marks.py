"""Count econ.lambda marks (dot colour 223,40,77; docs/build-v48-2026-11-29.md) of OUR team in each decoded replay.
Usage: python3 -I marks.py SCRATCH_DIR (needs table.json from analyze.py). Also counts all distinct mark colours of our team."""
import collections, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
S = sys.argv[1]
for t in json.load(open(os.path.join(S, "table.json"))):
    f = [x for x in os.listdir(S) if x.endswith(".replay26") and x.split("_game_")[0][:8] == "" ]
    cand = [x for x in os.listdir(S) if x.endswith(".replay26")]
    # find by gid prefix: scoreboard gid = match_game_N; file = match_game_N.replay26 -> match id prefix matches gid[:8]
    rp = [x for x in cand if x[:8] == t["gid"]]
    if not rp: continue
    o = decode.overlays(os.path.join(S, rp[0]))
    us = [i for i, tm in o["team"].items() if tm == t["seat"]]
    cols = collections.Counter((d[4], d[5], d[6]) for d in o["dots"] if d[1] in us)
    lam = cols.get((223, 40, 77), 0)
    lamr = sorted(d[0] for d in o["dots"] if d[1] in us and (d[4], d[5], d[6]) == (223, 40, 77))
    print(t["opp"], "v%d" % t["ver"], t["gid"], "W" if t["W"] else "L", "lam_dots", lam, "first/last r", (lamr[0], lamr[-1]) if lamr else None, "ncolours", len(cols))
