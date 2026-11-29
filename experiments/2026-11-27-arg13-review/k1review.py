"""k1review: independent recounts for the review of selection argument 13 (K1 ring-2 mines). No verdict, no bot change.

Same 70 server games and guards as experiments/2026-11-27-arg13-count/cover13.py (imports it read-only: its game list, asserts,
holdout guards; graphfeat.refuse_holdout on both team ids). Tables on the 60 non-oresund games, our side.

Per game, for r <= 300: live(r) (policy13.live_paths), EL2(r) = empty, not wall/void, outside our 4x4 block, Chebyshev 2 from our
core, 8-adjacent to live(r). pre2 mine round of a tile = first EL2 round (+ L). Per mine: Ti floor(6 x scale/100), scale term
0.01 x base cost of our builds in (r0, COST_H].

1. Cost-rule mirrors that follow the rule text of the argument (7.2, 7.4): (ㄱ) cuts are first cuts <= r150 only; gain counted to
   r300; mines laid <= MH (150 or 300) with the scale term to r300; per game either every blocked spike (ALL) or only the
   earliest blocked spike (FIRST, "판마다 첫 것"); lay delay L in {0, 5, 8} (8 = the argument's own W); shift D.
2. Puppet shift feasibility (tools/replay/branch.py retry): for each pre2-blocked first-cut spike (L = 0) the placer's tile at
   rp .. rp+4 (the retry window is 5 rounds); candidate tiles = its 4 orthogonal neighbours other than the spike tile, legal
   (env not wall/void, no building and no bot at rp-1, not in our 4x4 block, not pre2-mined by rp-1), reaching a recorded target
   (an entity of ours on the spike tile's 8 neighbours at rp-1, as the puppet's rule) and, stricter, 8-adjacent to a live(rp-1)
   tile that the spike tile touched (cuts the same delivering path).
3. Another enemy spike alive on the 8 neighbours of the blocked spike tile at rp-1 (the bot's K1 never names such a tile, I8 H2).
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-review/k1review.py > experiments/2026-11-27-arg13-review/k1review_log.txt"""
import gzip, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
CNT = os.path.join(HERE, "..", "2026-11-27-arg13-count")
CUT = os.path.join(HERE, "..", "2026-11-27-cut-count")
sys.path.insert(0, CNT)
os.environ.setdefault("ARG13_H", "150")
import cover13 as C  # noqa: E402
import policy13 as P  # noqa: E402
G, cutlib, common, c9 = C.G, C.cutlib, C.common, C.c9
cheb = cutlib.cheb
HMAX = 300


def analyze(g0):
    path, S = g0["path"], g0["seat"]
    O = cutlib.other(S)
    ctx = cutlib.Ctx(path)
    core, block = ctx.core[S], ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)
    need = set()
    for l in ctx.spikes[O]:
        if l["born"] <= 150:
            need |= set(range(l["born"] - 1, l["born"] + 5))
    first = {}
    snap = {}
    for st in G.iter_states(path):
        r = st.r
        if r > HMAX:
            break
        gS = G.flow_graph(st, S)
        reach = G._reach_core(gS)
        live = P.live_paths(st, gS, reach, S, ctx)
        for t in live:
            for dx, dy in C.N8:
                q = (t[0] + dx, t[1] + dy)
                if q in st.bld or q in block or q in first:
                    continue
                e = ctx.env(q)
                if e is None or e in (G.WALL, G.VOID):
                    continue
                if core_d(q) == 2:
                    first[q] = r
        if r in need:
            bots = {}
            for T in "AB":
                for e in st.bots[T]:
                    bots[e["id"]] = (e["x"], e["y"])
            snap[r] = {"live": live, "bld": dict((k, v["team"]) for k, v in st.bld.items()), "bots": bots,
                       "botpos": set(bots.values()), "ourbots": set((e["x"], e["y"]) for e in st.bots[S])}
    ours = [l for l in ctx.life if l["team"] == S and l["kind"] in C.INC]

    def scale(r):
        return 100 + sum(C.INC[l["kind"]] for l in ours if l["born"] <= r and (l["died"] is None or l["died"] > r))
    builds = sorted((l["born"], C.BASE[l["kind"]]) for l in ours)
    mines = []
    for q, r0 in first.items():
        mines.append({"t": list(q), "r0": r0, "ti": (6 * scale(r0)) // 100,
                      "term300": round(sum(c for (b, c) in builds if r0 < b <= 300) * 0.01, 3),
                      "term_end": round(sum(c for (b, c) in builds if r0 < b) * 0.01, 3)})
    # spikes: shift feasibility and neighbour spikes
    sp = []
    alive = [(l["x"], l["y"], l["born"], l["died"], l["id"]) for l in ctx.spikes[O]]
    for l in ctx.spikes[O]:
        rp = l["born"]
        if rp > 150 or (rp - 1) not in snap:
            continue
        T = (l["x"], l["y"])
        s1 = snap[rp - 1]
        live = s1["live"]
        touch = [t for t in live if cheb(t, T) == 1]
        if not touch or core_d(T) != 2:
            continue
        nb_spike = any(cheb((x, y), T) == 1 and b <= rp - 1 and (d is None or d > rp - 1) and i != l["id"]
                       for x, y, b, d, i in alive)
        targets = [q for q, tm in s1["bld"].items() if tm == S and cheb(q, T) == 1]
        targets += [p for p in s1["ourbots"] if cheb(p, T) == 1]   # the puppet's enemy_at counts our bots too
        ba = [b for b in ctx.build_at.get((rp, T[0], T[1]), []) if b[1] == O]
        pl = ba[0][0] if ba else None
        feas_any = feas_path = False
        stands = []
        for rr in range(rp, rp + 5):
            s = snap.get(rr)
            if s and pl in s["bots"]:
                stands.append(s["bots"][pl])
        for st_ in dict.fromkeys(stands):
            for dx, dy in C.N4:
                q = (st_[0] + dx, st_[1] + dy)
                if q == T:
                    continue
                e = ctx.env(q)
                if e is None or e in (G.WALL, G.VOID) or q in s1["bld"] or q in s1["botpos"] or q in block:
                    continue
                if core_d(q) == 2 and first.get(q, 10 ** 6) <= rp - 1:
                    continue
                if any(cheb(q, t) == 1 for t in targets):
                    feas_any = True
                if any(cheb(q, t) == 1 for t in touch):
                    feas_path = True
        sp.append({"id": l["id"], "rp": rp, "x": T[0], "y": T[1], "first2": first.get(T), "nb_spike": nb_spike,
                   "feas_any": feas_any, "feas_path": feas_path, "placer_found": bool(stands)})
    return {"gid": g0["gid"], "map": g0["map"], "team": g0["team"], "mines": mines, "sp": sp}


def main():
    print("$ FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-review/k1review.py > experiments/2026-11-27-arg13-review/k1review_log.txt\n")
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
    assert len(games) == 70, len(games)
    with Pool(4) as p:
        out = list(p.imap(analyze, games))
    with gzip.open(os.path.join(HERE, "k1review_rows.jsonl.gz"), "wt") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    report(out)


def report(out):
    cut = [json.loads(l) for l in gzip.open(os.path.join(CUT, "rows_ours.jsonl.gz"), "rt")]
    cut = {r["gid"]: r for r in cut if r["is_us"]}
    ng = [g for g in out if g["map"] != "oresund"]
    print("games %d, non-oresund %d" % (len(out), len(ng)))
    # first cuts <= r150 by spike, saved rounds to r300 (as tables13p / shiftmirror13)
    def firsts(gid, H=300, CUTH=150):
        res = []
        for h in cut[gid]["res"]["harv"]:
            if not h["cuts"]:
                continue
            cu = h["cuts"][0]
            if cu.get("cause") != "spike" or cu["r"] > CUTH or not cu.get("spike"):
                continue
            end = min(H, h["r_last"])
            conn = sum(max(0, min(b, end) - max(a, cu["r"]) + 1) for a, b in h["conn_iv"] if b >= cu["r"])
            res.append((cu["spike"]["id"], cu["spike"]["x"], cu["spike"]["y"], cu["spike"]["born"], max(0, end - cu["r"] + 1 - conn)))
        return res
    print("\n## 1. Blocked first cuts <= r150 (pre2, d = 2 live contact) by lay delay L\n")
    for L in (0, 5, 8):
        n = 0
        tot = 0
        for g in ng:
            first2 = {tuple(m["t"]): m["r0"] for m in g["mines"]}
            for sid, x, y, rp, sv in firsts(g["gid"], CUTH=150):
                tot += 1
                r0 = first2.get((x, y))
                if r0 is not None and r0 <= 150 and r0 + L <= rp - 1:
                    n += 1
        print("L = %d: blocked %d / %d first spike cuts" % (L, n, tot))
    print("\n## 2. Cost-rule mirrors (per game, benefit 2.5 x saved rounds to r300 of blocked first cuts <= r150; pass = benefit >= cost)\n")
    print("| scope | mines laid <= | L | D (re-cut) | games with a block | cost misses | share | rule (<= half) |")
    print("|---|---|---|---|---|---|---|---|")
    for scope in ("ALL", "FIRST"):
        for MH in (300, 150):
            for L in (0, 8):
                for D in (None, 40, 20, 10):
                    hit = miss = 0
                    for g in ng:
                        first2 = {tuple(m["t"]): m["r0"] for m in g["mines"]}
                        bl = []
                        for sid, x, y, rp, sv in firsts(g["gid"], CUTH=150):
                            r0 = first2.get((x, y))
                            if r0 is not None and r0 <= MH and r0 + L <= rp - 1:
                                bl.append((rp, sid, sv))
                        if not bl:
                            continue
                        if scope == "FIRST":
                            s0 = min(bl)[1]
                            bl = [b for b in bl if b[1] == s0]
                        b = sum(2.5 * (sv if D is None else min(D, sv)) for rp, sid, sv in bl)
                        if b <= 0:
                            continue
                        c = sum(m["ti"] + m["term300"] for m in g["mines"] if m["r0"] <= MH)
                        hit += 1
                        miss += b < c
                    print("| %s | r%d | %d | %s | %d | %d | %d%% | %s |" % (scope, MH, L, "never" if D is None else D, hit, miss,
                          round(100 * miss / hit) if hit else 0, "pass" if miss * 2 <= hit else "FAIL"))
    print("\n## 2b. Horizon = the harvester's end in the base (no cap; the mechanism's own horizon), cuts <= r150, mines <= r150, FIRST and ALL\n")
    print("| scope | L | D | games with a block | cost misses | share | rule |")
    print("|---|---|---|---|---|---|---|")
    for scope in ("ALL", "FIRST"):
        for L in (0, 8):
            for D in (None, 40, 20, 10):
                hit = miss = 0
                for g in ng:
                    first2 = {tuple(m["t"]): m["r0"] for m in g["mines"]}
                    bl = []
                    for sid, x, y, rp, sv in firsts(g["gid"], H=10 ** 6, CUTH=150):
                        r0 = first2.get((x, y))
                        if r0 is not None and r0 <= 150 and r0 + L <= rp - 1:
                            bl.append((rp, sid, sv))
                    if not bl:
                        continue
                    if scope == "FIRST":
                        s0 = min(bl)[1]
                        bl = [b for b in bl if b[1] == s0]
                    b = sum(2.5 * (sv if D is None else min(D, sv)) for rp, sid, sv in bl)
                    if b <= 0:
                        continue
                    c = sum(m["ti"] + m["term_end"] for m in g["mines"] if m["r0"] <= 150)
                    hit += 1
                    miss += b < c
                print("| %s | %d | %s | %d | %d | %d%% | %s |" % (scope, L, "never" if D is None else D, hit, miss,
                      round(100 * miss / hit) if hit else 0, "pass" if miss * 2 <= hit else "FAIL"))
    print("\n## 3. Blocked spikes (pre2, L = 0): could the react puppet retry beside, and was another enemy spike already beside\n")
    OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
    rows = []
    for g in ng:
        fs = set(s[0] for s in firsts(g["gid"], CUTH=150))
        for s in g["sp"]:
            if s["id"] in fs and s["first2"] is not None and s["first2"] <= s["rp"] - 1:
                rows.append((next(o for o in OPP if g["team"].startswith(o)), s))
    print("| | " + " | ".join(OPP) + " | all |")
    print("|---|" + "---|" * 6)
    for name, f in (("blocked cutting spikes", lambda s: True), ("  placer track found", lambda s: s["placer_found"]),
                    ("  puppet retry tile reaching a recorded target", lambda s: s["feas_any"]),
                    ("  retry tile touching the same live path", lambda s: s["feas_path"]),
                    ("  another enemy spike beside at rp-1", lambda s: s["nb_spike"])):
        cells = [str(sum(1 for o, s in rows if o == oo and f(s))) for oo in OPP] + [str(sum(1 for o, s in rows if f(s)))]
        print("| %s | %s |" % (name, " | ".join(cells)))


if __name__ == "__main__":
    main()
