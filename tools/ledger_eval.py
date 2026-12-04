"""Offline check of the income ledger (bots/v16/ledger.py) against server replays.

Replays a game from one seat: our core and builders see the tiles within their vision radius (core r^2 36, builder
r^2 20, docs/florent-docs.md 1366) at the end of each round, a stand-in mem takes the same arrays mem.sense keeps (env,
buildings, belts, own net / harvesters / broken pieces, symmetry candidates) and the real ledger.observe runs on it.
Every 10 rounds the estimates are set against the replay's truth: enemy titanium_collected per round (harvest income;
passive income is not in it), enemy live Ti harvesters, enemy harvesters / belts removed, our own collected per round.

  .venv/bin/python -I tools/ledger_eval.py REPLAY_DIR_OR_FILES... [--view union|core] [--jobs 2] [--set K=V ...]
                   [--json OUT]

The seat is the file name's last letter before .r26 (NAME_MAP_A.r26 = we are A). --set overrides a ledger constant
(STALE, REBUILD, YIELD_E, YIELD_O, PRIOR_K) for tuning. Standard library plus the bot's own modules (fcode for const)."""
import argparse
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "replay"))
sys.path.insert(0, os.path.join(HERE, "..", "bots", "v16"))

import decode  # noqa: E402
import ledger  # noqa: E402
import symm  # noqa: E402
from const import (E_EMPTY, E_TI, E_UNK, E_VOID, E_VOLT, E_WALL, K_BAR, K_CONV, K_CORE, K_GUN, K_HARV, K_LAU,  # noqa: E402
                   K_MINE, K_SENT, K_SPIKE, K_SPLIT, T_ENEMY, T_NONE, T_OWN)

ENVC = {"0": E_EMPTY, "1": E_WALL, "2": E_TI, "4": E_VOLT, "5": E_VOID}
KIND = {"conveyor": K_CONV, "splitter": K_SPLIT, "harvester": K_HARV, "barrier": K_BAR, "mine": K_MINE,
        "spike": K_SPIKE, "sentinel": K_SENT, "gunner": K_GUN, "launcher": K_LAU}
CARD = {"north": 1, "east": 2, "south": 3, "west": 4}      # bdir = card index + 1 (const.CD order N, E, S, W)
VR = {"core": 36, "builder_bot": 20}


class FakeMem:
    """The fields of bots/v16/mem.Mem that ledger.py reads."""

    def __init__(self, W, H):
        self.W, self.H, self.N = W, H, W * H
        self.env = bytearray(self.N)
        self.bk = bytearray(self.N)
        self.bt = bytearray(self.N)
        self.bdir = bytearray(self.N)
        self.vis = []
        self.net, self.harv, self.broken = {}, set(), {}
        self.core = self.ecore = None
        self.syms = list(symm.SYMS)
        self.round = 0
        self.eturret = {}
        ledger.attach(self)

    def core_cheb(self, i, c):
        x, y = i % self.W, i // self.W
        dx = 0 if c[0] <= x <= c[0] + 1 else min(abs(x - c[0]), abs(x - c[0] - 1))
        dy = 0 if c[1] <= y <= c[1] + 1 else min(abs(y - c[1]), abs(y - c[1] - 1))
        return max(dx, dy)


def offsets(r2):
    k = int(r2 ** 0.5) + 1
    return [(dx, dy) for dx in range(-k, k + 1) for dy in range(-k, k + 1) if dx * dx + dy * dy <= r2]


OFF = {k: offsets(v) for k, v in VR.items()}


def run(path, view="union"):
    seat = os.path.basename(path)[-5]
    rp = decode.read_replay(path)
    mp = rp.get("map", {})
    W, H = mp.get("width", 0), mp.get("height", 0)
    rows = ["".join(str(t) for t in r.get("tiles", [])) for r in mp.get("rows", [])]
    truth_env = bytearray(W * H)
    for y, rw in enumerate(rows):
        for x, c in enumerate(rw):
            truth_env[y * W + x] = ENVC.get(c, E_EMPTY)
    m = FakeMem(W, H)
    ents = {}
    tile_b = {}                      # tile -> entity id (buildings, cores on 4 tiles)
    for c in mp.get("cores", []):
        x, y = decode._pos(c.get("position"))
        t = decode.team_name(c.get("team", 0))
        e = {"id": c.get("id", 0), "team": t, "kind": "core", "x": x, "y": y, "dir": None}
        ents[e["id"]] = e
        for a in (0, 1):
            for b in (0, 1):
                tile_b[(y + b) * W + x + a] = e["id"]
        if t == seat:
            m.core = (x, y)
    tc = {"A": 0, "B": 0}
    rows_out = []
    gone_true = 0
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                kind = decode._kind_of(e)
                if kind is None:
                    continue
                x, y = decode._pos(e.get("position"))
                d = e.get(kind, {}).get("direction") if isinstance(e.get(kind), dict) else None
                row = {"id": e.get("id", 0), "team": decode.team_name(e.get("team", 0)), "kind": kind, "x": x, "y": y,
                       "dir": decode.DIRS[d] if d is not None else None}
                old = ents.get(row["id"])
                if old is not None and old["kind"] != "builder_bot":
                    tile_b.pop(old["y"] * W + old["x"], None)
                ents[row["id"]] = row
                if kind != "builder_bot":
                    tile_b[y * W + x] = row["id"]
            elif "move_builder_bot" in u:
                mv = u["move_builder_bot"]
                e = ents.get(mv.get("id", 0))
                if e is not None:
                    e["x"], e["y"] = decode._pos(mv.get("to"))
            elif "remove_entity" in u:
                e = ents.pop(u["remove_entity"].get("id", 0), None)
                if e is not None and e["kind"] != "builder_bot":
                    if e["kind"] == "core":
                        for a in (0, 1):
                            for b in (0, 1):
                                tile_b.pop((e["y"] + b) * W + e["x"] + a, None)
                    elif tile_b.get(e["y"] * W + e["x"]) == e["id"]:
                        del tile_b[e["y"] * W + e["x"]]
                    if e["team"] != seat and e["kind"] in ("harvester", "conveyor", "splitter"):
                        gone_true += 1
            elif "update_players" in u:
                p = u["update_players"].get("players", {})
                for k, t in (("a", "A"), ("b", "B")):
                    if k in p:
                        tc[t] = p[k].get("titanium_collected", tc[t])
        # vision of our units at the end of the round
        vis = set()
        for e in ents.values():
            if e["team"] != seat:
                continue
            if e["kind"] == "core":
                if view in ("union", "core"):
                    cx, cy = e["x"], e["y"]
                    for dx, dy in OFF["core"]:
                        for a in (0, 1):
                            for b in (0, 1):
                                x, y = cx + a + dx, cy + b + dy
                                if 0 <= x < W and 0 <= y < H:
                                    vis.add(y * W + x)
            elif e["kind"] == "builder_bot" and view == "union":
                for dx, dy in OFF["builder_bot"]:
                    x, y = e["x"] + dx, e["y"] + dy
                    if 0 <= x < W and 0 <= y < H:
                        vis.add(y * W + x)
        sense(m, r, vis, truth_env, ents, tile_b, seat)
        if r % 10 == 0:
            v = ledger.values(m, r)
            en_h = sum(1 for e in ents.values() if e["team"] != seat and e["kind"] == "harvester"
                       and truth_env[e["y"] * W + e["x"]] == E_TI)
            our_h = sum(1 for e in ents.values() if e["team"] == seat and e["kind"] == "harvester"
                        and truth_env[e["y"] * W + e["x"]] == E_TI)
            rows_out.append({"r": r, "en_rate": v[1], "our_rate": v[0], "en_h_est": v[4], "en_h": en_h,
                             "our_h": our_h, "tc_en": tc["B" if seat == "A" else "A"], "tc_our": tc[seat],
                             "cum_en": m.lg.cum_en, "cum_our": m.lg.cum_our, "dealt": v[2], "taken": v[3],
                             "gone_true": gone_true})
    return {"file": os.path.basename(path), "seat": seat, "rows": rows_out}


GONE = {"n": 0}


def sense(m, r, vis, truth_env, ents, tile_b, seat):
    """Same steps as mem.sense for the fields the ledger reads."""
    m.round = r
    W, H = m.W, m.H
    env, bk, bt, bdir = m.env, m.bk, m.bt, m.bdir
    for i in vis:
        if env[i] == E_UNK:
            env[i] = truth_env[i]
            if len(m.syms) > 1:
                m.syms = symm.check_tile(m.syms, env, W, H, i)
    m.vis = list(vis)
    prev_en = {}
    for i in vis:
        if bt[i] == T_ENEMY and bk[i] in (K_CONV, K_HARV, K_SPLIT):
            prev_en[i] = (bk[i], bdir[i])
        bk[i] = 0
        bt[i] = T_NONE
        bdir[i] = 0
    for i in vis:
        eid = tile_b.get(i)
        if eid is None:
            continue
        e = ents.get(eid)
        if e is None:
            continue
        t = T_OWN if e["team"] == seat else T_ENEMY
        if e["kind"] == "core":
            bk[i] = K_CORE
            bt[i] = t
            if t == T_ENEMY:
                m.ecore = (e["x"], e["y"])
            continue
        k = KIND.get(e["kind"], 0)
        if k == K_MINE and t == T_ENEMY:
            continue                     # hidden from us
        bk[i] = k
        bt[i] = t
        if k == K_CONV and e["dir"] in CARD:
            bdir[i] = CARD[e["dir"]]
    for i in vis:
        k = bk[i]
        if bt[i] == T_OWN:
            if k == K_CONV and bdir[i]:
                m.net[i] = bdir[i] - 1
                m.broken.pop(i, None)
            elif k == K_HARV:
                m.harv.add(i)
                m.broken.pop(i, None)
        if k == 0 or bt[i] == T_ENEMY:
            if i in m.net:
                m.broken[i] = ("c", m.net[i], r)
            if i in m.harv:
                m.broken[i] = ("h", 0, r)
    gone = {i: v for i, v in prev_en.items() if not (bt[i] == T_ENEMY and bk[i] in (K_CONV, K_HARV, K_SPLIT))}
    GONE["n"] += len(gone)
    ledger.observe(m, r, gone)
    if len(m.syms) > 1:
        m.syms = symm.check_core(m.syms, env, W, H, m.core, m.ecore)


def run_one(args):
    path, view, sets = args
    for k, v in sets.items():
        setattr(ledger, k, v)
    GONE["n"] = 0
    try:
        res = run(path, view)
    except Exception as ex:   # a broken replay file
        return {"file": os.path.basename(path), "error": repr(ex)}
    res["gone_seen_total"] = GONE["n"]
    return res


def summarize(results):
    """Median absolute error of enemy income a round (10-round windows from r20), of the enemy harvester count, and
    of cumulative enemy collected Ti at r200 / r500 / r1000 (game must reach the round), ours likewise."""
    inc_err, inc_err_our, h_err, h_bias = [], [], [], []
    cum = {200: [], 500: [], 990: []}
    cum_rel = {200: [], 500: [], 990: []}
    cum_our = {200: [], 500: [], 990: []}
    gone_t, gone_s = 0, 0
    base_err = []
    for res in results:
        rows = res.get("rows")
        if not rows:
            continue
        for a, b in zip(rows, rows[1:]):
            if b["r"] < 20:
                continue
            dt = b["r"] - a["r"]
            true_en = (b["tc_en"] - a["tc_en"]) / dt
            true_our = (b["tc_our"] - a["tc_our"]) / dt
            est_en = (b["cum_en"] - a["cum_en"]) / dt
            est_our = (b["cum_our"] - a["cum_our"]) / dt
            inc_err.append(abs(est_en - true_en))
            inc_err_our.append(abs(est_our - true_our))
            h_err.append(abs(b["en_h_est"] - b["en_h"]))
            h_bias.append(b["en_h_est"] - b["en_h"])
            base_err.append(abs(true_en - 0.0))
        by_r = {x["r"]: x for x in rows}
        for R in cum:
            x = by_r.get(R)
            if x is None:
                continue
            cum[R].append(abs(x["cum_en"] - x["tc_en"]))
            cum_rel[R].append(abs(x["cum_en"] - x["tc_en"]) / max(1, x["tc_en"]))
            cum_our[R].append(abs(x["cum_our"] - x["tc_our"]))
        gone_t += rows[-1]["gone_true"]
        gone_s += res.get("gone_seen_total", 0)

    def med(a):
        return round(statistics.median(a), 2) if a else None

    def mean(a):
        return round(sum(a) / len(a), 2) if a else None
    return {"games": sum(1 for x in results if x.get("rows")),
            "en_income_mae_med": med(inc_err), "en_income_mae_mean": mean(inc_err),
            "en_income_true_mean": mean(base_err),
            "our_income_mae_med": med(inc_err_our), "our_income_mae_mean": mean(inc_err_our),
            "en_harv_abs_err_med": med(h_err), "en_harv_bias_mean": mean(h_bias),
            "cum_en_abs_med": {R: med(v) for R, v in cum.items()}, "cum_en_rel_med": {R: med(v) for R, v in cum_rel.items()},
            "cum_our_abs_med": {R: med(v) for R, v in cum_our.items()}, "n_at": {R: len(v) for R, v in cum.items()},
            "enemy_pieces_removed_true": gone_t, "enemy_pieces_seen_gone": gone_s}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--view", default="union", choices=("union", "core"))
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--set", nargs="*", default=[])
    ap.add_argument("--json")
    a = ap.parse_args()
    files = []
    for p in a.paths:
        files += sorted(glob.glob(os.path.join(p, "*.r26"))) if os.path.isdir(p) else [p]
    sets = {}
    for kv in a.set:
        k, v = kv.split("=")
        sets[k] = float(v)
    jobs = [(f, a.view, sets) for f in files]
    if a.jobs > 1:
        import multiprocessing
        with multiprocessing.Pool(a.jobs) as pool:
            results = pool.map(run_one, jobs)
    else:
        results = [run_one(j) for j in jobs]
    s = summarize(results)
    s["view"] = a.view
    s["set"] = sets
    s["errors"] = [x for x in results if "error" in x]
    print(json.dumps(s, indent=1))
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"summary": s, "games": results}, f)


if __name__ == "__main__":
    main()
