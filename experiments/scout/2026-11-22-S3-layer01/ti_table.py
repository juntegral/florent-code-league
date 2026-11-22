#!/usr/bin/env python3
"""Scouting S3, layers 0 and 1 (docs/scout-method.md sections 2-3): in games decided on titanium (win condition
titanium_collected), what separates the winner from the loser, and when is it decided? Counts only: no game is read in
depth here, no expectation is written. Standard library only; parsing tools/replay/decode.py, flow graphs
tools/replay/graphfeat.py. No server call. At most 2 worker processes.

Games
  pool      experiments/scout/2026-11-22-layer01/scene_table.py pool(): every ops/features/*.json game with its refusal
            reason; a game is refused when its map is sealed, or when for EITHER team id holdout.Holdout.why or
            graphfeat.refuse_holdout refuses. Refused games are counted from the feature file's top-level result only
            (winner side, win condition), never decoded. ops/cache/match_info is not read.
  ladder    loop/ladder/20261121T233325Z-ladder.json (scene_table.ladder()); top 8 = ranks 1-8.
  band      ops/gauntlets.json set "band" minus Pantheon (rank 3, stays in top 8): 5m, Leviathan, Big O, Lorem Ipsum,
            The Flotte Experience (same grouping as experiments/2026-11-22-selection-4/review/review_top8.py).
  groups    us_top8 = our games (meowsaurus) against a top-8 team; us_band = our games against a band team;
            top8_top8 = games without us between two top-8 teams. Only games whose win_condition is titanium_collected
            are decoded. Our version: feature-file version; v4d = server version 5, v11 = server version 10
            (docs/selection-argument-4.md 13.1 and review_top8.txt use the same mapping).

Rounds    decode.py row r = the state after turns[0..r]. "rN" = row N-1 (the state after N rounds), r1000 = the last row
          (a titanium_collected game always runs 1000 rounds, docs/florent-docs.md:21; checked below).
          Phases: p1 = rows 0-99, p2 = 100-249, p3 = 250-499, p4 = 500-749, p5 = 750-end.

Per seat (team t, opponent o)
  tc curve      titanium_collected at r100/250/500/750/1000 (replay player field; R-TIE-01: delivered titanium only,
                passive income and stock not counted, engine-confirmed P01).
  decided       for the winner W and loser L: decided = 1 + the last row in which tc_W <= tc_L (the first round from which
                W's lead in collected titanium never reversed or tied again; reported as a round number = row + 1).
                last_l_lead = the last round (row + 1) in which tc_L > tc_W strictly (None = L never led).
                half_margin = the first round at which tc_W - tc_L reached half of the final margin (a descriptive
                modelling choice, not a rule: "decided" alone is set by tiny early leads).
  maps          the tables split oresund from the other maps: on oresund most seats rebuild a harvester about every
                round (>= 700 harvester builds; counts in ti_table.txt) and its numbers would dominate every median.
  conn curve    connected harvesters (a harvester of t from which t's core is reachable in t's flow graph,
                graphfeat.flow_graph/_reach_core = scene_table "conn") at r100/250/500/750/1000; harvesters alive (all,
                R-TIE-02 counts every harvester) at the same rounds.
  spend         titanium paid per phase and category, from a cost model: each placement of t costs floor(base * scale)
                with scale = 100% + the contributions of t's living non-core entities at that moment, processed in the
                replay's update order (docs/florent-docs.md:1688 increments, team-wide factor R-SCALE-01, destroy removes
                the contribution R-DES-01; an entity removed by damage is assumed to stop counting too, not probed - the
                same assumption as experiments/scout/2026-11-22-S2/kill_s2.py). Base costs doc:1699-1709. Categories:
                eco = harvester + conveyor + splitter; turret = gunner + sentinel + launcher; spike; mine; builder
                (builder_bot); barrier; action = builder attacks x 2 Ti (doc:1711, R-SCALE-03) + heals x 1 Ti (doc:1711).
                Check: the accounted spend per phase = stock(start-1) - stock(end) + tc(end) - tc(start-1) + passive
                (10 Ti in rows r with (r+1) % 4 == 0; R-PASS-01, the row phase checked on a replay before this script:
                rows 3, 7, 11 ... carry +10 with nothing built), stock(-1) = 500 (doc:1683). residual = accounted - model
                (gunner rotate() 10 Ti, doc:1704, is not in the event list and lands here, as does any model error).
  lost          titanium value (the modelled price paid at placement) of t's entities removed in a row in which, or one
                row after, they took damage, plus builders killed by an enemy mine (decode "mine" event victim). A
                triggered mine itself is not counted as lost (it was used). Own destroy, self-destruct and pit falls take
                no damage and are not counted. Per phase.
  stock_end     t's titanium at the last row. Rule: stored titanium is only the THIRD tiebreak (doc:21, doc:813, doc:1676:
                collected -> harvesters -> stored -> coin flip); R-TIE-01 (engine-confirmed) says the first tiebreak does
                not count it. The third tiebreak has no register entry (rules/register.jsonl has R-TIE-01..03 only):
                unprobed. So in a titanium_collected game the unspent stock counted for nothing.
  strike        stock = ammo // 2 + voltium (the quantity of bots/v11/strike.py:110 and bots/v4d/strike.py:67);
                stock60 / stock140 = first round stock >= 60 / >= 140 (depart_volt / fire_volt, bots/v11/config.py:26);
                strike_place = first round t places a sentinel within Chebyshev distance 4 of o's core block (every tile
                of d <= 4 has a footprint tile within r2 = 4^2 + 4^2 = 32, the sentinel attack radius, doc:1706);
                first_core_hit = first round o's core takes damage; turret_ti = modelled titanium spent on gunners and
                sentinels over the game. "Cost relative to the opponent": turret_ti against the final tc margin
                (opponent - t). A spend is not subtracted from titanium_collected (R-TIE-01); its cost to the tiebreak
                is only what the same titanium would have delivered as harvesters (not modelled here).
Usage: python3 -I experiments/scout/2026-11-22-S3-layer01/ti_table.py [--recompute] > .../ti_table.txt
Writes ti_games.jsonl (one row per decoded game) next to this file."""
import collections
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01"))
import scene_table as ST  # noqa: E402  (pool, ladder, decode, graphfeat, holdout)

decode, G = ST.decode, ST.G
US = ST.US
BAND = ("5m", "Leviathan", "Big O", "Lorem Ipsum", "The Flotte Experience")
OUT = os.path.join(HERE, "ti_games.jsonl")
CHECK = (100, 250, 500, 750, 1000)
PHASES = (("p1", 0, 99), ("p2", 100, 249), ("p3", 250, 499), ("p4", 500, 749), ("p5", 750, 10 ** 6))
BASE = {"builder_bot": 30, "conveyor": 3, "splitter": 6, "harvester": 20, "barrier": 3, "gunner": 20, "sentinel": 30,
        "launcher": 20, "spike": 20, "mine": 6}
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}
CAT = {"harvester": "eco", "conveyor": "eco", "splitter": "eco", "gunner": "turret", "sentinel": "turret",
       "launcher": "turret", "spike": "spike", "mine": "mine", "builder_bot": "builder", "barrier": "barrier"}
CATS = ("eco", "turret", "spike", "mine", "builder", "barrier", "action")
VERS = {5: "v4d", 10: "v11"}
PUMP = 700   # descriptive: seats' harvester builds are 0-424 or 725-800 in these games (histogram in ti_table.txt);
             # >= 700 = a harvester rebuilt about every round (R-CLM-05, R-HAR-02), not a late pump
SPLIT = "oresund"   # the map on which those seats sit (ti_table.txt map counts); tables split it from the other maps


def other(t):
    return "B" if t == "A" else "A"


def phase_of(r):
    for nm, a, b in PHASES:
        if a <= r <= b:
            return nm
    return None


def group(g, rank):
    nm = [g["teams"][s]["team_name"] for s in "AB"]
    rk = [rank.get(g["teams"][s]["team_id"], 99) for s in "AB"]
    if US in nm:
        o = 1 if nm[0] == US else 0
        if rk[o] <= 8:
            return "us_top8"
        if nm[o] in BAND:
            return "us_band"
        return None
    if rk[0] <= 8 and rk[1] <= 8:
        return "top8_top8"
    return None


def one(g):
    path = g["path"]
    D = decode.decode(path)
    R = D["rounds"]
    N = len(R)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    live = {}                  # id -> (team, kind, value)
    contrib = {"A": 0, "B": 0}  # living scale contributions, percent
    dmg_row = {}               # id -> last row it took damage
    mine_victims = set()
    spend = {t: {p[0]: dict.fromkeys(CATS, 0) for p in PHASES} for t in "AB"}
    lost = {t: {p[0]: 0 for p in PHASES} for t in "AB"}
    lost_n = {t: collections.Counter() for t in "AB"}
    built_n = {t: collections.Counter() for t in "AB"}
    first_core_hit = {"A": None, "B": None}
    strike_place = {"A": None, "B": None}
    turret_ti = {"A": 0, "B": 0}
    core_ids = {}
    for c in D["header"]["cores"]:
        core_ids[c["id"]] = c["team"]
    for e in D["events"]:
        r, k = e[0], e[1]
        ph = phase_of(r)
        if k == "place":
            i, t, kind, x, y = e[2], e[3], e[4], e[5], e[6]
            if kind not in BASE:
                continue
            pct = 100 + contrib[t]
            cost = BASE[kind] * pct // 100
            contrib[t] += INC[kind]
            live[i] = (t, kind, cost)
            spend[t][ph][CAT[kind]] += cost
            built_n[t][kind] += 1
            if kind in ("gunner", "sentinel"):
                turret_ti[t] += cost
            if kind == "sentinel" and strike_place[t] is None and ST.cheb_block((x, y), cores[other(t)]) <= 4:
                strike_place[t] = r + 1
        elif k == "remove":
            i = e[2]
            x = live.pop(i, None)
            if x is None:
                continue
            t, kind, cost = x
            contrib[t] -= INC[kind]
            if kind == "mine":
                continue
            d = dmg_row.get(i)
            if (d is not None and r - d <= 1) or i in mine_victims:
                lost[t][ph] += cost
                lost_n[t][kind] += 1
        elif k == "damage":
            dmg_row[e[2]] = r
            if e[2] in core_ids:
                hurt = core_ids[e[2]]
                if first_core_hit[other(hurt)] is None:
                    first_core_hit[other(hurt)] = r + 1
        elif k == "mine":
            mine_victims.add(e[3])
        elif k == "attack":
            spend[e[3]][ph]["action"] += 2
        elif k == "heal":
            spend[e[3]][ph]["action"] += 1
    # accounted spend per phase and residual
    acct = {t: {} for t in "AB"}
    for t in "AB":
        for nm, a, b in PHASES:
            if a >= N:
                acct[t][nm] = None
                continue
            b = min(b, N - 1)
            s0 = R[a - 1][t]["titanium"] if a > 0 else 500
            c0 = R[a - 1][t]["titanium_collected"] if a > 0 else 0
            passive = 10 * sum(1 for r in range(a, b + 1) if (r + 1) % 4 == 0)
            acct[t][nm] = s0 - R[b][t]["titanium"] + R[b][t]["titanium_collected"] - c0 + passive
    # connected harvesters at the checkpoints
    want = set(min(c - 1, N - 1) for c in CHECK)
    conn = {"A": {}, "B": {}}
    for st in G.iter_states(path):
        if st.r in want:
            for t in "AB":
                gg = G.flow_graph(st, t)
                reach = G._reach_core(gg)
                conn[t][st.r] = sum(1 for p, kd in gg["nodes"].items() if kd == "harvester" and p in reach)
    res = D["result"]
    w = res["winner"]
    seats = {}
    for t in "AB":
        stock = [R[r][t]["ammo"] // 2 + R[r][t]["voltium"] for r in range(N)]
        f60 = next((r + 1 for r in range(N) if stock[r] >= 60), None)
        f140 = next((r + 1 for r in range(N) if stock[r] >= 140), None)
        seats[t] = {
            "tc": {str(c): R[min(c - 1, N - 1)][t]["titanium_collected"] for c in CHECK},
            "conn": {str(c): conn[t].get(min(c - 1, N - 1)) for c in CHECK},
            "harv": {str(c): R[min(c - 1, N - 1)][t]["kinds"].get("harvester", 0) for c in CHECK},
            "spend": spend[t], "acct": acct[t], "lost": lost[t], "lost_n": dict(lost_n[t]), "built_n": dict(built_n[t]),
            "stock_end": R[-1][t]["titanium"], "volt_coll": R[-1][t]["voltium_collected"], "ammo_end": R[-1][t]["ammo"],
            "stock60": f60, "stock140": f140, "strike_place": strike_place[t], "first_core_hit": first_core_hit[t],
            "turret_ti": turret_ti[t]}
    decided = last_l_lead = half = None
    if w in ("A", "B"):
        l_ = other(w)
        tw = [R[r][w]["titanium_collected"] for r in range(N)]
        tl = [R[r][l_]["titanium_collected"] for r in range(N)]
        lastle = max((r for r in range(N) if tw[r] <= tl[r]), default=-1)
        decided = lastle + 2          # round number of the first row after it
        ll = max((r for r in range(N) if tl[r] > tw[r]), default=None)
        last_l_lead = ll + 1 if ll is not None else None
        fin = tw[-1] - tl[-1]
        half = next((r + 1 for r in range(N) if 2 * (tw[r] - tl[r]) >= fin), None)
    return {"gid": g["gid"], "winner": w, "win_condition": res["win_condition"], "rounds": res["turns"],
            "check": [w == g["winner"], res["win_condition"] == g["win_condition"], res["turns"] == g["rounds"]],
            "decided": decided, "last_l_lead": last_l_lead, "half_margin": half, "seats": seats}


# ---------------------------------------------------------------- tables

def med(xs):
    xs = sorted(x for x in xs if x is not None)
    n = len(xs)
    if not n:
        return "-"
    v = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
    return "%g" % v


def entries(games, res, rank):
    """one entry per (game, focus seat): for us_* the focus is our seat; for top8_top8 both seats (labelled by team)."""
    out = []
    for g in games:
        x = res.get(g["gid"])
        if x is None:
            continue
        for s in "AB":
            me, op = g["teams"][s], g["teams"][other(s)]
            if g["grp"] != "top8_top8" and me["team_name"] != US:
                continue
            out.append({"gid": g["gid"], "grp": g["grp"], "map": g["map"], "side": s, "team": me["team_name"],
                        "version": me["version"], "opp": op["team_name"], "opp_rank": rank.get(op["team_id"], 99),
                        "rank": rank.get(me["team_id"], 99), "won": x["winner"] == s, "me": x["seats"][s],
                        "op": x["seats"][other(s)], "decided": x["decided"], "last_l_lead": x["last_l_lead"],
                        "half_margin": x.get("half_margin"),
                        "completed_at": g["completed_at"]})
    return out


def pair(es, f):
    return "%s/%s" % (med([f(e["me"]) for e in es]), med([f(e["op"]) for e in es]))


def bins(xs):
    edges = ((1, 100), (101, 250), (251, 500), (501, 750), (751, 1000))
    c = [sum(1 for x in xs if a <= x <= b) for a, b in edges]
    return " ".join("%3d" % v for v in c)


def table(title, rows):
    """rows: [(label, entries)]. Every cell is 'focus seat / opponent seat' medians."""
    print("== " + title)
    print("   cells: median focus seat / median opponent seat")
    print("%-28s %4s | %-11s %-11s %-11s %-11s %-11s | %-13s | %s" % (
        "row", "n", "tc r100", "tc r250", "tc r500", "tc r750", "tc r1000", "margin r1000", "decided round: median; bins <=100 101-250 251-500 501-750 751-1000; L never led"))
    for lab, es in rows:
        if not es:
            print("%-28s %4d" % (lab, 0))
            continue
        dec = [e["decided"] for e in es]
        nl = sum(1 for e in es if e["last_l_lead"] is None)
        print("%-28s %4d | %-11s %-11s %-11s %-11s %-11s | %-13s | %5s; %s; %d" % (
            lab, len(es), *[pair(es, lambda s, c=c: s["tc"][str(c)]) for c in CHECK],
            med([e["me"]["tc"]["1000"] - e["op"]["tc"]["1000"] for e in es]), med(dec), bins(dec), nl))
    print("%-28s %4s | %-15s | %-22s | %s" % ("row", "n", "half-margin rnd", "harvester builds med", "seats with >= 700 harvester builds (focus/opp)"))
    for lab, es in rows:
        if es:
            print("%-28s %4d | %-15s | %-22s | %d/%d" % (
                lab, len(es), med([e["half_margin"] for e in es]), pair(es, lambda s: s["built_n"].get("harvester", 0)),
                sum(1 for e in es if e["me"]["built_n"].get("harvester", 0) >= PUMP),
                sum(1 for e in es if e["op"]["built_n"].get("harvester", 0) >= PUMP)))
    print("%-28s %4s | %-11s %-11s %-11s %-11s %-11s | %-11s %-11s %-11s %-11s %-11s" % (
        "row", "n", "conn r100", "conn r250", "conn r500", "conn r750", "conn r1000", "harv r100", "harv r250", "harv r500", "harv r750", "harv r1000"))
    for lab, es in rows:
        if es:
            print("%-28s %4d | %s | %s" % (lab, len(es), " ".join("%-11s" % pair(es, lambda s, c=c: s["conn"][str(c)]) for c in CHECK),
                                           " ".join("%-11s" % pair(es, lambda s, c=c: s["harv"][str(c)]) for c in CHECK)))
    for nm, a, b in PHASES:
        print("%-28s %4s | spend %s: %s | %-11s | %-11s | %s" % (
            "row", "n", nm, " ".join("%-11s" % c for c in CATS), "model sum", "accounted", "lost to opponent"))
        for lab, es in rows:
            if es:
                print("%-28s %4d | spend %s: %s | %-11s | %-11s | %s" % (
                    lab, len(es), nm, " ".join("%-11s" % pair(es, lambda s, c=c: s["spend"][nm][c]) for c in CATS),
                    pair(es, lambda s: sum(s["spend"][nm].values())), pair(es, lambda s: s["acct"][nm]),
                    pair(es, lambda s: s["lost"][nm])))
    print("%-28s %4s | %-11s %-11s %-11s %-11s | %-15s %-15s %-15s %-15s | %s" % (
        "row", "n", "stock end", "volt coll", "turret_ti", "lost total", "stock60 (n)", "stock140 (n)", "strike_place(n)",
        "core hit (n)", "turret_ti > opp margin (focus lost)"))
    for lab, es in rows:
        if not es:
            continue

        def cnt(k):
            return "%s/%s (%d/%d)" % (med([e["me"][k] for e in es]), med([e["op"][k] for e in es]),
                                      sum(1 for e in es if e["me"][k] is not None), sum(1 for e in es if e["op"][k] is not None))
        lo = [e for e in es if not e["won"]]
        print("%-28s %4d | %-11s %-11s %-11s %-11s | %-15s %-15s %-15s %-15s | %d/%d" % (
            lab, len(es), pair(es, lambda s: s["stock_end"]), pair(es, lambda s: s["volt_coll"]), pair(es, lambda s: s["turret_ti"]),
            pair(es, lambda s: sum(s["lost"].values())), cnt("stock60"), cnt("stock140"), cnt("strike_place"), cnt("first_core_hit"),
            sum(1 for e in lo if e["me"]["turret_ti"] > e["op"]["tc"]["1000"] - e["me"]["tc"]["1000"]), len(lo)))
    print()


def DSETS(us, t8):
    out = []
    for ms, mf in (("not-" + SPLIT, lambda e: e["map"] != SPLIT), (SPLIT, lambda e: e["map"] == SPLIT)):
        for grp in ("us_top8", "us_band"):
            for won in (True, False):
                out.append(("%s %s we %s" % (ms, grp, "won" if won else "lost"),
                            [e for e in us if e["grp"] == grp and e["won"] == won and mf(e)]))
        out.append(("%s top8_top8" % ms, [e for e in t8 if e["won"] and mf(e)]))
    return out


def main():
    L = ST.ladder()
    rank = {k: v[0] for k, v in L.items()}
    games = ST.pool()
    for g in games:
        g["grp"] = group(g, rank)
    sel = [g for g in games if g["grp"]]
    print("layer 0: feature files %d; in the three groups %d" % (len(games), len(sel)))
    print("counts by group and win condition (refused = counted from the feature file's top-level result only):")
    c = collections.Counter((g["grp"], g["win_condition"], "refused" if g["refused"] else "open") for g in sel)
    for k in sorted(c):
        print("  %-10s %-20s %-8s %4d" % (k[0], k[1], k[2], c[k]))
    ref = [g for g in sel if g["refused"] and g["win_condition"] == "titanium_collected"]
    rc = collections.Counter((g["grp"], g["refused"][:60]) for g in ref)
    print("refused titanium_collected games by reason:")
    for k in sorted(rc):
        print("  %-10s %-60s %4d" % (k[0], k[1], rc[k]))
    for grp in ("us_top8", "us_band"):
        xs = [g for g in ref if g["grp"] == grp]
        won = sum(1 for g in xs if g["teams"][g["winner"]]["team_name"] == US)
        print("  refused %s titanium_collected: %d games, our wins %d (feature-file result)" % (grp, len(xs), won))
        bym = collections.Counter((g["map"], g["teams"][g["winner"]]["team_name"] == US) for g in xs)
        print("    by map (our wins/losses): %s" % ", ".join(
            "%s %d/%d" % (m, bym[(m, True)], bym[(m, False)]) for m in sorted(set(k[0] for k in bym))))
    todo = [g for g in sel if not g["refused"] and g["win_condition"] == "titanium_collected"]
    res = {}
    if os.path.isfile(OUT) and "--recompute" not in sys.argv:
        for line in open(OUT):
            x = json.loads(line)
            res[x["gid"]] = x
    missing = [g for g in todo if g["gid"] not in res]
    if missing:
        with mp.Pool(2) as p:
            for x in p.imap_unordered(one, missing, chunksize=2):
                res[x["gid"]] = x
        with open(OUT, "w") as fh:
            for gid in sorted(res):
                fh.write(json.dumps(res[gid], sort_keys=True) + "\n")
    todo_ids = set(g["gid"] for g in todo)
    bad = [gid for gid in todo_ids if not all(res[gid]["check"])]
    print("decoded titanium_collected games: %d (decoder result = feature-file result in all but %d)" % (len(todo), len(bad)))
    rows1000 = sum(1 for gid in todo_ids if res[gid]["rounds"] == 1000)
    tcok = sum(1 for gid in todo_ids if res[gid]["seats"][res[gid]["winner"]]["tc"]["1000"] > res[gid]["seats"][other(res[gid]["winner"])]["tc"]["1000"])
    print("  games of 1000 rounds: %d; winner's final titanium_collected > loser's: %d" % (rows1000, tcok))
    # model check: residual = accounted - model, whole game, per seat
    resid, tot = [], []
    for gid in todo_ids:
        for t in "AB":
            s = res[gid]["seats"][t]
            a = sum(v for v in s["acct"].values() if v is not None)
            m = sum(sum(s["spend"][p].values()) for p in s["spend"])
            resid.append(a - m)
            tot.append(a)
    ar = sorted(abs(x) for x in resid)
    print("  cost-model check over %d seats: accounted spend median %s; residual (accounted - model) median %s, |residual| p50 %s p90 %s max %s;"
          " seats with |residual| <= 1%% of accounted: %d" % (
              len(resid), med(tot), med(resid), ar[len(ar) // 2], ar[9 * len(ar) // 10], ar[-1],
              sum(1 for x, a in zip(resid, tot) if abs(x) <= 0.01 * max(a, 1))))
    hb = collections.Counter(min(res[gid]["seats"][t]["built_n"].get("harvester", 0) // 25 * 25, 800) for gid in todo_ids for t in "AB")
    print("  harvester builds per seat (bins of 25): %s" % ", ".join("%d: %d" % kv for kv in sorted(hb.items())))
    mc = collections.Counter((g["grp"], g["map"]) for g in todo)
    print("  decoded games per group and map: %s" % ", ".join("%s %s %d" % (k[0], k[1], v) for k, v in sorted(mc.items())))
    pm = collections.Counter((g["grp"], g["map"]) for g in todo for t in "AB" if res[g["gid"]]["seats"][t]["built_n"].get("harvester", 0) >= PUMP)
    print("  seats with >= %d harvester builds per group and map: %s" % (PUMP, ", ".join("%s %s %d" % (k[0], k[1], v) for k, v in sorted(pm.items()))))
    print()
    G_ = [dict(g) for g in todo]
    E = entries(G_, res, rank)
    us = [e for e in E if e["grp"] in ("us_top8", "us_band")]

    def vlab(v):
        return VERS.get(v, "other")
    for grp, title in (("us_top8", "(a1) our titanium_collected games vs the top 8 (focus = us)"),
                       ("us_band", "(a2) our titanium_collected games vs the band (focus = us)")):
        es = [e for e in us if e["grp"] == grp]
        rows = []
        for ms, mf in (("not-%s" % SPLIT, lambda e: e["map"] != SPLIT), (SPLIT, lambda e: e["map"] == SPLIT)):
            for won in (True, False):
                wl = "won" if won else "lost"
                rows.append(("%s %s all" % (ms, wl), [e for e in es if mf(e) and e["won"] == won]))
                for v in ("v4d", "v11", "other"):
                    rows.append(("%s %s %s" % (ms, wl, v), [e for e in es if mf(e) and e["won"] == won and vlab(e["version"]) == v]))
        table(title, rows)
        print("   versions (server version: games won/lost): %s" % ", ".join(
            "%d: %d/%d" % (v, sum(1 for e in es if e["version"] == v and e["won"]), sum(1 for e in es if e["version"] == v and not e["won"]))
            for v in sorted(set(e["version"] for e in es))))
        print("   by opponent (won/lost): %s" % ", ".join(
            "%s %d/%d" % (o, sum(1 for e in es if e["opp"] == o and e["won"]), sum(1 for e in es if e["opp"] == o and not e["won"]))
            for o in sorted(set(e["opp"] for e in es))))
        print()
    t8 = [e for e in E if e["grp"] == "top8_top8"]
    rows = [("winner seats", [e for e in t8 if e["won"]]), ("loser seats", [e for e in t8 if not e["won"]]),
            ("not-%s winner seats" % SPLIT, [e for e in t8 if e["won"] and e["map"] != SPLIT]),
            ("not-%s loser seats" % SPLIT, [e for e in t8 if not e["won"] and e["map"] != SPLIT]),
            ("%s winner seats" % SPLIT, [e for e in t8 if e["won"] and e["map"] == SPLIT]),
            ("%s loser seats" % SPLIT, [e for e in t8 if not e["won"] and e["map"] == SPLIT])]
    table("(b) top-8 vs top-8 titanium_collected games (focus = winner seat, then loser seat)", rows)
    rows = []
    for rk_, nm, _ in sorted(v for v in L.values() if v[0] <= 8):
        rows.append(("%d %s won" % (rk_, nm[:16]), [e for e in t8 if e["team"] == nm and e["won"] and e["map"] != SPLIT]))
        rows.append(("%d %s lost" % (rk_, nm[:16]), [e for e in t8 if e["team"] == nm and not e["won"] and e["map"] != SPLIT]))
    table("(b2) top-8 vs top-8 titanium_collected games by team, maps other than %s (focus = that team)" % SPLIT, rows)
    # decided-round distribution, all groups, the winner's view
    print("== decided round (first round from which the winner's collected-titanium lead never reversed or tied)")
    for lab, es in DSETS(us, t8):
        d = sorted(e["decided"] for e in es)
        q = (lambda p: d[min(len(d) - 1, int(p * len(d)))]) if d else (lambda p: "-")
        print("  %-34s n %3d | p10 %s p25 %s p50 %s p75 %s p90 %s | bins <=100 101-250 251-500 501-750 751-1000: %s | decided <= 250: %d | loser never led: %d" % (
            lab, len(d), q(0.1), q(0.25), q(0.5), q(0.75), q(0.9), bins(d), sum(1 for x in d if x <= 250),
            sum(1 for e in es if e["last_l_lead"] is None)))
    print()
    # lead at r250 kept: of games where the eventual winner led at r250, and the share of the final margin already there
    print("== lead at r250 and r500 (winner's view): games where the winner already led; median share of the final margin present")
    for lab, es in DSETS(us, t8):
        out = []
        for c in ("250", "500"):
            lead = 0
            sh = []
            for e in es:
                W, Lo = (e["me"], e["op"]) if e["won"] else (e["op"], e["me"])
                m = W["tc"][c] - Lo["tc"][c]
                fin = W["tc"]["1000"] - Lo["tc"]["1000"]
                if m > 0:
                    lead += 1
                if fin > 0:
                    sh.append(m / fin)
            out.append("r%s led %d/%d, share %s" % (c, lead, len(es), ("%.2f" % float(med(sh))) if sh else "-"))
        print("  %-34s %s" % (lab, " | ".join(out)))
    print("\nEXIT lines: none")


if __name__ == "__main__":
    main()
