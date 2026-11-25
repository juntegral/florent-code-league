#!/usr/bin/env python3
"""Review of docs/selection-argument-8.md 5.1: the upload entries run cpu.soft_us at its default (5000 us, half 2500 for
sweeps and spike checks: bots/v15/params.py:106), while every local equality and "on" test of the switches fixed it at
10^9 (experiments/2026-11-25-hyp-build/README.md:15, mkbots.py). Does the time branch change play locally?
For each case the same entry is played twice with the same seed: soft default (the upload recipe of 5.1) and soft 10^9
(the tested recipe), and branch.fidelity names the first round where the two replays differ. Local only.
  python3 -I experiments/2026-11-25-selection-8/review_soft.py SCRATCH_DIR
Machine timing is not the server's, so a "same" here does not show the server is the same; a difference shows the
branch is live. Standard library only."""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402

FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
ENTRY = ("from botcore import make_player\nfrom params import as_cfg\nfrom entries import *  # noqa: F401,F403\n\n"
         "_Base = make_player(as_cfg(%s))\n\n\nclass Player(_Base):\n    pass\n")
ARMS = {"risk": "SHIP3D, RISK, MARK", "base": "SHIP3D, MARK"}
CASES = [("bank/b10_rot_30x20", 1, "bots/_probe/spike_mine.py", "A"), ("fano", 1, "bots/_probe/spike_raider.py", "B"),
         ("hallands", 1, "bots/_probe/spike_raider.py", "B")]


def folder(sp, name, sets):
    d = os.path.join(sp, name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    v15 = os.path.join(ROOT, "bots", "v15")
    for f in os.listdir(v15):
        if f.endswith(".py") and not f.startswith("main") and f != "diag_placebo.py":
            shutil.copy(os.path.join(v15, f), d)
    with open(os.path.join(d, "main.py"), "w") as fh:
        fh.write(ENTRY % sets)
    return os.path.join(d, "main.py")


def run(a, b, mp, seed, rp):
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed), "--tle", "0", "--json", "--mark", "0",
           "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    print("$ fcode " + " ".join(x.replace(ROOT + "/", "") for x in cmd[1:]))
    if p.returncode:
        print("EXIT %d" % p.returncode)


def main():
    sp = os.path.abspath(sys.argv[1])
    for arm, sets in ARMS.items():
        dflt = folder(sp, arm + "_soft_default", sets)
        big = folder(sp, arm + "_soft_1e9", sets + ', {"cpu.soft_us": 10 ** 9}')
        for mp, seed, probe, seat in CASES:
            reps = []
            for tag, bot in (("default", dflt), ("1e9", big)):
                rp = os.path.join(sp, "%s_%s_%s_%s.replay26" % (arm, mp.replace("/", "_"), seat, tag))
                a, b = (bot, probe) if seat == "A" else (probe, bot)
                run(a, b, mp, seed, rp)
                reps.append(rp)
            f = branch.fidelity(reps[0], reps[1])
            print("%-5s %-20s seat %s soft default vs 1e9: first_divergence %-5s results %s/%s vs %s/%s | %s" % (
                arm, mp, seat, f["first_divergence"], f["result_server"]["winner"], f["result_server"]["turns"],
                f["result_local"]["winner"], f["result_local"]["turns"], (f["diff"] or ["-"])[0][:140]))


if __name__ == "__main__":
    main()
