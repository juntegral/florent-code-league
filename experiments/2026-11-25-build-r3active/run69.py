"""Acting R3, the 69 reproducing v15 server games (argument 8 base1/base5; experiments/2026-11-25-arg9-baserepro/repro.txt):
play each against the record puppet of the opponent (branch.build_script + write_puppet mode record), our seat as on the
server, the game's mapSeed, --tle 10, with the upload-shaped R3 folder (mkfolders.py r3a: SHIP3D + RELAY + MARK,
cpu.soft_us 5000 as uploaded), then branch.fidelity(server, local). Method as experiments/2026-11-25-build-r3shadow/run69.py.
Once R3 changes what a unit does (a held reopen or a fire) the game leaves the server record; the puppet keeps playing the
record, so after that point these games are firing / scene checks only (no counterfactual).
Held-out games are refused by common.load()'s holdout check before decoding; the forbidden maps are asserted out.
  python3 -I experiments/2026-11-25-build-r3active/run69.py --bot DIR --tag r3a [--jobs 2] [--redo gid_prefix ...]
Writes runs_<tag>/<gid>.json (command, exit, fidelity, the first R3 change round, our max exec us per unit turn);
stderr (R3S lines) and local replays stay in scratch (r3active/work/<gid>/)."""
import json, multiprocessing as mp, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa: E402
import branch  # noqa: E402

SCR = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/r3active"
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
WORK = os.path.join(SCR, "work")
EXCLUDE70 = "8b59d180-7c76-4f8a-82d4-b423eafff352_game_4"   # not reproduced by the base (baserepro r680): the 70th game
A = sys.argv[1:]
BOT = os.path.abspath(A[A.index("--bot") + 1])
TAG = A[A.index("--tag") + 1]
OUT = os.path.join(HERE, "runs_" + TAG)


def games():
    gs, _ = common.load()
    out = []
    for g in gs:
        if g["arm"] not in ("base1", "base5"):
            continue
        assert g["map"] not in common.FORBID
        if g["holdout"]:
            print("refused holdout", g["gid"][:8], flush=True)
            continue
        if g["gid"] == EXCLUDE70:
            continue
        out.append(g)
    return out


def one(g):
    work = os.path.join(WORK, g["gid"])
    os.makedirs(work, exist_ok=True)
    sc = branch.build_script(g["path"], g["map"], g["team_id"])
    pup = branch.write_puppet(sc, g["opp_side"], os.path.join(work, "opp"), mode="record")
    a, b = (BOT, pup) if g["seat"] == "A" else (pup, BOT)
    loc = os.path.join(work, TAG + ".replay26")
    cmd = [common.FCODE, "run", a, b, "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10", "--json", "--replay", loc]
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    open(os.path.join(work, TAG + ".err"), "w").write(p.stderr)
    r = {"gid": g["gid"], "team": g["team"], "map": g["map"], "seat": g["seat"], "arm": g["arm"], "exit": p.returncode,
         "cmd": " ".join(cmd).replace(SCR, "$SCR").replace(common.ROOT + "/", "")}
    if p.returncode:
        print("EXIT %d fcode run %s" % (p.returncode, g["gid"]), flush=True)
        r["fidelity_first_divergence"] = "run failed"
    else:
        fid = branch.fidelity(g["path"], loc)
        r["fidelity_first_divergence"] = fid["first_divergence"]
        r["diff"] = (fid["diff"] or [])[:3]
    r["tracebacks"] = sum(1 for ln in p.stderr.splitlines() if "Traceback" in ln)
    r["r3s_lines"] = sum(1 for ln in p.stderr.splitlines() if ln.startswith("R3S "))
    r["v3err"] = [ln for ln in p.stderr.splitlines() if ln.startswith("V3ERR")][:5]   # only with debug.report (r3arep)
    ch = [int(ln.split()[1][1:]) for ln in p.stderr.splitlines() if ln.startswith("R3S ") and
          (" act " in ln or " reopen-held " in ln)]
    r["first_r3_change"] = min(ch) if ch else None
    if os.path.exists(loc):
        res = decode.decode(loc)["result"]
        r["max_exec_us_ours"] = res["max_exec_us"][g["seat"]]
        r["tle_turns"] = res["tle_turns"]
    json.dump(r, open(os.path.join(OUT, g["gid"] + ".json"), "w"), indent=1)
    return r


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    redo = A[A.index("--redo") + 1:] if "--redo" in A else []

    def todo(g):
        if any(g["gid"].startswith(x) for x in redo):
            return True
        return not os.path.isfile(os.path.join(OUT, g["gid"] + ".json"))
    gs = [g for g in games() if todo(g)]
    print("$ python3 -I experiments/2026-11-25-build-r3active/run69.py %s (%d games to run)" % (" ".join(A).replace(SCR, "$SCR"), len(gs)), flush=True)
    jobs = int(A[A.index("--jobs") + 1]) if "--jobs" in A else 2
    with mp.Pool(jobs) as pool:
        for r in pool.imap_unordered(one, gs):
            print(r["gid"][:8], r["gid"][-6:], r["team"][:12], r["map"], "seat", r["seat"], r["arm"], "exit", r["exit"],
                  "fidelity_first_divergence", r["fidelity_first_divergence"], "first_r3_change", r["first_r3_change"], "tb", r["tracebacks"], "r3s", r["r3s_lines"], "max_us", r.get("max_exec_us_ours"), flush=True)
