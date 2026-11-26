"""Count 1 (selection-argument-10 stage 2): the dovre isolated harvesters.
(a) the 5 dovre games of the v20 holdn window: every task_drop line with a harvester of mine standing unconnected (h=1 conn=0)
    and every claim-only finish: ore tile, tile in our frame (seat A tiles mirrored by (x,y) -> (30-x,30-y), dovre's point
    symmetry: cores (2,2) and (27,27)), side (nearer the enemy core than mine = "far": plan() uses econ.max_chain_far),
    the shortest chain plan() could lay in the replay's truth at the drop round (c10.chain_len) against the limit
    (far 12 / near 40), and the path (why). claim.contest is off in base26 (bots/v15/params.py:281), so co=1 lines are
    econ.far_ore claim-only harvesters (bots/v15/dec_claim.py plan, the `path is None or len(path) > lim` branch) or
    scripted extras (dovre has no economy script: the oresund games are the scripted ones).
(b) the lever3 rows (experiments/2026-11-26-lever-count): our sides on dovre with isolated Ti harvesters at r150 (same
    definition as review_iso_age.py): their tiles in our frame, how often each tile recurs, and its side and chain length.
  python3 -I experiments/2026-11-26-arg10-count/cnt1_dovre.py > experiments/2026-11-26-arg10-count/cnt1_dovre_log.txt"""
import collections, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c10  # noqa: E402
G = c10.G


def canon(seat, x, y):
    return (x, y) if seat == "B" else (30 - x, 30 - y)


def part_a():
    gs = [g for g in c10.holdn() if g["map"] == "dovre"]
    assert len(gs) == 5
    rows = []
    for g in gs:
        tds = [d for d in c10.task_drops(g["gid"]) if (d["h"] == "1" and d["conn"] == "0") or d["co"] == "1"]
        want = {int(d["r"]) for d in tds}
        seat, en = g["seat"], c10.other(g["seat"])
        for st in G.iter_states(g["path"]):
            if st.r not in want:
                continue
            for d in tds:
                if int(d["r"]) != st.r:
                    continue
                x, y = int(d["x"]), int(d["y"])
                du, de = c10.core_dist(st, seat, x, y), c10.core_dist(st, en, x, y)
                side = "far" if du > de else "near"
                L = c10.chain_len(st, seat, (x, y))
                L1 = c10.chain_len(st, seat, (x, y), "own_dead_free")
                L2 = c10.chain_len(st, seat, (x, y), "terrain")
                L3 = c10.chain_len(st, seat, (x, y), "own_dead_enemy_free")
                lim = c10.LIM_FAR if side == "far" else c10.LIM_NEAR
                rows.append(dict(team=g["team"], seat=seat, r=st.r, ore=(x, y), canon=canon(seat, x, y), why=d["why"],
                                 h=d["h"], conn=d["conn"], co=d["co"], placed=d["placed"], du=du, de=de, side=side, chain=L,
                                 lim=lim, over=("none" if L is None else ("over" if L > lim else "within")), L1=L1, L2=L2, L3=L3))
    print("## (a) dovre, v20 holdn window (5 games): task_drop lines with h=1 conn=0 or claim only\n")
    print("| opp | seat | r | ore | our frame | path | h | conn | co | placed | d_us | d_enemy | side | chain (truth) | limit | chain vs limit | chain, my dead belts free | chain, maze only |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for x in sorted(rows, key=lambda x: (x["team"], x["r"])):
        print("| %s | %s | %d | %d,%d | %d,%d | %s | %s | %s | %s | %s | %d | %d | %s | %s | %d | %s | %s | %s |" % (
            x["team"], x["seat"], x["r"], x["ore"][0], x["ore"][1], x["canon"][0], x["canon"][1], x["why"], x["h"], x["conn"],
            x["co"], x["placed"], x["du"], x["de"], x["side"], x["chain"], x["lim"], x["over"], x["L1"], x["L2"]))
    unc = [x for x in rows if x["h"] == "1" and x["conn"] == "0"]
    print("\nh=1 conn=0 lines: %d (claim-only %d, plan_far %d, other %d)" % (
        len(unc), sum(x["why"] == "finish_done:claim_only" for x in unc), sum(x["why"] == "finish_blocked:plan_far" for x in unc),
        sum(x["why"] not in ("finish_done:claim_only", "finish_blocked:plan_far") for x in unc)))
    print("  by side:", dict(collections.Counter(x["side"] for x in unc)))
    print("  chain vs limit:", dict(collections.Counter((x["side"], x["over"]) for x in unc)))
    def cls(x):
        if x["chain"] is not None:
            return "truth_%s" % x["over"]
        if x["L1"] is not None:
            return "blocked_by_my_dead_belts(len %s %s lim)" % ("<=" if x["L1"] <= x["lim"] else ">", x["side"])
        if x["L3"] is not None:
            return "blocked_by_enemy_buildings(+my dead belts)"
        if x["L2"] is not None:
            return "blocked_by_my_other_buildings"
        return "no_path_in_maze"
    print("  class (truth none -> which blocks):", dict(collections.Counter(cls(x) for x in unc)))
    ch = sorted(x["chain"] for x in unc if x["chain"] is not None)
    print("  chain lengths (truth, tiles):", ch)
    print("  our-frame tiles x games:", dict(collections.Counter("%d,%d" % x["canon"] for x in unc).most_common()))
    return rows


def work_b(k):
    s, sides = k
    d = json.load(open(s["feat"]))
    assert d["map"] == "dovre"
    for sd in "AB":
        G.refuse_holdout(s["path"], d["map"], d["teams"][sd]["team_id"])
    ever = set()
    out = []
    for st in G.iter_states(s["path"]):
        r = st.r
        if r > 150:
            break
        for sd in sides:
            _, conn = G.flow_features(st, sd)
            if r % 5 == 0:
                ever |= {st.bld[p]["id"] for p in conn}
            if r == 150:
                g = G.flow_graph(st, sd)
                cset = set(conn)
                for p, kd in g["nodes"].items():
                    if kd != "harvester" or p in cset or st.env(*p) != G.ORE_TI:
                        continue
                    if st.bld[p]["id"] in ever or g["edges"].get(p) or p in g["leaks"]:
                        continue
                    du, de = c10.core_dist(st, sd, *p), c10.core_dist(st, c10.other(sd), *p)
                    out.append(dict(mid=s["match_id"], game=s["game"], side=sd, tile=p, canon=canon(sd, *p),
                                    sidefar="far" if du > de else "near", chain=c10.chain_len(st, sd, p),
                                    L1=c10.chain_len(st, sd, p, "own_dead_free"), L2=c10.chain_len(st, sd, p, "terrain"),
                                    L3=c10.chain_len(st, sd, p, "own_dead_enemy_free")))
    return out


def part_b():
    L = os.path.join(c10.ROOT, "experiments", "2026-11-26-lever-count")
    rows = [json.loads(l) for l in open(os.path.join(L, "lever3_rows.jsonl"))]
    sel = {(s["match_id"], s["game"]): s for s in json.load(open(os.path.join(L, "lever3_selected.json")))}
    todo = collections.defaultdict(list)
    n_sides = 0
    for r in rows:
        if r["group"] != "a" or not r["is_us"] or r["map"] != "dovre":
            continue
        n_sides += 1
        x = r["R"].get("150")
        if x and x["reasons"]["isolated"] > 0:
            todo[(r["match_id"], r["game"])].append(r["side"])
    with Pool(4) as pool:
        res = [y for xs in pool.map(work_b, [(sel[k], v) for k, v in sorted(todo.items())]) for y in xs]
    print("\n## (b) lever3 group a (us vs top), dovre, isolated Ti harvesters at r150\n")
    print("our dovre sides with an r150 row: %d; sides with >= 1 isolated: %d; isolated harvesters: %d" % (
        n_sides, sum(len(v) for v in todo.values()), len(res)))
    c = collections.Counter(x["canon"] for x in res)
    info = {}
    for x in res:
        info.setdefault(x["canon"], []).append(x)
    print("\n| our-frame tile | sides (games) | side | chain at r150 (truth): min / median / max / none |")
    print("|---|---|---|---|")
    for t, n in c.most_common():
        chs = sorted(y["chain"] for y in info[t] if y["chain"] is not None)
        nn = sum(1 for y in info[t] if y["chain"] is None)
        sf = collections.Counter(y["sidefar"] for y in info[t])
        print("| %d,%d | %d | %s | %s / %s / %s / %d |" % (t[0], t[1], n, dict(sf), chs[0] if chs else "-",
              chs[len(chs) // 2] if chs else "-", chs[-1] if chs else "-", nn))
    print("\nby side:", dict(collections.Counter(x["sidefar"] for x in res)))
    allch = [x["chain"] for x in res]
    print("chain > 12 (far limit): %d, <= 12: %d, none: %d" % (sum(1 for v in allch if v is not None and v > 12),
          sum(1 for v in allch if v is not None and v <= 12), sum(1 for v in allch if v is None)))
    def clsb(x):
        if x["chain"] is not None:
            return "truth_chain_exists(%s %s)" % ("<=12" if x["chain"] <= 12 else (">12,<=40" if x["chain"] <= 40 else ">40"), x["sidefar"])
        if x["L1"] is not None:
            return "blocked_by_my_dead_belts"
        if x["L3"] is not None:
            return "blocked_by_enemy_buildings(+my dead belts)"
        if x["L2"] is not None:
            return "blocked_by_my_other_buildings"
        return "no_path_in_maze"
    print("class at r150:", dict(collections.Counter(clsb(x) for x in res).most_common()))
    return res


if __name__ == "__main__":
    print("cmd: python3 -I experiments/2026-11-26-arg10-count/cnt1_dovre.py\n")
    a = part_a()
    b = part_b()
    ta = {x["canon"] for x in a if x["h"] == "1" and x["conn"] == "0"}
    tb = collections.Counter(x["canon"] for x in b)
    print("\n## (a) and (b) together\n")
    print("lever3 isolated harvesters on a tile that is an h=1 conn=0 tile of the v20 window: %d / %d" % (
        sum(n for t, n in tb.items() if t in ta), sum(tb.values())))
