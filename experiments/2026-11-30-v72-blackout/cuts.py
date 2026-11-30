"""Is a tile set a cut between the two cores? BFS over passable tiles (not wall / void; mapfeat grid) with 4- and
8-neighbour moves (a diagonal step between two walls counted both ways: 'free' = allowed, 'strict' = not), after
removing the listed tiles. python3 -I cuts.py MAP 'x,y x,y ...'"""
import collections, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-map-plans"))
import mapfeat as mf  # noqa: E402
m, W, H, g = mf.load(sys.argv[1])
cut = {tuple(int(v) for v in t.split(",")) for t in (sys.argv[2].split() if len(sys.argv) > 2 else [])}
cores = [(c[1], c[2]) for c in m["cores"]]


def ok(x, y):
    return 0 <= x < W and 0 <= y < H and g.get((x, y)) not in (1, 5, None) and (x, y) not in cut


def bfs(mode):
    s, t = cores
    seen = {s}
    q = collections.deque([s])
    while q:
        x, y = q.popleft()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (dx, dy) == (0, 0) or (mode == "4" and dx and dy):
                    continue
                nx, ny = x + dx, y + dy
                if not ok(nx, ny) or (nx, ny) in seen:
                    continue
                if mode == "strict" and dx and dy and not (ok(x + dx, y) or ok(x, y + dy)):
                    continue
                seen.add((nx, ny))
                q.append((nx, ny))
    return t in seen


print(sys.argv[1], "cut", sorted(cut), {md: bfs(md) for md in ("4", "strict", "free")})
