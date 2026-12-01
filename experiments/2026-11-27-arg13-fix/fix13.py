"""fix13: counts for the review fixes of selection argument 13 (docs/selection-argument-13.md section 12). Stage-3 fix counting,
no verdict, no bot change, no server call, no download.

Sample: the SELECTION windows only (they become the pre-send stop and the base rates; the adoption sample is the fresh v20 scout
games, which this script never opens). Same games, asserts and holdout guards as experiments/2026-11-27-arg13-count/cover13.py
(refuse_holdout on both team ids before any decode, forbidden maps asserted absent). match_info is never printed.

Part A (K1 as fixed, 12.3): the v20 holdn window (35 server games, 30 non-oresund), because only there do we hold the base's own
log of the same game (base26 + LOG on the record puppet, first divergence None in 35/35: experiments/2026-11-27-build-pkg3/runs/<gid>.json rec.baselog.r_div null,
run3_log.txt; files <scratch>/pkg3/srv/<gid>/rec_baselog.err copied to $PKG3SRV/<gid>/ once each .done existed, local logs of the same games). From the log:
  task of worker w     = from 'V3CLOG r=g give ore=.. w=w' to the first of: its 'DL task_drop .. rY bw@', its 'finish typ=' line,
                         the next give to w (the core's board claim, dec_claim.assign `busy`)
  branch turns         = 'DL pkg3 turn rR bN@ .. br=ld|hold|defend|emergency' (argument 12 13.1 line, written in the base log too)
  available(w, r)      = alive in the replay, holds no task at r, its turn r is not ld/hold/defend/emergency (the cover answer
                         sits after the task branch, 12.3; the core names no board-claim owner and no other alert's responder)
  Ti gate              = the last 'V3CORE .. T= C=' line at or before r: T >= C + floor(6 x scale) (harvester + mine, 3.1)
K1 models (sim; the official one is `fixed`, the design of 12.3): targets(r) = EL2 in any of the last `smooth` rounds (the core's
FLOW_WINDOW smoothing of 'delivering'; EL2 = empty, not wall/void, outside the 4x4 block, Chebyshev 2 from our core, 8-adjacent to
live(r) = belts forward-reachable from a Ti harvester in the core reach: the live upstream harvester is in the definition), not
built on now, no enemy spike on its 8 neighbours now (I8 H2), not mined. Up to `multi` open jobs: the core names the target touching
most live tiles (ties: earliest first target round, x, y) to the nearest available worker (Manhattan to an orthogonal stand, walls
ignored; pick "near": the pair with the fewest moves first); heard = named + 2 (store lag 1, R-STORE-03, + the carry turn); the
worker needs moves + 1 available rounds (walk + build). Hand-over: a worker that holds a task at a round >= heard gives the tile back
(the builder refuses, 12.3) and is not named for it again. A job ends without a mine when the tile stops being a target or the
worker dies. A mine stops counting when we build on its tile later (R-MIN-09 yield).
  fixed  multi 1, smooth 4, hand-over, pick weight, available = holds no task       (the design of 12.3)
  raw    multi 1, smooth 1, no hand-over                                           (the first run)
  near   as fixed, pick near
  multi  as fixed, every target at once                                            (not the design)
  any1   multi 1, smooth 4, any home worker (task holders too; "div" counts the task rounds a cover job took)  (not the design)
  blocked first cut   = first spike cut <= r150 (cut count rows) whose spike tile holds a standing model mine at rp - 1
  cost mirror         = per game, FIRST (the earliest blocked spike's harvesters, 7.2 "판마다 첫 것"), gain 2.5 x the base's lost
                        connected rounds of those harvesters to r300; cost = model mines laid <= r300: floor(6 x scale) + 0.01 x
                        base cost of our builds after the mine to r300 (as k1review.py); D = re-cut after D rounds
Part B (n6 base rate, 12.4): scenes = an enemy builder ends a turn orthogonally beside a standing model mine (tile empty in the base)
at s <= r150, after the approach form (Chebyshev <= 3 of the tile for >= 5 consecutive rounds ending at s; review 10); one scene per
(builder, tile). entries(q, r) = the entry belts (belt with an edge into the core) that the live tiles 8-adjacent to q flow into.
n6 = some enemy spike born in (s, s + 40] on a tile without a standing model mine at rp - 1, touching live(rp - 1) tiles whose
entries meet entries(q, s), that cuts some Ti harvester within 9 rounds of birth (any cut of the cut count rows, any builder).
(ii) fact = no enemy spike born in (s, s + 10] cuts the same entry within 9 rounds. Scenes for the models fixed and any1.
Part C (K2 live upstream, 12.5): all 60 non-oresund games of both windows (replays only): the first spike cuts <= r150 whose
spike later died, split by what died first (k2dead.py), with the lost-tile tests of reconn13b.py (empty, no enemy spike beside,
in core vision) and two knowledge probes for the builder gate: the nearest builder of ours at sd + 1 had the harvester tile in its
vision (r2 20) in [harvester death, sd + 1] (it knows the harvester gone) / in [cut, sd + 1] (it saw it alive after the loss).
K2 cases left under the fixed K1: v20 games by the Part A model; PKG2 games by pre2 with the Part A median lay delay (model).
Part D (w1): removed tiles of the free K2 cases with an 8-neighbour out of the core's vision (r2 36 from a core tile).
  FLORENT_SCRATCH=<scratch>/florent PKG3SRV=<scratch>/pkg3/srv python3 -I experiments/2026-11-27-arg13-fix/fix13.py
  -> fix13_rows.jsonl.gz, fix13_log.txt (stdout)"""
import gzip, json, os, re, statistics as stt, sys
from collections import Counter, deque
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
CNT = os.path.join(HERE, "..", "2026-11-27-arg13-count")
REV = os.path.join(HERE, "..", "2026-11-27-arg13-review")
sys.path.insert(0, CNT)
os.environ.setdefault("ARG13_H", "150")
import cover13 as C  # noqa: E402
import policy13 as P  # noqa: E402
G, cutlib, common, c9 = C.G, C.cutlib, C.common, C.c9
cheb = cutlib.cheb
HMAX = 300
SRV = os.environ["PKG3SRV"]   # a copy of <scratch>/pkg3/srv/<gid>/rec_baselog.err (copied once each .done exists)
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
short = lambda t: next(o for o in OPP if t.startswith(o))

GIVE = re.compile(r"^V3CLOG r=(\d+) give ore=\((\d+),(\d+)\) w=(\d+)")
DROP = re.compile(r"^DL task_drop \S+ r(\d+) b(\d+)@")
FIN = re.compile(r"^V3LOG r=(\d+) id=(\d+) num=(\d+) .*finish typ=")
TURN = re.compile(r"^DL pkg3 turn r(\d+) b(\d+)@\S+ u\d+ \S+ br=(\w+)")
CORE = re.compile(r"^V3CORE .* r=(\d+) .*T=(-?\d+) C=(\d+)")
IDN = re.compile(r"id=(\d+) num=(\d+)")


def parse_log(path):
    gives, ends, turns, core, idof = [], {}, {}, [], {}
    last = 0
    for ln in open(path, errors="replace"):
        m = GIVE.match(ln)
        if m:
            gives.append((int(m.group(1)), int(m.group(4))))
            continue
        m = DROP.match(ln)
        if m:
            ends.setdefault(int(m.group(2)), []).append(int(m.group(1)))
            continue
        m = TURN.match(ln)
        if m:
            turns.setdefault(int(m.group(2)), set()).add(int(m.group(1)))
            continue
        m = CORE.match(ln)
        if m:
            core.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
            continue
        m = FIN.match(ln)
        if m:
            ends.setdefault(int(m.group(3)), []).append(int(m.group(1)))
        for a, b in IDN.findall(ln):
            idof[int(b)] = int(a)
        m = re.match(r"^V3\w* r=(\d+)", ln)
        if m:
            last = max(last, int(m.group(1)))
    tasks = {}
    for (g, w) in gives:
        nxt = [r2 for (r2, w2) in gives if w2 == w and r2 > g]
        e = [x for x in ends.get(w, []) if x >= g]
        tasks.setdefault(w, []).append((g, min(e + nxt + [10 ** 6])))
    return {"tasks": tasks, "turns": turns, "core": sorted(core), "idof": idof, "last": last}


def entries_of(g, live):
    """live tile -> frozenset of entry belts (belts with an edge into CORE) it flows into (forward along edges)."""
    out = {}
    for t in live:
        seen, dq, ent = {t}, deque([t]), set()
        while dq:
            u = dq.popleft()
            for q in g["edges"].get(u, ()):
                if q == G.CORE:
                    ent.add(u)
                elif q in live and q not in seen:
                    seen.add(q)
                    dq.append(q)
        out[t] = frozenset(ent)
    return out


def analyze(job):
    g0, logp = job
    path, S = g0["path"], g0["seat"]
    O = cutlib.other(S)
    ctx = cutlib.Ctx(path)
    core, block = ctx.core[S], ctx.block[S]

    def core_d(p):
        return min(cheb(p, q) for q in core)
    lg = parse_log(logp) if logp else None
    ours = [l for l in ctx.life if l["team"] == S and l["kind"] in C.INC]

    def scale(r):
        return 100 + sum(C.INC[l["kind"]] for l in ours if l["born"] <= r and (l["died"] is None or l["died"] > r))
    builds = sorted((l["born"], C.BASE[l["kind"]]) for l in ours)
    later = {}
    for l in ctx.life:
        if l["team"] == S and l["kind"] != "builder_bot":
            later.setdefault((l["x"], l["y"]), []).append(l["born"])
    per = {}
    for st in G.iter_states(path):
        r = st.r
        if r > HMAX:
            break
        gS = G.flow_graph(st, S)
        reach = G._reach_core(gS)
        live = P.live_paths(st, gS, reach, S, ctx)
        el2 = {}
        for t in live:
            for dx, dy in C.N8:
                q = (t[0] + dx, t[1] + dy)
                if q in st.bld or q in block or q in el2:
                    continue
                e = ctx.env(q)
                if e is None or e in (G.WALL, G.VOID) or core_d(q) != 2:
                    continue
                el2[q] = sum(1 for dx2, dy2 in C.N8 if (q[0] + dx2, q[1] + dy2) in live)
        esp = [(e["x"], e["y"]) for e in st.ents if e["team"] == O and e["kind"] == "spike"]
        tg = {q: n for q, n in el2.items() if not any(cheb(q, s) <= 1 for s in esp)}
        per[r] = {"live": live, "ent": entries_of(gS, live), "tg": tg, "el2": el2, "esp": esp, "bld": frozenset(st.bld),
                  "eb": {e["id"]: (e["x"], e["y"]) for e in st.bots[O]}}
    rounds = sorted(per)
    res = {"gid": g0["gid"], "arm": g0["arm"], "map": g0["map"], "opp": short(g0["team"]), "seat": S, "n_rounds": len(rounds)}
    if lg is None:
        return res
    # ---- Part A: the K1 model
    idnum = lg["idof"]
    alive_ids = {l["id"]: l for l in ctx.bots[S]}

    def pos(n, r):
        i = idnum.get(n)
        if i is None or i not in ctx.bpos:
            return None
        return ctx.bpos[i].get(r)

    def holds(n, r):
        return any(a <= r < b for a, b in lg["tasks"].get(n, ()))

    def avail(n, r):
        return pos(n, r) is not None and not holds(n, r) and r not in lg["turns"].get(n, ())

    def ti_ok(r):
        cs = [c for c in lg["core"] if c[0] <= r]
        if not cs:
            return False
        _, T, Cc = cs[-1]
        return T >= Cc + (6 * scale(r)) // 100
    first_tg = {}
    for r in rounds:
        for q in per[r]["tg"]:
            first_tg.setdefault(q, r)
    nums = sorted(idnum)

    def targets(r, smooth):
        """tile -> weight: EL2 in any of the last `smooth` rounds (the core's FLOW_WINDOW smoothing of 'delivering'), not
        built on now, no enemy spike on its 8 neighbours now."""
        out = {}
        for rr in range(r - smooth + 1, r + 1):
            if rr in per:
                for q, n in per[rr]["el2"].items():
                    out[q] = max(out.get(q, 0), n)
        bl, esp = per[r]["bld"], per[r]["esp"]
        return {q: n for q, n in out.items() if q not in bl and not any(cheb(q, s) <= 1 for s in esp)}

    def sim(multi, smooth, handover, pick, anyw=False):
        av = (lambda n, r: pos(n, r) is not None and r not in lg["turns"].get(n, ())) if anyw else avail
        mined, yielded, jobs, cur = {}, {}, [], []
        noidle_r = noti_r = 0
        refused = {}
        for r in rounds:
            for q in list(mined):
                if q not in yielded and any(mined[q] < b <= r for b in later.get(q, [])):
                    yielded[q] = r
            tg = targets(r, smooth)
            keep = []
            for job in cur:
                q, n = job["q"], job["w"]
                if q not in tg or q in mined:
                    job["end"] = ("untarget", r)
                elif pos(n, r) is None:
                    job["end"] = ("dead", r)
                elif handover and r >= job["heard"] and holds(n, r):
                    job["end"] = ("handover", r)
                    refused.setdefault(q, set()).add(n)
                elif r >= job["heard"] and av(n, r):
                    job["used"] += 1
                    job["div"] += holds(n, r)
                    if job["used"] >= job["need"]:
                        mined[q] = r
                        job["end"] = ("mine", r)
                else:
                    if r >= job["heard"]:
                        job["wait"] += 1
                    keep.append(job)
                    continue
                if "end" in job:
                    jobs.append(job)
                else:
                    keep.append(job)
            cur = keep
            busyw = set(j["w"] for j in cur)
            busyq = set(j["q"] for j in cur)
            while len(cur) < multi:
                open_ = [q for q in tg if q not in mined and q not in busyq]
                if not open_:
                    break
                if not ti_ok(r):
                    noti_r += 1
                    break
                pairs = []
                for q in open_:
                    stands = [(q[0] + dx, q[1] + dy) for dx, dy in C.N4 if ctx.env((q[0] + dx, q[1] + dy)) not in (None, G.WALL, G.VOID)]
                    if not stands:
                        continue
                    for n in nums:
                        p_ = pos(n, r)
                        if p_ is None or n in busyw or n in refused.get(q, ()) or not av(n, r):
                            continue
                        d = min(abs(p_[0] - s[0]) + abs(p_[1] - s[1]) for s in stands)
                        key = (-tg[q], first_tg.get(q, r), q, d, n) if pick == "weight" else (d, -tg[q], first_tg.get(q, r), q, n)
                        pairs.append((key, q, n, d))
                if not pairs:
                    noidle_r += 1
                    break
                if pick == "weight":
                    q0 = min(pairs)[1]
                    key, q, n, d = min(x for x in pairs if x[1] == q0)
                else:
                    key, q, n, d = min(pairs)
                cur.append({"q": q, "w": n, "named": r, "heard": r + 2, "need": d + 1, "used": 0, "wait": 0, "div": 0,
                            "first_tg": first_tg.get(q, r)})
                busyw.add(n)
                busyq.add(q)
        for job in cur:
            job["end"] = ("open", rounds[-1])
            jobs.append(job)
        return mined, yielded, jobs, noidle_r, noti_r

    VAR = {"raw": (1, 1, False, "weight"), "fixed": (1, 4, True, "weight"), "near": (1, 4, True, "near"),
           "multi": (99, 4, True, "weight"), "any1": (1, 4, False, "weight", True)}
    res["var"] = {}
    stand_of = {}
    for name, prm in VAR.items():
        mined, yielded, jobs, noidle_r, noti_r = sim(*prm)

        def standing(q, r, mined=mined, yielded=yielded):
            return q in mined and mined[q] <= r and (q not in yielded or yielded[q] > r)
        stand_of[name] = (standing, mined)
        mines = []
        for q, r0 in sorted(mined.items(), key=lambda x: x[1]):
            mines.append({"t": list(q), "r0": r0, "ti": (6 * scale(r0)) // 100,
                          "term300": round(sum(c for (b, c) in builds if r0 < b <= 300) * 0.01, 3)})
        tg_runs = Counter()
        for r in rounds:
            for q in targets(r, prm[1]):
                tg_runs[q] += 1
        named = set(j["q"] for j in jobs)
        res["var"][name] = {"mines": mines, "noidle_rounds": noidle_r, "noti_rounds": noti_r,
                            "jobs": [{"q": list(j["q"]), "w": j["w"], "named": j["named"], "end": j["end"], "need": j["need"],
                                      "wait": j["wait"], "div": j["div"], "first_tg": j["first_tg"]} for j in jobs],
                            "recall16": [sum(1 for q, k in tg_runs.items() if k >= 16),
                                         sum(1 for q, k in tg_runs.items() if k >= 16 and q in named)]}
    standing, mined = stand_of["fixed"]
    sp = []
    for l in ctx.spikes[O]:
        rp = l["born"]
        if rp - 1 not in per or rp > HMAX:
            continue
        T = (l["x"], l["y"])
        lv = per[rp - 1]["live"]
        touch = [t for t in lv if cheb(t, T) == 1]
        ents = set()
        for t in touch:
            ents |= per[rp - 1]["ent"].get(t, frozenset())
        sp.append({"id": l["id"], "rp": rp, "x": T[0], "y": T[1], "d": core_d(T), "touch": bool(touch), "ents": sorted(ents),
                   "mined": {nm: f(T, rp - 1) for nm, (f, _) in stand_of.items()}})
    res["spikes"] = sp
    # ---- Part B: (ii) scenes on standing model mines, approach form, entries (models fixed and any1)
    res["scenes"] = {}
    for vn in ("fixed", "any1"):
        standing, mined = stand_of[vn]
        scenes = []
        seen_pair = set()
        run = {}
        for r in rounds:
            if r > 150:
                break
            eb = per[r]["eb"]
            for bid, p in eb.items():
                for q in [q for q in mined if standing(q, r) and q not in per[r]["bld"]]:
                    k = (bid, q)
                    run[k] = run.get(k, 0) + 1 if cheb(p, q) <= 3 else 0
                    if abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1 and k not in seen_pair:
                        seen_pair.add(k)
                        ents = set()
                        for dx, dy in C.N8:
                            t = (q[0] + dx, q[1] + dy)
                            if t in per[r]["live"]:
                                ents |= per[r]["ent"].get(t, frozenset())
                        scenes.append({"b": bid, "q": list(q), "s": r, "appr": run[k] >= 5, "ents": sorted(ents)})
            for k in [k for k in run if k[0] not in eb]:
                run[k] = 0
        res["scenes"][vn] = scenes
    return res


def part_c(g0, p13):
    """K2 cases: first spike cuts <= r150 whose spike died; what died first; lost-tile tests; knowledge probes."""
    cutrow = CUTROWS[g0["gid"]]
    g13 = G13[g0["gid"]]
    sp = {s["id"]: s for s in g13["spikes"]}
    cases = []
    for h in cutrow["res"]["harv"]:
        if not h["cuts"]:
            continue
        cu = h["cuts"][0]
        if cu.get("cause") != "spike" or cu["r"] > 150 or not cu.get("spike"):
            continue
        s = sp[cu["spike"]["id"]]
        if s["died"] is None:
            continue
        cases.append((h, cu, s))
    if not cases:
        return []
    S = g0["seat"]
    O = cutlib.other(S)
    ctx = cutlib.Ctx(g0["path"])
    need = set()
    for h, cu, s in cases:
        need |= {cu["r"] - 1, cu["r"], s["died"] + 1}
    states = {}
    for st in G.iter_states(g0["path"]):
        if st.r in need:
            states[st.r] = st
        if st.r > max(need):
            break
    out = []
    for h, cu, s in cases:
        st0, st1, st2 = states.get(cu["r"] - 1), states.get(cu["r"]), states.get(s["died"] + 1)
        if not (st0 and st1 and st2):
            continue
        g_ = G.flow_graph(st0, S)
        reach0 = G._reach_core(g_)
        Pth, dist, dcore = cutlib.path_info(g_, reach0, (h["x"], h["y"]))
        removed = [t for t in Pth if t != (h["x"], h["y"]) and (st1.bld.get(t) is None or st1.bld[t]["id"] != st0.bld[t]["id"])]
        if not removed:
            continue
        free = True
        nbr_out = 0
        spike_out = 0
        for t in removed:
            b = st2.bld.get(t)
            if b is not None:
                free = False
            if any(e["team"] == O and e["kind"] == "spike" and cheb((e["x"], e["y"]), t) <= 1 for e in st2.ents):
                free = False
            vis = any((q[0] - t[0]) ** 2 + (q[1] - t[1]) ** 2 <= cutlib.CORE_VIS for q in ctx.core[S])
            if not vis:
                free = False
            outs = [(t[0] + dx, t[1] + dy) for dx, dy in C.N8 if not any((q[0] - t[0] - dx) ** 2 + (q[1] - t[1] - dy) ** 2 <= cutlib.CORE_VIS
                                                                       for q in ctx.core[S])]
            nbr_out += bool(outs)
            spike_out += any(e["team"] == O and e["kind"] == "spike" and (e["x"], e["y"]) in outs for e in st2.ents)
        sd = s["died"]
        dead_first = sd > h["r_last"]
        # the nearest builder of ours at sd + 1 (to a removed tile) and what it saw of the harvester tile
        H = (h["x"], h["y"])
        best = None
        for l in ctx.bots[S]:
            p = ctx.bpos[l["id"]].get(sd + 1)
            if p is None:
                continue
            d = min(abs(p[0] - t[0]) + abs(p[1] - t[1]) for t in removed)
            if best is None or d < best[0]:
                best = (d, l["id"])
        saw_gone = saw_alive = None
        if best is not None:
            bp = ctx.bpos[best[1]]
            vis20 = lambda rr: bp.get(rr) is not None and (bp[rr][0] - H[0]) ** 2 + (bp[rr][1] - H[1]) ** 2 <= 20
            if dead_first:
                saw_gone = any(vis20(rr) for rr in range(h["r_last"], sd + 2))
            else:
                saw_alive = any(vis20(rr) for rr in range(cu["r"], sd + 2))
        pre2 = p13.get("%d,%d" % (s["x"], s["y"]))
        out.append({"gid": g0["gid"], "arm": g0["arm"], "opp": short(g0["team"]), "dead_first": dead_first, "free": free, "sd": sd,
                    "rp": s["rp"], "sx": s["x"], "sy": s["y"], "sid": s["id"], "n_removed": len(removed), "nbr_out": nbr_out,
                    "spike_out": spike_out, "saw_gone": saw_gone, "saw_alive": saw_alive, "pre2_r0": pre2})
    return out


def init_c():
    global CUTROWS, G13
    CUTROWS = {}
    for l in gzip.open(os.path.join(C.CUT, "rows_ours.jsonl.gz"), "rt"):
        r = json.loads(l)
        if r["is_us"]:
            CUTROWS[r["gid"]] = r
    G13 = {g["gid"]: g for g in (json.loads(l) for l in gzip.open(os.path.join(CNT, "rows13.jsonl.gz"), "rt"))}


def work_c(job):
    g0, p13 = job
    return part_c(g0, p13)


def main():
    print("$ FLORENT_SCRATCH=... PKG3SRV=... python3 -I experiments/2026-11-27-arg13-fix/fix13.py > experiments/2026-11-27-arg13-fix/fix13_log.txt\n")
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
    jobs = []
    for g in gs20:
        if g["map"] == "oresund":
            continue
        lp = os.path.join(SRV, g["gid"], "rec_baselog.err")
        assert "--c-only" in sys.argv or os.path.isfile(lp), lp
        jobs.append((g, lp))
    assert len(jobs) == 30, len(jobs)
    if "--c-only" in sys.argv:
        outA = []
    else:
        with Pool(4) as p:
            outA = list(p.imap(analyze, jobs))
    p13 = {}
    for l in gzip.open(os.path.join(CNT, "rows13p.jsonl.gz"), "rt"):
        x = json.loads(l)
        p13[x["gid"]] = x["pol"]["pre2"]["mined"]
    with Pool(4, initializer=init_c) as p:
        outC = [c for cs in p.imap(work_c, [(g, p13.get(g["gid"], {})) for g in games if g["map"] != "oresund"]) for c in cs]
    with gzip.open(os.path.join(HERE, "fix13_rows.jsonl.gz"), "wt") as f:
        for r in outA:
            f.write(json.dumps({"part": "A", **r}) + "\n")
        for r in outC:
            f.write(json.dumps({"part": "C", **r}) + "\n")
    if "--c-only" in sys.argv:
        report_c(outC, None, [])
        return
    report(outA, outC)


def firsts(cut, gid, H=300, CUTH=150):
    """(spike id, x, y, born, saved rounds to H) of every first spike cut <= CUTH of the game (k1review.firsts)."""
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


def cut_spikes(cut, gid):
    """spike id -> earliest cut round it caused (any cut index)."""
    out = {}
    for h in cut[gid]["res"]["harv"]:
        for cu in h["cuts"] or []:
            if cu.get("cause") == "spike" and cu.get("spike"):
                i = cu["spike"]["id"]
                out[i] = min(out.get(i, 10 ** 6), cu["r"])
    return out


def mirror(V, cut, vn, D):
    hit = miss = 0
    for g in V:
        sp = {s["id"]: s for s in g["spikes"]}
        bl = [(rp, sid, sv) for sid, x, y, rp, sv in firsts(cut, g["gid"]) if sp.get(sid, {}).get("mined", {}).get(vn)]
        if not bl:
            continue
        s0 = min(bl)[1]
        b = sum(2.5 * (sv if D is None else min(D, sv)) for rp, sid, sv in bl if sid == s0)
        if b <= 0:
            continue
        c = sum(m["ti"] + m["term300"] for m in g["mines"])
        hit += 1
        miss += b < c
    return "%d/%d misses (%s)" % (miss, hit, "pass" if miss * 2 <= hit else "FAIL")


def q4(xs):
    xs = sorted(xs)
    if not xs:
        return "-"
    if len(xs) < 2:
        return "%s" % xs[0]
    q = stt.quantiles(xs, n=4)
    return "%s (%s-%s)" % (stt.median(xs), q[0], q[2])


def report(outA, outC):
    cut = {}
    for l in gzip.open(os.path.join(C.CUT, "rows_ours.jsonl.gz"), "rt"):
        r = json.loads(l)
        if r["is_us"]:
            cut[r["gid"]] = r
    k1r = {}
    for l in gzip.open(os.path.join(REV, "k1review_rows.jsonl.gz"), "rt"):
        x = json.loads(l)
        k1r[x["gid"]] = {tuple(m["t"]): m for m in x["mines"]}
    A = [g for g in outA if "var" in g]
    NAMES = {"fixed": "the design of 12.3: one tile at a time, workers without a task, FLOW_WINDOW smoothing, a worker given a task hands the tile over",
             "raw": "the first run: no smoothing, no hand-over",
             "near": "as fixed, but the (tile, worker) pair with the fewest moves first",
             "multi": "not the design: every target tile at once, still only workers without a task",
             "any1": "not the design: one tile at a time, any home worker (a task holder too; its task waits)"}
    dl = []
    for vn in ("fixed", "raw", "near", "multi", "any1"):
        print("## A. K1 model `%s` (%s), v20 holdn window, %d non-oresund games\n" % (vn, NAMES[vn], len(A)))
        V = [dict(g["var"][vn], gid=g["gid"], opp=g["opp"], spikes=g["spikes"]) for g in A]
        print("games with a model mine <= r150: %d / %d; per opponent: %s" % (
            sum(1 for g in V if any(m["r0"] <= 150 for m in g["mines"])), len(V),
            ", ".join("%s %d/%d" % (o, sum(1 for g in V if g["opp"] == o and any(m["r0"] <= 150 for m in g["mines"])),
                                    sum(1 for g in V if g["opp"] == o)) for o in OPP)))
        print("mines <= r150 per game: %s; first mine round: %s; mines <= r300 per game: %s" % (
            q4([sum(1 for m in g["mines"] if m["r0"] <= 150) for g in V]), q4([g["mines"][0]["r0"] for g in V if g["mines"]]),
            q4([len(g["mines"]) for g in V])))
        js = [j for g in V for j in g["jobs"]]
        lay = [j["end"][1] - j["first_tg"] for j in js if j["end"][0] == "mine"]
        if vn == "fixed":
            dl = lay
        print("jobs <= r300: %d; ends %s" % (len(js), dict(Counter(j["end"][0] for j in js))))
        print("lay delay (laid - first target round): %s; named -> laid: %s; wait rounds: %s" % (
            q4(lay), q4([j["end"][1] - j["named"] for j in js if j["end"][0] == "mine"]), q4([j["wait"] for j in js if j["end"][0] == "mine"])))
        print("worker rounds in jobs per game (<= r150): %s; rounds with an open target and no free worker: %s; Ti gate closed: %s" % (
            q4([sum(min(j["end"][1], 150) - j["named"] for j in g["jobs"] if j["named"] <= 150) for g in V]),
            q4([g["noidle_rounds"] for g in V]), q4([g["noti_rounds"] for g in V])))
        print("task rounds diverted to a cover job (<= r150) per game: %s" % q4([sum(j["div"] for j in g["jobs"] if j["named"] <= 150) for g in V]))
        rc = [g["recall16"] for g in V]
        print("recall: target tiles with >= 16 target rounds %d, named while a target %d (%.0f%%)" % (
            sum(a for a, b in rc), sum(b for a, b in rc), 100.0 * sum(b for a, b in rc) / max(1, sum(a for a, b in rc))))
        tot = n = 0
        po, pt = Counter(), Counter()
        for g in V:
            sp = {s["id"]: s for s in g["spikes"]}
            for sid, x, y, rp, sv in firsts(cut, g["gid"]):
                tot += 1
                pt[g["opp"]] += 1
                if sp.get(sid, {}).get("mined", {}).get(vn):
                    n += 1
                    po[g["opp"]] += 1
        print("blocked first spike cuts <= r150: %d / %d; per opponent %s" % (n, tot, ", ".join("%s %d/%d" % (o, po[o], pt[o]) for o in OPP)))
        print("cost mirror (FIRST, r300, model mines <= r300): " + "; ".join(
            "D %s: %s" % ("never" if D is None else D, mirror(V, cut, vn, D)) for D in (None, 40, 20)))
        print("cost per game (Ti + scale term): %s\n" % q4([round(sum(m["ti"] + m["term300"] for m in g["mines"]), 1) for g in V]))
    tot = n0 = n8 = 0
    for g in A:
        for sid, x, y, rp, sv in firsts(cut, g["gid"]):
            tot += 1
            m = k1r[g["gid"]].get((x, y))
            n0 += m is not None and m["r0"] <= 150 and m["r0"] <= rp - 1
            n8 += m is not None and m["r0"] <= 150 and m["r0"] + 8 <= rp - 1
    print("reference on the same %d games: pre2 (all tiles at their first EL2 round, any builder) blocks %d / %d at L = 0, %d at L = 8\n" % (len(A), n0, tot, n8))
    for vn in ("fixed", "any1"):
        print("\n## B. n6 base rate and the (ii) facts on the K1 model `%s` mines (v20 window, scenes <= r150)\n" % vn)
        rows = []
        for g in A:
            cs = cut_spikes(cut, g["gid"])
            for sc in g["scenes"][vn]:
                E = set(sc["ents"])
                n6 = any(sc["s"] < s["rp"] <= sc["s"] + 40 and not s["mined"][vn] and set(s["ents"]) & E and cs.get(s["id"], 10 ** 6) <= s["rp"] + 9
                         for s in g["spikes"])
                f10 = any(sc["s"] < s["rp"] <= sc["s"] + 10 and set(s["ents"]) & E and cs.get(s["id"], 10 ** 6) <= s["rp"] + 9
                          for s in g["spikes"])
                rows.append((g["opp"], g["gid"], sc["appr"], bool(E), n6, not f10))
        print("| | " + " | ".join(OPP) + " | all |")
        print("|---|" + "---|" * 6)
        for name, f in (("scenes (enemy builder beside a standing model mine)", lambda x: True),
                        ("  with the approach form (>= 5 rounds within Chebyshev 3)", lambda x: x[2]),
                        ("  approach form, tile on a delivering entry", lambda x: x[2] and x[3]),
                        ("  approach form, entry: n6 (re-cut of the entry <= 40 rounds)", lambda x: x[2] and x[3] and x[4]),
                        ("  approach form, entry: (ii) fact (no cut of the entry <= 10 rounds)", lambda x: x[2] and x[3] and x[5]),
                        ("  without the approach form, entry: (ii) fact", lambda x: (not x[2]) and x[3] and x[5]),
                        ("  without the approach form, entry: all", lambda x: (not x[2]) and x[3])):
            cells = [str(sum(1 for x in rows if x[0] == o and f(x))) for o in OPP] + [str(sum(1 for x in rows if f(x)))]
            print("| %s | %s |" % (name, " | ".join(cells)))
        print("games with an approach-form scene on an entry: %d / %d" % (len(set(x[1] for x in rows if x[2] and x[3])), len(A)))
    report_c(outC, A, dl)


def report_c(outC, A, dl):
    print("\n## C. K2 cases (60 non-oresund games, both windows): first spike cuts <= r150 whose spike died\n")
    free = [c for c in outC if c["free"]]
    print("cases %d; spike died while the harvester stood %d, harvester died first %d" % (
        len(outC), sum(1 for c in outC if not c["dead_first"]), sum(1 for c in outC if c["dead_first"])))
    print("free (every removed tile empty, no enemy spike beside, in core vision) %d: live upstream %d (games %d), harvester dead first %d (games %d)" % (
        len(free), sum(1 for c in free if not c["dead_first"]), len(set(c["gid"] for c in free if not c["dead_first"])),
        sum(1 for c in free if c["dead_first"]), len(set(c["gid"] for c in free if c["dead_first"]))))
    for o in OPP:
        v = [c for c in free if c["opp"] == o]
        print("  %-9s live %d, dead-first %d" % (o, sum(1 for c in v if not c["dead_first"]), sum(1 for c in v if c["dead_first"])))
    lv = [c for c in free if not c["dead_first"]]
    dd = [c for c in free if c["dead_first"]]
    print("knowledge probes, nearest builder at sd+1: live cases with the harvester seen alive in [cut, sd+1] %d / %d; dead-first cases with the harvester seen gone in [death, sd+1] %d / %d" % (
        sum(1 for c in lv if c["saw_alive"]), len(lv), sum(1 for c in dd if c["saw_gone"]), len(dd)))
    # under the fixed K1: v20 by the model, PKG2 by pre2 at the model's median lay delay
    if A is None:
        report_w1(free, dd)
        return
    Lm = int(round(stt.median(dl))) if dl else 8
    Am = {g["gid"]: {s["id"]: s["mined"]["fixed"] for s in g["spikes"]} for g in A}
    left = []
    for c in lv:
        if c["arm"] == "holdn":
            blocked = Am.get(c["gid"], {}).get(c["sid"], False)
        else:
            blocked = c["pre2_r0"] is not None and c["pre2_r0"] + Lm <= c["rp"] - 1
        if not blocked:
            left.append(c)
    print("live free cases left under the fixed K1 (v20: model; pkg2: pre2 at L = %d): %d, games %d (v20 %d, pkg2 %d), opponents %s" % (
        Lm, len(left), len(set(c["gid"] for c in left)), len(set(c["gid"] for c in left if c["arm"] == "holdn")),
        len(set(c["gid"] for c in left if c["arm"] == "pkg2")), dict(Counter(c["opp"] for c in left))))
    report_w1(free, dd)


def report_w1(free, dd):
    print("dead-first free cases (K2 would fire out of condition without the gate): %d, games %d" % (len(dd), len(set(c["gid"] for c in dd))))
    print("\n## D. w1: removed tiles of the free cases with an 8-neighbour out of core vision\n")
    print("free cases %d, removed tiles %d, tiles with an out-of-vision neighbour %d, an enemy spike standing on such a neighbour at sd+1 %d" % (
        len(free), sum(c["n_removed"] for c in free), sum(c["nbr_out"] for c in free), sum(c["spike_out"] for c in free)))


if __name__ == "__main__":
    main()
