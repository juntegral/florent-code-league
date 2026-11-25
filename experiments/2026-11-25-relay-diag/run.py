"""Re-lay diagnosis, step 1: replay the version-15 base games (argument 8 base1/base5, SHIP3D + MARK) that hold
cut-but-alive pairs (experiments/2026-11-25-arg9-counts3/out/cut_b.jsonl: alive_at_gone and still_cut_at_d) locally
with the print-only diagnostic copy (instrument.py), and check that each local game equals the server game.
Method as experiments/2026-11-25-arg8-material/fires.py (R1): opponent script from the server replay
(branch.build_script, holdout refused by opponent id), record-mode puppet in the opponent seat, our copy in the server
seat, the game's mapSeed, --tle 10; then branch.fidelity(server, local).
  python3 -I experiments/2026-11-25-relay-diag/run.py [--jobs 4]
Writes runs/<gid>.json (command, exit, fidelity); stderr and local replays stay in the scratch folder."""
import gzip, json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa: E402  (chdir to the repo root, holdout and forbidden-map filters)
import branch  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/relaydiag"
BOT = os.path.join(SCR, "bot")
WORK = os.path.join(SCR, "work")
OUT = os.path.join(HERE, "runs")
CUT = os.path.join(HERE, "..", "2026-11-25-arg9-counts3", "out", "cut_b.jsonl.gz")


def targets():
    rows = [json.loads(l) for l in gzip.open(CUT, "rt")]
    return [r for r in rows if r["alive_at_gone"] and r.get("still_cut_at_d") and r["version"] == 15]


def games():
    gs, _ = common.load()
    want = set(r["gid"] for r in targets())
    out = []
    for g in gs:
        if g["version"] != 15 or "%s_%s" % (g["match_id"], g["game"]) not in want:
            continue
        assert g["map"] not in common.FORBID
        if g["holdout"]:
            print("refused holdout", g["gid"][:8], flush=True)
            continue
        out.append(g)
    return out


def one(g):
    work = os.path.join(WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    a, b = (BOT, pup) if g["seat"] == "A" else (pup, BOT)
    loc = os.path.join(work, "diag.replay26")
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json",
           "--replay", loc]
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    open(os.path.join(work, "diag.err"), "w").write(p.stderr)
    r = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "arm": g["arm"], "exit": p.returncode,
         "cmd": " ".join(cmd).replace(SCR, "$SCR").replace(common.ROOT + "/", "")}
    if p.returncode:
        print("EXIT %d fcode run %s" % (p.returncode, g["gid"]), flush=True)
        r["fidelity_first_divergence"] = "run failed"
    else:
        fid = branch.fidelity(g["path"], loc)
        r["fidelity_first_divergence"] = fid["first_divergence"]
        r["diff"] = (fid["diff"] or [])[:3]
    r["err_bytes"] = len(p.stderr)
    json.dump(r, open(os.path.join(OUT, g["gid"] + ".json"), "w"), indent=1)
    return r


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    gs = [g for g in games() if not os.path.isfile(os.path.join(OUT, g["gid"] + ".json"))]
    print("$ python3 -I experiments/2026-11-25-relay-diag/run.py (%d games to run)" % len(gs), flush=True)
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    with mp.Pool(jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print(r["gid"][:8], r["gid"][-6:], r["team"][:12], r["map"], "seat", r["seat"], r["arm"], "exit", r["exit"],
                  "fidelity_first_divergence", r["fidelity_first_divergence"], "err", r["err_bytes"], flush=True)
