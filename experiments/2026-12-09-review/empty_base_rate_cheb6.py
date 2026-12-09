# Base rate: among non-wall, non-void tiles near each core on the 15 ladder maps,
# what fraction are EMPTY (vs ore)? Compares with "125 of 140 sentinels stood on empty ground".
import sys, glob, os
sys.path.insert(0, sys.argv[1])
import mapcodec as mc
tot_e = tot_o = 0
for p in sorted(glob.glob(os.path.join(sys.argv[2], "*.map26"))):
    m = mc.read(p)
    w, h, rows = m["width"], m["height"], m["rows"]
    e = o = 0
    for team, cx, cy in m["cores"]:
        foot = {(cx + dx, cy + dy) for dx in (0, 1) for dy in (0, 1)}
        for y in range(h):
            for x in range(w):
                if (x, y) in foot:
                    continue
                d2 = 0 if min(max(abs(x - a), abs(y - b)) for a, b in foot) <= 6 else 99
                if d2 > 32:          # sentinel attack radius^2 = 32
                    continue
                t = rows[y][x] if y < len(rows) and x < len(rows[y]) else 1
                if t == mc.EMPTY:
                    e += 1
                elif t in (mc.TI, mc.VOLT):
                    o += 1
    tot_e += e; tot_o += o
    print(os.path.basename(p), "empty", e, "ore", o, "empty_share %.3f" % (e / max(1, e + o)))
print("ALL empty_share %.3f (n=%d)" % (tot_e / (tot_e + tot_o), tot_e + tot_o))
print("observed 125/140 = %.3f" % (125 / 140))
