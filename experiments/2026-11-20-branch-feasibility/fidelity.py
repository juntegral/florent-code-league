#!/usr/bin/env python3
"""Method A fidelity: replay whole server games with two puppets (tools/replay/branch.py) under each game's server seed
(ops/results.jsonl games[].seed) and compare the local replay with the server replay round by round (team numbers,
every living entity's id / kind / tile / hp / facing, the store). Games: ladder games and band challenge games that
tools/replay/holdout.py lets us decode (experiments/2026-11-20-situations/games.jsonl status "decoded"), every map,
up to N per map (default 5), chosen in file order. At most 4 workers.

  python3 -I experiments/2026-11-20-branch-feasibility/fidelity.py [--per-map 5] > experiments/2026-11-20-branch-feasibility/fidelity.txt
Only failed commands print an EXIT line."""
import argparse
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import decode  # noqa: E402
import holdout  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/"
REPLAYS = os.path.join(SCR, "florent", "replays")
WORK = os.path.join(SCR, "branch", "fid")


def games(per_map):
    band = set()
    for l in open(os.path.join(ROOT, "ops", "challenges.jsonl")):
        c = json.loads(l)
        if c.get("set") == "band" and c.get("match_id"):
            band.add(c["match_id"])
    res = {}
    for l in open(os.path.join(ROOT, "ops", "results.jsonl")):
        r = json.loads(l)
        res[r["match_id"]] = r
    H = holdout.Holdout(ROOT)
    out, per = [], {}
    for l in open(os.path.join(ROOT, "experiments", "2026-11-20-situations", "games.jsonl")):
        g = json.loads(l)
        if g["status"] != "decoded" or not (g["kind"] == "ladder" or g["match_id"] in band):
            continue
        if H.why(g["match_id"], g["map"], g["opponent_id"]):
            continue
        if per.get(g["map"], 0) >= per_map:
            continue
        gm = [x for x in res[g["match_id"]]["games"] if x["n"] == g["game"]][0]
        g["seed"] = gm["seed"]
        g["src"] = "band" if g["match_id"] in band else "ladder"
        per[g["map"]] = per.get(g["map"], 0) + 1
        out.append(g)
    return out


def one(g):
    t0 = time.time()
    rp = os.path.join(REPLAYS, "%s_game_%s.replay26" % (g["match_id"], g["game"]))
    w = os.path.join(WORK, g["gid"])
    os.makedirs(w, exist_ok=True)
    sc = branch.build_script(rp, g["map"], g["opponent_id"])
    t1 = time.time()
    for t in "AB":
        branch.write_puppet(sc, t, os.path.join(w, t))
    loc = os.path.join(w, "local.replay26")
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", os.path.join(w, "A", "main.py"),
           os.path.join(w, "B", "main.py"), "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "0",
           "--json", "--mark", "0", "--replay", loc]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    t2 = time.time()
    if p.returncode != 0:
        return g, {"exit": p.returncode, "cmd": " ".join(cmd[1:]), "err": p.stderr[-300:]}
    f = branch.fidelity(rp, loc)
    fails = sum(1 for e in decode.decode(loc)["events"] if e[1] in ("stdout", "stdout_error") and "PUPPET_FAIL" in e[5])
    f.update({"exit": 0, "puppet_fails": fails, "unattributed": sc["unattributed"], "warnings": sc["n_warnings"],
              "warn_sample": sc["warnings"][:3], "sec_script": round(t1 - t0, 2), "sec_game": round(t2 - t1, 2),
              "sec_compare": round(time.time() - t2, 2)})
    return g, f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-map", type=int, default=5)
    a = ap.parse_args()
    gs = games(a.per_map)
    print("$ python3 -I experiments/2026-11-20-branch-feasibility/fidelity.py --per-map %d" % a.per_map)
    rows = []
    with mp.Pool(4) as pool:
        for g, f in pool.imap_unordered(one, gs):
            rows.append((g, f))
    rows.sort(key=lambda x: (x[0]["map"], x[0]["gid"]))
    exact = 0
    for g, f in rows:
        if f["exit"]:
            print("EXIT %d %s %s" % (f["exit"], f["cmd"], f["err"]))
            continue
        ok = f["first_divergence"] is None and f["rounds_server"] == f["rounds_local"]
        exact += ok
        print("%-9s %-6s v%s %-26s rounds %4d/%4d first divergence %s puppet_fails %d warnings %d | %.1fs script, "
              "%.1fs game, %.1fs compare%s" % (
                  g["map"], g["src"], g["version"], (g["opponent"] or "")[:26], f["rounds_server"], f["rounds_local"],
                  f["first_divergence"], f["puppet_fails"], f["warnings"], f["sec_script"], f["sec_game"],
                  f["sec_compare"], "" if ok else "  DIFF " + "; ".join(f["diff"] or [])[:400]))
    print("games %d, identical to the server replay in every round %d" % (len(rows), exact))
    with open(os.path.join(HERE, "fidelity.jsonl"), "w") as fh:
        for g, f in rows:
            fh.write(json.dumps({"gid": g["gid"], "map": g["map"], "src": g["src"], "version": g["version"],
                                 "opponent": g["opponent"], "seed": g["seed"], **f}, sort_keys=True, default=str) + "\n")


if __name__ == "__main__":
    main()
