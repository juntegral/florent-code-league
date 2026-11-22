#!/usr/bin/env python3
"""Scouting layers 0 and 1 (docs/scout-method.md sections 3 and 5) for the questions S1 and S2: our scene detectors run
on BOTH seats of every allowed game on disk, then one scene table per question. Standard library only; parsing is
tools/replay/decode.py, flow graphs tools/replay/graphfeat.py (flow_graph/_reach_core). No server call.

Games
  pool          every decoded game in ops/features/*.json (one file per server game; written by ops/intel.py, which never
                downloads a sealed scoring map game).
  refusal       a game is not opened when, for EITHER team id, tools/replay/holdout.py Holdout.why(match, map, team) is
                not None, or graphfeat.refuse_holdout(path, map, team) refuses (sealed scoring map, held-out challenge
                set, held-out (team, map) pair, held-out map against a top-five team). Applying the (team, map) rule to
                both teams of a game without us is the conservative reading of holdout.py (b). Refused games are counted
                (number, and for held-out non-sealed games the winner/win condition from the feature file), never decoded.
  ladder        loop/ladder/20261121T233325Z-ladder.json (50 teams fetched, ops/config ladder_limit 50).
                top 8 = ranks 1-8. top half = ranks 1-25 of the 50 fetched teams (modelling choice: the full ladder may be
                longer; ranks 1-25 is then a stronger set than the true top half, the conservative side). A team not in
                the snapshot is not top half.
  table rows    for a top-8 team T: games WITHOUT us (meowsaurus) where T plays an opponent of the top half (other top-8
                teams included). Reference row "meowsaurus": our games against top-half opponents (all versions), and
                "meowsaurus v10" (our latest version on disk).

Per seat (team t, opponent o; rounds are replay rounds, decode.py convention: state after turns[0..r])
  conn(r)       t's harvesters from which t's core is reachable in t's flow graph of round r (= graphfeat.flow_features
                "connected"); conn_v(r) the ones not on a titanium ore tile.
  line tile     a conveyor/splitter of t from which t's core is reachable in round r-1, or a harvester of t connected in
                round r-1 (= experiments/2026-11-20-replay-reading/detect.py).
  line kill     a line tile of t removed in round r after it took damage in round r or r-1.
  cut event     a line kill in a round r with conn(r) < conn(r-1).
  HOME_CUT      the first cut event of t. Same rule as detect.py except detect.py's "before our FIRE" (our store head) is
                dropped: other teams' stores have no known layout. Recorded: round, killed kind, Chebyshev distance to t's
                core block, means (o's spike / builder attack / gunner-sentinel fire at the tile within rounds r-5..r),
                conn before/after, "replaced" (an o building stands on the tile within 10 rounds), whether it came before
                t's first damage to o's core.
  n_cuts        number of cut events of t in the game; inflicted = n_cuts of o (cuts t made).
  recovered N   after HOME_CUT at round c with conn(c-1) = k: some round in c+1..c+N has conn >= k. N = 20 and N = 50 are
                modelling choices, not rules: 20 rounds = 5 spike periods (a spike fires every 4 rounds, rules/register.jsonl
                R-SPK-01), i.e. the time in which a repaired line meets the same spike five times; 50 is the sensitivity.
                A game that ended before c+N without recovery is "ended inside the window" and counted apart.
  economy milestones of t (for "cut relative to its own economy")
                first_conn (first round conn >= 1), v_conn (first round conn_v >= 1), stock60 / stock140 (first round
                ammo // 2 + voltium >= 60 / 140; this is the quantity our bot gates on, bots/v4d/strike.py:67, used here
                only as a neutral resource level), conn_peak_before_cut (max conn in rounds < c).
  S2 timing     first_attack = first round an o entity took damage (= ops/intel.py feature first_attack_round);
                first_fire = first round a turret of t fired (decode.py "fire" = fire_turret updates of gunner, sentinel,
                spike AND launcher, so a launcher throw counts); first_core_hit = first round o's core HP is below its
                round-0 HP; rounds = game length.
  S2 end state  t's titanium_collected, titanium stock, voltium, ammo, voltium_collected in the last round; conn and
                harvesters at rounds 100, 250, 500 and the last round, conn max and its first round.
  S2 spending   per kind, entities t built over the game (ops/features <file>.features.<side>.built, decode.py result).
  reference     "meowsaurus vs top8": our games against ranks 1-8 only (the top-8 rows are mostly against ranks 1-8, see
                the opponents block at the end).
Usage: python3 -I experiments/scout/2026-11-22-layer01/scene_table.py [--recompute]
Writes scene_games.jsonl (one row per opened game, both seats) next to this file; prints the tables."""
import json
import multiprocessing as mp
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402

REPLAYS = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
LADDER = os.path.join(ROOT, "loop", "ladder", "20261121T233325Z-ladder.json")
US = "meowsaurus"
TOP8, HALF = 8, 25
NS = (20, 50)
BELTS = ("conveyor", "splitter")
OUT = os.path.join(HERE, "scene_games.jsonl")


def early_window():
    """W = nearest-rank 90th percentile of the first-cut rounds of our weak-four losses (detect.jsonl of
    experiments/2026-11-20-replay-reading): the window in which our own losing cuts happen."""
    weak4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")
    xs = sorted(x["cut"]["r"] for x in map(json.loads, open(os.path.join(ROOT, "experiments", "2026-11-20-replay-reading", "detect.jsonl")))
                if x["opponent"] in weak4 and not x["won"] and x["cut"])
    return xs[-(-9 * len(xs) // 10) - 1], len(xs)


def ladder():
    t = json.load(open(LADDER))["teams"]
    return {x["team_id"]: (x["rank"], x["team_name"], x["rating"]) for x in t}


def other(t):
    return "B" if t == "A" else "A"


def cheb_block(p, core):
    return max(max(core[0] - p[0], 0, p[0] - (core[0] + 1)), max(core[1] - p[1], 0, p[1] - (core[1] + 1)))


def pool():
    """All feature files with their refusal reason (None = may be opened)."""
    H = holdout.Holdout(ROOT)
    games = []
    for fn in sorted(os.listdir(os.path.join(ROOT, "ops", "features"))):
        if not fn.endswith(".json"):
            continue
        d = json.load(open(os.path.join(ROOT, "ops", "features", fn)))
        mid, n, mp_ = d["match_id"], d["game"], d["map"]
        path = os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n))
        why = None
        if mp_ in H.sealed:
            why = "sealed scoring map"
        for s in "AB":
            if why:
                break
            tid = d["teams"][s]["team_id"]
            why = H.why(mid, mp_, tid)
            if not why:
                try:
                    G.refuse_holdout(path, mp_, tid)
                except SystemExit as e:
                    why = str(e)
        if not why and not os.path.isfile(path):
            why = "missing replay"
        games.append({"gid": "%s_%s" % (mid, n), "match_id": mid, "n": n, "map": mp_, "kind": d.get("kind"),
                      "completed_at": d.get("completed_at"), "winner": d["winner_side"], "win_condition": d["win_condition"],
                      "rounds": d["rounds"], "teams": d["teams"], "path": path, "refused": why,
                      "built": {s: d["features"][s]["built"] for s in "AB"}})
    return games


def seat(t, D, conn, connv, cuts, core_hit_by, first_fire):
    o = other(t)
    rows = D["rounds"]
    N = len(rows)
    last = rows[-1][t] if N else {}

    def first(pred):
        for r in range(N):
            if pred(r):
                return r
        return None

    def at(series, r):
        return series[min(r, N - 1)] if N else None
    stock = [rows[r][t]["ammo"] // 2 + rows[r][t]["voltium"] for r in range(N)]
    harv = [rows[r][t]["kinds"].get("harvester", 0) for r in range(N)]
    ms = {"first_conn": first(lambda r: conn[t][r] >= 1), "v_conn": first(lambda r: connv[t][r] >= 1),
          "stock60": first(lambda r: stock[r] >= 60), "stock140": first(lambda r: stock[r] >= 140)}
    cm = max(conn[t]) if N else 0
    c = cuts[t][0] if cuts[t] else None
    if c is not None:
        r0, k = c["r"], c["conn_before"]
        c["conn_peak_before_cut"] = max(conn[t][:r0]) if r0 > 0 else 0
        c["before_own_core_hit"] = core_hit_by[t] is None or r0 < core_hit_by[t]
        back = first(lambda r: r > r0 and conn[t][r] >= k)
        c["recovered_round"] = back
        for n_ in NS:
            c["rec%d" % n_] = back is not None and back <= r0 + n_
            c["ended_in_window%d" % n_] = (not c["rec%d" % n_]) and (N - 1) < r0 + n_
    dmg = [e[0] for e in D["events"] if e[1] == "damage" and e[3] == o]
    return {"cut": c, "n_cuts": len(cuts[t]), "inflicted": len(cuts[o]), "milestones": ms,
            "first_attack": min(dmg) if dmg else None, "first_fire": first_fire[t], "first_core_hit": core_hit_by[t],
            "end": {"ti_collected": last.get("titanium_collected"), "ti": last.get("titanium"), "volt": last.get("voltium"),
                    "ammo": last.get("ammo"), "volt_collected": last.get("voltium_collected"),
                    "builders": last.get("kinds", {}).get("builder_bot", 0)},
          "conn_at": {str(r): at(conn[t], r) for r in (100, 250, 500)}, "conn_end": conn[t][-1] if N else None,
          "harv_at": {str(r): at(harv, r) for r in (100, 250, 500)}, "harv_end": harv[-1] if N else None,
          "conn_max": cm, "conn_max_round": first(lambda r: conn[t][r] == cm) if N else None}


def one(g):
    path = g["path"]
    D = decode.decode(path)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    ev = {}
    for e in D["events"]:
        ev.setdefault(e[0], []).append(e)
    conn = {"A": [], "B": []}
    connv = {"A": [], "B": []}
    line_prev = {"A": set(), "B": set()}
    hits = {"A": {}, "B": {}}          # tile of team t -> [(round, means)] of the other team's action at it
    cuts = {"A": [], "B": []}
    pending = {"A": [], "B": []}       # cut events waiting for the "replaced" check
    dmg_prev = set()
    first_fire = {"A": None, "B": None}
    rows = D["rounds"]
    core0 = {t: rows[0][t]["core_hp"] for t in "AB"} if rows else {}
    core_hit_by = {"A": None, "B": None}
    for r, row in enumerate(rows):
        for t in "AB":
            o = other(t)
            if core_hit_by[t] is None and row[o]["core_hp"] < core0[o]:
                core_hit_by[t] = r
    for st in G.iter_states(path):
        r = st.r
        g_ = {}
        for t in "AB":
            gg = G.flow_graph(st, t)
            reach = G._reach_core(gg)
            g_[t] = (gg, reach)
            ch = [p for p, k in gg["nodes"].items() if k == "harvester" and p in reach]
            conn[t].append(len(ch))
            connv[t].append(sum(1 for p in ch if st.env(*p) != G.ORE_TI))
        evs = ev.get(r, [])
        dmg = set(e[2] for e in evs if e[1] == "damage")
        for e in evs:
            k = e[1]
            if k == "attack":
                hits[other(e[3])].setdefault((e[6], e[7]), []).append((r, "builder"))
            elif k == "fire":
                if first_fire[e[2]] is None:
                    first_fire[e[2]] = r
                hits[other(e[2])].setdefault((e[6], e[7]), []).append((r, "spike" if e[3] == "spike" else "turret"))
            elif k == "remove" and e[4] in BELTS + ("harvester",):
                t = e[3]
                tile = (e[5], e[6])
                if (e[2] in dmg or e[2] in dmg_prev) and tile in line_prev[t] and r >= 1 and conn[t][r] < conn[t][r - 1]:
                    means = sorted(set(m for (rr_, m) in hits[t].get(tile, []) if r - 5 <= rr_ <= r))
                    c = {"r": r, "tile": list(tile), "d_core": cheb_block(tile, cores[t]), "means": means, "kind": e[4],
                         "conn_before": conn[t][r - 1], "conn_after": conn[t][r], "replaced": None}
                    cuts[t].append(c)
                    if len(cuts[t]) == 1:
                        pending[t].append(c)
        for t in "AB":
            for c in pending[t]:
                if r <= c["r"] + 10 and c["replaced"] is None:
                    b = st.bld.get(tuple(c["tile"]))
                    if b is not None and b["team"] == other(t):
                        c["replaced"] = b["kind"]
            pending[t] = [c for c in pending[t] if r < c["r"] + 10 and c["replaced"] is None]
            gg, reach = g_[t]
            line_prev[t] = set(p for p, k in gg["nodes"].items() if p in reach)
        dmg_prev = dmg
    res = D["result"]
    out = {"gid": g["gid"], "winner": res["winner"], "win_condition": res["win_condition"], "rounds": res["turns"],
           "check": [res["winner"] == g["winner"], res["win_condition"] == g["win_condition"], res["turns"] == g["rounds"]],
           "seats": {t: seat(t, D, conn, connv, cuts, core_hit_by, first_fire) for t in "AB"}}
    return out


# ---------------------------------------------------------------- tables

def med(xs):
    xs = sorted(x for x in xs if x is not None)
    n = len(xs)
    if not n:
        return "-"
    v = xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0
    return ("%g" % v)


def pct(a, b):
    return "%d/%d (%s)" % (a, b, ("%.0f%%" % (100.0 * a / b)) if b else "-")


def entries(games, res, L):
    """(team label, entry) rows: an entry = one seat of one opened game, with opponent info."""
    rank = {tid: v[0] for tid, v in L.items()}
    out = []
    for g in games:
        if g["refused"] or g["gid"] not in res:
            continue
        x = res[g["gid"]]
        names = [g["teams"][s]["team_name"] for s in "AB"]
        for s in "AB":
            o = other(s)
            me, op = g["teams"][s], g["teams"][o]
            r_me, r_op = rank.get(me["team_id"], 99), rank.get(op["team_id"], 99)
            if r_op > HALF:
                continue
            if me["team_name"] == US:
                lab = [US] + ([US + " v10"] if me["version"] == 10 else []) + ([US + " vs top8"] if r_op <= TOP8 else [])
            elif US in names or r_me > TOP8:
                continue
            else:
                lab = [me["team_name"]]
            e = dict(x["seats"][s])
            e.update({"gid": g["gid"], "match_id": g["match_id"], "n": g["n"], "map": g["map"], "side": s,
                      "version": me["version"], "opp": op["team_name"], "opp_rank": r_op, "won": x["winner"] == s,
                      "win_condition": x["win_condition"], "rounds": x["rounds"], "completed_at": g["completed_at"],
                      "built": g["built"][s]})
            for lb in lab:
                out.append((lb, e))
    return out


def s1_table(rows_by):
    print("S1. home delivery line cut (HOME_CUT per seat), games vs top-half opponents")
    print("%-22s %5s %5s | %-14s %6s %6s %8s %8s %8s %6s | %-13s %-13s %-13s | %-10s %-10s %-10s %-10s" % (
        "team", "games", "wins", "cut games", "cut_r", "-1conn", "<stock60", "<v_conn", "<ownhit", "d_core",
        "rec20", "rec50", "ended_in_w20", "won|cut", "won|rec20", "won|norec20", "won|nocut"))
    for lab, es in rows_by:
        n = len(es)
        w = sum(1 for e in es if e["won"])
        cut = [e for e in es if e["cut"]]
        r20 = [e for e in cut if e["cut"]["rec20"]]
        r50 = [e for e in cut if e["cut"]["rec50"]]
        eiw = [e for e in cut if e["cut"]["ended_in_window20"]]
        nr20 = [e for e in cut if not e["cut"]["rec20"] and not e["cut"]["ended_in_window20"]]
        nocut = [e for e in es if not e["cut"]]
        print("%-22s %5d %5d | %-14s %6s %6s %8s %8s %8s %6s | %-13s %-13s %-13s | %-10s %-10s %-10s %-10s" % (
            lab, n, w, pct(len(cut), n), med([e["cut"]["r"] for e in cut]),
            med([e["cut"]["r"] - e["milestones"]["first_conn"] for e in cut if e["milestones"]["first_conn"] is not None]),
            "%d" % sum(1 for e in cut if e["milestones"]["stock60"] is None or e["cut"]["r"] < e["milestones"]["stock60"]),
            "%d" % sum(1 for e in cut if e["milestones"]["v_conn"] is None or e["cut"]["r"] < e["milestones"]["v_conn"]),
            "%d" % sum(1 for e in cut if e["cut"]["before_own_core_hit"]), med([e["cut"]["d_core"] for e in cut]),
            pct(len(r20), len(cut)), pct(len(r50), len(cut)), pct(len(eiw), len(cut)),
            "%d/%d" % (sum(1 for e in cut if e["won"]), len(cut)), "%d/%d" % (sum(1 for e in r20 if e["won"]), len(r20)),
            "%d/%d" % (sum(1 for e in nr20 if e["won"]), len(nr20)), "%d/%d" % (sum(1 for e in nocut if e["won"]), len(nocut))))
    print("  columns: cut_r = median round of HOME_CUT; -1conn = median (cut round - first_conn); <stock60 / <v_conn / <ownhit ="
          " cuts before the team's stock60 (or never) / first voltium connection (or never) / its first damage to the enemy core"
          " (or never); d_core = median Chebyshev distance of the killed tile to the team's core block; rec20/rec50 = recovered"
          " within 20/50 rounds; ended_in_w20 = game ended inside the 20-round window without recovery; won|X = wins among games"
          " with X (norec20 excludes ended_in_w20)")
    print()
    W_, n_ = early_window()
    print("S1c. early cut = HOME_CUT at round <= %d (nearest-rank p90 of the first-cut rounds of our %d weak-four losses with a cut)" % (W_, n_))
    print("%-22s %5s | %-14s %-14s %-14s | %-10s %-10s" % ("team", "games", "early cut", "won|early", "won|no early", "rec20|early", "rec50|early"))
    for lab, es in rows_by:
        ec = [e for e in es if e["cut"] and e["cut"]["r"] <= W_]
        ne = [e for e in es if not (e["cut"] and e["cut"]["r"] <= W_)]
        print("%-22s %5d | %-14s %-14s %-14s | %-10s %-10s" % (
            lab, len(es), pct(len(ec), len(es)), pct(sum(1 for e in ec if e["won"]), len(ec)), pct(sum(1 for e in ne if e["won"]), len(ne)),
            "%d/%d" % (sum(1 for e in ec if e["cut"]["rec20"]), len(ec)), "%d/%d" % (sum(1 for e in ec if e["cut"]["rec50"]), len(ec))))
    print()
    print("S1b. means, replaced tile, number of cut events, cuts inflicted on the opponent")
    print("%-22s %6s %7s %7s %6s %8s | %9s %9s | %11s %11s | %s" % (
        "team", "cuts", "spike", "builder", "turret", "unknown", "replaced", "kind=harv", "n_cuts med", "inflicted",
        "inflicted med (wins / losses)"))
    for lab, es in rows_by:
        cut = [e for e in es if e["cut"]]
        print("%-22s %6d %7d %7d %6d %8d | %9d %9d | %11s %11s | %s / %s" % (
            lab, len(cut), sum(1 for e in cut if "spike" in e["cut"]["means"]), sum(1 for e in cut if "builder" in e["cut"]["means"]),
            sum(1 for e in cut if "turret" in e["cut"]["means"]), sum(1 for e in cut if not e["cut"]["means"]),
            sum(1 for e in cut if e["cut"]["replaced"]), sum(1 for e in cut if e["cut"]["kind"] == "harvester"),
            med([e["n_cuts"] for e in es]), "%d games" % sum(1 for e in es if e["inflicted"]),
            med([e["inflicted"] for e in es if e["won"]]), med([e["inflicted"] for e in es if not e["won"]])))
    print()


def s2_table(rows_by):
    print("S2. how the games end, games vs top-half opponents")
    print("%-22s %5s %5s | %-40s | %-40s" % ("team", "games", "wins", "win conditions of WINS", "win conditions of LOSSES"))
    for lab, es in rows_by:
        def wc(xs):
            d = {}
            for e in xs:
                d[e["win_condition"]] = d.get(e["win_condition"], 0) + 1
            return ", ".join("%s %d" % kv for kv in sorted(d.items(), key=lambda kv: -kv[1])) or "-"
        W = [e for e in es if e["won"]]
        Lo = [e for e in es if not e["won"]]
        print("%-22s %5d %5d | %-40s | %-40s" % (lab, len(es), len(W), wc(W), wc(Lo)))
    print()
    print("S2b. timing (medians; W = wins, L = losses; '-' = none)")
    print("%-22s | %-11s | %-11s | %-11s | %-11s | %-14s | %s" % (
        "team", "rounds W/L", "1st atk W/L", "1st fire W/L", "core hit W/L", "core hit share W/L", "rounds of core_destroyed wins"))
    for lab, es in rows_by:
        W = [e for e in es if e["won"]]
        Lo = [e for e in es if not e["won"]]
        cdw = [e["rounds"] for e in W if e["win_condition"] == "core_destroyed"]
        print("%-22s | %5s/%-5s | %5s/%-5s | %5s/%-5s | %5s/%-5s | %-14s | %s" % (
            lab, med([e["rounds"] for e in W]), med([e["rounds"] for e in Lo]),
            med([e["first_attack"] for e in W]), med([e["first_attack"] for e in Lo]),
            med([e["first_fire"] for e in W]), med([e["first_fire"] for e in Lo]),
            med([e["first_core_hit"] for e in W]), med([e["first_core_hit"] for e in Lo]),
            "%d/%d %d/%d" % (sum(1 for e in W if e["first_core_hit"] is not None), len(W),
                             sum(1 for e in Lo if e["first_core_hit"] is not None), len(Lo)),
            "n %d, median %s, min %s, max %s" % (len(cdw), med(cdw), min(cdw) if cdw else "-", max(cdw) if cdw else "-")))
    print()
    print("S2c. end state (medians, W/L): titanium collected, titanium stock, voltium, ammo, voltium collected, builders")
    print("%-22s | %-13s | %-11s | %-11s | %-11s | %-11s | %s" % ("team", "ti_coll", "ti", "volt", "ammo", "volt_coll", "builders"))
    for lab, es in rows_by:
        W = [e for e in es if e["won"]]
        Lo = [e for e in es if not e["won"]]
        f = lambda k: "%s/%s" % (med([e["end"][k] for e in W]), med([e["end"][k] for e in Lo]))  # noqa: E731
        print("%-22s | %-13s | %-11s | %-11s | %-11s | %-11s | %s" % (
            lab, f("ti_collected"), f("ti"), f("volt"), f("ammo"), f("volt_collected"), f("builders")))
    print()
    print("S2d. harvester curve (medians, W/L): connected harvesters at r100, r250, r500, end; max; first round of max; harvesters at end")
    print("%-22s | %-9s | %-9s | %-9s | %-9s | %-9s | %-11s | %s" % ("team", "c100", "c250", "c500", "c_end", "c_max", "c_max_round", "harv_end"))
    for lab, es in rows_by:
        W = [e for e in es if e["won"]]
        Lo = [e for e in es if not e["won"]]
        c = lambda r: "%s/%s" % (med([e["conn_at"][r] for e in W if e["rounds"] > int(r)]),  # noqa: E731
                                 med([e["conn_at"][r] for e in Lo if e["rounds"] > int(r)]))
        g2 = lambda k: "%s/%s" % (med([e[k] for e in W]), med([e[k] for e in Lo]))  # noqa: E731
        print("%-22s | %-9s | %-9s | %-9s | %-9s | %-9s | %-11s | %s" % (
            lab, c("100"), c("250"), c("500"), g2("conn_end"), g2("conn_max"), g2("conn_max_round"), g2("harv_end")))
    print("  (c100/c250/c500 only over games longer than that round)")
    print()
    kinds = ("builder_bot", "harvester", "conveyor", "splitter", "barrier", "mine", "gunner", "sentinel", "spike", "launcher")
    print("S2e. spending: entities built over the game, per kind (medians, W/L)")
    print("%-22s | %s" % ("team", " | ".join("%-9s" % k[:9] for k in kinds)))
    for lab, es in rows_by:
        W = [e for e in es if e["won"]]
        Lo = [e for e in es if not e["won"]]
        print("%-22s | %s" % (lab, " | ".join("%-9s" % ("%s/%s" % (med([e["built"].get(k, 0) for e in W]), med([e["built"].get(k, 0) for e in Lo])))
                                              for k in kinds)))
    print()


def main():
    L = ladder()
    games = pool()
    names = lambda g: [g["teams"][s]["team_name"] for s in "AB"]  # noqa: E731
    rank = {tid: v[0] for tid, v in L.items()}
    top8 = sorted((v for v in L.values() if v[0] <= TOP8))

    def wanted(g):
        """Decode only what a table row uses: a game with a top-8 team (without us) against a top-half opponent, or our
        game against a top-half opponent."""
        ids = [g["teams"][s]["team_id"] for s in "AB"]
        rk = [rank.get(i, 99) for i in ids]
        if US in names(g):
            o = ids[1] if names(g)[0] == US else ids[0]
            return rank.get(o, 99) <= HALF
        return (rk[0] <= TOP8 and rk[1] <= HALF) or (rk[1] <= TOP8 and rk[0] <= HALF)
    todo = [g for g in games if not g["refused"] and wanted(g)]
    res = {}
    if os.path.isfile(OUT) and "--recompute" not in sys.argv:
        for line in open(OUT):
            x = json.loads(line)
            res[x["gid"]] = x
    missing = [g for g in todo if g["gid"] not in res]
    if missing:
        with mp.Pool(2) as p:
            for x in p.imap_unordered(one, missing, chunksize=4):
                res[x["gid"]] = x
        with open(OUT, "w") as fh:
            for gid in sorted(res):
                fh.write(json.dumps(res[gid], sort_keys=True) + "\n")
    bad = [gid for gid in res if not all(res[gid]["check"])]
    print("layer 0: feature files %d; without us %d; with us %d" % (
        len(games), sum(1 for g in games if US not in names(g)), sum(1 for g in games if US in names(g))))
    ref = [g for g in games if g["refused"]]
    rc = {}
    for g in ref:
        k = g["refused"][:70]
        rc[k] = rc.get(k, 0) + 1
    print("  refused (never opened) %d: %s" % (len(ref), "; ".join("%s %d" % kv for kv in sorted(rc.items(), key=lambda kv: -kv[1]))))
    print("  opened for the tables %d (decoder result = server result in all but %d)" % (len(todo), len(bad)))
    print("  top 8: %s" % ", ".join("%d %s %.0f" % (v[0], v[1], v[2]) for v in top8))
    print()
    # held-out / refused games of the top 8 without us, counted only
    print("refused games of the top 8 without us vs top-half opponents (counted from the feature file's top-level result only):")
    for rk_, nm, _ in top8:
        xs = []
        for g in ref:
            if US in names(g) or nm not in names(g):
                continue
            s = "A" if names(g)[0] == nm else "B"
            if rank.get(g["teams"][other(s)]["team_id"], 99) <= HALF:
                xs.append((g, s))
        wcs = {}
        for g, s in xs:
            k = ("W " if g["winner"] == s else "L ") + str(g["win_condition"])
            wcs[k] = wcs.get(k, 0) + 1
        print("  %-22s %3d games: %s" % (nm, len(xs), ", ".join("%s %d" % kv for kv in sorted(wcs.items()))))
    print()
    ent = entries(games, res, L)
    order = [v[1] for v in top8] + [US, US + " v10", US + " vs top8"]
    rows_by = [(lab, [e for (lb, e) in ent if lb == lab]) for lab in order]
    s1_table(rows_by)
    s2_table(rows_by)
    print("opponents (top-half) per team: games by opponent rank band 1-8 / 9-16 / 17-25")
    for lab, es in rows_by:
        print("  %-22s %d / %d / %d" % (lab, sum(1 for e in es if e["opp_rank"] <= 8), sum(1 for e in es if 9 <= e["opp_rank"] <= 16),
                                        sum(1 for e in es if 17 <= e["opp_rank"] <= 25)))
    print("maps per team (games): ")
    for lab, es in rows_by:
        d = {}
        for e in es:
            d[e["map"]] = d.get(e["map"], 0) + 1
        print("  %-22s %s" % (lab, ", ".join("%s %d" % kv for kv in sorted(d.items()))))


if __name__ == "__main__":
    main()
