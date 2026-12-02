"""Does symmetry detection from immovable pieces only (core, ore, wall) work on real games?

For each replay and each team, replay that team's vision round by round (radius only, tools/replay/textgrid.seen), keep
every tile it has seen, and eliminate a symmetry candidate S (rot180, mirror-x, mirror-y) when a seen tile t holds an
immovable piece (wall, titanium ore, voltium ore, core) and its image S(t) is also seen with a different kind.
Confirmed = one candidate left. Truth = candidates that hold on the whole map (several may hold).
  python3 -I symcheck.py [--pit] [--max-round R] REPLAY...
Prints one line per (replay, team) and a summary: false confirmations (must be 0), rounds to confirm."""
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../tools/replay"))
from render import Game  # noqa: E402
from textgrid import VISION  # noqa: E402

KIND = {"1": "wall", "2": "ti", "4": "volt", "5": "pit"}


def cands(w, h):
    return {"rot180": lambda x, y: (w - 1 - x, h - 1 - y),
            "mirror_x": lambda x, y: (w - 1 - x, y),
            "mirror_y": lambda x, y: (x, h - 1 - y)}


def kinds(g, pit):
    """Tile -> immovable kind (terrain + both core blocks). Empty tiles are absent."""
    k = {}
    for y, row in enumerate(g.rows):
        for x, c in enumerate(row):
            if c in KIND and (pit or c != "5"):
                k[(x, y)] = KIND[c]
    for e in g.entities(0):
        if e["kind"] == "core":
            for a in (0, 1):
                for b in (0, 1):
                    k[(e["x"] + a, e["y"] + b)] = "core"
    return k


def truth(g, k, cs):
    tiles = [(x, y) for y in range(g.h) for x in range(g.w)]
    return {n for n, f in cs.items() if all(k.get(t) == k.get(f(*t)) for t in tiles)}


def run(path, pit, rmax):
    g = Game(path)
    cs = cands(g.w, g.h)
    k = kinds(g, pit)
    tr = truth(g, k, cs)
    out = []
    for team in ("A", "B"):
        seen, alive, conf = set(), set(cs), None
        for r in range(min(rmax, len(g.d["rounds"]))):
            for e in g.entities(r):
                if e["team"] != team or e["kind"] not in VISION:
                    continue
                r2 = VISION[e["kind"]]
                src = [(e["x"] + a, e["y"] + b) for a in (0, 1) for b in (0, 1)] if e["kind"] == "core" else [(e["x"], e["y"])]
                for sx, sy in src:
                    d = int(r2 ** 0.5)
                    for y in range(max(0, sy - d), min(g.h, sy + d + 1)):
                        for x in range(max(0, sx - d), min(g.w, sx + d + 1)):
                            if (x - sx) ** 2 + (y - sy) ** 2 <= r2:
                                seen.add((x, y))
            for n in list(alive):
                f = cs[n]
                for t in seen:
                    if t in k:
                        u = f(*t)
                        if u in seen and k.get(u) != k[t]:
                            alive.discard(n)
                            break
            if len(alive) == 1 and conf is None:
                conf = (r, next(iter(alive)))
                break
        out.append((team, conf, alive, len(seen)))
    return g, tr, out


def main():
    a = sys.argv[1:]
    pit = "--pit" in a
    rmax = 200
    if "--max-round" in a:
        rmax = int(a[a.index("--max-round") + 1])
    files = [f for f in a if f.endswith(".replay26")]
    false, rounds, never, seen_sz = 0, [], 0, {}
    for f in files:
        try:
            g, tr, out = run(f, pit, rmax)
        except Exception as e:  # noqa: BLE001
            print("SKIP", os.path.basename(f), e)
            continue
        for team, conf, alive, ns in out:
            ok = conf is not None and conf[1] in tr
            if conf is not None and not ok:
                false += 1
            if conf is None:
                never += 1
            else:
                rounds.append(conf[0])
            print("%s %dx%d %s truth=%s confirm=%s %s left=%s" % (os.path.basename(f)[:20], g.w, g.h, team, ",".join(sorted(tr)),
                                                                   conf, "OK" if ok else ("WRONG" if conf else "-"),
                                                                   ",".join(sorted(alive))))
    print("\nsummary: team-games %d, confirmed %d, never by r%d %d, FALSE %d" % (len(rounds) + never, len(rounds), rmax, never, false))
    if rounds:
        q = sorted(rounds)
        print("rounds to confirm: median %s, p90 %s, max %s, mean %.1f" % (statistics.median(q), q[int(0.9 * (len(q) - 1))], q[-1],
                                                                          statistics.mean(q)))


if __name__ == "__main__":
    main()
