"""Graph features of a Florent replay: the spatial relations a human reads off a map picture, as numbers.

Usage:
  python3 -I tools/replay/graphfeat.py REPLAY --team B --round R [--out OUT.json]
  python3 -I tools/replay/graphfeat.py REPLAY --team B --series [--every K] [--out OUT.json]
  python3 -I tools/replay/graphfeat.py --loss-key KEY [--round R | --series ...]   (replay and team from ops/loss_tags.jsonl)

For one round and one team ("us"; the other team is "them") it computes, from the state after round R
(decode.py's convention: turns[0..R] applied; state reconstruction as in render.py):

  flow      directed flow graph harvester -> conveyor / splitter -> our core; connected harvesters, delivering chains,
            tiles per chain, leaks (receivers that are dead ends or enemy conveyors).
  cuts      chain tiles whose removal disconnects >= 1 connected harvester from the core, weighted by how many.
  threat    tiles in reach of the enemy's spikes, sentinels and gunners; our cut tiles / harvesters / core spawn ring
            under that cover.
  frontier  multi-source BFS on the walkable grid (walls and pit block) from each team's builders and buildings;
            each tile goes to the strictly nearer team; territory size, ore in territory, frontier tiles (tied tiles plus tiles
            orthogonally next to a tile of the other team), our share.
  distance  for each enemy builder, BFS steps (builder passability) to our nearest cut tile, and to a tile from which
            it can attack one (orthogonally adjacent).

Series mode computes the features every round, keeps every K-th round (default 5) and reports the first round of:
  spike_on_top3_cut      one of our top-3 cut tiles (that round's ranking) is in enemy spike reach;
  connected_drop2        connected harvesters <= (peak over earlier rounds) - 2;
  share_below_0.4        our territory share < 0.4.

Rules used (rules/register.jsonl ids; doc = docs/florent-docs.md line). "unprobed" = rulebook only, no engine probe.
  Core 2x2 from its top-left tile                              R-CORE-01
  Spawn ring = the 12 ring tiles around the core footprint      R-CORE-02 (doc:897, doc:903)
  Harvester -> core only when orthogonally adjacent             R-HAR-01
  Harvester -> adjacent receivers, enemy conveyors included     R-HAR-04 (counted as a leak, not as delivery)
  Conveyor accepts from its 3 non-output sides                  R-CNV-03 (doc:1167)
  Conveyor next to the core pointing into it delivers           R-CNV-02
  Conveyor -> conveyor along its facing                         doc:1167 (unprobed beyond R-CNV-02/03)
  Splitter accepts from the back only; outputs facing + the two
    adjacent cardinals                                          doc:1179 (unprobed)
  Conveyor facing a diagonal                                    no rule; treated as a dead end, counted
  Own team only: a belt -> enemy belt hop is a leak             R-CORE-09 / no probe of belt-to-enemy-belt
  Spike reach = 8 surrounding tiles                             R-SPK-01, R-SPK-03, R-MIN-03 (doc:1119-1121)
    (R-SPK-03: an enemy bot standing on our building shields it; reach is reported regardless)
  Sentinel line 5 straight / 4 diagonal, never blocked          R-TUR-02, R-SEN-01 (doc:1090-1092), R-PIT-01
  Gunner line 3 straight / 2 diagonal, stops at the first
    building or bot (inclusive), walls block (exclusive)        R-TUR-02, R-GUN-01 (doc:1080-1082), R-PIT-02
  Builder passability: empty, ore, conveyors, splitters of
    either team, mines; not walls, void, harvesters, barriers,
    cores, turrets (other bots ignored)                         doc:960-984, doc:1276, doc:839
  Builder moves are cardinal only; attack range is an
    orthogonally adjacent tile                                  R-MOV-01, doc:958

Standard library only. Never run on sealed-map or held-out games (same guard as render.py).
"""
import argparse
import json
import os
import sys
import time
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from decode import DIRS, ENTITY_KINDS, decode, read_replay  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DVEC = {"north": (0, -1), "northeast": (1, -1), "east": (1, 0), "southeast": (1, 1), "south": (0, 1),
        "southwest": (-1, 1), "west": (-1, 0), "northwest": (-1, -1)}
CARD = ("north", "east", "south", "west")
LEFT = {"north": "west", "west": "south", "south": "east", "east": "north"}
RIGHT = {v: k for k, v in LEFT.items()}
N4 = ((0, -1), (1, 0), (0, 1), (-1, 0))
N8 = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))
WALL, VOID, ORE_TI, ORE_V = "1", "5", "2", "4"
BELTS = ("conveyor", "splitter")
BOT_PASSABLE_BUILDINGS = ("conveyor", "splitter", "mine")      # doc:960-984, doc:1276
CORE = "CORE"                                                  # sink node of the flow graph


def other(team):
    return "B" if team == "A" else "A"


# ---------------------------------------------------------------- state

class State:
    """One round's board. rows: list of strings of env digits (decode header). entities: dicts with
    id, team ("A"/"B"), kind, x, y, dir (direction name or None). A core is one entity at its top-left tile."""

    def __init__(self, width, height, rows, entities, r=None):
        self.w, self.h, self.rows, self.r = width, height, rows, r
        self.ents = entities
        self.bld = {}          # (x, y) -> building entity (core on all 4 footprint tiles)
        self.bots = {"A": [], "B": []}
        self.core = {"A": None, "B": None}
        for e in entities:
            if e["kind"] == "builder_bot":
                self.bots[e["team"]].append(e)
            elif e["kind"] == "core":
                self.core[e["team"]] = e
                for dx in (0, 1):
                    for dy in (0, 1):
                        self.bld[(e["x"] + dx, e["y"] + dy)] = e
            else:
                self.bld[(e["x"], e["y"])] = e
        self.bot_tiles = {(e["x"], e["y"]) for tm in self.bots for e in self.bots[tm]}

    def env(self, x, y):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return None
        rw = self.rows[y] if y < len(self.rows) else ""
        return rw[x] if x < len(rw) else "0"

    def inb(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def walkable(self, x, y):
        """Frontier grid: walls and pit/void block, nothing else."""
        t = self.env(x, y)
        return t is not None and t not in (WALL, VOID)

    def bot_passable(self, x, y):
        if not self.walkable(x, y):
            return False
        b = self.bld.get((x, y))
        return b is None or b["kind"] in BOT_PASSABLE_BUILDINGS

    def core_tiles(self, team):
        c = self.core[team]
        if c is None:
            return set()
        return {(c["x"] + dx, c["y"] + dy) for dx in (0, 1) for dy in (0, 1)}


def state_from_dict(d):
    """Tiny synthetic states for tests: {"rows": [...], "entities": [...]}."""
    rows = d["rows"]
    return State(len(rows[0]), len(rows), rows, [dict(e) for e in d["entities"]], d.get("r"))


def iter_states(path):
    """Yield State per round, rebuilt like render.Game._snapshots (decode lifetimes for kind/team, raw turns for
    positions, directions of re-placed entities and removals)."""
    d = decode(path, with_entities=True)
    h = d["header"]
    life = {lf["id"]: lf for lf in d["lifetimes"]}
    rp = read_replay(path)
    live = {}
    for c in rp.get("map", {}).get("cores", []):
        p = c.get("position", {})
        live[c.get("id", 0)] = [None, p.get("x", 0), p.get("y", 0)]
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = next((nm for f, nm in ENTITY_KINDS.items() if nm in e), None)
                if kind is None:
                    continue
                sub = e.get(kind, {})
                dr = DIRS[sub.get("direction", 0)] if "direction" in sub else None
                p = e.get("position", {})
                live[e.get("id", 0)] = [dr, p.get("x", 0), p.get("y", 0)]
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]
                s = live.get(m.get("id", 0))
                if s:
                    s[1], s[2] = m.get("to", {}).get("x", 0), m.get("to", {}).get("y", 0)
            elif "remove_entity" in u:
                live.pop(u["remove_entity"].get("id", 0), None)
        ents = []
        for i, (dr, x, y) in live.items():
            lf = life.get(i)
            if lf is None:
                continue
            ents.append({"id": i, "team": lf["team"], "kind": lf["kind"], "x": x, "y": y, "dir": dr})
        yield State(h["width"], h["height"], h["rows"], ents, r)


# ---------------------------------------------------------------- 1. flow graph

def _accepts(st, team, src, q):
    """Does the tile q accept a stack pushed from tile src, for the flow graph of `team`?
    Returns CORE, the tile q, "leak" (an enemy belt that accepts) or None (nothing accepts)."""
    if q in st.core_tiles(team):
        return CORE
    b = st.bld.get(q)
    if b is None or b["kind"] not in BELTS:
        return None
    d = b["dir"]
    if d not in DVEC:
        return None
    vx, vy = DVEC[d]
    if b["kind"] == "conveyor":
        # R-CNV-03: not from its output side. A diagonal-facing receiver refuses no cardinal side (no rule).
        ok = (q[0] + vx, q[1] + vy) != src
    else:
        # splitter: from the back only (doc:1179, unprobed)
        ok = d in CARD and (q[0] - vx, q[1] - vy) == src
    if not ok:
        return None
    return q if b["team"] == team else "leak"


def flow_graph(st, team):
    """Directed graph of `team`'s harvesters and belts towards its core.
    Returns dict with nodes (tile -> kind), edges (tile -> list of tiles or CORE), leaks, diag belts."""
    nodes, edges, leaks = {}, {}, {}
    diag = 0
    for (x, y), b in st.bld.items():
        if b["team"] != team or b["kind"] not in BELTS + ("harvester",):
            continue
        p = (x, y)
        nodes[p] = b["kind"]
        out, lk = [], 0
        if b["kind"] == "harvester":
            # R-HAR-01 (core only orthogonally), R-HAR-04 (any accepting neighbour, enemy conveyors too)
            for dx, dy in N4:
                q = (x + dx, y + dy)
                a = _accepts(st, team, p, q)
                if a == "leak":
                    lk += 1
                elif a is not None:
                    out.append(a)
        else:
            d = b["dir"]
            if d not in CARD:
                diag += 1
                dirs = []
            elif b["kind"] == "conveyor":
                dirs = [d]
            else:
                dirs = [d, LEFT[d], RIGHT[d]]
            for dn in dirs:
                vx, vy = DVEC[dn]
                q = (x + vx, y + vy)
                a = _accepts(st, team, p, q)
                if a == "leak":
                    lk += 1
                elif a is not None:
                    out.append(a)
                else:
                    lk += 1          # output into nothing: a dead end
        edges[p] = sorted(set(out), key=lambda t: (t == CORE, t))
        if lk:
            leaks[p] = lk
    return {"nodes": nodes, "edges": edges, "leaks": leaks, "diag_belts": diag}


def _reach_core(g, removed=None):
    """Tiles from which CORE is reachable, skipping the tile `removed`."""
    rev = {}
    for p, outs in g["edges"].items():
        if p == removed:
            continue
        for q in outs:
            if q != removed:
                rev.setdefault(q, []).append(p)
    seen = set()
    dq = deque([CORE])
    while dq:
        u = dq.popleft()
        for p in rev.get(u, ()):
            if p not in seen:
                seen.add(p)
                dq.append(p)
    return seen


def flow_features(st, team):
    g = flow_graph(st, team)
    reach = _reach_core(g)
    harv = [p for p, k in g["nodes"].items() if k == "harvester"]
    conn = sorted(p for p in harv if p in reach)
    # belts reachable from a connected harvester through belts that reach the core
    fwd = set()
    dq = deque(conn)
    while dq:
        u = dq.popleft()
        for q in g["edges"].get(u, ()):
            if q != CORE and q in reach and q not in fwd and g["nodes"].get(q) in BELTS:
                fwd.add(q)
                dq.append(q)
    deliv = fwd
    # chains: weakly connected components of connected harvesters + delivering belts
    members = set(conn) | deliv
    adj = {p: set() for p in members}
    for p in members:
        for q in g["edges"].get(p, ()):
            if q in members:
                adj[p].add(q)
                adj[q].add(p)
    chains, seen = [], set()
    for s in sorted(members):
        if s in seen:
            continue
        comp, dq = [], deque([s])
        seen.add(s)
        while dq:
            u = dq.popleft()
            comp.append(u)
            for v in adj[u]:
                if v not in seen:
                    seen.add(v)
                    dq.append(v)
        hs = sorted(p for p in comp if g["nodes"][p] == "harvester")
        bs = sorted(p for p in comp if g["nodes"][p] in BELTS)
        entries = sorted(p for p in comp if CORE in g["edges"].get(p, ()))
        chains.append({"harvesters": len(hs), "tiles": len(bs), "entries": [list(p) for p in entries],
                       "harvester_tiles": [list(p) for p in hs]})
    chains.sort(key=lambda c: (-c["harvesters"], -c["tiles"], c["entries"]))
    # 2. cut tiles
    cuts = []
    cset = set(conn)
    for t in sorted(deliv):
        rr = _reach_core(g, removed=t)
        lost = sum(1 for p in cset if p not in rr)
        if lost:
            cuts.append({"x": t[0], "y": t[1], "kind": g["nodes"][t], "weight": lost})
    cuts.sort(key=lambda c: (-c["weight"], c["x"], c["y"]))
    ti = sum(1 for p in conn if st.env(*p) == ORE_TI)
    leaking_h = sum(1 for p in harv if p in g["leaks"])
    return {
        "harvesters": len(harv), "connected": len(conn), "connected_ti": ti, "connected_v": len(conn) - ti,
        "unconnected_tiles": [list(p) for p in sorted(set(harv) - cset)],
        "chains": chains, "n_chains": len(chains), "tiles_per_chain": [c["tiles"] for c in chains],
        "delivering_tiles": len(deliv),
        "belts_total": sum(1 for k in g["nodes"].values() if k in BELTS),
        "harvesters_with_leak": leaking_h, "belts_with_leak": sum(1 for p in g["leaks"] if g["nodes"][p] in BELTS),
        "diag_belts": g["diag_belts"],
        "cuts": cuts,
    }, conn


# ---------------------------------------------------------------- 3. threat cover

def threat_cover(st, team):
    """Tiles in reach of `team`'s spikes, sentinels and gunners: (x, y) -> set of kinds."""
    cov = {}

    def add(p, k):
        cov.setdefault(p, set()).add(k)

    for e in st.ents:
        if e["team"] != team:
            continue
        k, x, y = e["kind"], e["x"], e["y"]
        if k == "spike":
            for dx, dy in N8:
                if st.inb(x + dx, y + dy):
                    add((x + dx, y + dy), "spike")
        elif k in ("sentinel", "gunner") and e["dir"] in DVEC:
            vx, vy = DVEC[e["dir"]]
            diag = vx != 0 and vy != 0
            n = (4 if diag else 5) if k == "sentinel" else (2 if diag else 3)
            for s in range(1, n + 1):
                p = (x + vx * s, y + vy * s)
                if not st.inb(*p):
                    break
                if k == "gunner":
                    if st.env(*p) == WALL:
                        break
                    add(p, k)
                    if p in st.bld or p in st.bot_tiles:
                        break
                else:
                    add(p, k)
    return cov


def spawn_ring(st, team):
    c = st.core[team]
    if c is None:
        return []
    out = []
    for x in range(c["x"] - 1, c["x"] + 3):
        for y in range(c["y"] - 1, c["y"] + 3):
            if c["x"] <= x <= c["x"] + 1 and c["y"] <= y <= c["y"] + 1:
                continue
            if st.walkable(x, y):
                out.append((x, y))
    return out


def threat_features(st, team, flow, cov):
    cuts = flow["cuts"]
    covered = [c for c in cuts if (c["x"], c["y"]) in cov]
    by_kind = {}
    for k in ("spike", "sentinel", "gunner"):
        cc = [c for c in cuts if k in cov.get((c["x"], c["y"]), ())]
        by_kind[k] = {"count": len(cc), "weight": sum(c["weight"] for c in cc)}
    harv = [p for p, b in st.bld.items() if b["team"] == team and b["kind"] == "harvester"]
    ring = spawn_ring(st, team)
    top3 = cuts[:3]
    return {
        "cover_tiles": len(cov),
        "cuts_covered": len(covered), "cuts_covered_weight": sum(c["weight"] for c in covered),
        "cuts_covered_by": by_kind,
        "top3_cut_under_spike": sum(1 for c in top3 if "spike" in cov.get((c["x"], c["y"]), ())),
        "harvesters_covered": sum(1 for p in harv if p in cov),
        "spawn_ring": len(ring), "spawn_ring_covered": sum(1 for p in ring if p in cov),
        "spawn_ring_covered_spike": sum(1 for p in ring if "spike" in cov.get(p, ())),
    }


# ---------------------------------------------------------------- 4. frontier

def _bfs(st, sources, ok):
    dist = {}
    dq = deque()
    for p in sources:
        if p not in dist:
            dist[p] = 0
            dq.append(p)
    while dq:
        x, y = dq.popleft()
        dd = dist[(x, y)] + 1
        for dx, dy in N4:
            q = (x + dx, y + dy)
            if q not in dist and ok(*q):
                dist[q] = dd
                dq.append(q)
    return dist


def frontier_features(st, team):
    src = {"A": set(), "B": set()}
    for p, b in st.bld.items():
        src[b["team"]].add(p)
    for tm in ("A", "B"):
        for e in st.bots[tm]:
            src[tm].add((e["x"], e["y"]))
    dist = {tm: _bfs(st, src[tm], st.walkable) for tm in ("A", "B")}
    own = {}
    for p in set(dist["A"]) | set(dist["B"]):
        a, b = dist["A"].get(p), dist["B"].get(p)
        if b is None or (a is not None and a < b):
            own[p] = "A"
        elif a is None or b < a:
            own[p] = "B"
        else:
            own[p] = "tie"
    size = {"A": 0, "B": 0, "tie": 0}
    ore = {"A": [0, 0], "B": [0, 0], "tie": [0, 0]}
    front = 0
    for (x, y), o in own.items():
        size[o] += 1
        t = st.env(x, y)
        if t == ORE_TI:
            ore[o][0] += 1
        elif t == ORE_V:
            ore[o][1] += 1
        if o == "tie":
            front += 1
        else:
            for dx, dy in N4:
                if own.get((x + dx, y + dy)) == other(o):
                    front += 1
                    break
    us, them = team, other(team)
    tot = size[us] + size[them]
    return {"territory": {"us": size[us], "them": size[them], "tie": size["tie"]},
            "ore_ti": {"us": ore[us][0], "them": ore[them][0]}, "ore_v": {"us": ore[us][1], "them": ore[them][1]},
            "frontier_tiles": front, "share": round(size[us] / tot, 4) if tot else None}


# ---------------------------------------------------------------- 5. distance

def distance_features(st, team, cuts):
    tiles = {(c["x"], c["y"]) for c in cuts}
    enemy = st.bots[other(team)]
    if not tiles:
        return {"min_steps": None, "min_attack_steps": None, "enemy_builders": len(enemy), "per_builder": []}
    d_on = _bfs(st, [p for p in tiles if st.bot_passable(*p)], st.bot_passable)
    adj = {(x + dx, y + dy) for (x, y) in tiles for dx, dy in N4}
    d_atk = _bfs(st, [p for p in adj if st.bot_passable(*p)], st.bot_passable)
    per = []
    for e in enemy:
        p = (e["x"], e["y"])
        per.append({"id": e["id"], "x": p[0], "y": p[1], "steps": d_on.get(p), "attack_steps": d_atk.get(p)})
    per.sort(key=lambda r: (r["attack_steps"] is None, r["attack_steps"] or 0, r["id"]))
    s = [r["steps"] for r in per if r["steps"] is not None]
    a = [r["attack_steps"] for r in per if r["attack_steps"] is not None]
    return {"min_steps": min(s) if s else None, "min_attack_steps": min(a) if a else None,
            "enemy_builders": len(enemy), "per_builder": per}


# ---------------------------------------------------------------- one round, both views

def features(st, team, top=5):
    """All graph features of state `st` from the view of `team` ("A" or "B")."""
    flow, _ = flow_features(st, team)
    cov = threat_cover(st, other(team))
    thr = threat_features(st, team, flow, cov)
    fr = frontier_features(st, team)
    dist = distance_features(st, team, flow["cuts"])
    them_flow, _ = flow_features(st, other(team))
    out = {"round": st.r, "team": team,
           "flow": {k: v for k, v in flow.items() if k not in ("cuts", "chains")},
           "chains": flow["chains"],
           "cuts": {"count": len(flow["cuts"]), "weight": sum(c["weight"] for c in flow["cuts"]),
                    "top": flow["cuts"][:top]},
           "threat": thr, "frontier": fr, "distance": dist,
           "them": {"connected": them_flow["connected"], "harvesters": them_flow["harvesters"],
                    "n_chains": them_flow["n_chains"], "cuts": len(them_flow["cuts"])}}
    return out


def compact(f):
    """One flat row for a time series."""
    return {"r": f["round"], "harv": f["flow"]["harvesters"], "conn": f["flow"]["connected"],
            "chains": f["flow"]["n_chains"], "tiles_per_chain": f["flow"]["tiles_per_chain"],
            "cuts": f["cuts"]["count"], "cut_w": f["cuts"]["weight"],
            "cut_cov": f["threat"]["cuts_covered"], "cut_cov_w": f["threat"]["cuts_covered_weight"],
            "cut_cov_spike": f["threat"]["cuts_covered_by"]["spike"]["count"],
            "top3_spike": f["threat"]["top3_cut_under_spike"], "harv_cov": f["threat"]["harvesters_covered"],
            "ring_cov": f["threat"]["spawn_ring_covered"], "ring": f["threat"]["spawn_ring"],
            "terr_us": f["frontier"]["territory"]["us"], "terr_them": f["frontier"]["territory"]["them"],
            "ore_ti_us": f["frontier"]["ore_ti"]["us"], "ore_ti_them": f["frontier"]["ore_ti"]["them"],
            "front": f["frontier"]["frontier_tiles"], "share": f["frontier"]["share"],
            "min_steps": f["distance"]["min_steps"], "min_atk": f["distance"]["min_attack_steps"],
            "them_conn": f["them"]["connected"]}


def series(states, team, every=5, share_thr=0.4, drop=2):
    """Features every round (exact first-event rounds), rows kept every `every` rounds and at the last round."""
    rows, firsts, peak, last = [], {}, None, None
    t0 = time.time()
    for st in states:
        f = features(st, team)
        c = compact(f)
        r = st.r
        if "spike_on_top3_cut" not in firsts and c["top3_spike"]:
            firsts["spike_on_top3_cut"] = {"round": r, "tiles": [[t["x"], t["y"], t["weight"]] for t in
                                                                  f["cuts"]["top"][:3]]}
        if "connected_drop2" not in firsts and peak is not None and c["conn"] <= peak - drop:
            firsts["connected_drop2"] = {"round": r, "peak": peak, "connected": c["conn"]}
        if "share_below_0.4" not in firsts and c["share"] is not None and c["share"] < share_thr:
            firsts["share_below_0.4"] = {"round": r, "share": c["share"]}
        peak = c["conn"] if peak is None else max(peak, c["conn"])
        if r % every == 0:
            rows.append(c)
        last = c
    if last is not None and (not rows or rows[-1]["r"] != last["r"]):
        rows.append(last)
    for k in ("spike_on_top3_cut", "connected_drop2", "share_below_0.4"):
        firsts.setdefault(k, None)
    return {"team": team, "every": every, "firsts": firsts, "rows": rows, "seconds": round(time.time() - t0, 2)}


# ---------------------------------------------------------------- guard and CLI

def _load(p):
    with open(p) as fh:
        return json.load(fh)


def _top5():
    try:
        return {e["team_id"] for e in _load(os.path.join(ROOT, "ops", "gauntlets.json"))["sets"]["top5"]["entries"]}
    except (OSError, ValueError, KeyError):
        raise SystemExit("graphfeat: cannot read the top-five list; refusing")


def refuse_holdout(path, map_name=None, opponent_id=None):
    """Never touch sealed-map games or held-out games (same rules as render.py _refuse_holdout, plus the map and
    opponent of a loss tag when given)."""
    try:
        sealed = set(_load(os.path.join(ROOT, "harness", "pool_split.json"))["split"]["score"])
    except (OSError, ValueError, KeyError):
        raise SystemExit("graphfeat: cannot read the sealed map list; refusing")
    if map_name in sealed:
        raise SystemExit("graphfeat: refused, sealed scoring map")
    if map_name in ("lofoten", "samso", "inari") and opponent_id is not None and opponent_id in _top5():
        raise SystemExit("graphfeat: refused, held-out map against a top-five team")
    base = os.path.basename(path)
    if any(s in base for s in sealed):
        raise SystemExit("graphfeat: refused, sealed map name in the file name")
    mid = base.split("_game_")[0] if "_game_" in base else None
    if not mid:
        return
    hold = set()
    try:
        with open(os.path.join(ROOT, "ops", "challenges.jsonl")) as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("set") == "top5_holdout" and r.get("match_id"):
                    hold.add(r["match_id"])
    except (OSError, ValueError):
        raise SystemExit("graphfeat: cannot read ops/challenges.jsonl; refusing")
    if mid in hold:
        raise SystemExit("graphfeat: refused, %s is a held-out (top5_holdout) match" % mid[:8])
    # every held-out set (tools/replay/holdout.py): band_holdout, band_b, ...
    import holdout as _h
    H = _h.Holdout(ROOT)
    if H.why(mid, map_name, opponent_id) or mid in H.matches:
        raise SystemExit("graphfeat: refused, %s" % (H.why(mid, map_name, opponent_id) or "a: match of a held-out challenge set"))
    _info = _load(os.path.join(ROOT, "ops", "cache", "match_info", mid + ".json")) if os.path.isfile(os.path.join(ROOT, "ops", "cache", "match_info", mid + ".json")) else None
    if _info:
        _n = int(base.split("_game_")[1].split(".")[0])
        _g = [x for x in _info.get("games", []) if x.get("gameNumber") == _n]
        _mp = _g[0].get("mapName") if _g else map_name
        for _tid in (_info["match"].get("teamAId"), _info["match"].get("teamBId")):
            if H.why(mid, _mp, _tid):
                raise SystemExit("graphfeat: refused, " + H.why(mid, _mp, _tid))
    if map_name is None and not os.path.isfile(os.path.join(ROOT, "ops", "cache", "match_info", mid + ".json")):
        raise SystemExit("graphfeat: refused, cannot tell the map of server match %s (no match_info cache)" % mid[:8])
    info_p = os.path.join(ROOT, "ops", "cache", "match_info", mid + ".json")
    if os.path.isfile(info_p):
        d = _load(info_p)
        n = int(base.split("_game_")[1].split(".")[0])
        g = [x for x in d.get("games", []) if x.get("gameNumber") == n]
        if g and g[0].get("mapName") in sealed:
            raise SystemExit("graphfeat: refused, sealed scoring map")
        top = _top5()
        m = d.get("match", {})
        if g and g[0].get("mapName") in ("lofoten", "samso", "inari") and (m.get("teamAId") in top or
                                                                          m.get("teamBId") in top):
            raise SystemExit("graphfeat: refused, held-out map against a top-five team")


def from_loss_key(key):
    """(replay path, our seat, map) of a loss tag; lines with "skipped" are never used."""
    with open(os.path.join(ROOT, "ops", "loss_tags.jsonl")) as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("key") != key:
                continue
            if "skipped" in line:
                raise SystemExit("graphfeat: %s is a skipped line in ops/loss_tags.jsonl" % key)
            return r["replay_path"], r["our_seat"], r.get("map"), (r.get("opponent") or {}).get("team_id")
    raise SystemExit("graphfeat: no loss tag with key %s" % key)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("replay", nargs="?")
    ap.add_argument("--team", choices=("A", "B"))
    ap.add_argument("--loss-key")
    ap.add_argument("--round", type=int)
    ap.add_argument("--series", action="store_true")
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--out")
    a = ap.parse_args()
    map_name = opp = None
    if a.loss_key:
        a.replay, team, map_name, opp = from_loss_key(a.loss_key)
        a.team = a.team or team
    if not a.replay or not a.team:
        ap.error("give REPLAY and --team, or --loss-key")
    if a.every < 1:
        ap.error("--every must be at least 1")
    refuse_holdout(a.replay, map_name, opp)
    if a.series:
        out = series(iter_states(a.replay), a.team, a.every)
    else:
        if a.round is None:
            ap.error("give --round R or --series")
        out = None
        for st in iter_states(a.replay):
            if st.r == a.round:
                out = features(st, a.team, a.top)
                break
        if out is None:
            sys.exit("round %d is out of range" % a.round)
    s = json.dumps(out, separators=(",", ":") if a.out else (", ", ": "))
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w") as f:
            f.write(s)
        print("wrote %s" % a.out)
    else:
        print(s)


if __name__ == "__main__":
    main()
