"""Shared library of the arg13 material (docs/selection-argument-13.md 7 as amended by 12-14): the truth of a replay (cover tiles, delivering
lines, live paths, connected Ti harvesters, enemy spikes, mines, buildings; the definitions of 12.6 (다) and 12.10 12, as in
experiments/2026-11-27-build-pkg4/pre4.py), the `DL pkg4` parser, the live-upstream test of a relink alert (count4.live_upstream). Replays are
read only after common13 has asserted map and holdout. Standard library + tools/replay + the argument-13 count libraries."""
import os, re, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-arg13-count"))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-27-arg13-fix"))
os.environ.setdefault("ARG13_H", "150")
os.environ.setdefault("PKG3SRV", "-")   # fix13 reads it at import; only its entries_of is used here
import common13 as common  # noqa: E402  (chdir ROOT)
import cover13 as C  # noqa: E402
import policy13 as P  # noqa: E402
import fix13  # noqa: E402
G, cutlib = C.G, C.cutlib
import decode  # noqa: E402
cheb = cutlib.cheb
HMAX = 310
WORK = common.WORK13
DLX = re.compile(r"^DL pkg4 (\S+) (\S+) r(\d+) (\S+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")
DROP = re.compile(r"^DL task_drop (\S+) r(\d+) (\S+) u(\d+) (-?\d+),(-?\d+) ?(.*)$")
RETRY = re.compile(r"PUPPET_RETRY r(\d+) id(\d+) ")


def dl_lines(err):
    out = []
    for l in open(err, errors="replace"):
        m = DLX.match(l.rstrip("\n"))
        if m:
            kv = dict(x.split("=", 1) for x in m.group(8).split() if "=" in x)
            out.append({"k": m.group(1), "s": m.group(2), "r": int(m.group(3)), "u": m.group(4), "uid": int(m.group(5)), "xy": (int(m.group(6)), int(m.group(7))),
                        "kv": kv, "rest": m.group(8)})
    return out


def task_drops(err):
    out = []
    for l in open(err, errors="replace"):
        m = DROP.match(l.rstrip("\n"))
        if m:
            out.append({"why": m.group(1), "r": int(m.group(2)), "u": m.group(3), "xy": (int(m.group(5)), int(m.group(6))), "rest": m.group(7)})
    return out


def vis6(core, p):
    """core vision: r^2 <= 36 from a core tile (R-CORE-12)."""
    return any((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 <= 36 for q in core)


def truth(path, S, hmax=HMAX):
    """-> (ctx, per): per[r] after turn r (r <= hmax): cov (cover tiles of 12.6 (다), no enemy spike beside), cov_ns (the same without the spike rule),
    deliv, live, ent (entries of live tiles), conn (our Ti harvesters in the core reach), harv, esp (enemy spikes), mine (our mines), bld (all
    building tiles), eb (enemy builder tiles)."""
    ctx = cutlib.Ctx(path)
    O = cutlib.other(S)
    core, block = ctx.core[S], ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)
    rp_ = decode.read_replay(path)
    origin = {}
    into = defaultdict(set)
    for r, turn in enumerate(rp_.get("turns", [])):
        if r > hmax:
            break
        for u in turn.get("updates", []):
            if "distribute_resources" in u:
                for mv in u["distribute_resources"].get("moves", []):
                    a = (mv.get("from", {}).get("x", 0), mv.get("from", {}).get("y", 0))
                    b = (mv.get("to", {}).get("x", 0), mv.get("to", {}).get("y", 0))
                    rid = mv.get("resource_id")
                    origin.setdefault(rid, a)
                    if b in core and ctx.env(origin[rid]) == G.ORE_TI:
                        into[r].add(a)
    ring2 = set()
    for (cx, cy) in core:
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                q = (cx + dx, cy + dy)
                if core_d(q) == 2:
                    ring2.add(q)
    per = {}
    for st in G.iter_states(path):
        r = st.r
        if r > hmax:
            break
        gS = G.flow_graph(st, S)
        reach = G._reach_core(gS)
        live = P.live_paths(st, gS, reach, S, ctx)
        ent = set()
        for rr in range(r - 3, r + 1):
            ent |= into.get(rr, set())
        emap = fix13.entries_of(gS, live)
        deliv = set(ent) | set(t for t in live if emap.get(t, frozenset()) & ent)
        esp = [(e["x"], e["y"]) for e in st.ents if e["team"] == O and e["kind"] == "spike"]
        cov_ns = set()
        for q in ring2:
            if q in st.bld or q in block:
                continue
            e = ctx.env(q)
            if e is None or e in (G.WALL, G.VOID):
                continue
            if any((q[0] + dx, q[1] + dy) in deliv for dx, dy in C.N8):
                cov_ns.add(q)
        cov = set(q for q in cov_ns if not any(cheb(q, s) <= 1 for s in esp))
        harvs = set(t for t, b in st.bld.items() if b["team"] == S and b["kind"] == "harvester")
        conn = set(t for t in harvs if t in reach)
        mine = set(t for t, b in st.bld.items() if b["team"] == S and b["kind"] == "mine")
        per[r] = {"cov": cov, "cov_ns": cov_ns, "conn": conn, "harv": harvs, "esp": set(esp), "mine": mine, "live": live, "ent": emap,
                  "deliv": deliv, "bld": frozenset(st.bld),
                  "eb": {e["id"]: (e["x"], e["y"]) for e in st.bots[O]}}
    return ctx, per


VOLT = {}


def live_upstream(path, S, asks):
    """asks: [(round, tile)] -> {(round, tile): True when a Ti harvester of S stands up the line of the tile at that round}; count4.live_upstream:
    in the state after round - 1, walk up from the tile (a neighbour u feeds the current tile when it holds a conveyor of S facing it, a splitter or
    a harvester of S, or, a lost tile of the line, u is empty and the last conveyor of S that stood there faced the current tile); True when the walk
    meets a harvester of S on Ti ore. VOLT[(path, r, tile)] marks a dead upstream that ends in a voltium harvester."""
    if not asks:
        return {}
    ctx = cutlib.Ctx(path)
    DV = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}
    dead = defaultdict(list)
    for l in ctx.life:
        if l["team"] == S and l["kind"] == "conveyor" and l["died"] is not None:
            dead[(l["x"], l["y"])].append((l["died"], l.get("dir")))
    want = defaultdict(list)
    for r, t in asks:
        want[r - 1].append(t)
    out = {}
    for st in G.iter_states(path):
        if st.r not in want:
            if st.r > max(want):
                break
            continue

        def feeds(u, cur):
            dx, dy = cur[0] - u[0], cur[1] - u[1]
            b = st.bld.get(u)
            if b is not None:
                if b["team"] != S:
                    return False
                return b["kind"] in ("harvester", "splitter") or (b["kind"] == "conveyor" and DV.get(b.get("dir")) == (dx, dy))
            ds = [x for x in dead.get(u, ()) if x[0] <= st.r]
            return bool(ds) and DV.get(max(ds)[1]) == (dx, dy)
        for t in want[st.r]:
            seen = {t}
            stack = [t]
            live = False
            volt = False
            while stack and not live and len(seen) < 200:
                cur = stack.pop()
                for dx, dy in G.N4:
                    u = (cur[0] + dx, cur[1] + dy)
                    if u in seen or not feeds(u, cur):
                        continue
                    seen.add(u)
                    b = st.bld.get(u)
                    if b is not None and b["kind"] == "harvester":
                        if ctx.env(u) == G.ORE_TI:
                            live = True
                            break
                        volt = True
                        continue
                    stack.append(u)
            out[(st.r + 1, t)] = live
            VOLT[(path, st.r + 1, t)] = volt and not live
    return out


def table(header, rows):
    out = ["| " + " | ".join(str(h) for h in header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n:
        return None
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
