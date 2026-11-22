#!/usr/bin/env python3
"""Step 5 of docs/postmortem-method.md for the Big O ladder_check match: re-play a lost game from its turning point with
an alternative move and compare the window.

Our side: bots/v13 SHIP3 from round 0 under the server game's seed (games.json), through main_pm.py in a scratch copy
of bots/v13 (bots/ is not edited); the alternative is switched on after round R. Big O's side: the REACTIVE puppet of
the server game (tools/replay/branch.py mode react from R: spikes fire at any enemy beside them, builders re-path to
their recorded tiles, failed turret builds are retried; it has no plan of its own). Our core resigns after R + H.
The baseline ("none") must reproduce the server game through R + H (branch.fidelity); otherwise the game's branches are
reported but marked "baseline not reproduced".
Measures over (R, R + H] (tools/replay/judge.window, plus): titanium collected by both teams in the window, our
connected harvesters, our builders, our heal actions, harvesters standing for both and Big O harvesters on ore of our
half (the nearer core by Chebyshev distance to the 2x2 block), our titanium stock; the puppet's failure counts
(judge.puppet_counts). Local games only (.venv/bin/fcode run, --tle 10), two worker processes at most.
Usage: python3 -I pm_branch.py GAME:R:H:alt1,alt2,... [...]      (prints a table, appends branch.jsonl)
Every game is checked with tools/replay/holdout.py and graphfeat.refuse_holdout (in branch.build_script) first."""
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PM = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(PM, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import decode  # noqa: E402
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402
import judge  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
REPLAYS = os.environ.get("FLORENT_SCRATCH") or os.path.join(SCR, "florent", "replays")
WORK = os.path.join(SCR, "pm-bigo", "branch")
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")


def cheb(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


def game(n):
    for g in json.load(open(os.path.join(PM, "games.json"))):
        if g["n"] == n:
            g["replay"] = os.path.join(REPLAYS, "%s_game_%d.replay26" % (g["match_id"], n))
            return g
    raise SystemExit("no game %d" % n)


def bot_dir():
    d = os.path.join(WORK, "bot")
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    src = os.path.join(ROOT, "bots", "v13")
    for f in os.listdir(src):
        if f.endswith(".py"):
            shutil.copy(os.path.join(src, f), os.path.join(d, f))
    shutil.copy(os.path.join(HERE, "main_pm.py"), os.path.join(d, "pm_main.py"))
    return os.path.join(d, "pm_main.py")


def prepare(g):
    why = holdout.Holdout().why(g["match_id"], g["map"], g["opp_id"])
    if why:
        raise SystemExit("refused: " + why)
    sc = branch.build_script(g["replay"], g["map"], g["opp_id"])          # refuse_holdout inside
    return branch.write_puppet(sc, "B" if g["us"] == "A" else "A", os.path.join(WORK, "g%d" % g["n"], "opp"), mode="react")


def run(job):
    g, alt, R, H, ours, opp = job
    d = os.path.join(WORK, "g%d" % g["n"], "R%d_H%d" % (R, H))
    os.makedirs(d, exist_ok=True)
    loc = os.path.join(d, alt + ".replay26")
    a, b = (ours, os.path.join(opp, "main.py")) if g["us"] == "A" else (os.path.join(opp, "main.py"), ours)
    env = dict(os.environ, PM_ALT=alt, PM_FROM=str(R), PM_STOP=str(R + H), PUPPET_REACT_FROM=str(R))
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--mark", "0",
           "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    out = {"game": g["n"], "map": g["map"], "alt": alt, "R": R, "H": H, "exit": p.returncode, "sec": round(time.time() - t, 1),
           "cmd": " ".join(["PM_ALT=%s PM_FROM=%d PM_STOP=%d PUPPET_REACT_FROM=%d" % (alt, R, R + H, R)] + cmd[1:])}
    if p.returncode != 0:
        out["stderr"] = p.stderr[-400:]
        return out
    try:
        out["m"] = judge.window(loc, g["us"], R, H)
        out["x"] = extra(loc, g["us"], R, H)
        with open(os.path.join(opp, "script.json")) as fh:
            acts = json.load(fh)["acts"]
        pc = judge.puppet_counts(loc, "B" if g["us"] == "A" else "A", acts, R, H)
        out["puppet"] = pc
        out["puppet_fail_share"] = round((pc["fail"] + pc["dropped"]) / float(pc["script"]), 3) if pc["script"] else None
        if alt == "none":
            f = branch.fidelity(g["replay"], loc)
            out["first_divergence"] = f["first_divergence"]
            out["reproduced"] = f["first_divergence"] is None or f["first_divergence"] > R + H
            if not out["reproduced"]:
                out["diff"] = (f["diff"] or [])[:3]
        else:
            base = os.path.join(d, "none.replay26")
            out["diverged_at"] = branch.fidelity(base, loc)["first_divergence"] if os.path.exists(base) else None
    except Exception as e:  # noqa: BLE001
        out["error"] = "%s: %s" % (type(e).__name__, str(e)[:200])
    return out


def extra(path, us, R, H):
    them = "B" if us == "A" else "A"
    D = decode.decode(path)
    rows = D["rounds"]
    r2 = min(R + H, len(rows) - 1)
    cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
    heals = sum(1 for e in D["events"] if e[1] == "heal" and e[3] == us and R < e[0] <= r2)
    spikes = [[e[0], e[5], e[6]] for e in D["events"] if e[1] == "place" and e[3] == us and e[4] == "spike" and R < e[0] <= r2]
    them_bot_deaths = sum(1 for e in D["events"] if e[1] == "remove" and e[3] == them and e[4] == "builder_bot" and R < e[0] <= r2)
    us_bot_deaths = sum(1 for e in D["events"] if e[1] == "remove" and e[3] == us and e[4] == "builder_bot" and R < e[0] <= r2)
    st_end = None
    for st in G.iter_states(path):
        if st.r == r2:
            st_end = st
            break
    on_our_half = 0
    harv = {us: 0, them: 0}
    if st_end is not None:
        for (x, y), b in st_end.bld.items():
            if b["kind"] == "harvester":
                harv[b["team"]] += 1
                if b["team"] == them and cheb((x, y), cores[us]) < cheb((x, y), cores[them]):
                    on_our_half += 1
    return {"r_end": r2, "ti_coll_us": rows[r2][us]["titanium_collected"] - rows[R][us]["titanium_collected"],
            "ti_coll_them": rows[r2][them]["titanium_collected"] - rows[R][them]["titanium_collected"],
            "ti_total_us": rows[r2][us]["titanium_collected"], "ti_total_them": rows[r2][them]["titanium_collected"],
            "builders_us": rows[r2][us]["kinds"].get("builder_bot", 0), "builders_them": rows[r2][them]["kinds"].get("builder_bot", 0),
            "heals_us": heals, "harv_us": harv[us], "harv_them": harv[them], "them_harv_on_our_half": on_our_half,
            "stock_us": rows[r2][us]["titanium"], "spikes_us": spikes, "them_bot_deaths": them_bot_deaths,
            "us_bot_deaths": us_bot_deaths, "winner": D["result"]["winner"] if r2 == len(rows) - 1 else None}


def main():
    os.makedirs(WORK, exist_ok=True)
    ours = bot_dir()
    rows = []
    for spec in sys.argv[1:]:
        n, R, H, alts = spec.split(":")
        n, R, H = int(n), int(R), int(H)
        g = game(n)
        opp = prepare(g)
        base = run((g, "none", R, H, ours, opp))
        jobs = [(g, a, R, H, ours, opp) for a in alts.split(",") if a != "none"]
        with mp.Pool(2) as pool:
            res = [base] + pool.map(run, jobs)
        print("=" * 110)
        print("game %d %s: branch at R=%d, window (R, R+%d]" % (n, g["map"], R, H))
        for b in res:
            if b.get("exit") != 0 or "m" not in b:
                print("  %-16s FAILED exit %s %s %s" % (b["alt"], b.get("exit"), b.get("error", ""), b.get("stderr", "")[-300:]))
                print("EXIT %s" % b.get("exit"))
                continue
            x = b["x"]
            tag = ("baseline reproduced through R+H: %s (first divergence %s)" % (b["reproduced"], b["first_divergence"])) \
                if b["alt"] == "none" else ("diverged from baseline at r%s" % b.get("diverged_at"))
            print("  %-16s %s | puppet fail+dropped share %s" % (b["alt"], tag, b["puppet_fail_share"]))
            print("      window Ti collected us %d / Big O %d | totals at r%d us %d / Big O %d | conn_end %d | builders %d / %d | "
                  "heals %d | harvesters %d / %d (Big O on our half %d) | our stock %d | lost %d | d_core %d%s" % (
                      x["ti_coll_us"], x["ti_coll_them"], x["r_end"], x["ti_total_us"], x["ti_total_them"], b["m"]["conn_end"],
                      x["builders_us"], x["builders_them"], x["heals_us"], x["harv_us"], x["harv_them"],
                      x["them_harv_on_our_half"], x["stock_us"], b["m"]["losses"], b["m"]["d_core"],
                      (" | winner %s" % x["winner"]) if x["winner"] else ""))
            if x["spikes_us"] or x["them_bot_deaths"] or x["us_bot_deaths"]:
                print("      our spikes placed [r,x,y] %s | builders removed: Big O %d, us %d" % (
                    x["spikes_us"][:6], x["them_bot_deaths"], x["us_bot_deaths"]))
            rows.append(b)
    with open(os.path.join(HERE, "branch.jsonl"), "a") as fh:
        for b in rows:
            fh.write(json.dumps(b, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
