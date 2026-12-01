"""Per-team curves of one replay at given rounds: Ti collected, stock, units, buildings, harvesters alive (and the
per-kind building counts). python3 -I curves.py REPLAY [r1 r2 ...]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
p = sys.argv[1]
rs = [int(x) for x in sys.argv[2:]] or [50, 100, 150, 200, 300, 400, 600, 800, 1000]
d = decode.decode(p, with_entities=True)
life = d["lifetimes"]
life = list(life.values() if isinstance(life, dict) else life)
R = d["rounds"]
for r in rs:
    row = R[min(r, len(R)) - 1]
    out = []
    for t in "AB":
        x = row[t]
        hv = sum(1 for L in life if L["team"] == t and L["kind"] == "harvester" and L["born"] <= r and (L["died"] is None or L["died"] > r))
        out.append("%s coll %6d st %6d u %2d b %3d hv %2d volt %d k=%s" % (t, x["titanium_collected"], x["titanium"], x["units"],
                                                                     x["buildings"], hv, x.get("voltium_collected", 0), x.get("kinds")))
    print("r%-4d" % r, " | ".join(out))
