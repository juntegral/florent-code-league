"""Choke-tile graph analysis of a rotation map (docs/choke-graph-2026-12-02.md; user 2026-12-02 00:2x UTC, docs/RULINGS.md).

python3 -I tools/chokes.py MAP [MAP ...] [--top N] [--deg8 N] [--json OUT]   (MAP = tjorn or maps/tjorn.map26; "all" = the 15 maps)

Pure map analysis: the .map26 board (tools/mapgen/mapcodec.py, the pit put in as tools/mapid_build.py) and the engine
constants (fcode/_types.py GameConstants). No replay, no server data.

Rules used (docs/florent-docs.md): a builder moves only N/E/S/W (one tile per round, a move or an action per round), and
builds / attacks / heals / destroys only on an orthogonally adjacent tile. A spike hits its 8 surrounding tiles (r2 2).
A sentinel hits a straight line in one of 8 directions out to r2 32, not blocked by walls or units. A launcher picks up a
builder on one of its 8 surrounding tiles and throws it to any passable tile within r2 26 of the launcher (walls do not
stop a throw; a pit wider than PIT_CROSSABLE_TILES does). Passable = not WALL, not VOID (ore and core tiles are walkable
for the graph; a core's 2x2 is never a target tile). A core spawns builders on the ring within r2 2 of its 2x2.

Per seat (our core = that seat's core) and per passable tile t:
  deg8  passable tiles among t's 8 neighbours (the user's count: tjorn (7,10) has 4: (8,10) (8,11) (6,9) (6,11)).
        A building on t is hit by spikes only from these tiles.
  deg4  passable orthogonal neighbours: the only tiles a builder can build on / attack / heal t from.
  wu/we walking rounds from our / the enemy's spawn ring to t (a builder born r0 on the best ring tile; BFS, 4-way).
  tu/te earliest round a builder can stand on t when the team throws it: a builder born r0 on ring tile s builds a launcher
        at r1 on a free orthogonal neighbour L of s (not a core tile), the launcher throws at r2 to a tile u with
        d2(L, u) <= 26 (and across the pit only when it is <= 2 wide), then the builder walks u -> t. TF on tjorn
        (server 2bda05fc g5): builder born r2 (16,13), launcher (15,13) r3, thrown r4 to (10,12), on (8,10) r8.
  reach the earliest of walking / throwing for each team ("u"/"e" = who stands on t first, "=" a tie).
  sentC a sentinel on t has a line (8 directions, r2 <= 32) through a tile of our core ("C"), of the enemy core ("E").
  aorth our access: min walking rounds from our ring to any orthogonal neighbour of t (where a builder of ours must
        stand to attack or heal a building on t).
A "fortress" tile (for the enemy, on our side) has sentC "C" and deg4 <= 2: an enemy sentinel there shoots our core and
only builders on its 1-2 orthogonal neighbours can dig it out; spikes must come from its deg8 tiles.
Cuts: articulation points of the 4-way passable graph that cut our core off from the enemy core or from ore; the min
vertex cut between our ring and (a) the front (tiles with |wu - we| <= 1) and (b) each of our ore clusters (8-connected
ore tiles with wu < we), with the cut tiles when the cut is <= 3.
"""
import collections, glob, json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "mapgen"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import mapcodec as mc  # noqa: E402
from mapid_build import board  # noqa: E402

try:
    sys.path.insert(0, os.path.join(ROOT, ".venv/lib/python3.13/site-packages"))
    from fcode._types import GameConstants as G
    THROW_R2 = 26                                  # launcher throw radius2 (docs: Launcher "Throw radius2 26"; no constant)
    PIT_OK = G.PIT_CROSSABLE_TILES
    SENT_R2 = G.SENTINEL_VISION_RADIUS_SQ          # attack r2 = vision r2 = 32 (docs table)
    SPAWN_R2 = G.CORE_SPAWNING_RADIUS_SQ
except Exception:                                  # pragma: no cover
    THROW_R2, PIT_OK, SENT_R2, SPAWN_R2 = 26, 2, 32, 2
INF = 10 ** 6
DEG8 = 4            # candidates: passable tiles among the 8 neighbours <= DEG8 (the user: 3-4); --deg8 N
N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
N8 = tuple((dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy)


class Board:
    def __init__(self, name):
        path = name if name.endswith(".map26") else os.path.join(ROOT, "maps", name + ".map26")
        self.name = os.path.basename(path)[:-6]
        m = mc.read(path)
        self.w, self.h, self.g, cores = board(m)
        self.pit = m["pit"]
        self.cores = [(x, y) for _t, x, y in sorted(cores)]   # seat A (team 0) first

    def ok(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h and self.g[y][x] not in (mc.WALL, mc.VOID)

    def ore(self, x, y):
        return self.g[y][x] in (mc.TI, mc.VOLT)

    def foot(self, c):
        return {(c[0] + i, c[1] + k) for i in (0, 1) for k in (0, 1)}

    def ring(self, c):
        f = self.foot(c)
        out = []
        for y in range(c[1] - 2, c[1] + 4):
            for x in range(c[0] - 2, c[0] + 4):
                if (x, y) in f or not self.ok(x, y):
                    continue
                if min((x - a) ** 2 + (y - b) ** 2 for a, b in f) <= SPAWN_R2:
                    out.append((x, y))
        return out

    def same_side(self, a, b):
        """False when a pit lies between a and b and is too wide to throw over."""
        p = self.pit
        if not p or not p.get("width"):
            return True
        lo, hi = p["at"], p["at"] + p["width"] - 1
        k = 0 if p["axis"] == "x" else 1
        sa, sb = a[k] < lo, b[k] < lo
        return sa == sb or p["width"] <= PIT_OK

    def bfs(self, srcs, block=frozenset()):
        d = {}
        q = collections.deque()
        for s in srcs:
            if s not in d and s not in block:
                d[s] = srcs[s] if isinstance(srcs, dict) else 0
                q.append(s)
        # 0-1 BFS is not needed: all steps cost 1; sources may carry a start round (dict)
        order = sorted(q, key=lambda s: d[s])
        q = collections.deque(order)
        while q:
            x, y = q.popleft()
            for dx, dy in N4:
                n = (x + dx, y + dy)
                if n not in d and n not in block and self.ok(*n):
                    d[n] = d[(x, y)] + 1
                    q.append(n)
        return d

    def bfs_dial(self, start):
        """Shortest walking rounds when sources have different start rounds (dict tile -> round)."""
        import heapq
        d = dict()
        h = [(r, s) for s, r in start.items() if self.ok(*s)]
        heapq.heapify(h)
        while h:
            r, s = heapq.heappop(h)
            if s in d:
                continue
            d[s] = r
            for dx, dy in N4:
                n = (s[0] + dx, s[1] + dy)
                if n not in d and self.ok(*n):
                    heapq.heappush(h, (r + 1, n))
        return d


def throw_arrival(B, c, core_tiles):
    """Earliest round a builder of the team with core c stands on each tile when it uses one launcher (see module doc)."""
    ring = B.ring(c)
    land = {}
    for s in ring:
        for dx, dy in N4:
            L = (s[0] + dx, s[1] + dy)
            if not B.ok(*L) or L in core_tiles:
                continue
            for y in range(L[1] - 5, L[1] + 6):
                for x in range(L[0] - 5, L[0] + 6):
                    u = (x, y)
                    if (x - L[0]) ** 2 + (y - L[1]) ** 2 <= THROW_R2 and B.ok(x, y) and u not in core_tiles \
                            and B.same_side(L, u) and (u not in land or land[u] > 2):
                        land[u] = 2
    return B.bfs_dial(land)


def sentinel_hits(B, t, foot):
    """True when a sentinel on t has one of its 8 lines through a tile of foot within r2 SENT_R2."""
    for dx, dy in N8:
        k = 1
        while (k * dx) ** 2 + (k * dy) ** 2 <= SENT_R2:
            if (t[0] + k * dx, t[1] + k * dy) in foot:
                return True
            k += 1
    return False


def min_cut(B, srcs, snks, cap=8):
    """Unit node-capacity max flow srcs -> snks on the 4-way passable graph; returns (flow, cut tiles) (cut when < cap)."""
    srcs, snks = set(srcs), set(snks)
    free = srcs | snks
    adj = collections.defaultdict(dict)

    def add(a, b, c):
        adj[a][b] = adj[a].get(b, 0) + c
        adj[b].setdefault(a, 0)
    for y in range(B.h):
        for x in range(B.w):
            if not B.ok(x, y):
                continue
            add(((x, y), 0), ((x, y), 1), cap if (x, y) in free else 1)
            for dx, dy in N4:
                n = (x + dx, y + dy)
                if B.ok(*n):
                    add(((x, y), 1), (n, 0), cap)
    S, T = "S", "T"
    for s in srcs:
        add(S, (s, 0), cap)
    for s in snks:
        add((s, 1), T, cap)
    flow = 0
    while flow < cap:
        par = {S: None}
        q = collections.deque([S])
        while q and T not in par:
            a = q.popleft()
            for b, cc in adj[a].items():
                if cc > 0 and b not in par:
                    par[b] = a
                    q.append(b)
        if T not in par:
            break
        b = T
        while par[b] is not None:
            a = par[b]
            adj[a][b] -= 1
            adj[b][a] += 1
            b = a
        flow += 1
    if flow >= cap:
        return flow, None
    seen = {S}
    q = collections.deque([S])
    while q:
        a = q.popleft()
        for b, cc in adj[a].items():
            if cc > 0 and b not in seen:
                seen.add(b)
                q.append(b)
    cut = sorted(t for (t, o) in [k for k in seen if isinstance(k, tuple)] if o == 0 and (t, 1) not in seen and t not in free)
    return flow, cut


def articulation(B, root):
    """Articulation points of the 4-way passable component holding root (iterative Tarjan)."""
    disc, low, aps = {}, {}, set()
    t = 0
    disc[root] = low[root] = 0
    stack = [(root, None, iter([(root[0] + dx, root[1] + dy) for dx, dy in N4]))]
    kids = collections.Counter()
    while stack:
        v, p, it = stack[-1]
        adv = False
        for n in it:
            if not B.ok(*n):
                continue
            if n not in disc:
                t += 1
                disc[n] = low[n] = t
                kids[v] += 1
                stack.append((n, v, iter([(n[0] + dx, n[1] + dy) for dx, dy in N4])))
                adv = True
                break
            elif n != p:
                low[v] = min(low[v], disc[n])
        if adv:
            continue
        stack.pop()
        if p is not None:
            low[p] = min(low[p], low[v])
            if stack[-1][1] is not None and low[v] >= disc[p]:
                aps.add(p)
    if kids[root] > 1:
        aps.add(root)
    return aps


def clusters(tiles):
    left, out = set(tiles), []
    while left:
        s = left.pop()
        comp, q = [s], [s]
        while q:
            x, y = q.pop()
            for dx, dy in N8:
                n = (x + dx, y + dy)
                if n in left:
                    left.remove(n)
                    comp.append(n)
                    q.append(n)
        out.append(sorted(comp))
    return sorted(out)


def analyse_seat(B, seat):
    c, e = B.cores[seat], B.cores[1 - seat]
    fc, fe = B.foot(c), B.foot(e)
    cores = fc | fe
    du = B.bfs({s: 0 for s in B.ring(c)})
    de = B.bfs({s: 0 for s in B.ring(e)})
    tu = throw_arrival(B, c, cores)
    te = throw_arrival(B, e, cores)
    rows = []
    for y in range(B.h):
        for x in range(B.w):
            t = (x, y)
            if not B.ok(x, y) or t in cores:
                continue
            d8 = sum(1 for dx, dy in N8 if B.ok(x + dx, y + dy))
            w8 = sum(1 for dx, dy in N8 if 0 <= x + dx < B.w and 0 <= y + dy < B.h and not B.ok(x + dx, y + dy))
            o4 = [(x + dx, y + dy) for dx, dy in N4 if B.ok(x + dx, y + dy)]
            wu, we = du.get(t, INF), de.get(t, INF)
            ru, re_ = min(wu, tu.get(t, INF)), min(we, te.get(t, INF))
            rows.append({"t": t, "deg8": d8, "w8": w8, "deg4": len(o4), "orth": o4, "wu": wu, "we": we,
                         "tu": tu.get(t, INF), "te": te.get(t, INF), "ru": ru, "re": re_,
                         "first": "u" if ru < re_ else ("e" if re_ < ru else "="),
                         "sentC": sentinel_hits(B, t, fc), "sentE": sentinel_hits(B, t, fe),
                         "aorth": min((du.get(n, INF) for n in o4), default=INF),
                         "ore": B.ore(x, y),
                         "ore8": sum(1 for dx, dy in N8 if 0 <= x + dx < B.w and 0 <= y + dy < B.h and B.ore(x + dx, y + dy))})
    # cuts
    root = B.ring(c)[0]
    aps = articulation(B, root) - cores
    reach_all = set(du)
    ore_us = {r["t"] for r in rows if r["ore"] and r["wu"] < r["we"]}
    apinfo = []
    for v in sorted(aps):
        d2 = B.bfs({s: 0 for s in B.ring(c)}, block={v})
        lost = reach_all - set(d2) - {v}
        cut_enemy = not any(s in d2 for s in B.ring(e)) and any(s in du for s in B.ring(e))
        ore_lost = sum(1 for t in lost if B.ore(*t))
        if cut_enemy or ore_lost:
            apinfo.append({"t": v, "cuts_enemy": cut_enemy, "tiles_lost": len(lost), "ore_lost": ore_lost,
                           "wu": du.get(v, INF), "we": de.get(v, INF)})
    # spike seal: with a spike on t, its reach (t and its 8 neighbours) is a wall for an enemy walker that will not be
    # hit: does the enemy ring still reach our ring, and how many of our-side ore tiles does it still reach?
    ering = {s: 0 for s in B.ring(e)}
    base_e = set(de)
    for r in rows:
        if r["deg8"] > DEG8 or r["w8"] < 2:
            r["sealC"], r["sealO"] = False, 0
            continue
        x, y = r["t"]
        reach = {(x + dx, y + dy) for dx, dy in N8} | {r["t"]}
        d2 = B.bfs(ering, block=frozenset(reach))
        r["sealC"] = any(s in base_e for s in B.ring(c)) and not any(s in d2 for s in B.ring(c))
        r["sealO"] = sum(1 for t in ore_us if t in base_e and t not in d2 and t not in reach)
    front = [r["t"] for r in rows if r["wu"] < INF and r["we"] < INF and abs(r["wu"] - r["we"]) <= 1]
    fcut = min_cut(B, B.ring(c), front) if front else (None, None)
    ocuts = []
    for cl in clusters(ore_us):
        f, cut = min_cut(B, B.ring(c), cl)
        ocuts.append({"cluster": cl, "flow": f, "cut": cut if (cut is not None and f <= 3) else None,
                      "wu": min(du.get(t, INF) for t in cl), "we": min(de.get(t, INF) for t in cl)})
    return {"seat": "AB"[seat], "core": c, "enemy": e, "rows": rows, "aps": apinfo,
            "front_cut": {"flow": fcut[0], "cut": fcut[1] if fcut[0] is not None and fcut[0] <= 3 else None,
                          "front_tiles": len(front)},
            "ore_cuts": ocuts}


def candidates(S, top):
    """Low-degree tiles (deg8 <= 4, the user's 3-4, with >= 2 of the 8 neighbours wall or pit) that matter to this
    seat, best first.
    kind F (fortress against us): an enemy sentinel there shoots our core and only deg4 <= 2 builder tiles reach it.
    kind S (spike seal): a spike there puts its reach across every enemy walk to our core (sealC) or to >= 1 of our-side
          ore tiles (sealO), on our half (wu <= we).
    kind D (our deny tile): on our half and within 12 walking rounds of our ring, or next to ore.
    kind X: an F tile of the enemy core (our fortress tile)."""
    out = []
    for r in S["rows"]:
        if r["deg8"] > DEG8 or r["w8"] < 2:
            continue
        kind = None
        if r["sentC"] and r["deg4"] <= 2:
            kind = "F"
        elif r["wu"] <= r["we"] and (r["sealC"] or r["sealO"]):
            kind = "S"
        elif r["wu"] <= r["we"] and (r["wu"] <= 12 or r["ore8"]):
            kind = "D"
        elif r["sentE"] and r["deg4"] <= 2:
            kind = "X"     # the same against the enemy core: our fortress tile
        if kind is None:
            continue
        key = ({"F": 0, "S": 1, "X": 2, "D": 3}[kind], not r["sealC"], -r["sealO"], r["deg4"], r["deg8"],
               min(r["ru"], r["re"]))
        out.append((key, kind, r))
    out.sort(key=lambda z: z[0])
    return [(k, r) for _key, k, r in out[:top]]


def fortresses(S, top=5):
    """Sentinel spots on our core (any degree) the enemy stands on well before our builders can reach a tile beside them:
    enemy first round re vs our walk to an orthogonal neighbour aorth, aorth - re >= 5, most lopsided first."""
    out = [r for r in S["rows"] if r["sentC"] and r["re"] < INF and r["aorth"] - r["re"] >= 5]
    out.sort(key=lambda r: (-(min(r["aorth"], 99) - r["re"]), r["re"]))
    return out[:top]


def fmt_r(v):
    return "-" if v >= INF else str(v)


def report(B, top=12):
    lines = ["## %s (%dx%d, cores A %s B %s, pit %s)" % (B.name, B.w, B.h, B.cores[0], B.cores[1],
                                                         (B.pit["axis"], B.pit["at"], B.pit["width"]) if B.pit and B.pit.get("width") else "-")]
    res = {}
    for seat in (0, 1):
        S = analyse_seat(B, seat)
        res["AB"[seat]] = S
        lines.append("")
        lines.append("### seat %s (core %s)" % (S["seat"], S["core"]))
        lines.append("")
        lines.append("| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |")
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for kind, r in candidates(S, top):
            lines.append("| %s | %s | %d (%d) | %d | %s | %s/%s | %s/%s | %s | %s/%s | %s | %d | %s/%d |" % (
                kind, "(%d,%d)" % r["t"], r["deg8"], r["w8"], r["deg4"], " ".join("(%d,%d)" % o for o in r["orth"]),
                fmt_r(r["wu"]), fmt_r(r["we"]), fmt_r(r["tu"]), fmt_r(r["te"]), r["first"],
                "C" if r["sentC"] else "-", "E" if r["sentE"] else "-", fmt_r(r["aorth"]), r["ore8"],
                "Y" if r["sealC"] else "-", r["sealO"]))
        fo = fortresses(S)
        lines.append("")
        lines.append("- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): " + (
            ", ".join("(%d,%d) %s/%s deg4 %d" % (r["t"] + (fmt_r(r["re"]), fmt_r(r["aorth"]), r["deg4"])) for r in fo)
            or "none"))
        ap = [a for a in S["aps"] if a["cuts_enemy"] or a["ore_lost"] >= 2]
        lines.append("")
        lines.append("- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): " + (", ".join(
            "(%d,%d)%s ore-%d walk %s/%s" % (a["t"] + ("E" if a["cuts_enemy"] else "", a["ore_lost"], fmt_r(a["wu"]), fmt_r(a["we"])))
            for a in ap[:10]) or "none"))
        fc = S["front_cut"]
        lines.append("- min vertex cut our ring -> front (%d tiles with |wu-we|<=1): %s%s" % (
            fc["front_tiles"], fc["flow"], (" at " + " ".join("(%d,%d)" % t for t in fc["cut"])) if fc["cut"] else ""))
        oc = [o for o in S["ore_cuts"] if o["cut"]]
        lines.append("- our ore clusters with a cut <= 3 from our ring: " + ("; ".join(
            "%s..(%d tiles, walk %s/%s) cut %d at %s" % ("(%d,%d)" % o["cluster"][0], len(o["cluster"]), fmt_r(o["wu"]), fmt_r(o["we"]),
                                                       o["flow"], " ".join("(%d,%d)" % t for t in o["cut"])) for o in oc) or "none"))
    return "\n".join(lines), res


def chokes_for(name, n=8):
    """The choke tiles of a map for tools/movegraph.py (v131 asks for chokes_for(name) -> [(x, y), ...]): per seat, in
    this order, the F tiles (enemy sentinel on that seat's core, deg4 <= 2), the late sentinel spots (fortresses()), the
    S tiles, the min vertex cut ring -> front when it has <= 4 tiles; the two seats interleaved (A, B, A, B, ...), no
    repeats, at most n. [] when the map has none (movegraph then uses its own min cut)."""
    B = Board(name)
    per = []
    for seat in (0, 1):
        S = analyse_seat(B, seat)
        lst = [r["t"] for k, r in candidates(S, 50) if k == "F"]
        lst += [r["t"] for r in fortresses(S)]
        lst += [r["t"] for k, r in candidates(S, 50) if k == "S"]
        fc = S["front_cut"]
        if fc["flow"] is not None and fc["flow"] <= 4 and fc["cut"]:
            lst += list(fc["cut"])
        per.append(lst)
    out = []
    for i in range(max(len(per[0]), len(per[1]))):
        for lst in per:
            if i < len(lst) and tuple(lst[i]) not in out:
                out.append(tuple(lst[i]))
    return out[:n]


def main(argv):
    top = 12
    out_json = None
    names = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--top":
            top = int(argv[i + 1]); i += 2; continue
        if a == "--json":
            out_json = argv[i + 1]; i += 2; continue
        if a == "--deg8":
            global DEG8
            DEG8 = int(argv[i + 1]); i += 2; continue
        names.append(a)
        i += 1
    if not names or names == ["all"]:
        names = sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(ROOT, "maps", "*.map26")))
    dump = {}
    for n in names:
        B = Board(n)
        txt, res = report(B, top)
        print(txt)
        print()
        dump[B.name] = {s: {"core": v["core"], "aps": v["aps"], "front_cut": v["front_cut"],
                            "ore_cuts": [dict(o, cluster=o["cluster"][:3]) for o in v["ore_cuts"]],
                            "candidates": [dict(kind=k, **{kk: vv for kk, vv in r.items()}) for k, r in candidates(v, top)]}
                        for s, v in res.items()}
    if out_json:
        with open(out_json, "w") as f:
            json.dump(dump, f, indent=1, default=list)


if __name__ == "__main__":
    main(sys.argv[1:])
