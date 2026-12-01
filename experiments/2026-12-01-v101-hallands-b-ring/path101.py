"""v101: the path of one of our builders (by id) between two rounds, with the ring / land marks it printed.
  python3 -I path101.py REPLAY ID R0 R1"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

p, bid, r0, r1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
d = decode.decode(p, with_entities=True)
L = [x for x in d["lifetimes"] if x["id"] == bid][0]
print("born", L["born"], "died", L["died"], "keys", sorted(L.keys()))
path = L.get("path") or []
print("path", [q for q in path if r0 <= q[0] <= r1])
ov = decode.overlays(p)
for r, uid, txt in ov["stdout"]:
    if uid == bid and r0 <= r <= r1:
        for ln in txt.splitlines():
            if ln.startswith("DL"):
                print("  r%d %s" % (r, ln[:120]))
