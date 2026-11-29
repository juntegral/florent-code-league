"""policy13: cover policies replayed on the base server games (stage-2 counting, no verdict). Same 70 games, asserts and guards
as cover13.py (experiments/2026-11-27-cut-count/run_ours.py). Our side S only, plus the opponent's builders.

live(r)    = our belts forward-reachable from a Ti harvester that is in the core reach (graphfeat.flow_graph after turn r): the
             delivering Ti paths (the lever's chains), not every belt in the reach.
EL(r)      = empty tiles (no building), not wall/void, outside our core 4x4 block, Chebyshev <= 4 from our core, 8-adjacent to live(r);
             each with its band d = Chebyshev to the core (2, 3, 4).
Policies (a tile once mined stays mined unless we build on it; nothing is cleared by the enemy here: an upper bound for blocking):
  pre<b>    mine every EL tile with d <= b at its first EL round + L (L = lay delay).
  react     an enemy builder in our vision (core r2 36 or a builder of ours r2 20) within Chebyshev 2 of an EL tile marks the EL tiles
            within Chebyshev 2 of it; a marked tile is mined at mark + lag + moves + 1 + (its rank among that round's new marks),
            lag 0 when a builder of ours sees the enemy builder, 2 when only the core does (store writes read a round later,
            R-STORE-03, one more round for the core's own turn order: the 2-round alert lag of dec_line), moves = Manhattan moves of our
            nearest builder to an orthogonal neighbour of the tile (walls and buildings ignored).
  pre2+react  both.
For every enemy spike born <= r150 that touches live(rp-1): is its tile mined by rp-1 under each policy (conservative: a mine laid in
round rp, before the enemy's turn, is not counted).
Per game per policy: distinct mined tiles <= r150, their mine Ti (floor(6 x scale)), scale term (1% x the base cost of our builds after
the mine to r150), mined tiles later built on by us (yield), and the react policy's trigger rounds (firing band).
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-count/policy13.py  -> rows13p.jsonl.gz, policy13_log.txt (tee)"""
import gzip, json, os, sys, time
from collections import deque
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cover13 as C  # noqa: E402  (paths, guards, constants)
G, cutlib, common, c9 = C.G, C.cutlib, C.common, C.c9
cheb = cutlib.cheb
R150 = int(os.environ.get("ARG13_H", "150"))   # horizon (default r150, the lever); 300 for the horizon check
LAGS = (0, 2)


def live_paths(st, g, reach, S, ctx):
    src = [t for t, b in st.bld.items() if b["team"] == S and b["kind"] == "harvester" and ctx.env(t) == G.ORE_TI and t in reach]
    seen = set(src)
    dq = deque(src)
    while dq:
        t = dq.popleft()
        for q in g["edges"].get(t, ()):
            if q == G.CORE or q in seen or q not in reach:
                continue
            seen.add(q)
            dq.append(q)
    return frozenset(t for t in seen if g["nodes"].get(t) in C.BELTS)


def analyze(g0):
    path, S = g0["path"], g0["seat"]
    O = cutlib.other(S)
    ctx = cutlib.Ctx(path)
    core, block = ctx.core[S], ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)

    per = {}
    occ = {}
    ring2 = set((x, y) for x in range(min(c[0] for c in core) - 2, max(c[0] for c in core) + 3)
                for y in range(min(c[1] for c in core) - 2, max(c[1] for c in core) + 3) if core_d((x, y)) == 2)
    for st in G.iter_states(path):
        r = st.r
        if r > R150 + 1:
            break
        gS = G.flow_graph(st, S)
        reach = G._reach_core(gS)
        live = live_paths(st, gS, reach, S, ctx)
        el = {}
        for t in live:
            for dx, dy in C.N8:
                q = (t[0] + dx, t[1] + dy)
                if q in st.bld or q in block or q in el:
                    continue
                e = ctx.env(q)
                if e is None or e in (G.WALL, G.VOID):
                    continue
                d = core_d(q)
                if d <= 4:
                    el[q] = d
        per[r] = (live, el, {e["id"]: (e["x"], e["y"]) for e in st.bots[S]}, {e["id"]: (e["x"], e["y"]) for e in st.bots[O]})
        occ[r] = frozenset(q for q in ring2 if q in st.bld)
    rounds = sorted(per)
    ours = [l for l in ctx.life if l["team"] == S and l["kind"] in C.INC]

    def scale(r):
        return 100 + sum(C.INC[l["kind"]] for l in ours if l["born"] <= r and (l["died"] is None or l["died"] > r))
    builds = sorted((l["born"], C.BASE[l["kind"]]) for l in ours)
    later = {}
    for l in ctx.life:
        if l["team"] == S and l["kind"] != "builder_bot":
            later.setdefault((l["x"], l["y"]), []).append(l["born"])

    def moves(r, q):
        stands = [(q[0] + dx, q[1] + dy) for dx, dy in C.N4 if ctx.env((q[0] + dx, q[1] + dy)) not in (None, G.WALL, G.VOID)]
        ds = [min(abs(p[0] - s[0]) + abs(p[1] - s[1]) for s in stands) for p in per[r][2].values()] if stands else []
        return min(ds) if ds else None

    # pre<b>: first EL round per tile with d <= b
    first = {}
    for r in rounds:
        if r > R150:
            break
        for q, d in per[r][1].items():
            first.setdefault(q, (r, d))
    # react: mark rounds and lay rounds
    lay = {}
    trig_rounds = 0
    trig_events = 0
    prev_trig = False
    for r in rounds:
        if r > R150:
            break
        live, el, ob, eb = per[r]
        new = []
        hit = False
        for bid, p in eb.items():
            near = [q for q in el if cheb(q, p) <= 2]
            if not near:
                continue
            seen_bot = ctx.visible(S, p, r, bots_only=True)
            seen_any = seen_bot or ctx.visible(S, p, r)
            if not seen_any:
                continue
            hit = True
            lag = 0 if seen_bot else 2
            for q in sorted(near, key=lambda q: (cheb(q, p), q)):
                if q not in lay and q not in [x[0] for x in new]:
                    new.append((q, lag))
        if hit:
            trig_rounds += 1
            if not prev_trig:
                trig_events += 1
        prev_trig = hit
        for i, (q, lag) in enumerate(new):
            mv = moves(r, q)
            if mv is None:
                continue
            lay[q] = r + lag + mv + 1 + i
    pol = {}
    for name in ("pre2", "pre3", "pre4", "react", "pre2+react"):
        mined = {}
        for q, (r0, d) in first.items():
            b = {"pre2": 2, "pre3": 3, "pre4": 4}.get(name.split("+")[0]) if name.startswith("pre") else None
            if b is not None and d <= b:
                mined[q] = r0
        if "react" in name:
            for q, rl in lay.items():
                if rl <= R150:
                    mined[q] = min(mined.get(q, 10 ** 6), rl)
        ti = st_ = yl = 0
        for q, r0 in mined.items():
            sc = scale(r0)
            ti += (6 * sc) // 100
            st_ += sum(c for (b2, c) in builds if r0 < b2 <= R150) * 0.01
            if any(r0 < b2 <= R150 for b2 in later.get(q, [])):
                yl += 1
        pol[name] = {"n": len(mined), "ti": ti, "scale_term": round(st_, 2), "yield": yl, "mined": {"%d,%d" % q: r for q, r in mined.items()}}
    # enemy builders at pre2-mined tiles after the mine round while the tile is still empty in the base (rounds <= R150):
    # ending a turn orthogonally next to it (a stand from which it could build there: blocked under pre2) or on it (R-MIN-08)
    m2 = pol["pre2"]["mined"]
    stand_ev, on_ev = set(), set()
    for r in rounds:
        if r > R150:
            break
        for bid, p in per[r][3].items():
            for k, r0 in m2.items():
                q = tuple(int(v) for v in k.split(","))
                if r0 > r or q in occ.get(r, ()):
                    continue
                if abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1:
                    stand_ev.add((bid, k))
                elif p == q:
                    on_ev.add((bid, k))
    pre2_stand = len(stand_ev)
    pre2_on = len(on_ev)
    pre2_on_builders = len(set(b for b, k in on_ev))
    # spikes touching live paths
    sp = []
    for l in ctx.spikes[O]:
        rp = l["born"]
        if rp > R150 or rp - 1 not in per:
            continue
        t = (l["x"], l["y"])
        live = per[rp - 1][0]
        if not any((t[0] + dx, t[1] + dy) in live for dx, dy in C.N8):
            continue
        rec = {"id": l["id"], "rp": rp, "x": t[0], "y": t[1], "core_d": core_d(t), "in_EL": t in per[rp - 1][1]}
        f = first.get(t)
        rec["first_EL"] = f[0] if f else None
        rec["react_lay"] = lay.get(t)
        sp.append(rec)
    return {"gid": g0["gid"], "arm": g0["arm"], "map": g0["map"], "team": g0["team"], "seat": S, "pol": pol, "spikes": sp,
            "trig_rounds": trig_rounds, "trig_events": trig_events, "pre2_stand": pre2_stand, "pre2_on": pre2_on,
            "pre2_on_builders": pre2_on_builders,
            "el_sizes": [len(per[r][1]) for r in rounds if r <= R150 and per[r][0]]}


def work(g):
    t = time.time()
    res = analyze(g)
    res["sec"] = round(time.time() - t, 1)
    return res


def main():
    print("$ FLORENT_SCRATCH=... ARG13_H=%d python3 -I experiments/2026-11-27-arg13-count/policy13.py\n" % R150)
    gs27, _ = common.load27()
    gs20, _ = c9.load9()
    gs20 = [g for g in gs20 if g["arm"] == "holdn" and os.path.isfile(g["path"])]
    games = []
    for g in gs27 + gs20:
        assert g["map"] not in common.SEEN_FORBID, g["map"]
        assert not g["holdout"], g["gid"]
        G.refuse_holdout(g["path"], g["map"], g["team_id"])
        G.refuse_holdout(g["path"], g["map"], common.OUR_ID)
        games.append(g)
    print("games: %d" % len(games))
    out = []
    with Pool(4) as p:
        for i, r in enumerate(p.imap(work, games)):
            out.append(r)
            if i % 10 == 0:
                print(i, r["gid"][:8], r["map"], r["sec"], "s", flush=True)
    with gzip.open(os.path.join(HERE, "rows13p.jsonl.gz" if R150 == 150 else "rows13p_h%d.jsonl.gz" % R150), "wt") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print("done", len(out), "games")


if __name__ == "__main__":
    main()
