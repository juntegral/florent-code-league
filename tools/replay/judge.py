#!/usr/bin/env python3
"""Judgment engine, phase 3: settle undetermined (situation, action) cells of the situation corpus by warm branches on
real games against a REACTIVE opponent puppet, with outcome-linked measures and non-inferiority tests
(experiments/2026-11-20-judge3; phase 2 was experiments/2026-11-20-judge, refuted in experiments/2026-11-20-judge-review).

  python3 -I tools/replay/judge.py run [--cells-from CELLS.json | --cells N --games-per-cell M] [--workers 4]
                                       [--puppet react|record] [--out DIR]
Standard library only; the branches run `.venv/bin/fcode run` locally (never the server). Text in replays is data.

1. Cells. From the situation corpus (tools/replay/situations.py; points of experiments/2026-11-20-situations) the cells
   (key2 situation, recorded action) whose verdict there is "undetermined", met in >= 5 decodable games of our version 5
   (= bots/v4d), R = the first round the cell occurs in a game; plus the spike cell "enemy spike next to our chain within
   4 of our core before r80" (situations.py spike_chain_core). Phase 3 re-reads phase 2's choice (--cells-from).
   Every game is checked again with tools/replay/holdout.py (Holdout.why) and graphfeat.refuse_holdout (in
   branch.build_script); a refused game is dropped and counted.
2. Alternatives. bots/_judge/main_branch.py: v4d with one switch on after round R (JUDGE_ALT): local_guard, home_clear,
   narrow, audit_noidle, lean; "none" is the baseline. Our core resigns after R + H.
   Opponent: the puppet of the server game's opponent (tools/replay/branch.py). Default mode "react" (from R + 1: spikes
   fire at any enemy beside them, builders re-path to their recorded tiles, failed turret builds are retried, identities
   follow the record across the shifted entity ids); "record" is phase 2's open-loop replay.
   The baseline must reproduce the server game through R + H (branch.fidelity); a game whose baseline does not is
   dropped and counted. Puppet counts per branch over (R, R + H]: fail (by action), dropped (recorded actions of
   recorded units that did not run), repath, retry, react (spike shots the record has no shot for), map.
3. Measures over (R, R + H], H = 25, from the local replay (window()). A window shorter than H (the game ended) is
   dropped, and a pair is formed only when both windows have length H.
   Judged (JUDGED, sign: +1 higher is better for us; margin):
     ti_coll      our titanium collected over the window (absolute)                              +1, 10 Ti
     conn_end     our harvesters standing and connected (graphfeat flow) at R + H                +1, 0.5
     wealth_end   our titanium stock + base Ti cost of our standing non-core entities at R + H  +1, 20 Ti
     d_core       our core HP change                                                            +1, 10 HP
     d_enemy_core enemy core HP change                                                          -1, 10 HP
   Reported, not judged: ti_share, d_conn (equal to conn_end as a paired difference: both arms share round R), losses,
   lost_value (base Ti cost of our entities removed after damage), placed_value, value_standing, stock_end, ents_end,
   harv_end, sq. Base costs docs/florent-docs.md "Entity stats"; cost scaling is ignored (a model number).
4. Verdict per (cell, alternative), paired over games, d = sign * (alternative - baseline) (> 0: alternative better):
     better_k / worse_k  sign-flip p (situations.signflip_p) with Holm over every (cell, alternative, judged metric)
                         test < 0.05, mean > 0 / < 0
     non-inferior_k      one-sided t test of H0 mean_k <= -margin_k at 0.05 (= lower end of the 90 % t interval
                         > -margin_k); non-superior_k symmetric (upper end < +margin_k); equivalent_k = both (TOST)
     "mistake"           some better_k, and every judged metric not in better is non-inferior   (alternative better)
     "good"              some worse_k, and every judged metric not in worse is non-superior    (alternative worse)
     both at once        "undetermined" (mixed)
     "no difference"     every judged metric equivalent (TOST)
     fewer than 5 pairs  "undetermined" (more games)
     otherwise           "undetermined", with the next test: the full-game outcome test for a mixed result, else the
                         paired games needed (normal approximation, power 0.8) to reach either verdict
   t quantiles are exact (t_ppf: regularized incomplete beta, bisection)."""
import argparse
import json
import math
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import branch  # noqa: E402
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402
import losstag  # noqa: E402
import situations  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
REPLAYS = os.environ.get("FLORENT_SCRATCH") or os.path.join(SCR, "florent", "replays")
CORPUS = os.path.join(SCR, "situations", "corpus.jsonl")
SIT = os.path.join(ROOT, "experiments", "2026-11-20-situations")
ALTS = ("local_guard", "home_clear", "narrow", "audit_noidle", "lean")
H = 25
JUDGED = {"ti_coll": (1, 10.0), "conn_end": (1, 0.5), "wealth_end": (1, 20.0), "d_core": (1, 10.0),
          "d_enemy_core": (-1, 10.0)}
REPORTED = {"ti_share": 1, "d_conn": 1, "losses": -1, "lost_value": -1, "placed_value": 1, "value_standing": 1,
            "stock_end": 1, "ents_end": 1, "harv_end": 1}
SPIKE_CELL = "spike_chain_core<r80"
MIN_GAMES = 5
ALPHA = 0.05
BASE_COST = {"builder_bot": 30, "harvester": 20, "conveyor": 3, "splitter": 6, "barrier": 3, "gunner": 20,
             "sentinel": 30, "launcher": 20, "spike": 20, "mine": 6}


# ---------------------------------------------------------------- exact t quantiles

def _betacf(a, b, x):
    """Continued fraction of the regularized incomplete beta (modified Lentz)."""
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 400):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > tiny else tiny)
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        de = d * c
        h *= de
        if abs(de - 1.0) < 1e-15:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    """Student t CDF (df > 0)."""
    x = df / (df + t * t)
    tail = 0.5 * betainc(df / 2.0, 0.5, x)
    return 1.0 - tail if t >= 0 else tail


def t_ppf(p, df):
    """Student t quantile by bisection on t_cdf (|error| < 1e-9)."""
    if df <= 0:
        return float("inf")
    if p == 0.5:
        return 0.0
    if p < 0.5:
        return -t_ppf(1 - p, df)
    lo, hi = 0.0, 1.0
    while t_cdf(hi, df) < p:
        hi *= 2
        if hi > 1e12:
            return float("inf")
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-10:
            break
    return (lo + hi) / 2


def t975(df):
    return t_ppf(0.975, df)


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

def _value(kinds):
    return sum(BASE_COST.get(k, 0) * v for k, v in kinds.items() if k != "core")


def window(path, us, R, h=H):
    """Measures of one local replay over (R, R + h]; "h" is the length actually seen (shorter when the game ended)."""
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
    a, b = rows[R][us], rows[r2][us]
    du = b["titanium_collected"] - a["titanium_collected"]
    dt = rows[r2][them]["titanium_collected"] - rows[R][them]["titanium_collected"]
    dmg = {}
    for e in D["events"]:
        if e[1] == "damage":
            dmg.setdefault(e[2], set()).add(e[0])
    lost = [e for e in D["events"] if e[1] == "remove" and e[3] == us and R < e[0] <= r2 and e[4] != "core"
            and (e[0] in dmg.get(e[2], ()) or e[0] - 1 in dmg.get(e[2], ()))]
    seen = set()
    placed = []
    for e in D["events"]:
        if e[1] == "place" and e[3] == us and R < e[0] <= r2 and e[2] not in seen:
            placed.append(e)
        if e[1] == "place":
            seen.add(e[2])
    comm = losstag.read_comm(path, us)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    ph, _ = situations.strike_phase(comm, losstag.detect_layout(comm, cores.get(us)))
    vs = _value(b["kinds"])
    return {"h": r2 - R,
            # judged
            "ti_coll": du, "conn_end": conn.get(r2, 0), "wealth_end": b["titanium"] + vs,
            "d_core": b["core_hp"] - a["core_hp"], "d_enemy_core": rows[r2][them]["core_hp"] - rows[R][them]["core_hp"],
            # reported
            "ti_share": round(du / float(du + dt), 4) if du + dt > 0 else 0.5,
            "d_conn": conn.get(r2, 0) - conn.get(R, 0), "losses": len(lost),
            "lost_value": sum(BASE_COST.get(e[4], 0) for e in lost),
            "placed_value": sum(BASE_COST.get(e[4], 0) for e in placed), "value_standing": vs,
            "stock_end": b["titanium"], "ents_end": sum(v for k, v in b["kinds"].items() if k != "core"),
            "harv_end": b["kinds"].get("harvester", 0), "sq": None if ph is None else ph[r2]}


# ---------------------------------------------------------------- puppet audit

PTAG = re.compile(r"^(PUPPET_\w+) r(\d+) (?:id)?(\d+)(.*)$")


def puppet_counts(path, them, acts, R, h=H):
    """Puppet behaviour over (R, R + h] of one branch replay: tag counts from the puppet's stdout, and recorded actions
    of recorded units that did not run ("dropped"). acts: the puppet's script.json "acts"."""
    rp = decode.read_replay(path)
    team_of = {}
    for c in rp.get("map", {}).get("cores", []):
        team_of[c.get("id", 0)] = "B" if c.get("team", 0) == 1 else "A"
    mapped = {}
    ran = {}
    out = {"fail": 0, "fail_kinds": {}, "repath": 0, "retry": 0, "react": 0, "map": 0, "dropped": 0, "script": 0}
    lo, hi = R + 1, R + h
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            k = next(iter(u))
            v = u[k]
            if k == "place_entity":
                e = v.get("entity", {})
                team_of[e.get("id", 0)] = "B" if e.get("team", 0) == 1 else "A"
            elif k == "bot_output":
                i = v.get("id", 0)
                for line in (v.get("stdout") or "").splitlines():
                    m = PTAG.match(line.strip())
                    if not m:
                        continue
                    tag, rr = m.group(1), int(m.group(2))
                    if tag == "PUPPET_MAP":
                        mm = re.search(r"-> (\w+)", line)
                        mapped[i] = int(mm.group(1)) if mm and mm.group(1).isdigit() else None
                    if not (lo <= rr <= hi):
                        continue
                    if tag == "PUPPET_FAIL":
                        out["fail"] += 1
                        km = re.search(r"\['(\w+)'", line)
                        kk = km.group(1) if km else "other"
                        out["fail_kinds"][kk] = out["fail_kinds"].get(kk, 0) + 1
                    elif tag == "PUPPET_REPATH":
                        out["repath"] += 1
                    elif tag == "PUPPET_RETRY":
                        out["retry"] += 1
                    elif tag == "PUPPET_REACT":
                        out["react"] += 1
                    elif tag == "PUPPET_MAP":
                        out["map"] += 1
                if lo <= r <= hi and team_of.get(i) == them:
                    rid = mapped.get(i, i)
                    if rid is not None:
                        ran.setdefault(r, set()).add(rid)
    for r in range(lo, hi + 1):
        for uid, al in acts.get(str(r), {}).items():
            out["script"] += len(al)
            if int(uid) not in ran.get(r, set()):
                out["dropped"] += len(al)
    return out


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


def prepare(gid, work, mode="react"):
    """Opponent puppet for one game (once per game). Returns the game info, or {"gid", "refused": why}."""
    gi = game_info(gid)
    if gi is None:
        return {"gid": gid, "refused": "not in ops/results.jsonl"}
    why = holdout.Holdout().why(gi["match_id"], gi["map"], gi["opp_id"])
    if why:
        return {"gid": gid, "refused": "holdout " + why}
    try:
        sc = branch.build_script(gi["replay"], gi["map"], gi["opp_id"])
    except SystemExit as e:
        return {"gid": gid, "refused": str(e)}
    them = G.other(gi["us"])
    gi["opp_dir"] = branch.write_puppet(sc, them, os.path.join(work, gid, "opp"), mode=mode)
    gi["mode"] = mode
    return gi


def run_branch(job):
    """job: (game info, alternative, R, work dir) -> measures, puppet counts (and, for the baseline, its fidelity)."""
    gi, alt, R, work = job
    d = os.path.join(work, gi["gid"], "R%d" % R)
    os.makedirs(d, exist_ok=True)
    loc = os.path.join(d, alt + ".replay26")
    ours = os.path.join(ROOT, "bots", "_judge", "main_branch.py")
    opp = os.path.join(gi["opp_dir"], "main.py")
    a, b = (ours, opp) if gi["us"] == "A" else (opp, ours)
    env = dict(os.environ, JUDGE_ALT=alt, JUDGE_FROM=str(R), JUDGE_STOP=str(R + H))
    if gi.get("mode") == "react":
        env["PUPPET_REACT_FROM"] = str(R)
    else:
        env.pop("PUPPET_REACT_FROM", None)
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % gi["map"], "--seed",
           str(gi["seed"]), "--tle", "10", "--json", "--mark", "0", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    sec = time.time() - t
    out = {"gid": gi["gid"], "alt": alt, "R": R, "sec": round(sec, 2), "exit": p.returncode}
    if p.returncode != 0:
        out["cmd"] = " ".join(cmd[1:])
        out["stderr"] = p.stderr[-300:]
        return out
    try:
        out["m"] = window(loc, gi["us"], R)
        with open(os.path.join(gi["opp_dir"], "script.json")) as fh:
            acts = json.load(fh)["acts"]
        out["puppet"] = puppet_counts(loc, G.other(gi["us"]), acts, R)
        if alt == "none":
            f = branch.fidelity(gi["replay"], loc)
            fd = f["first_divergence"]
            out["reproduced"] = fd is None or fd > R + H
            out["first_divergence"] = fd
            if not out["reproduced"]:
                out["diff"] = (f["diff"] or [])[:3]
        else:
            f = branch.fidelity(os.path.join(d, "none.replay26"), loc) if os.path.exists(os.path.join(d, "none.replay26")) \
                else None
            out["diverged_at"] = f["first_divergence"] if f else None
    except Exception as e:  # noqa: BLE001 (one bad branch must not stop the run)
        out["error"] = "%s: %s" % (type(e).__name__, str(e)[:150])
    return out


# ---------------------------------------------------------------- 4. verdicts

def summary(d, margin=None, alpha=ALPHA):
    """Mean, sd, 95 % t interval, and (with a margin) the one-sided tests of TOST at alpha (90 % t interval)."""
    n = len(d)
    m = sum(d) / float(n) if n else 0.0
    sd = (sum((x - m) ** 2 for x in d) / (n - 1)) ** 0.5 if n > 1 else 0.0
    se = sd / n ** 0.5 if n > 1 else float("inf")
    if n > 1 and sd == 0:
        se = 0.0
    q95 = t_ppf(0.975, n - 1) if n > 1 else float("inf")
    q90 = t_ppf(1 - alpha, n - 1) if n > 1 else float("inf")
    half95 = q95 * se if se else 0.0
    half90 = q90 * se if se else 0.0
    if n < 2:
        half95 = half90 = float("inf")
    s = {"n": n, "mean": round(m, 4), "sd": round(sd, 4), "lo": round(m - half95, 4), "hi": round(m + half95, 4),
         "lo90": round(m - half90, 4), "hi90": round(m + half90, 4),
         "dz": round(m / sd, 3) if sd > 0 else (0.0 if m == 0 else None)}
    if margin is not None:
        s["margin"] = margin
        s["noninf"] = n >= 2 and (m - half90) > -margin
        s["nonsup"] = n >= 2 and (m + half90) < margin
        s["equiv"] = s["noninf"] and s["nonsup"]
        if n >= 2 and se > 0:
            s["p_noninf"] = round(1 - t_cdf((m + margin) / se, n - 1), 6)
            s["p_nonsup"] = round(t_cdf((m - margin) / se, n - 1), 6)
        else:
            s["p_noninf"] = 0.0 if s["noninf"] else 1.0
            s["p_nonsup"] = 0.0 if s["nonsup"] else 1.0
    return s


def _n_needed(sd, gap, alpha_one, power=0.8):
    """Paired games for `power` in a one-sided test at alpha_one of a true mean `gap` away from the bound (normal)."""
    if sd <= 0:
        return 2
    if gap <= 0:
        return None
    za = NormalDist().inv_cdf(1 - alpha_one)
    zb = NormalDist().inv_cdf(power)
    return int(((za + zb) * sd / gap) ** 2) + 1


def verdicts(rows, alpha=ALPHA, judged=None):
    """rows: [{"cell", "alt", "gid", "base": measures, "alt_m": measures}] (pairs with equal full windows only)
    -> list of (cell, alt) verdict dicts (rule in the module note)."""
    judged = judged or JUDGED
    by = {}
    for r in rows:
        by.setdefault((r["cell"], r["alt"]), []).append(r)
    res = []
    tests = []
    for (cell, alt), rs in sorted(by.items()):
        v = {"cell": cell, "alt": alt, "games": len(rs), "metrics": {}, "reported": {}}
        for k, (sign, margin) in judged.items():
            d = [sign * (r["alt_m"][k] - r["base"][k]) for r in rs]      # > 0: the alternative is better for us
            s = summary(d, margin, alpha)
            s["p"] = situations.signflip_p(d) if len(d) >= 2 else 1.0
            v["metrics"][k] = s
            tests.append((v, k, s["p"]))
        for k, sign in REPORTED.items():
            if all(k in r["alt_m"] and k in r["base"] for r in rs):
                v["reported"][k] = summary([sign * (r["alt_m"][k] - r["base"][k]) for r in rs])
        v["changed"] = sum(1 for r in rs if any(r["alt_m"][k] != r["base"][k] for k in judged))
        res.append(v)
    adj = situations.holm([t[2] for t in tests]) if tests else []
    for (v, k, _), q in zip(tests, adj):
        v["metrics"][k]["p_holm"] = q
    m_tests = max(1, len(tests))
    for v in res:
        ms = v["metrics"]
        better = [k for k, s in ms.items() if s["p_holm"] < alpha and s["mean"] > 0]
        worse = [k for k, s in ms.items() if s["p_holm"] < alpha and s["mean"] < 0]
        mistake = bool(better) and all(ms[k]["noninf"] for k in ms if k not in better)
        good = bool(worse) and all(ms[k]["nonsup"] for k in ms if k not in worse)
        equal = all(s["equiv"] for s in ms.values())
        v["better"], v["worse"], v["all_equiv"] = better, worse, equal
        pos = [(s["dz"], k) for k, s in ms.items() if s["mean"] > 0 and s["dz"] is not None]
        v["best_pos"] = max(pos) if pos else None
        if v["games"] < MIN_GAMES:
            v["verdict"], v["why"] = "undetermined", "only %d pairs (fewer than %d)" % (v["games"], MIN_GAMES)
            v["next_test"] = "more version-5 server games of this cell"
        elif mistake and good:
            v["verdict"], v["why"] = "undetermined", "mixed: better on %s, worse on %s, each within the other's " \
                                                     "margins" % (",".join(better), ",".join(worse))
            v["next_test"] = "full-game outcome test (switch on at the cell's trigger, win and titanium margin)"
        elif mistake:
            v["verdict"], v["why"] = "mistake", "alternative better on %s (Holm p < %.2f), non-inferior on the rest " \
                                                "(TOST bounds)" % (",".join(better), alpha)
        elif good:
            v["verdict"], v["why"] = "good", "alternative worse on %s (Holm p < %.2f), non-superior on the rest" % (
                ",".join(worse), alpha)
        elif equal:
            v["verdict"], v["why"] = "no difference", "every judged metric equivalent within its margin (TOST at %.2f;" \
                                                      " %d of %d pairs changed at all)" % (alpha, v["changed"], v["games"])
        else:
            v["verdict"] = "undetermined"
            blk = [k for k in ms if k not in better and not ms[k]["noninf"]] if better else []
            blk_w = [k for k in ms if k not in worse and not ms[k]["nonsup"]] if worse else []
            if better or worse:
                v["why"] = "better on %s / worse on %s, but not non-inferior on %s" % (
                    ",".join(better) or "-", ",".join(worse) or "-", ",".join(blk or blk_w))
                v["next_test"] = "full-game outcome test (switch on at the cell's trigger, win and titanium margin)"
            else:
                # games to reach "no difference" (every metric equivalent) and to resolve the best positive / negative
                eq = []
                for k, s in ms.items():
                    gap = s["margin"] - abs(s["mean"])
                    eq.append(_n_needed(s["sd"], gap, alpha))
                n_eq = None if any(x is None for x in eq) else max(eq)
                sup = []
                for k, s in ms.items():
                    if s["mean"] != 0 and s["sd"] > 0:
                        sup.append((_n_needed(s["sd"], abs(s["mean"]), alpha / (2.0 * m_tests)), k))
                sup.sort()
                v["why"] = "no metric beyond noise and not all inside the margins"
                parts = []
                if n_eq:
                    parts.append("about %d paired games (now %d) for 'no difference' at the observed spread" % (
                        n_eq, v["games"]))
                if sup:
                    parts.append("about %d paired games to resolve %s's observed difference after Holm" % sup[0])
                if not parts:
                    parts.append("an observed mean outside a margin with no significance: a full-game outcome test")
                v["next_test"] = "; ".join(parts)
    return res


def pair_rows(cells, base, alts, alt_names=ALTS, h=H):
    """Pairs (cell, alternative, game) whose baseline reproduced and whose two windows both have length h.
    Returns (rows, dropped counts)."""
    rows = []
    drop = {"base_not_reproduced": 0, "base_short": 0, "alt_short": 0, "alt_missing": 0}
    for c in cells:
        for g, R in c["games"]:
            b = base.get((g, R))
            if not (b and b.get("reproduced") and "m" in b):
                drop["base_not_reproduced"] += 1
                continue
            if b["m"]["h"] != h:
                drop["base_short"] += 1
                continue
            for alt in alt_names:
                o = alts.get((g, R, alt))
                if not (o and "m" in o):
                    drop["alt_missing"] += 1
                    continue
                if o["m"]["h"] != h:
                    drop["alt_short"] += 1
                    continue
                rows.append({"cell": c["cell"], "alt": alt, "gid": g, "R": R, "base": b["m"], "alt_m": o["m"]})
    return rows, drop


# ---------------------------------------------------------------- CLI

def read_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def lambda_prepare(x):
    return prepare(*x)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run")
    s.add_argument("--cells-from", help="a cells_chosen.json of an earlier run (same cells, same games, same R)")
    s.add_argument("--cells", type=int, default=12)
    s.add_argument("--games-per-cell", type=int, default=10)
    s.add_argument("--workers", type=int, default=4)
    s.add_argument("--puppet", default="react", choices=("react", "record"))
    s.add_argument("--out", default=os.path.join(ROOT, "experiments", "2026-11-20-judge3"))
    s.add_argument("--work", default=os.path.join(SCR, "judge3"))
    a = ap.parse_args()
    a.workers = max(1, min(4, a.workers))
    os.makedirs(a.out, exist_ok=True)
    if a.cells_from:
        sel = json.load(open(a.cells_from))
    else:
        pts = read_jsonl(CORPUS)
        sel = select_cells(pts, read_jsonl(os.path.join(SIT, "games.jsonl")),
                           read_jsonl(os.path.join(SIT, "cells.jsonl")), top=a.cells)
        for c in sel:
            if c["cell"] != SPIKE_CELL:
                c["games"] = c["games"][:a.games_per_cell]
    with open(os.path.join(a.out, "cells_chosen.json"), "w") as fh:
        json.dump(sel, fh, indent=1)
    gids = sorted(set(g for c in sel for g, R in c["games"]))
    t0 = time.time()
    with mp.Pool(a.workers) as pool:
        prep = pool.map(lambda_prepare, [(g, a.work, a.puppet) for g in gids])
        refused = [x for x in prep if "refused" in x]
        infos = dict((gi["gid"], gi) for gi in prep if "refused" not in gi)
        base_jobs = sorted(set((g, R) for c in sel for g, R in c["games"] if g in infos))
        base = {}
        for o in pool.imap_unordered(run_branch, [(infos[g], "none", R, a.work) for g, R in base_jobs]):
            base[(o["gid"], o["R"])] = o
        ok = [k for k, o in base.items() if o.get("reproduced") and "m" in o]
        alt_jobs = [(infos[g], alt, R, a.work) for g, R in sorted(ok) for alt in ALTS]
        alts = {}
        for o in pool.imap_unordered(run_branch, alt_jobs):
            alts[(o["gid"], o["R"], o["alt"])] = o
    with open(os.path.join(a.out, "branches.jsonl"), "w") as fh:
        for o in sorted(list(base.values()) + list(alts.values()), key=lambda o: (o["gid"], o["R"], o["alt"])):
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    with open(os.path.join(a.out, "refused.json"), "w") as fh:
        json.dump(refused, fh, indent=1)
    rows, drop = pair_rows(sel, base, alts)
    res = verdicts(rows)
    with open(os.path.join(a.out, "verdicts.jsonl"), "w") as fh:
        for v in res:
            fh.write(json.dumps(v, sort_keys=True) + "\n")
    with open(os.path.join(a.out, "rows.jsonl"), "w") as fh:
        for r in rows:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    secs = [o["sec"] for o in list(base.values()) + list(alts.values())]
    fails = [o for o in list(base.values()) + list(alts.values()) if o.get("exit") or "error" in o]
    for o in fails:
        print("EXIT %s %s %s" % (o.get("exit"), o.get("cmd", ""), o.get("error", "")))
    print("puppet %s; cells %d, games %d (refused %d), baseline branches %d (reproduced through R+%d: %d), "
          "alternative branches %d, failed %d; wall %.0f s, mean %.1f s per branch" % (
              a.puppet, len(sel), len(gids), len(refused), len(base), H, len(ok), len(alts), len(fails),
              time.time() - t0, sum(secs) / max(1, len(secs))))
    print("pairs %d; dropped %s" % (len(rows), json.dumps(drop, sort_keys=True)))
    cnt = {}
    for v in res:
        cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
    print("verdicts (cell x alternative) %d: %s" % (len(res), json.dumps(cnt, sort_keys=True)))


if __name__ == "__main__":
    main()
