"""cmp.py SEAT DEC1.json DEC2.json ... : per game, enemy builders killed (by round band), my harvesters / conveyors lost by
band, my builders lost, my mines, and my builder count by round."""
import json
import sys

seat = sys.argv[1]
o = "B" if seat == "A" else "A"
B = (0, 200, 400, 600, 800, 1001)
for f in sys.argv[2:]:
    d = json.load(open(f))
    L = d["lifetimes"]

    def band(team, kinds):
        c = [0] * (len(B) - 1)
        for l in L:
            if l["team"] == team and l["kind"] in kinds and l["died"] is not None:
                for i in range(len(B) - 1):
                    if B[i] <= l["died"] < B[i + 1]:
                        c[i] += 1
        return c

    nb = []
    for r in (100, 200, 300, 400, 500, 600, 700, 800, 900):
        nb.append(sum(1 for l in L if l["team"] == seat and l["kind"] == "builder_bot" and l["born"] <= r and
                      (l["died"] is None or l["died"] > r)))
    print(f.split("/")[-1], "foe_bld_dead", band(o, ("builder_bot",)), "my_harv_lost", band(seat, ("harvester",)),
          "my_conv_lost", band(seat, ("conveyor", "splitter")), "my_bld_dead", band(seat, ("builder_bot",)),
          "my_mines", sum(1 for l in L if l["team"] == seat and l["kind"] == "mine"), "nb", nb)
