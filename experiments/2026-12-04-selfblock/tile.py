"""History of one tile and its 4 neighbours in a replay (our pieces and theirs) plus our marks naming the tile.
  python3 -I experiments/2026-12-04-selfblock/tile.py REPLAY X Y [R0 R1]"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

path, x, y = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
r0, r1 = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, 10 ** 6)
seat = os.path.basename(path).rsplit("_", 3)[1]
d = decode.decode(path, True)
print("seat", seat, "core", [c for c in d["header"]["cores"]])
near = {(x + a, y + b) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))}
for l in d["lifetimes"]:
    if (l["x"], l["y"]) in near and l["kind"] != "builder_bot":
        died = l["died"] if l["died"] is not None else 10 ** 6
        if died >= r0 and l["born"] <= r1:
            print("  %s %-9s (%d,%d) born=%s died=%s dir=%s hp_last=%s" % (
                "US " if l["team"] == seat else "ENE", l["kind"], l["x"], l["y"], l["born"], l["died"], l["dir"],
                l["hp_last"]))
ov = decode.overlays(path)
key = "(%d, %d)" % (x, y)
for r, uid, text in ov["stdout"]:
    if ov["team"].get(uid) == seat and r0 <= r <= r1:
        for ln in text.splitlines():
            if key in ln and ln.startswith("DL"):
                print(" ", ln)
