"""The fortified spike post (user observation, 6ffd100a g6 hallands B, Clankers): enemy builders that stay put next to their own
spikes near our core, the spikes' tiles and lives, the walls around the builder, and our belts killed there.
  python3 -I fort106.py REPLAY OUR_SEAT [X Y]
Prints: our core; enemy spikes within Chebyshev 6 of our core (born, died, tile); enemy builders that stood on one tile for
>= 30 rounds within Chebyshev 6 of our core (tile, from, to) with the 8-neighbourhood (W wall, S enemy spike, . open);
our belts destroyed beside those spikes (round, tile)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


rep, X = sys.argv[1], sys.argv[2]
Y = "B" if X == "A" else "A"
d = D.decode(rep, with_entities=True)
rows = d["header"]["rows"]
L = d["lifetimes"]
T = d["result"]["turns"]
cx, cy = [c["pos"] for c in d["header"]["cores"] if c["team"] == X][0]
fp = [(cx + a, cy + b) for a in (0, 1) for b in (0, 1)]
dc = lambda p: min(cheb(p, f) for f in fp)  # noqa: E731
print("our core", (cx, cy), "turns", T)
esp = [l for l in L if l["team"] == Y and l["kind"] == "spike" and dc((l["x"], l["y"])) <= 6]
for s in sorted(esp, key=lambda s: s["born"]):
    print("spike (%d,%d) d%d born r%d died %s" % (s["x"], s["y"], dc((s["x"], s["y"])), s["born"], s["died"]))
for l in L:
    if l["team"] != Y or l["kind"] != "builder_bot":
        continue
    path = [(l["born"], l["x"], l["y"])] + [tuple(q) for q in l.get("path", [])]
    end = l["died"] if l["died"] is not None else T
    for i, (r0, x, y) in enumerate(path):
        r1 = path[i + 1][0] if i + 1 < len(path) else end
        if r1 - r0 >= 30 and dc((x, y)) <= 6:
            nb = ""
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        nb += "B"
                        continue
                    t = (x + dx, y + dy)
                    ch = rows[t[1]][t[0]] if 0 <= t[1] < len(rows) and 0 <= t[0] < len(rows[0]) else "1"
                    sp = any((s["x"], s["y"]) == t and s["born"] <= r0 + 30 and (s["died"] is None or s["died"] > r0) for s in esp)
                    nb += "S" if sp else ("W" if ch in "15" else ".")
                nb += "|"
            print("builder %d parked (%d,%d) d%d r%d-r%d nbhd %s hp_last %s" % (l["id"] % 10000, x, y, dc((x, y)), r0, r1, nb,
                                                                               l.get("hp_last")))
kills = []
for l in L:
    if l["team"] == X and l["kind"] in ("conveyor", "splitter") and l["died"] is not None and l["hp_last"] <= 0:
        p = (l["x"], l["y"])
        if any(cheb(p, (s["x"], s["y"])) <= 1 and s["born"] <= l["died"] and (s["died"] is None or s["died"] >= l["died"])
               for s in esp):
            kills.append((l["died"], p))
print("our belts killed beside those spikes:", len(kills), sorted(kills)[:30])
