#!/usr/bin/env python3
"""Review of docs/selection-argument-8.md 3.2 step 4 (가): does `branch.py puppet ... --until 0 --real BOT` reproduce a
game the way our real bot played it from round 0? Local only, nothing is sent to the server.

For each (map, seed): play the base SHIP3D + MARK (a scratch copy of bots/v15, main.py = as_cfg(SHIP3D, MARK), the
5.1 recipe) as seat B against a probe in seat A and keep the replay as the stand-in for "the server game". Then build the
probe's puppet from that replay (branch.build_script / write_puppet, record mode) and replay the game two ways:
  warm   our seat = the base bot's main.py itself from round 0 (experiments/2026-11-20-branch-feasibility "warm")
  until0 our seat = branch.write_puppet(script, "B", until=0, real=<base copy>), the command named in 3.2 4 (가)
and print branch.fidelity(stand-in, replay). Rounds are 0-indexed (docs/florent-docs.md:1462).
  python3 -I experiments/2026-11-25-selection-8/review_until0.py SCRATCH_DIR
Standard library only (the engine is the repo's .venv fcode)."""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
CASES = [("dovre", 7, "bots/_probe/spike_raider.py"), ("fano", 3, "bots/_probe/spike_harvester.py")]
MAIN = ("from botcore import make_player\nfrom params import as_cfg\nfrom entries import *  # noqa: F401,F403\n\n"
        "_Base = make_player(as_cfg(SHIP3D, MARK))\n\n\nclass Player(_Base):\n    pass\n")


def run(a, b, mp, seed, rp):
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed), "--tle", "0", "--json", "--mark", "0",
           "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    print("$ fcode " + " ".join(x.replace(ROOT + "/", "") for x in cmd[1:]))
    if p.returncode:
        print("EXIT %d" % p.returncode)
    return p.returncode


def main():
    sp = os.path.abspath(sys.argv[1])
    base = os.path.join(sp, "base")
    if os.path.isdir(base):
        shutil.rmtree(base)
    os.makedirs(base)
    v15 = os.path.join(ROOT, "bots", "v15")
    for f in os.listdir(v15):
        if f.endswith(".py") and not f.startswith("main") and f != "diag_placebo.py":
            shutil.copy(os.path.join(v15, f), base)
    with open(os.path.join(base, "main.py"), "w") as fh:
        fh.write(MAIN)
    for mp, seed, probe in CASES:
        tag = "%s_s%d" % (mp, seed)
        orig = os.path.join(sp, tag + "_orig.replay26")
        run(probe, os.path.join(base, "main.py"), mp, seed, orig)
        sc = branch.build_script(orig, mp, None, check_holdout=False)
        opp = branch.write_puppet(sc, "A", os.path.join(sp, tag + "_oppA"))
        cold = branch.write_puppet(sc, "B", os.path.join(sp, tag + "_until0B"), until=0, real=base)
        for how, bot in (("warm", os.path.join(base, "main.py")), ("until0", os.path.join(cold, "main.py"))):
            rp = os.path.join(sp, "%s_%s.replay26" % (tag, how))
            run(os.path.join(opp, "main.py"), bot, mp, seed, rp)
            f = branch.fidelity(orig, rp)
            print("%-9s %-6s first_divergence %-5s stand-in %s/%s at %s | replay %s/%s at %s | first diff %s" % (
                tag, how, f["first_divergence"], f["result_server"]["winner"], f["result_server"]["win_condition"],
                f["result_server"]["turns"], f["result_local"]["winner"], f["result_local"]["win_condition"],
                f["result_local"]["turns"], (f["diff"] or ["-"])[0][:160]))


if __name__ == "__main__":
    main()
