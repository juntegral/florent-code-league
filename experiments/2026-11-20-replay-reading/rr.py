"""Shared code of the replay-reading trial (experiments/2026-11-20-replay-reading). Standard library only; parsing is
tools/replay/decode.py, flow graphs tools/replay/graphfeat.py, our plan stage tools/replay/losstag.py (read_comm,
detect_layout; phase bits 18-20 of our store slot 0 as in losstag.py:98-122).

Every replay is opened through open_game(), which first asks tools/replay/holdout.py (Holdout.why) and then
graphfeat.refuse_holdout; a refused game raises Refused and is never decoded.

Per-round series of one game (series()): for each round r (decode.py's convention: state after turns[0..r]) and each
side: res (resources_collected: titanium + voltium), ti_coll, v_coll, ti (stock), volt, ammo, conn / conn_v / conn_ti
(harvesters connected to the core, graphfeat.flow_features), harv, value (base Ti cost of standing non-core entities,
judge.BASE_COST), core (core HP), builders, turrets by kind; and for our side phase (0 PREP, 1 GO, 2 PLACE, 3 FIRE, None
when the head is not valid) and stock = ammo // 2 + voltium (the quantity bots/v4d/strike.py:67 gates on)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402
import losstag  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
REPLAYS = os.environ.get("FLORENT_SCRATCH") or os.path.join(SCR, "florent", "replays")
CACHE = os.path.join(SCR, "replay-reading", "series")       # per-game series (large; not in the repo)
BASE_COST = {"builder_bot": 30, "harvester": 20, "conveyor": 3, "splitter": 6, "barrier": 3, "gunner": 20,
             "sentinel": 30, "launcher": 20, "spike": 20, "mine": 6}     # = tools/replay/judge.py BASE_COST
TURRETS = ("gunner", "sentinel", "launcher", "spike")
WEAK4 = ("Pantheon", "The Flotte Experience", "Lorem Ipsum", "Big O")
ECO_MAP = "oresund"
_H = [None]


class Refused(Exception):
    pass


def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def other(t):
    return "B" if t == "A" else "A"


def band_games(version=5, set_name="band"):
    """Every game of our `version` in challenge set `set_name` (ops/results.jsonl + ops/challenges.jsonl), with the
    holdout reason (None = allowed). No replay is opened."""
    if _H[0] is None:
        _H[0] = holdout.Holdout(ROOT)
    band = set(c["match_id"] for c in read_jsonl(os.path.join(ROOT, "ops", "challenges.jsonl"))
               if c.get("set") == set_name and c.get("match_id"))
    rows = []
    for r in read_jsonl(os.path.join(ROOT, "ops", "results.jsonl")):
        if r["match_id"] not in band or r.get("our_version") != version:
            continue
        opp = r.get("opponent") or {}
        for g in r.get("games", []):
            why = _H[0].why(r["match_id"], g["map"], opp.get("team_id"))
            if g.get("scored_map") and not why:
                why = "c: sealed scoring map"
            rows.append({"gid": "%s_%s" % (r["match_id"], g["n"]), "match_id": r["match_id"], "n": g["n"],
                         "map": g["map"], "opponent": opp.get("team_name"), "opp_id": opp.get("team_id"),
                         "us": g["our_side"], "won": bool(g.get("we_won")), "win_condition": g.get("win_condition"),
                         "rounds": g.get("rounds"), "seed": g.get("seed"), "completed_at": r.get("completed_at"),
                         "held_out": why})
    rows.sort(key=lambda x: (x["completed_at"], x["n"]))
    return rows


def selection():
    return json.load(open(os.path.join(HERE, "selection.json")))["games"]


def replay_path(g):
    return os.path.join(REPLAYS, "%s_game_%s.replay26" % (g["match_id"], g["n"]))


def open_game(g):
    """Path of the replay of game g after both holdout checks; raises Refused."""
    if _H[0] is None:
        _H[0] = holdout.Holdout(ROOT)
    why = _H[0].why(g["match_id"], g["map"], g["opp_id"])
    if why:
        raise Refused("holdout " + why)
    p = replay_path(g)
    try:
        G.refuse_holdout(p, g["map"], g["opp_id"])
    except SystemExit as e:
        raise Refused(str(e))
    if not os.path.isfile(p):
        raise Refused("missing replay")
    return p


def value(kinds):
    return sum(BASE_COST.get(k, 0) * v for k, v in kinds.items() if k != "core")


def phases(path, us, core_xy):
    comm = losstag.read_comm(path, us)
    layout = losstag.detect_layout(comm, core_xy)
    out = []
    mode = {}
    for v in comm:
        if layout != "v3" or v is None or not (v >> 24) & 1:
            out.append(None)
            continue
        out.append((v >> 18) & 7)
        md = (v >> 14) & 7
        mode[md] = mode.get(md, 0) + 1
    return out, layout, (max(mode, key=mode.get) if mode else None)


def series(g):
    """Per-round series of game g (dict; see the module text)."""
    return series_path(open_game(g), g)


def series_path(path, g):
    """The same series from any replay file of game g's setting (used for local branch replays of an allowed game;
    the caller has passed the source game through open_game)."""
    us = g["us"]
    D = decode.decode(path)
    rows = D["rounds"]
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    ph, layout, mode = phases(path, us, cores.get(us))
    flow = {}
    for st in G.iter_states(path):
        f = {}
        for tm in "AB":
            ff = G.flow_features(st, tm)[0]
            f[tm] = (ff["connected"], ff["connected_v"], ff["connected_ti"], ff["harvesters"], ff["delivering_tiles"])
        flow[st.r] = f
    out = {"gid": g["gid"], "us": us, "map": g["map"], "opponent": g["opponent"], "won": g["won"],
           "win_condition": D["result"]["win_condition"], "winner": D["result"]["winner"], "turns": len(rows),
           "cores": {t: list(c) for t, c in cores.items()}, "layout": layout, "mode": mode, "rows": []}
    for r, row in enumerate(rows):
        o = {"r": r, "phase": ph[r] if r < len(ph) else None}
        for side, tm in (("us", us), ("them", other(us))):
            t = row[tm]
            c = flow.get(r, {}).get(tm, (0, 0, 0, 0, 0))
            o[side] = {"res": t["resources_collected"], "ti_coll": t["titanium_collected"], "v_coll": t["voltium_collected"],
                       "ti": t["titanium"], "volt": t["voltium"], "ammo": t["ammo"], "conn": c[0], "conn_v": c[1],
                       "conn_ti": c[2], "harv": c[3], "deliv": c[4], "value": value(t["kinds"]), "core": t["core_hp"],
                       "builders": t["kinds"].get("builder_bot", 0),
                       "tur": {k: t["kinds"][k] for k in TURRETS if t["kinds"].get(k)}}
        o["stock"] = o["us"]["ammo"] // 2 + o["us"]["volt"]
        out["rows"].append(o)
    return out


def cached_series(g, compute=True):
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, g["gid"] + ".json")
    if os.path.isfile(p):
        return json.load(open(p))
    if not compute:
        return None
    s = series(g)
    with open(p, "w") as fh:
        json.dump(s, fh, separators=(",", ":"))
    return s


def first(rows, pred):
    for o in rows:
        if pred(o):
            return o["r"]
    return None


MILESTONES = ("v_harv", "v_conn", "stock60", "go", "stock140", "place", "fire", "enemy_core_hit")


def milestones(s):
    """First rounds of our plan's steps (None = never): our first voltium harvester connected (v_conn; v_harv is not
    in the series and is filled by callers that decode events), stock >= 60 (depart_volt, bots/v4d/config.py:21),
    GO, stock >= 140 (fire_volt), PLACE, FIRE (phase bits), first round the enemy core is below 500 HP."""
    rows = s["rows"]
    return {"v_conn": first(rows, lambda o: o["us"]["conn_v"] >= 1),
            "stock60": first(rows, lambda o: o["stock"] >= 60),
            "go": first(rows, lambda o: (o["phase"] or 0) >= 1),
            "stock140": first(rows, lambda o: o["stock"] >= 140),
            "place": first(rows, lambda o: (o["phase"] or 0) >= 2),
            "fire": first(rows, lambda o: (o["phase"] or 0) >= 3),
            "enemy_core_hit": first(rows, lambda o: o["them"]["core"] < 500),
            "end": s["turns"] - 1}
