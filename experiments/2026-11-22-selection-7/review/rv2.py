#!/usr/bin/env python3
"""Review of selection argument 7, check of the claim.contest rule (5.3) on the seven selection maps.
Uses count7.game_list() (sealed and verdict maps dropped by name, held-out games refused, before any decoding) and reads
only the first state of ONE game a map (its first in gid order) to get the core blocks and the ore. No server call.
  python3 -I experiments/2026-11-22-selection-7/review/rv2.py > experiments/2026-11-22-selection-7/review/rv2.txt
For every own-half titanium ore (count7.py definition: walk distance to our core block < to theirs):
  du, de   Manhattan distance from our / their 2x2 core block (the rule's model, 5.3)
  L        du - 1 (0 when du <= 1), the rule's chain estimate
  contest  de <= du + L (5.3)
  wu, we   4-neighbour walk distances (count7.walk_bfs from the ring around each core block)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import count7 as C  # noqa: E402
G = C.G

def mdist(x, y, c):
    return max(c[0] - x, 0, x - (c[0] + 1)) + max(c[1] - y, 0, y - (c[1] + 1))

def main():
    games, refused = C.game_list()
    print("refused before decoding:", refused)
    seen = {}
    for g in sorted(games, key=lambda g: g["gid"]):
        if g["map"] in seen or g["map"] in C.SEALED or g["map"] in C.VERDICT_MAPS:
            continue
        seen[g["map"]] = g
    for m in sorted(seen):
        g = seen[m]
        us, them = g["us"], C.other(g["us"])
        st = next(iter(G.iter_states(g["path"])))
        cu = (st.core[us]["x"], st.core[us]["y"])
        ce = (st.core[them]["x"], st.core[them]["y"])
        du_w = C.walk_bfs(st, C.ring(cu))
        de_w = C.walk_bfs(st, C.ring(ce))
        big = 10 ** 6
        ore_t = [(x, y) for y in range(st.h) for x in range(st.w) if st.env(x, y) == G.ORE_TI]
        own = [p for p in ore_t if du_w.get(p, big) < de_w.get(p, big)]
        rows = []
        for (x, y) in own:
            du, de = mdist(x, y, cu), mdist(x, y, ce)
            L = 0 if du <= 1 else du - 1
            rows.append(((x, y), du, de, L, de <= du + L, du_w.get((x, y)), de_w.get((x, y))))
        nc = sum(1 for r in rows if r[4])
        print("\n%s  our core %s  their core %s  own-half Ti ore %d  contested by 5.3: %d" % (m, cu, ce, len(rows), nc))
        for r in sorted(rows, key=lambda r: r[1]):
            print("   ore %-9s du %2d de %2d L %2d contest %-5s walk du %s de %s" % (r[0], r[1], r[2], r[3], r[4], r[5], r[6]))

if __name__ == "__main__":
    main()
