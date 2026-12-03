"""How many rounds until the raider can trust the symmetry, walking vs hopping (offline, maps only, no engine).

Model (rules: docs/florent-docs.md 958/990 builder moves 1 cardinal tile per round, vision r2 20; hop.py header:
launcher built on an empty cardinal neighbour L, thrown next round to a passable tile within r2 26 of L = 2 rounds per
hop, landing only on tiles the raider has seen; a pit wider than 2 cannot be thrown over):
  - the raider starts on the core ring tile nearest the map centre and knows only what IT has seen (Mem is per unit)
    plus our core; symmetry rules are bots/v16/symm.py (same functions as the bot)
  - goal each round: see a probe tile (symm.probe_tiles: unseen tiles whose sight can drop a candidate)
  - WALK: one step along the shortest path (unknown tiles counted open) to a tile that sees a probe tile
  - ORE : as HOP, but the landing looks at unseen tiles within Chebyshev 2 of seen ore (V2 option (가), "광석 방향")
  - HOP : every 2 rounds a throw to the seen landing tile that sees the most probe tiles; if none sees one, the landing
          nearest a probe tile; if no launcher spot, walk
  - confirmed = one candidate left, or every candidate left puts the enemy core on the same tiles, or the enemy core
    was seen (symm.agreed_core)
  python3 -I symhop.py MAP...      (prints one line per map and side, then a summary)"""
import os
import statistics
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/mapgen"))
sys.path.insert(0, os.path.join(HERE, "../../bots/v16"))
import mapcodec as mc  # noqa: E402
import symm  # noqa: E402
import tmpl  # noqa: E402

ENV = {0: 1, 1: 2, 2: 3, 4: 4, 5: 5}
VIS = tmpl.VISION[20]
RMAX = 300


def truth_syms(W, H, full, cores):
    out = []
    for s in symm.SYMS:
        if all(not (full[i] in (2, 3, 4) or full[symm.image(W, H, i, s)] in (2, 3, 4))
               or full[i] == full[symm.image(W, H, i, s)] for i in range(W * H)):
            out.append(s)
    return out


def run(W, H, full, core, ecore_true, pit, mode):
    N = W * H
    blocked = set()
    for t in (core, ecore_true):
        for a in (0, 1):
            for b in (0, 1):
                blocked.add((t[1] + b) * W + t[0] + a)
    etiles = {(ecore_true[1] + b) * W + ecore_true[0] + a for a in (0, 1) for b in (0, 1)}
    cx, cy = (W - 1) / 2, (H - 1) / 2
    ring = [(core[0] + dx, core[1] + dy) for dx in range(-1, 3) for dy in range(-1, 3)
            if not (0 <= dx <= 1 and 0 <= dy <= 1)]
    ring = [p for p in ring if 0 <= p[0] < W and 0 <= p[1] < H and full[p[1] * W + p[0]] in (1, 3, 4)]
    pos = min(ring, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
    pos = pos[1] * W + pos[0]
    env = bytearray(N)
    syms, ecore, evid = list(symm.SYMS), None, set()
    hops = 0
    wait = 0                          # rounds left until the throw lands
    landing = None
    for r in range(1, RMAX + 1):
        for j in tmpl.tiles(W, H, pos, VIS):
            if env[j] == 0:
                env[j] = full[j]
                if full[j] in (2, 3, 4):
                    evid.add(j)
                if j in etiles:
                    ecore = ecore_true
                if len(syms) > 1:
                    syms = symm.check_tile(syms, env, W, H, j)
        if len(syms) > 1:
            syms = symm.check_core(syms, env, W, H, core, ecore)
        ag = symm.agreed_core(syms, W, H, core, ecore)
        if len(syms) == 1 or ag is not None:
            how = "seen" if ecore is not None else ("one" if len(syms) == 1 else "agree")
            ok = ag == ecore_true
            return r, how, hops, ok
        if wait:
            wait -= 1
            if wait == 0:
                pos = landing
            continue
        probe = symm.probe_tiles(syms, env, W, H, evid, core)
        sees = set()
        for p in probe:
            sees.update(tmpl.tiles(W, H, p, VIS))
        if mode in ("hop", "ore"):
            if mode == "ore":
                # V2 (가) "광석 방향" as read here: unseen tiles within Chebyshev 2 of a seen ore tile (ore comes in fields,
                # and an ore tile is evidence) are what a landing should look at
                ores = [j for j in evid if env[j] in (3, 4)]
                near_ore = set()
                for o in ores:
                    ox, oy = o % W, o // W
                    for ddx in range(-2, 3):
                        for ddy in range(-2, 3):
                            a, b = ox + ddx, oy + ddy
                            if 0 <= a < W and 0 <= b < H and env[b * W + a] == 0:
                                near_ore.add(b * W + a)
                look = near_ore if near_ore else probe
            else:
                look = probe
            best = None
            x, y = pos % W, pos // W
            for dx, dy in tmpl.ORTHO:
                lx, ly = x + dx, y + dy
                if not (0 <= lx < W and 0 <= ly < H):
                    continue
                L = ly * W + lx
                if env[L] != 1 or L in blocked:
                    continue
                for T in tmpl.tiles(W, H, L, tmpl.LAUNCH):
                    if T == pos or T in blocked or env[T] not in (1, 3, 4):
                        continue
                    if pit is not None and pit[2] > 2:
                        tx, ty = T % W, T // W
                        s, t = (x, tx) if pit[0] == "x" else (y, ty)
                        if (s < pit[1] and t > pit[1] + pit[2] - 1) or (t < pit[1] and s > pit[1] + pit[2] - 1):
                            continue
                    n = sum(1 for q in tmpl.tiles(W, H, T, VIS) if q in look)
                    tx, ty = T % W, T // W
                    dmin = min(((tx - p % W) ** 2 + (ty - p // W) ** 2 for p in look), default=0)
                    key = (n, -dmin)
                    if best is None or key > best[0]:
                        best = (key, T)
            cur = min(((x - p % W) ** 2 + (y - p // W) ** 2 for p in look), default=0)
            if best is not None and (best[0][0] > 0 or -best[0][1] < cur):
                hops += 1
                landing = best[1]
                wait = 1              # built this round, thrown next round, senses there the round after
                continue
        # walk one step toward a tile that sees a probe tile (unknown counted open)
        prev = {pos: None}
        dq = deque([pos])
        goal = None
        while dq:
            u = dq.popleft()
            if u in sees:
                goal = u
                break
            ux, uy = u % W, u // W
            for dx, dy in tmpl.ORTHO:
                vx, vy = ux + dx, uy + dy
                if 0 <= vx < W and 0 <= vy < H:
                    v = vy * W + vx
                    if v not in prev and v not in blocked and env[v] not in (2, 5):
                        prev[v] = u
                        dq.append(v)
        if goal is None or goal == pos:
            continue
        while prev[goal] != pos:
            goal = prev[goal]
        pos = goal
    return None, "-", hops, True


def main():
    files = sys.argv[1:]
    MODES = ("walk", "hop", "ore")
    res = {k: [] for k in MODES}
    never = {k: 0 for k in MODES}
    wrong = {k: 0 for k in MODES}
    hopn = []
    for f in files:
        m = mc.read(f)
        W, H = m["width"], m["height"]
        full = bytearray(ENV.get(c, 1) for row in m["rows"] for c in row)
        cores = {t: (x, y) for t, x, y in m["cores"]}
        p = m.get("pit")
        pit = (p["axis"], p["at"], p["width"]) if p else None
        line = [os.path.basename(f)[:-6], "%dx%d" % (W, H), "truth=" + ",".join(truth_syms(W, H, full, cores))]
        for team in (0, 1):
            for mode in MODES:
                r, how, hops, ok = run(W, H, full, cores[team], cores[1 - team], pit, mode)
                if r is None:
                    never[mode] += 1
                else:
                    res[mode].append(r)
                    wrong[mode] += (not ok)
                if mode == "hop" and r is not None:
                    hopn.append(hops)
                line.append("%s%d:%s/%s%s" % (mode[0], team, r, how, "" if ok else "!WRONG"))
        print(" ".join(line))
    for mode in MODES:
        q = sorted(res[mode])
        print("\n%s: sides %d, confirmed %d, never by r%d %d, WRONG %d" % (mode, len(q) + never[mode], len(q), RMAX,
                                                                          never[mode], wrong[mode]))
        if q:
            print("  rounds: median %s, p75 %s, p90 %s, max %s, mean %.1f" % (
                statistics.median(q), q[int(0.75 * (len(q) - 1))], q[int(0.9 * (len(q) - 1))], q[-1], statistics.mean(q)))
    if hopn:
        print("hops used: median %s, max %s (launcher 20 Ti base each)" % (statistics.median(hopn), max(hopn)))


if __name__ == "__main__":
    main()
