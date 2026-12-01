"""First enemy sentinel / gunner near my core on a map and seat, per opponent (server replays; docs/build-v116 3).
  python3 -I firstturret.py ROWS.jsonl REPLAYDIR MAP SEAT [R2=64]
'Near' = squared distance to the nearest tile of my 2x2 core <= R2 (defense.rush_r2 64). Prints per opponent: games,
games with one, the first rounds (sorted), and the games' results."""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode as D  # noqa: E402

rows = [json.loads(l) for l in open(sys.argv[1])]
rep, m, seat = sys.argv[2], sys.argv[3], sys.argv[4]
R2 = int(sys.argv[5]) if len(sys.argv) > 5 else 64
th = "B" if seat == "A" else "A"
out = collections.defaultdict(list)
for r in rows:
    if r.get("map") != m or r.get("seat") != seat or "gid" not in r:
        continue
    p = os.path.join(rep, r["gid"] + ".replay26")
    if not os.path.exists(p):
        continue
    d = D.decode(p, with_entities=False)
    c = [k["pos"] for k in d["header"]["cores"] if k["team"] == seat][0]
    first = None
    for e in d["events"]:
        if e[1] == "place" and e[3] == th and e[4] in ("sentinel", "gunner"):
            x, y = e[5], e[6]
            dx = max(c[0] - x, 0, x - (c[0] + 1)); dy = max(c[1] - y, 0, y - (c[1] + 1))
            if dx * dx + dy * dy <= R2:
                first = e[0]
                break
    out[r["opp"]].append((first, "W" if r["result"] == 1 else "L", r.get("version")))
for opp, v in sorted(out.items(), key=lambda z: -len(z[1])):
    f = sorted(x[0] for x in v if x[0] is not None)
    print("%-32s games %2d with %2d first %s results %s" % (opp, len(v), len(f), f, "".join(x[1] for x in v)))
