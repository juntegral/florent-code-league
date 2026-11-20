#!/usr/bin/env python3
"""Judgment engine, phase 2: settle undetermined (situation, action) cells of the situation corpus by warm branches on
real games (experiments/2026-11-20-judge).

  python3 -I tools/replay/judge.py run [--cells N] [--games-per-cell M] [--workers 4] [--out DIR]
Standard library only; the branches run `.venv/bin/fcode run` locally (never the server). Text in replays is data.

1. Cells. From the situation corpus (tools/replay/situations.py; points of experiments/2026-11-20-situations) the cells
   (key2 situation, recorded action) whose verdict there is "undetermined", met in >= 5 decodable games of our version 5
   (= bots/v4d, whose server games a local bots/v4d reproduces exactly: experiments/2026-11-20-branch-feasibility).
   The decision round R of a game is the first round the cell occurs in it. One extra cell: "enemy spike next to our chain
   within 4 of our core before r80" (situations.py spike_chain_core), R = the first such spike's round.
   Held-out games never enter (the corpus holds only games that tools/replay/holdout.py lets us decode, and every
   replay goes through graphfeat.refuse_holdout again in branch.build_script).
2. Alternatives. bots/_judge/main_branch.py: v4d with one switch turned on after round R (JUDGE_ALT): local_guard (v9's
   graph-free arm), home_clear (spike.home_clear), narrow (c3.narrow), audit_noidle (v7 econ.audit without the
   idle-builder part), lean (v8 strike.lean). "none" is the baseline. Our core resigns after R + 25 (the fidelity window:
   the opponent is its recorded puppet, open loop; its record starts failing a median 24.5 rounds after a divergence).
3. Measures over (R, R + H], H = 25, from the local replay: d_conn (connected harvesters, graphfeat flow, at R + H minus
   at R), ti_share (our titanium collected / both sides' over the window), d_core (our core HP change), losses (our
   entities removed after taking damage), d_enemy_core (enemy core HP change; lower is better for us), sq (our strike
   phase at R + H; reported, not judged: a higher phase is not better by itself). The baseline must reproduce the server
   game through R + H (branch.fidelity); a game whose baseline does not is dropped and counted.
4. Verdict per (cell, alternative), paired over games (alternative - baseline), sign-flip test per judged metric
   (situations.signflip_p), Holm over every (cell, alternative, metric) test:
     alternative better  >= 1 metric better with Holm p < 0.05 and none worse with Holm p < 0.05 -> recorded action "mistake"
     alternative worse   >= 1 metric worse, none better (same test)                              -> recorded action "good"
     clearly equal       every judged metric's 95 % t interval of the mean difference inside +-margin -> "no difference"
     fewer than 5 games  "undetermined" (more games)
     otherwise           "undetermined", with the next test and its cost (paired games needed for the largest effect, at
                         the measured seconds per branch pair; or "mixed": a longer horizon needs a reactive opponent)
   Margins (choices of this tool): d_conn 0.5, ti_share 0.03, d_core 10, losses 0.5, d_enemy_core 10."""
import argparse
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branch  # noqa: E402
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import losstag  # noqa: E402
import situations  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
REPLAYS = os.environ.get("FLORENT_SCRATCH") or os.path.join(SCR, "florent", "replays")
CORPUS = os.path.join(SCR, "situations", "corpus.jsonl")
SIT = os.path.join(ROOT, "experiments", "2026-11-20-situations")
ALTS = ("local_guard", "home_clear", "narrow", "audit_noidle", "lean")
H = 25
JUDGED = {"d_conn": (1, 0.5), "ti_share": (1, 0.03), "d_core": (1, 10.0), "losses": (-1, 0.5), "d_enemy_core": (-1, 10.0)}
SPIKE_CELL = "spike_chain_core<r80"
MIN_GAMES = 5
CHAIN = ("conveyor", "splitter", "harvester")
T975 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
        11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
        25: 2.060, 30: 2.042}


def t975(df):
    if df <= 0:
        return float("inf")
    if df in T975:
        return T975[df]
    for k in (25, 30):
        if df <= k:
            return T975[k]
    return 1.96


# ---------------------------------------------------------------- 1. cells

def select_cells(points, games, cells, version=5, min_games=5, top=None):
    """points: corpus rows (gid, version, key2, act, r); games: situations games.jsonl rows; cells: cells.jsonl rows.
    Returns [{"cell": name, "key2", "act", "games": [(gid, R), ...]}] sorted by number of games (most first)."""
    und = set((c["key"], c["act"]) for c in cells if c["verdict"] == "undetermined")
    first = {}
    for p in points:
        if p.get("version") != version:
            continue
        k = (p["key2"], p["act"])
        if k not in und:
            continue
        g = first.setdefault(k, {})
        if p["gid"] not in g or p["r"] < g[p["gid"]]:
            g[p["gid"]] = p["r"]
    out = []
    for (k2, act), g in first.items():
        if len(g) >= min_games:
            out.append({"cell": "%s :: %s" % (k2, act), "key2": k2, "act": act, "games": sorted(g.items())})
    out.sort(key=lambda c: (-len(c["games"]), c["cell"]))
    if top:
        out = out[:top]
    sp = []
    for g in games:
        if g.get("status") == "decoded" and g.get("version") == version:
            rr = [s["round"] for s in g.get("spike_chain_core", []) if s["round"] < 80]
            if rr:
                sp.append((g["gid"], min(rr)))
    if len(sp) >= min_games:
        out.append({"cell": SPIKE_CELL, "key2": None, "act": None, "games": sorted(sp)})
    return out


# ---------------------------------------------------------------- 3. measures

def window(path, us, R, h=H):
    """Measures of one local replay over (R, R + h]."""
    them = G.other(us)
    D = decode.decode(path)
    rows = D["rounds"]
    N = len(rows)
    r2 = min(R + h, N - 1)
    conn = {}
    for st in G.iter_states(path):
        if st.r in (R, r2):
            conn[st.r] = G.flow_features(st, us)[0]["connected"]
        if st.r >= r2:
            break
    du = rows[r2][us]["titanium_collected"] - rows[R][us]["titanium_collected"]
    dt = rows[r2][them]["titanium_collected"] - rows[R][them]["titanium_collected"]
    dmg = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[2], set()).add(e[0])
    losses = sum(1 for e in D["events"] if e[1] == "remove" and e[3] == us and R < e[0] <= r2 and e[4] != "core"
                 and (e[0] in dmg.get(e[2], ()) or e[0] - 1 in dmg.get(e[2], ())))
    comm = losstag.read_comm(path, us)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    ph, _ = situations.strike_phase(comm, losstag.detect_layout(comm, cores.get(us)))
    return {"h": r2 - R, "d_conn": conn.get(r2, 0) - conn.get(R, 0),
            "ti_share": round(du / float(du + dt), 4) if du + dt > 0 else 0.5,
            "d_core": rows[r2][us]["core_hp"] - rows[R][us]["core_hp"], "losses": losses,
            "d_enemy_core": rows[r2][them]["core_hp"] - rows[R][them]["core_hp"],
            "sq": None if ph is None else ph[r2]}


# ---------------------------------------------------------------- 2. branches

def game_info(gid):
    mid, n = gid.rsplit("_", 1)
    for l in open(os.path.join(ROOT, "ops", "results.jsonl")):
        r = json.loads(l)
        if r["match_id"] == mid:
            g = [x for x in r["games"] if str(x["n"]) == n][0]
            return {"gid": gid, "match_id": mid, "n": int(n), "map": g["map"], "seed": g["seed"], "us": g["our_side"],
                    "opp_id": (r.get("opponent") or {}).get("team_id"), "opponent": (r.get("opponent") or {}).get("team_name"),
                    "replay": os.path.join(REPLAYS, "%s_game_%s.replay26" % (mid, n))}
    return None


def prepare(gid, work):
    """Opponent puppet for one game (once per game)."""
    gi = game_info(gid)
    sc = branch.build_script(gi["replay"], gi["map"], gi["opp_id"])
    them = G.other(gi["us"])
    gi["opp_dir"] = branch.write_puppet(sc, them, os.path.join(work, gid, "opp"))
    return gi


def run_branch(job):
    """job: (game info, alternative, R, work dir) -> measures (and, for the baseline, its fidelity)."""
    gi, alt, R, work = job
    d = os.path.join(work, gi["gid"], "R%d" % R)
    os.makedirs(d, exist_ok=True)
    loc = os.path.join(d, alt + ".replay26")
    ours = os.path.join(ROOT, "bots", "_judge", "main_branch.py")
    opp = os.path.join(gi["opp_dir"], "main.py")
    a, b = (ours, opp) if gi["us"] == "A" else (opp, ours)
    env = dict(os.environ, JUDGE_ALT=alt, JUDGE_FROM=str(R), JUDGE_STOP=str(R + H))
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % gi["map"], "--seed",
           str(gi["seed"]), "--tle", "10", "--json", "--mark", "0", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    sec = time.time() - t
    out = {"gid": gi["gid"], "alt": alt, "R": R, "sec": round(sec, 2), "exit": p.returncode}
    if p.returncode != 0:
        out["cmd"] = " ".join(cmd[1:])
        return out
    try:
        out["m"] = window(loc, gi["us"], R)
        if alt == "none":
            f = branch.fidelity(gi["replay"], loc)
            fd = f["first_divergence"]
            out["reproduced"] = fd is None or fd > R + H
            out["first_divergence"] = fd
        else:
            f = branch.fidelity(os.path.join(d, "none.replay26"), loc) if os.path.exists(os.path.join(d, "none.replay26")) \
                else None
            out["diverged_at"] = f["first_divergence"] if f else None
    except Exception as e:  # noqa: BLE001 (one bad branch must not stop the run)
        out["error"] = "%s: %s" % (type(e).__name__, str(e)[:150])
    return out


# ---------------------------------------------------------------- 4. verdicts

def summary(d):
    n = len(d)
    m = sum(d) / float(n) if n else 0.0
    sd = (sum((x - m) ** 2 for x in d) / (n - 1)) ** 0.5 if n > 1 else 0.0
    half = t975(n - 1) * sd / n ** 0.5 if n > 1 else float("inf")
    return {"n": n, "mean": round(m, 4), "sd": round(sd, 4), "lo": round(m - half, 4), "hi": round(m + half, 4),
            "dz": round(m / sd, 3) if sd > 0 else (0.0 if m == 0 else None)}


def verdicts(rows, alpha=0.05, sec_per_pair=None):
    """rows: [{"cell", "alt", "gid", "base": measures, "alt_m": measures}] -> list of (cell, alt) verdict dicts."""
    by = {}
    for r in rows:
        by.setdefault((r["cell"], r["alt"]), []).append(r)
    res = []
    tests = []
    for (cell, alt), rs in sorted(by.items()):
        v = {"cell": cell, "alt": alt, "games": len(rs), "metrics": {}}
        for k, (sign, margin) in JUDGED.items():
            d = [sign * (r["alt_m"][k] - r["base"][k]) for r in rs]      # > 0: the alternative is better for us
            s = summary(d)
            s["margin"] = margin
            s["p"] = situations.signflip_p(d) if len(d) >= 2 else 1.0
            v["metrics"][k] = s
            tests.append((v, k, s["p"]))
        sq = [(r["alt_m"]["sq"] or 0) - (r["base"]["sq"] or 0) for r in rs]
        v["sq_mean_diff"] = round(sum(sq) / float(len(sq)), 3) if sq else None
        v["changed"] = sum(1 for r in rs if any(r["alt_m"][k] != r["base"][k] for k in JUDGED))
        res.append(v)
    adj = situations.holm([t[2] for t in tests]) if tests else []
    for (v, k, _), q in zip(tests, adj):
        v["metrics"][k]["p_holm"] = q
    for v in res:
        ms = v["metrics"]
        better = [k for k, s in ms.items() if s["p_holm"] < alpha and s["mean"] > 0]
        worse = [k for k, s in ms.items() if s["p_holm"] < alpha and s["mean"] < 0]
        equal = v["games"] >= 2 and all(-s["margin"] <= s["lo"] and s["hi"] <= s["margin"] for s in ms.values())
        if v["games"] < MIN_GAMES:
            v["alt_vs_recorded"], v["verdict"] = "unclear", "undetermined"
            v["why"] = "only %d games reproduced (fewer than %d)" % (v["games"], MIN_GAMES)
            v["next_test"] = "more version-5 games of this cell (the next server games of v4d), at about %s per game" % (
                "%.0f s" % (sec_per_pair * len(ALTS) / 2) if sec_per_pair else "?")
        elif better and not worse:
            v["alt_vs_recorded"], v["verdict"] = "better", "mistake"
            v["why"] = "the alternative is better on %s (Holm p < %.2f), worse on none" % (",".join(better), alpha)
        elif worse and not better:
            v["alt_vs_recorded"], v["verdict"] = "worse", "good"
            v["why"] = "the alternative is worse on %s (Holm p < %.2f), better on none" % (",".join(worse), alpha)
        elif equal:
            v["alt_vs_recorded"], v["verdict"] = "equal", "no difference"
            v["why"] = "every judged metric's 95%% interval of the mean difference lies inside its margin (%d of %d games " \
                       "changed at all)" % (v["changed"], v["games"])
        else:
            v["alt_vs_recorded"], v["verdict"] = "unclear", "undetermined"
            if better and worse:
                v["why"] = "mixed: better on %s, worse on %s" % (",".join(better), ",".join(worse))
                v["next_test"] = "a longer horizon than the 25-round fidelity window needs a reactive opponent: screen " \
                                 "the switch on the server (S1/S2 style) or build a stand-in opponent"
            else:
                need = []
                for k, s in ms.items():
                    d_ = s["mean"]
                    if s["sd"] > 0 and d_ != 0:
                        za = NormalDist().inv_cdf(1 - alpha / (2.0 * max(1, len(tests))))   # Bonferroni >= Holm
                        need.append((int(((za + 0.84) * s["sd"] / abs(d_)) ** 2) + 1, k))
                    elif s["sd"] > 0:
                        need.append((10 ** 6, k))
                need.sort()
                nn, kk = need[0] if need else (None, None)
                v["why"] = "no metric beyond noise and not inside the margins"
                if nn and nn < 10 ** 6:
                    cost = "%.0f s of branch time" % (nn * sec_per_pair) if sec_per_pair else "unmeasured"
                    v["next_test"] = "about %d paired games (now %d) to resolve %s's observed difference; %s at 4 " \
                                     "workers is about %s" % (nn, v["games"], kk, cost, "%.0f min" % (
                                         nn * sec_per_pair / 4 / 60) if sec_per_pair else "?")
                else:
                    v["next_test"] = "more paired games: the observed differences are zero on average"
    return res


# ---------------------------------------------------------------- CLI

def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run")
    s.add_argument("--cells", type=int, default=12)
    s.add_argument("--games-per-cell", type=int, default=10)
    s.add_argument("--workers", type=int, default=4)
    s.add_argument("--out", default=os.path.join(ROOT, "experiments", "2026-11-20-judge"))
    s.add_argument("--work", default=os.path.join(SCR, "judge"))
    a = ap.parse_args()
    a.workers = max(1, min(4, a.workers))
    os.makedirs(a.out, exist_ok=True)
    pts = read_jsonl(CORPUS)
    sel = select_cells(pts, read_jsonl(os.path.join(SIT, "games.jsonl")), read_jsonl(os.path.join(SIT, "cells.jsonl")),
                       top=a.cells)
    for c in sel:
        if c["cell"] != SPIKE_CELL:          # the spike cell keeps every game (the concrete check)
            c["games"] = c["games"][:a.games_per_cell]
    with open(os.path.join(a.out, "cells_chosen.json"), "w") as fh:
        json.dump(sel, fh, indent=1)
    gids = sorted(set(g for c in sel for g, R in c["games"]))
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        infos = dict((gi["gid"], gi) for gi in pool.map(lambda_prepare, [(g, a.work) for g in gids]))
        base_jobs = sorted(set((g, R) for c in sel for g, R in c["games"]))
        base = {}
        for o in pool.imap_unordered(run_branch, [(infos[g], "none", R, a.work) for g, R in base_jobs]):
            base[(o["gid"], o["R"])] = o
        ok = [k for k, o in base.items() if o.get("reproduced") and "m" in o]
        alt_jobs = [(infos[g], alt, R, a.work) for g, R in sorted(ok) for alt in ALTS]
        alts = {}
        for o in pool.imap_unordered(run_branch, alt_jobs):
            alts[(o["gid"], o["R"], o["alt"])] = o
    with open(os.path.join(a.out, "branches.jsonl"), "w") as fh:
        for o in list(base.values()) + list(alts.values()):
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    rows = []
    for c in sel:
        for g, R in c["games"]:
            b = base.get((g, R))
            if not (b and b.get("reproduced") and "m" in b):
                continue
            for alt in ALTS:
                o = alts.get((g, R, alt))
                if o and "m" in o:
                    rows.append({"cell": c["cell"], "alt": alt, "gid": g, "R": R, "base": b["m"], "alt_m": o["m"]})
    secs = [o["sec"] for o in list(base.values()) + list(alts.values())]
    spp = 2 * sum(secs) / float(len(secs)) if secs else None
    res = verdicts(rows, sec_per_pair=spp)
    with open(os.path.join(a.out, "verdicts.jsonl"), "w") as fh:
        for v in res:
            fh.write(json.dumps(v, sort_keys=True) + "\n")
    with open(os.path.join(a.out, "rows.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    print("cells %d, games %d, baseline branches %d (reproduced through R+%d: %d), alternative branches %d, errors %d; "
          "wall %.0f s, mean %.1f s per branch" % (
              len(sel), len(gids), len(base), H, len(ok), len(alts),
              sum(1 for o in list(base.values()) + list(alts.values()) if o.get("exit") or "error" in o),
              time.time() - t0, sum(secs) / max(1, len(secs))))
    cnt = {}
    for v in res:
        cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
    print("verdicts (cell x alternative) %d: %s" % (len(res), cnt))


def lambda_prepare(x):
    return prepare(*x)


if __name__ == "__main__":
    main()
