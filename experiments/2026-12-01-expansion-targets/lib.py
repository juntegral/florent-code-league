"""Shared: load extracted games, map symmetry, canonical frame (the top team as replay side A), BFS."""
import collections, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.environ.get("EXT", "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/ext.jsonl")
MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "lofoten", "samso", "senja", "sognefjord", "tjorn")
TEAMS = ("TF", "Clankers", "Pantheon", "Merch", "Fable", "O1")
THROW = ("andoya", "sognefjord")
SINCE = "2026-11-28"   # games completed from this date (recent bot versions); older ones are not used


def load():
    games = json.load(open(os.path.join(HERE, "games.json")))
    po = os.path.join(HERE, "games_others.json")   # top-team games against other teams (others_pick.py)
    if os.path.exists(po):
        known = {(g["gid"], g["side"]) for g in games}
        games += [g for g in json.load(open(po)) if (g["gid"], g["side"]) not in known]
    ext = {}
    for l in open(SCR):
        d = json.loads(l)
        ext[d["gid"]] = d
    return games, ext


def sym(d):
    """Transform f with f(core A block) = core B block and the tile map invariant. Returns (name, f) for tiles."""
    W, H = len(d["rows"][0]), len(d["rows"])
    a, b = d["cores"]["A"], d["cores"]["B"]
    cands = {"rot": lambda x, y: (W - 1 - x, H - 1 - y), "mx": lambda x, y: (W - 1 - x, y), "my": lambda x, y: (x, H - 1 - y),
             "tr": lambda x, y: (y, x), "atr": lambda x, y: (H - 1 - y, W - 1 - x)}
    best = None
    for nm, f in cands.items():
        cells = {f(a[0] + dx, a[1] + dy) for dx in (0, 1) for dy in (0, 1)}
        if cells != {(b[0] + dx, b[1] + dy) for dx in (0, 1) for dy in (0, 1)}:
            continue
        bad = 0
        for y in range(H):
            for x in range(W):
                X, Y = f(x, y)
                if not (0 <= X < W and 0 <= Y < H) or d["rows"][Y][X] != d["rows"][y][x]:
                    bad += 1
        if best is None or bad < best[2]:
            best = (nm, f, bad)
    return best


def cheb_core(x, y, c):
    cx, cy = c
    dx = 0 if cx <= x <= cx + 1 else (cx - x if x < cx else x - cx - 1)
    dy = 0 if cy <= y <= cy + 1 else (cy - y if y < cy else y - cy - 1)
    return max(dx, dy)


def passable(rows, x, y):
    return 0 <= y < len(rows) and 0 <= x < len(rows[0]) and rows[y][x] not in ("1", "5")


def bfs(rows, starts, block=()):
    """4-neighbour walking distance from the start tiles; walls and void block; `block` tiles too."""
    block = set(block)
    dist = {}
    q = collections.deque()
    for s in starts:
        if passable(rows, *s) and s not in block:
            dist[s] = 0; q.append(s)
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in dist and (nx, ny) not in block and passable(rows, nx, ny):
                dist[(nx, ny)] = dist[(x, y)] + 1; q.append((nx, ny))
    return dist


def spawn_ring(c, rows):
    cx, cy = c
    return [(x, y) for x in range(cx - 1, cx + 3) for y in range(cy - 1, cy + 3)
            if not (cx <= x <= cx + 1 and cy <= y <= cy + 1) and passable(rows, x, y)]


def q(a, p):
    a = sorted(a)
    if not a:
        return None
    k = (len(a) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(a) - 1)
    return a[lo] + (a[hi] - a[lo]) * (k - lo)


def med(a):
    return None if not a else st.median(a)
