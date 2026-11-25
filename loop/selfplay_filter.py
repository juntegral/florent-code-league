#!/usr/bin/env python3
"""Local self-play filter: which hypothesis switches are worth a server ticket. A filter, not a verdict (CLAUDE.md "측정";
docs/reference-cambc-autumn.md: local gates must be calibrated against server results, so `summary --server-delta` and the
placebo arm say how far the filter can be trusted). Standard library only; local `fcode run` games, at most 2 in parallel,
always `--tle 10`.

  python3 -I loop/selfplay_filter.py run --cand main_ship3d.py --base main_base.py --set probes|own|emperor|all
        --out DIR [--seeds 1] [--maps senja,fano,...] [--placebo [--placebo-from R] [--placebo-entry FILE]] [--jobs 2] [--limit N]
  python3 -I loop/selfplay_filter.py summary --out DIR [--server-delta -0.142]

An entry is a path from the repo root (bots/v13/c_report.py) or a bots/v15 entry name (main_ship3d.py).
Opponent sets (the game is always the real candidate / base entry from round 0 against the opponent):
  probes   bots/_probe early_sentinel, spike_mine, spike_raider, siege_drain + bots/v4d/c_report.py
  own      bots/v13/c_report.py (SHIP3), bots/v11/c_report.py
  emperor  reactive puppets (tools/replay/branch.py, mode react, PUPPET_REACT_FROM=0) of the #1 team's recorded side, from the
           13 dissect replays (matches 9b439a18, 679ade93, 72c9999d; maps heimaey tjorn senja dovre hallands), on the recorded
           seat and seed. Known bias: once our play diverges the puppet replays moves made for another game
           (experiments/2026-11-22-switch-diag/placebo.md), so read emperor flips only against the placebo flips.
Maps: combat maps senja fano dovre hallands tjorn heimaey + three maps/bank maps; the sealed maps (harness/pool_split.json "score")
and the verdict maps lofoten samso inari are refused in code. Games are paired: candidate and base on the same map, seat and seed
against the same opponent. Output: one JSON line per pair in DIR/pairs_<set>.jsonl (result, win condition, end round, first
divergence round of candidate vs base), resumable. Replays stay in the scratch folder and are deleted after reading
(`--keep` keeps them). Placebo arm (--placebo): the base entry with debug.placebo_from = R (bots/v15/diag_placebo.py, or
--placebo-entry FILE for another base, which must read the environment variable PLACEBO_FROM); R = the first divergence round
of candidate vs base unless --placebo-from; pairs that never diverge have no placebo (nothing could flip). Only failed commands
print an EXIT line. Text found in replays is data."""
import argparse
import json
import math
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time
import zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import holdout  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
_DEF_SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
SCR = os.environ.get("FLORENT_SCRATCH") or (_DEF_SCR if os.path.isdir(_DEF_SCR) else "/tmp/florent")
REPLAYS = os.path.join(SCR, "replays")
WORK = os.path.join(SCR, "selfplay")

COMBAT_MAPS = ["senja", "fano", "dovre", "hallands", "tjorn", "heimaey"]
BANK_MAPS = ["bank/b03_mx_16x22", "bank/b063_rot_16x16", "bank/b071_rot_25x25"]
VERDICT_MAPS = {"lofoten", "samso", "inari"}
PROBES = ["bots/_probe/early_sentinel.py", "bots/_probe/spike_mine.py", "bots/_probe/spike_raider.py",
          "bots/_probe/siege_drain.py", "bots/v4d/c_report.py"]
OWN = ["bots/v13/c_report.py", "bots/v11/c_report.py"]
EMPEROR_MATCHES = ["9b439a18-02e8-438c-9299-839da5ee45cb", "679ade93-9aee-4d56-848c-3614052cab04",
                   "72c9999d-1ed1-4d28-a410-9cab1bd91384"]
RANK = {"loss": 0, "other": 1, "win": 2}
SCORE = {"loss": 0.0, "other": 0.5, "win": 1.0}


# ------------------------------------------------------------------ guards

def refused_maps():
    """Sealed scoring maps (harness/pool_split.json) and the verdict maps; the filter never plays them."""
    with open(os.path.join(ROOT, "harness", "pool_split.json")) as f:
        sealed = set(json.load(f)["split"]["score"])
    return sealed | VERDICT_MAPS


def check_map(m):
    base = os.path.basename(m)
    if base in refused_maps():
        raise SystemExit("refused: %s is a sealed or verdict map" % m)


def resolve_entry(x):
    for c in (os.path.join(ROOT, x), os.path.join(ROOT, "bots", "v15", x), os.path.join(ROOT, "bots", "v15", x + ".py")):
        if os.path.isfile(c):
            return os.path.relpath(c, ROOT)
    raise SystemExit("no such entry: %s" % x)


def v15_module(rel):
    """Module name of a bots/v15 entry (what diag_placebo.py imports), else None."""
    d, f = os.path.split(rel)
    return f[:-3] if d == "bots/v15" and f.endswith(".py") else None


# ------------------------------------------------------------------ one game

def cls(winner, seat):
    if winner == seat:
        return "win"
    return "loss" if winner in ("A", "B") else "other"


def run_game(a, b, map_rel, seed, rp, env_extra=None):
    """fcode run A B on a map; returns the result dict (None when the command failed)."""
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    env = dict(os.environ)
    env.pop("PLACEBO_FROM", None)
    env.pop("PLACEBO_BASE", None)
    env.update(env_extra or {})
    cmd = [FCODE, "run", a, b, map_rel, "--seed", str(seed), "--tle", "10", "--json", "--mark", "0", "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    if p.returncode != 0:
        print("EXIT %d %s" % (p.returncode, " ".join(cmd[1:])), flush=True)
        return None
    try:
        return json.loads(p.stdout)
    except ValueError:
        print("EXIT 1 %s (no json)" % " ".join(cmd[1:]), flush=True)
        return None


def lite(m, seat):
    return {"res": cls(m["winner"], seat), "winner": m["winner"], "cond": m["win_condition"], "turns": m["turns"]}


def play_pair(task):
    """task: dict(set, opp, map, seat, seed, cand, base, opp_path, env, placebo, placebo_from, placebo_entry, keep, key)."""
    t0 = time.time()
    seat = task["seat"]
    d = os.path.join(WORK, task["tag"], task["key"].replace("/", "_"))
    map_rel = "maps/%s.map26" % task["map"]

    def pl(entry, opp):
        return (entry, opp) if seat == "A" else (opp, entry)

    env = dict(task.get("env") or {})
    rec = {k: task[k] for k in ("set", "opp", "map", "seat", "seed", "key")}
    try:
        runs = {}
        for arm in ("base", "cand"):
            a, b = pl(task[arm], task["opp_path"])
            rp = os.path.join(d, arm + ".replay26")
            m = run_game(a, b, map_rel, task["seed"], rp, env)
            if m is None:
                rec["error"] = arm + " run failed"
                return rec
            runs[arm] = (m, rp)
            rec[arm] = lite(m, seat)
        f = branch.fidelity(runs["base"][1], runs["cand"][1])
        rec["div"] = f["first_divergence"]
        R = task.get("placebo_from") or rec["div"]
        if task.get("placebo") and R is not None:
            penv = dict(env, PLACEBO_FROM=str(R))
            if task.get("placebo_entry"):
                pe = task["placebo_entry"]
            else:
                pe = "bots/v15/diag_placebo.py"
                penv["PLACEBO_BASE"] = v15_module(task["base"])
            a, b = pl(pe, task["opp_path"])
            rp = os.path.join(d, "placebo.replay26")
            m = run_game(a, b, map_rel, task["seed"], rp, penv)
            if m is None:
                rec["error"] = "placebo run failed"
                return rec
            rec["placebo"] = dict(lite(m, seat), R=R)
            fp = branch.fidelity(runs["base"][1], rp)
            rec["placebo"]["div"] = fp["first_divergence"]
        rec["sec"] = round(time.time() - t0, 1)
    finally:
        if not task.get("keep"):
            shutil.rmtree(d, ignore_errors=True)
    return rec


# ------------------------------------------------------------------ task lists

def seed_of(*parts):
    return zlib.crc32("|".join(str(p) for p in parts).encode()) & 0x7FFFFFFF


def emperor_games():
    """The recorded games of the three dissect matches: [(match, n, map, seed, our_side, opp_team_id)] (ops/results.jsonl)."""
    out = []
    with open(os.path.join(ROOT, "ops", "results.jsonl")) as f:
        for line in f:
            d = json.loads(line)
            if d.get("match_id") in EMPEROR_MATCHES:
                for g in d["games"]:
                    out.append((d["match_id"], g["n"], g["map"], g["seed"], g["our_side"], d["opponent"]["team_id"]))
    return sorted(out, key=lambda x: (EMPEROR_MATCHES.index(x[0]), x[1]))


LADDER_TOP_LIST = os.path.join(ROOT, "experiments", "2026-11-25-selfplay-filter", "ladder_top_selection.md")


def ladder_top_games():
    """The games listed in ladder_top_selection.md (committed before any run): [(match, n, map, seed, our_side, opp_team_id)].
    Only replays already on disk are used (fetch_replay would download; ladder_top refuses that)."""
    want = set()
    for ln in open(LADDER_TOP_LIST):
        cells = [c.strip() for c in ln.split("|")]
        if len(cells) > 3 and len(cells[1]) == 36 and cells[2].isdigit():
            want.add((cells[1], int(cells[2])))
    out = []
    with open(os.path.join(ROOT, "ops", "results.jsonl")) as f:
        for line in f:
            d = json.loads(line)
            for g in d["games"]:
                if (d["match_id"], g["n"]) in want:
                    out.append((d["match_id"], g["n"], g["map"], g["seed"], g["our_side"], d["opponent"]["team_id"]))
    return sorted(out, key=lambda x: (x[0], x[1]))


def fetch_replay(match, n, no_download=False):
    rp = os.path.join(REPLAYS, "%s_game_%d.replay26" % (match, n))
    if not os.path.isfile(rp):
        if no_download:
            print("missing replay %s game %d (no download)" % (match[:8], n), flush=True)
            return None
        os.makedirs(REPLAYS, exist_ok=True)
        p = subprocess.run([FCODE, "match", "replay", match, "--game", str(n), "--output", rp], cwd=ROOT,
                           capture_output=True, text=True)
        if p.returncode != 0 or not os.path.isfile(rp):
            print("EXIT %d match replay %s --game %d" % (p.returncode, match, n), flush=True)
            return None
    return rp


def make_tasks(a):
    cand, base = resolve_entry(a.cand), resolve_entry(a.base)
    maps = [m for m in a.maps.split(",")] if a.maps else COMBAT_MAPS + BANK_MAPS
    for m in maps:
        check_map(m)
    common = {"cand": cand, "base": base, "placebo": a.placebo, "placebo_from": a.placebo_from,
              "placebo_entry": resolve_entry(a.placebo_entry) if a.placebo_entry else None, "keep": a.keep, "tag": a.tag}
    if a.placebo and not a.placebo_entry and not v15_module(base):
        raise SystemExit("placebo arm: base %s is not a bots/v15 entry; give --placebo-entry" % base)
    sets = ["probes", "own", "emperor"] if a.set == "all" else [a.set]
    tasks = []
    for s in sets:
        if s in ("probes", "own"):
            for opp in (PROBES if s == "probes" else OWN):
                for m in maps:
                    for seat in "AB":
                        for k in range(a.seeds):
                            key = "%s/%s/%s/%s/%d" % (s, os.path.basename(opp)[:-3] + "@" + os.path.basename(os.path.dirname(opp)),
                                                     m, seat, k)
                            tasks.append(dict(common, set=s, opp=opp, opp_path=opp, map=m, seat=seat,
                                              seed=seed_of(s, opp, m, seat, k), key=key))
        else:
            hold = holdout.Holdout()
            games = ladder_top_games() if s == "ladder_top" else emperor_games()
            for match, n, m, seed, side, opp_id in games:
                if (maps != COMBAT_MAPS + BANK_MAPS or s == "ladder_top") and m not in maps and not (s == "ladder_top" and not a.maps):
                    continue
                check_map(m)
                why = hold.why(match, m, opp_id)
                if why:
                    print("refused %s game %d: %s" % (match[:8], n, why))
                    continue
                rp = fetch_replay(match, n, no_download=(s == "ladder_top"))
                if rp is None:
                    continue
                them = "B" if side == "A" else "A"
                sc = branch.build_script(rp, m, opp_id)
                opp_dir = os.path.join(WORK, a.tag, "puppet_%s_%d" % (match[:8], n))
                branch.write_puppet(sc, them, opp_dir, mode="react")
                tasks.append(dict(common, set=s, opp=s, opp_path=os.path.join(opp_dir, "main.py"), map=m, seat=side,
                                  seed=seed, key="%s/%s_%d/%s" % (s, match[:8], n, m), env={"PUPPET_REACT_FROM": "0"}))
    return tasks


# ------------------------------------------------------------------ run / summary

def cmd_run(a):
    os.makedirs(a.out, exist_ok=True)
    a.tag = os.path.basename(os.path.abspath(a.out)) + "_%d" % os.getpid()
    done = {}
    for s in ("probes", "own", "emperor", "ladder_top"):
        p = os.path.join(a.out, "pairs_%s.jsonl" % s)
        done[s] = set()
        if os.path.isfile(p):
            for ln in open(p):
                done[s].add(json.loads(ln)["key"])
    tasks = [t for t in make_tasks(a) if t["key"] not in done[t["set"]]]
    if a.limit:
        tasks = tasks[:a.limit]
    print("$ python3 -I loop/selfplay_filter.py run --cand %s --base %s --set %s --out %s   (%d pairs to play)" % (
        a.cand, a.base, a.set, a.out, len(tasks)), flush=True)
    jobs = max(1, min(2, a.jobs))
    with mp.Pool(jobs) as pool:
        for r in pool.imap_unordered(play_pair, tasks):
            with open(os.path.join(a.out, "pairs_%s.jsonl" % r["set"]), "a") as fh:
                fh.write(json.dumps(r) + "\n")
            if "error" in r:
                print(r["key"], "ERROR", r["error"], flush=True)
            else:
                pb = r.get("placebo")
                print("%s base=%s/%s/%d cand=%s/%s/%d div=%s%s" % (
                    r["key"], r["base"]["res"], r["base"]["cond"], r["base"]["turns"], r["cand"]["res"], r["cand"]["cond"],
                    r["cand"]["turns"], r["div"], (" placebo=%s div=%s" % (pb["res"], pb["div"])) if pb else ""), flush=True)
    shutil.rmtree(os.path.join(WORK, a.tag), ignore_errors=True)


def se(xs):
    n = len(xs)
    if n < 2:
        return float("nan")
    m = sum(xs) / n
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1) / n)


def cluster_se(pairs, key):
    """SE of the mean of d with the map as the unit of independence (mean of d per cluster, then SE across clusters)."""
    cl = {}
    for p in pairs:
        cl.setdefault(key(p), []).append(p["d"])
    means = [sum(v) / len(v) for v in cl.values()]
    return se(means), len(means)


def load(out, s):
    p = os.path.join(out, "pairs_%s.jsonl" % s)
    rows = []
    if os.path.isfile(p):
        for ln in open(p):
            r = json.loads(ln)
            if "error" not in r:
                rows.append(r)
    return rows


def flips(rows, arm):
    up = dn = 0
    for r in rows:
        if arm in r:
            x = RANK[r[arm]["res"]] - RANK[r["base"]["res"]]
            up += x > 0
            dn += x < 0
    return up, dn


def summarize(rows, server_delta=None):
    """One set's numbers (a dict) from its pair records."""
    for r in rows:
        r["d"] = SCORE[r["cand"]["res"]] - SCORE[r["base"]["res"]]
    n = len(rows)
    div = [r for r in rows if r["div"] is not None]
    out = {"pairs": n, "diverged": len(div), "same": n - len(div),
           "base_wr": sum(SCORE[r["base"]["res"]] for r in rows) / n if n else None,
           "cand_wr": sum(SCORE[r["cand"]["res"]] for r in rows) / n if n else None}
    out["delta"] = (out["cand_wr"] - out["base_wr"]) if n else None
    out["se_pair"] = se([r["d"] for r in rows])
    out["se_map"], out["n_map"] = cluster_se(rows, lambda r: r["map"]) if n else (None, 0)
    out["cand_up"], out["cand_dn"] = flips(rows, "cand")
    pl = [r for r in rows if "placebo" in r]
    out["placebo_pairs"] = len(pl)
    if pl:
        out["pl_up"], out["pl_dn"] = flips(pl, "placebo")
        out["cand_up_on_pl"], out["cand_dn_on_pl"] = flips(pl, "cand")
        out["pl_early_div"] = sum(1 for r in pl if r["placebo"]["div"] is not None and r["placebo"]["div"] < r["placebo"]["R"])
        out["pl_no_div"] = sum(1 for r in pl if r["placebo"]["div"] is None)
        out["pl_delta"] = sum(SCORE[r["placebo"]["res"]] - SCORE[r["base"]["res"]] for r in pl) / len(pl)
        out["cand_delta_on_pl"] = sum(r["d"] for r in pl) / len(pl)
    if server_delta is not None and n:
        out["server_delta"] = server_delta
        out["sign_agrees"] = (out["delta"] < 0) == (server_delta < 0) and out["delta"] != 0
        out["gap"] = out["delta"] - server_delta
    out["by_opp"] = {}
    for o in sorted({r["opp"] for r in rows}):
        rs = [r for r in rows if r["opp"] == o]
        out["by_opp"][o] = {"pairs": len(rs), "base_wr": sum(SCORE[r["base"]["res"]] for r in rs) / len(rs),
                            "cand_wr": sum(SCORE[r["cand"]["res"]] for r in rs) / len(rs)}
    return out


def cmd_summary(a):
    print("| set | pairs | diverged | base wr | cand wr | delta (SE pair / SE map) | cand flips win/loss | placebo flips win/loss "
          "(same games) | cand flips on those games | server delta | sign agrees | gap |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    res = {}
    for s in ("probes", "own", "emperor", "ladder_top"):
        rows = load(a.out, s)
        if not rows:
            continue
        o = summarize(rows, a.server_delta)
        res[s] = o
        pl = ("%d/%d (%d games)" % (o["pl_up"], o["pl_dn"], o["placebo_pairs"])) if o["placebo_pairs"] else "-"
        cp = ("%d/%d" % (o["cand_up_on_pl"], o["cand_dn_on_pl"])) if o["placebo_pairs"] else "-"
        print("| %s | %d | %d | %.3f | %.3f | %+.3f (%.3f / %.3f) | %d/%d | %s | %s | %s | %s | %s |" % (
            s, o["pairs"], o["diverged"], o["base_wr"], o["cand_wr"], o["delta"], o["se_pair"], o["se_map"], o["cand_up"],
            o["cand_dn"], pl, cp, ("%+.3f" % a.server_delta) if a.server_delta is not None else "-",
            {True: "yes", False: "no"}.get(o.get("sign_agrees"), "-"), ("%+.3f" % o["gap"]) if "gap" in o else "-"))
    with open(os.path.join(a.out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    for s, o in res.items():
        print("\n%s per opponent:" % s)
        for k, v in o["by_opp"].items():
            print("  %-34s pairs %3d base wr %.3f cand wr %.3f" % (k, v["pairs"], v["base_wr"], v["cand_wr"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--cand", required=True)
    r.add_argument("--base", required=True)
    r.add_argument("--set", required=True, choices=("probes", "own", "emperor", "ladder_top", "all"))
    r.add_argument("--out", required=True)
    r.add_argument("--seeds", type=int, default=1)
    r.add_argument("--maps")
    r.add_argument("--placebo", action="store_true")
    r.add_argument("--placebo-from", type=int)
    r.add_argument("--placebo-entry")
    r.add_argument("--jobs", type=int, default=2)
    r.add_argument("--limit", type=int)
    r.add_argument("--keep", action="store_true")
    s = sub.add_parser("summary")
    s.add_argument("--out", required=True)
    s.add_argument("--server-delta", type=float)
    a = ap.parse_args()
    {"run": cmd_run, "summary": cmd_summary}[a.cmd](a)


if __name__ == "__main__":
    main()
