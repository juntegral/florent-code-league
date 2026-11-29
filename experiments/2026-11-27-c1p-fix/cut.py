"""C1' review fixes (docs/selection-argument-12.md 16, before any result): per v28 = PKG3 C1 raid and C2 pair of
experiments/2026-11-27-arg12-material (arm react vs part-off react, the same puppet), the data of the fixed rules. C2 pairs
(nothing detached; the part only adds spikes; window from r_part, the first pass spike's builder in place of the raider)
are the proxy of how fast a same-puppet counterfactual leaves the record. Also the local cut-flow (12.2 (na)) per
(harvester, round), so a local form can be cut too (16.1 (iii)).

(1) Ledger cut (16.1). Every PUPPET_FAIL / PUPPET_REPATH / PUPPET_RETRY line of the counterfactual (part off) in
    [r_name, close], close = min(190, both runs' ends), of ANY opponent unit (the ledger counts the whole map), is classed:
      X12  target tile is, in the arm, a part spike placed by then or a K building the part's spikes killed by then
           (12.3; truth check: the tile holds no building of ours in the counterfactual then)
      X14  target is the raider's tile or one of its 8 neighbours in the arm, that round or the one before (14.2)
           (a `launch` line so covered is classed E3l: the launcher picked up the raider)
      E3h  `heal` on a tile a part spike fired at in the arm in [b1, r]
      E3s  `no legal target` of an opponent spike / turret whose shot in the arm that round hit only part spikes or the
           raider's tile
      E3m  a build / mine line on a tile where, in the arm, the raider set off an opponent mine by then
      drift  anything else.
    cut = the first round with a drift line (close + 1 if none). The ledger counts [r_name, cut - 1] only.
    Arm PUPPET lines (the arm leaving the server record) are counted too: `arm_first` (description, 16.1 (ii)).
(2) Per round r in [r_name, close]: connected Ti harvesters (ours / theirs, arm / counterfactual; graphfeat flow graph,
    the lever's own count), so the ledger can be cut anywhere.
(3) Costs: per raid spike (b <= 150): DL value ti0 - ti, K value killed by cause spike in [b, b + 9] (base x opponent scale
    at b - 1 / 100, floored, once per building, with its death round), spike tax per later build of ours in the arm while
    the spike lives up to close = base x 10 / 100 (R-SCALE-01 additive share). S model (the spawned raider, no S arm in v28):
    builder value from select.json, builder tax per build of ours in the counterfactual (our economy without the raider)
    in (r_name, gone] = base x 20 / 100, gone = min(190, game end, raid end line, raider death).
(4) Harm filter data (16.4): per (r, chain building) of ours born in [r_name, 150] in the counterfactual and not standing
    on that tile in the arm by r: arm titanium at r - 1 and the arm's cost of that building then.
Every replay passes graphfeat.refuse_holdout on both team ids first. No game is played. Counts only; v28 is not evidence.
Usage: FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-c1p-fix/cut.py > experiments/2026-11-27-c1p-fix/cut_log.txt"""
import ast, json, os, re, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MAT = os.path.join(ROOT, "experiments", "2026-11-27-arg12-material")
CNT = os.path.join(ROOT, "experiments", "2026-11-27-c1p-count")
sys.path.insert(0, MAT)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-26-arg11-count"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-build-pkg3"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402
import fid  # noqa: E402
SC.RMAX = 1000
BASE = {"conveyor": 3, "splitter": 6, "barrier": 3, "mine": 6, "harvester": 20, "launcher": 20, "spike": 20, "builder_bot": 30,
        "gunner": 20, "sentinel": 30}
SHARE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10, "builder_bot": 20,
         "gunner": 20, "sentinel": 20}
CHAIN = ("harvester", "conveyor", "splitter")
END = re.compile(r"^DL pkg3 raid (end|closed) r(\d+) ")
SEL = {x["gid"]: x for x in json.load(open(os.path.join(CNT, "select.json")))}


def scale(g, team, r):
    return 100 + sum(SHARE.get(l["kind"], 0) for l in g.life if l["team"] == team and l["kind"] != "core" and g.alive(l, r))


def nconn(g, team, r):
    fg = G.flow_graph(g.state(r), team)
    reach = G._reach_core(fg)
    return sum(1 for p, k in fg["nodes"].items() if k == "harvester" and p in reach and g.env(p) == G.ORE_TI)


def puppet_lines(path):
    """[(kind, round, unit id, rest)] of the PUPPET_FAIL / REPATH / RETRY lines, and the PUPPET_MAP ids."""
    out, rid = [], {}
    ov = fid.decode.overlays(path)
    for r, uid, text in ov["stdout"]:
        for ln in text.splitlines():
            m = fid.RX_PUP.match(ln.strip())
            if not m:
                continue
            if m.group(1) == "PUPPET_MAP":
                mm = re.match(r"-> (\S+)", m.group(4))
                if mm:
                    rid[int(m.group(3))] = mm.group(1)
                continue
            out.append((m.group(1)[7:], int(m.group(2)), int(m.group(3)), m.group(4)))
    return out, rid


def downstream(fg, p):
    seen, st = set(), [p]
    while st:
        u = st.pop()
        for q in fg["edges"].get(u, ()):
            if q != G.CORE and q not in seen:
                seen.add(q)
                st.append(q)
    return seen


def one(args):
    gid, g, pr, part = args
    G.refuse_holdout(g["path"], g["map"], g["team_id"])
    G.refuse_holdout(g["path"], g["map"], L.common.OUR_ID)
    w = L.wdir(gid)
    la, lc = os.path.join(w, pr["arm_react"] + ".replay26"), os.path.join(w, pr["cf_react"] + ".replay26")
    ea = la[:-9] + ".err"
    dla = L.dl(ea)
    KEY = {"C1": "raid spike", "C2": "pass spike"}[part]
    nm = [rr for k, rr, who, u, xy, kv, rest in dla if k == "raid name"]
    if part == "C2":
        nm = [pr["r_part"]] if pr.get("r_part") is not None else []
    if not nm:
        return None
    r0 = nm[0]
    st = [u for k, rr, who, u, xy, kv, rest in dla if k == "raid start"] if part == "C1" else []
    sp = [(rr, xy, int(kv["ti0"]) - int(kv["ti"]), u) for k, rr, who, u, xy, kv, rest in dla if k == KEY]
    if part == "C2":
        sp = [s_ for s_ in sp if s_[3] == sp[0][3]] if sp else []
    pu = sp[0][3] if sp else (st[0] if st else None)
    ends = [int(m.group(2)) for l in open(ea, errors="replace") for m in [END.match(l)] if m]
    ga, gc = SC.Game(la), SC.Game(lc)
    S, E = g["seat"], g["opp_side"]
    close = min(190, ga.R, gc.R)
    rows_a = fid.branch.state_rows(la)[0]
    rows_c = fid.branch.state_rows(lc)[0]
    script = json.load(open(os.path.join(w, "opp_react", "script.json")))["acts"]
    sp150 = [s for s in sp if s[0] <= 150]
    b1 = sp150[0][0] if sp150 else None
    # part objects in the arm
    sp_tiles = [(rr, tuple(xy)) for rr, xy, v, u in sp]
    life_by_tile = {}
    for l in ga.life:
        if l["team"] == S and l["kind"] == "spike":
            life_by_tile.setdefault((l["x"], l["y"]), []).append(l)
    spikes = []  # (b, tile, value, died)
    for rr, xy, v, u in sp:
        ls = [l for l in life_by_tile.get(tuple(xy), []) if l["born"] <= rr + 1 and (l["died"] is None or l["died"] >= rr)]
        died = ls[0]["died"] if ls else None
        spikes.append((rr, tuple(xy), v, died))
    # K killed by the part (arm truth): building -> (kind, tile, died, value, spike b)
    kill = {}
    for (b, t, v, died) in spikes:
        K = fid.k_set(rows_a, b, t, E)
        for i, (kind, xy) in K.items():
            if i in kill:
                continue
            l = ga.byid.get(int(i)) if str(i).isdigit() else None
            if l is None or l["died"] is None or not (b <= l["died"] <= b + 9):
                continue
            if ga.cause(l["died"], l["id"], E, xy[0], xy[1]) != "spike":
                continue
            kill[i] = (kind, tuple(xy), l["died"], BASE[kind] * scale(ga, E, b - 1) // 100, b)
    k_tiles = [(d, xy) for (kind, xy, d, val, b) in kill.values()]
    fired_by_part = {}  # tile -> first round a part spike fired at it
    pset = set(t for (b, t) in sp_tiles)
    first_place = {}
    for (b, t) in sp_tiles:
        first_place.setdefault(t, b)
    for rr in sorted(ga.fires):
        for (ft, fk, fx, fy, tx, ty) in ga.fires[rr]:
            if ft == S and fk == "spike" and (fx, fy) in pset and first_place[(fx, fy)] <= rr:
                fired_by_part.setdefault((tx, ty), rr)
    mines = {}  # tile -> round the raider set off an opponent mine there (arm)
    for e in ga.ev:
        if e[1] == "mine" and pu is not None and e[3] == pu:
            mines.setdefault((e[4], e[5]), e[0])
    def raider_at(q):
        if pu is None:
            return None
        s = fid.ents_at(rows_a, q).get(pu)
        return ast.literal_eval(s[1]) if s is not None else None
    def part_spike_tiles(r):
        return set(t for (b, t) in sp_tiles if b <= r)
    def classify(kind, rr, i, rest, rid):
        tile = fid._tile_of(rest)
        if tile is None and "retry pending" in rest:
            rec = rid.get(i, str(i))
            for a in script.get(str(rr), {}).get(str(rec), []):
                if a[0] == "build":
                    tile = (a[2], a[3])
        pos = None
        for q in (rr, rr - 1):
            s = fid.ents_at(rows_c, q).get(i)
            if s is not None:
                pos = ast.literal_eval(s[1])
                break
        act = re.match(r"\['(\w+)'", rest)
        act = act.group(1) if act else rest.split()[0] if rest else "-"
        if tile is not None:
            ex = tuple(tile) in part_spike_tiles(rr) or any(d <= rr and xy == tuple(tile) for d, xy in k_tiles)
            if ex:
                ours = [s for s in fid.ents_at(rows_c, rr).values() if ast.literal_eval(s[1]) == tuple(tile) and s[4] != E
                        and s[0] != "builder_bot"]
                if not ours:
                    return "X12", act
        tgt = tuple(tile) if tile is not None else (pos if "no legal target" in rest else None)
        if tgt is not None:
            for q in (rr, rr - 1):
                p = raider_at(q)
                if p is not None and fid.cheb(p, tgt) <= 1:
                    return ("E3l" if act == "launch" else "X14"), act
        if act == "heal" and tile is not None:
            f = fired_by_part.get(tuple(tile))
            if f is not None and f <= rr:
                return "E3h", act
        if "no legal target" in rest and pos is not None:
            tg = [(tx, ty) for (ft, fk, fx, fy, tx, ty) in ga.fires.get(rr, []) if ft != S and (fx, fy) == pos]
            pb = raider_at(rr) or raider_at(rr - 1)
            if tg and all(x in part_spike_tiles(rr) or (pb is not None and x == pb) for x in tg):
                return "E3s", act
        if tile is not None and act in ("build",) and tuple(tile) in mines and mines[tuple(tile)] <= rr:
            return "E3m", act
        return "drift", act
    lc_lines, rid_c = puppet_lines(lc)
    cls_rows, cut = [], close + 1
    for kind, rr, i, rest in lc_lines:
        if not (r0 <= rr <= close):
            continue
        c, act = classify(kind, rr, i, rest, rid_c)
        q = fid.ents_at(rows_c, rr).get(i) or fid.ents_at(rows_c, rr - 1).get(i)
        cls_rows.append((rr, kind, c, act, list(ast.literal_eval(q[1])) if q is not None else None))
        if c == "drift":
            cut = min(cut, rr)
    la_lines, _ = puppet_lines(la)
    arm_in = [(rr, kind, rest[:40]) for kind, rr, i, rest in la_lines if r0 <= rr <= close]
    arm_first = min([x[0] for x in arm_in] or [close + 1])
    series = {}
    for r in range(r0, close + 1):
        series[r] = (nconn(ga, S, r), nconn(ga, E, r), nconn(gc, S, r), nconn(gc, E, r))
    # spike tax per later build of ours in the arm while the spike lives, up to close
    builds_a = [(l["born"], l["kind"]) for l in ga.life if l["team"] == S and l["kind"] in BASE]
    sp_cost = []
    for (b, t, v, died) in spikes:
        hi = min(close, (died - 1) if died is not None else close)
        tax = sum(BASE[k] * 10 / 100.0 for (bn, k) in builds_a if b < bn <= hi)
        tax_after = sum(BASE[k] * 10 / 100.0 for (bn, k) in builds_a if bn > close and (died is None or bn < died))
        sp_cost.append({"b": b, "tile": list(t), "value": v, "died": died, "tax": tax, "tax_after_close": tax_after})
    # S model: builder value and tax on the counterfactual's builds (our economy without the raider)
    died_r = ga.byid[pu]["died"] if pu in ga.byid else None
    gone = min([close] + [e for e in ends] + ([died_r] if died_r else []))
    builds_c = [(l["born"], l["kind"]) for l in gc.life if l["team"] == S and l["kind"] in BASE]
    sm = SEL.get(gid, {}).get("spawn") or {}
    s_tax = sum(BASE[k] * 20 / 100.0 for (bn, k) in builds_c if r0 < bn <= gone)
    s_tax_close = sum(BASE[k] * 20 / 100.0 for (bn, k) in builds_c if r0 < bn <= close)
    s_tax_game = sum(BASE[k] * 20 / 100.0 for (bn, k) in builds_c if r0 < bn and (ends == [] or bn <= min(ends + [10 ** 6])))
    # harm filter data: our chain buildings born in [r0, 150] in the counterfactual and not on that tile in the arm by then
    harm = []
    arm_tiles = {}
    for l in ga.life:
        if l["team"] == S and l["kind"] in CHAIN:
            arm_tiles.setdefault((l["x"], l["y"], l["kind"]), []).append(l["born"])
    for l in gc.life:
        if l["team"] == S and l["kind"] in CHAIN and r0 <= l["born"] <= 150:
            t = l["born"]
            if any(bn <= t for bn in arm_tiles.get((l["x"], l["y"], l["kind"]), [])):
                continue
            ti_a = ga.D["rounds"][t - 1][S]["titanium"] if t - 1 < len(ga.D["rounds"]) else None
            cost = BASE[l["kind"]] * scale(ga, S, t - 1) // 100
            s_tax_t = sum(BASE[k] * 20 / 100.0 for (bn, k) in builds_c if r0 < bn <= min(t, gone))
            harm.append({"r": t, "kind": l["kind"], "ti_arm": ti_a, "cost_arm": cost, "s_tax_t": s_tax_t})
    heals = []
    for rr, hs in ga.heals.items():
        for h in hs:
            if (h[1], h[2]) in fired_by_part and fired_by_part[(h[1], h[2])] <= rr and rr <= close:
                heals.append(rr)
    # local cut-flow (12.2 (na)): per spike b <= 150, the opponent Ti harvesters connected at b - 1 whose downstream passes
    # a K tile; (p, r) for r in [b, min(b + 40, rebuild, ends)] connected in the counterfactual and not in the arm
    cutpairs = {}
    for (b, t, v, died) in spikes:
        if b > 150:
            continue
        K = [l for l in ga.life if l["team"] == E and l["kind"] in CHAIN and ga.alive(l, b - 1) and fid.cheb((l["x"], l["y"]), t) == 1]
        H = min(b + 40, ga.R, gc.R)
        for l in K:
            if l["died"] is not None and b <= l["died"]:
                for m in ga.life:
                    if m["team"] == E and m["kind"] == l["kind"] and (m["x"], m["y"]) == (l["x"], l["y"]) and m["born"] >= l["died"]:
                        H = min(H, m["born"])
        fg = G.flow_graph(ga.state(b - 1), E)
        reach = G._reach_core(fg)
        kt = set((l["x"], l["y"]) for l in K)
        hv = [p for p, kk in fg["nodes"].items() if kk == "harvester" and p in reach and ga.env(p) == G.ORE_TI and (downstream(fg, p) & kt or p in kt)]
        for p in hv:
            la_ = [l for l in ga.life if l["team"] == E and l["kind"] == "harvester" and (l["x"], l["y"]) == p and ga.alive(l, b - 1)]
            lc_ = [l for l in gc.life if l["team"] == E and l["kind"] == "harvester" and (l["x"], l["y"]) == p]
            for r in range(b, H + 1):
                arm_conn = bool(la_) and any(ga.alive(l, r) for l in la_) and p in ga.live_line(E, r)
                cf_conn = any(gc.alive(l, r) for l in lc_) and p in gc.live_line(E, r)
                if cf_conn and not arm_conn:
                    cutpairs.setdefault("%d,%d" % p, []).append(r)
    cutpairs = {k: sorted(set(v)) for k, v in cutpairs.items()}
    opp_scale_b1 = scale(ga, E, b1 - 1) if b1 else None
    return {"gid": gid, "part": part, "cutpairs": cutpairs, "team": g["team"], "map": g["map"], "r0": r0, "b1": b1, "close": close, "cut": cut, "arm_first": arm_first,
            "raider": pu, "ends": ends, "raider_died": died_r, "gone_S": gone,
            "lines": cls_rows, "arm_lines": arm_in[:20], "n_arm_lines": len(arm_in),
            "series": {str(k): v for k, v in series.items()}, "spikes": sp_cost,
            "kill": {str(i): list(v[:2]) + list(v[2:]) for i, v in kill.items()},
            "s_value": sm.get("value"), "s_tax": s_tax, "s_tax_close": s_tax_close, "s_tax_to_end_line": s_tax_game,
            "opp_scale_b1": opp_scale_b1, "harm": harm, "heals": heals,
            "r150": series.get(150)}


def main():
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-c1p-fix/cut.py")
    games = L.games()
    work = []
    for gid, run in sorted(L.runs().items()):
        g = games[gid]
        if g["holdout"]:
            continue
        for part in ("C1", "C2"):
            pr = run["pairs"][part]
            if pr.get("react_from") is not None:
                work.append((gid, g, pr, part))
    with Pool(3) as p:
        res = [x for x in p.map(one, work) if x]
    json.dump(res, open(os.path.join(HERE, "cut.json"), "w"), indent=0)
    for x in res:
        dr = [l for l in x["lines"] if l[2] == "drift"]
        print(x["part"], x["team"][:10], x["map"], "r0=%s b1=%s close=%s cut=%s arm_first=%s first_drift=%s" % (
            x["r0"], x["b1"], x["close"], x["cut"], x["arm_first"], dr[0] if dr else None))


if __name__ == "__main__":
    main()
