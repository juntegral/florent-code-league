"""Shared helpers for the counts of docs/selection-argument-10.md (stage 2, mechanical, no judgment).
Games: the v20 "holdn" window, 35 server games (5 pinned opponents x 7 readable maps; experiments/2026-11-25-arg9-material
load9, arm "holdn"), server replays from the scratch replay folder. Held-out games are refused on BOTH team ids
(holdout.Holdout.why), sealed scoring maps and verdict maps by name (assert). Never prints match_info objects."""
import json, os, sys
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-25-arg9-material"))
import common9 as c9  # noqa: E402  (chdir ROOT; sys.path ops, tools/replay)
import graphfeat as G  # noqa: E402

FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
SS = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/ss/srv"   # build-stateslot reruns (stderr)
RUNS_SS = os.path.join(ROOT, "experiments", "2026-11-26-build-stateslot", "runs")
LIM_NEAR, LIM_FAR = 40, 12          # econ.max_chain, econ.max_chain_far (bots/v15/params.py:328, :331)


def holdn():
    gs, _ = c9.load9()
    out = []
    for g in gs:
        if g["arm"] != "holdn":
            continue
        assert g["map"] not in FORBID, g["map"]
        assert not g["holdout"], g["gid"]
        out.append(g)
    assert len(out) == 35, len(out)
    return sorted(out, key=lambda g: g["gid"])


def task_drops(gid):
    d = json.load(open(os.path.join(RUNS_SS, gid + ".json")))
    assert d["map"] not in FORBID
    assert d["tasklog_first_divergence"] is None and d["base_first_divergence"] is None, gid   # rerun = server game
    return d.get("task_drop", [])


def other(seat):
    return "B" if seat == "A" else "A"


def core_dist(st, team, x, y):
    c = st.core[team]
    if c is None:
        return None
    return min(abs(x - (c["x"] + dx)) + abs(y - (c["y"] + dy)) for dx in (0, 1) for dy in (0, 1))


def spike_reach(st, team):
    """Tiles within Chebyshev 1 of a live enemy spike (R-SPK-01: a spike strikes its 8 neighbours)."""
    out = set()
    for (x, y), b in st.bld.items():
        if b["kind"] == "spike" and b["team"] != team:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    out.add((x + dx, y + dy))
    return out


def chain_len(st, team, O, mode="truth", avoid=None):
    """Shortest conveyor chain (tiles) the bot's plan() could lay at this state, in the replay's truth: from an empty tile
    orthogonally beside O (plan's goals) to a source (an empty tile beside the core footprint, or beside a belt of mine
    that reaches the core: Builder.sources), over empty tiles (no building, not wall/void/ore: nav.chain_bfs takes env 0/1
    and no building). None = no such chain.
    avoid: a set of tiles the chain may not use (e.g. spike_reach: a chain that keeps out of known spike reach).
    mode "own_dead_free": my belts that do not reach the core count as free tiles (the chain could run where my dead
    line lies); mode "own_dead_enemy_free": that and every enemy building but the core; mode "terrain": every building but the cores counts as free (the maze alone)."""
    g = G.flow_graph(st, team)
    reach = G._reach_core(g)
    fp = st.core_tiles(team)

    def free_bld(x, y):
        b = st.bld.get((x, y))
        if b is None:
            return True
        if mode == "terrain":
            return b["kind"] != "core"
        own_dead = b["team"] == team and b["kind"] in G.BELTS and (x, y) not in reach
        if mode == "own_dead_free":
            return own_dead
        if mode == "own_dead_enemy_free":
            return own_dead or (b["team"] != team and b["kind"] != "core")
        return False

    def empty(x, y):
        t = st.env(x, y)
        return t is not None and t not in (G.WALL, G.VOID, G.ORE_TI, G.ORE_V) and free_bld(x, y) and \
            (avoid is None or (x, y) not in avoid)
    live = set() if mode == "terrain" else {p for p in reach if p != G.CORE and g["nodes"].get(p) in G.BELTS}
    srcs = set()
    for (x, y) in fp | live:
        for dx, dy in G.N4:
            q = (x + dx, y + dy)
            if empty(*q):
                srcs.add(q)
    goals = [(O[0] + dx, O[1] + dy) for dx, dy in G.N4 if empty(O[0] + dx, O[1] + dy)]
    dist = G._bfs(st, goals, empty)
    best = None
    for q in srcs:
        if q in dist and (best is None or dist[q] + 1 < best):
            best = dist[q] + 1
    return best


def connected_ids(st, team):
    g = G.flow_graph(st, team)
    reach = G._reach_core(g)
    return {st.bld[p]["id"]: p for p, k in g["nodes"].items() if k == "harvester" and p in reach}, g


def harvester_ids(st, team):
    return {b["id"]: p for p, b in st.bld.items() if b["kind"] == "harvester" and b["team"] == team}
