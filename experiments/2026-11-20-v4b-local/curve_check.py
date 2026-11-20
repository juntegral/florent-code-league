#!/usr/bin/env python3
"""Does bots/v4b reproduce the observed oresund curve? Plays v4b against bots/starter in both seats (seed 1) and
compares its titanium collected, round by round, with Coreflood's in the source replay (seat B; seat A is the mirror),
and reports the final harvesters and stored titanium of both, and of WER's 25,070 game.
  python3 -I experiments/2026-11-20-v4b-local/curve_check.py REPLAY_DIR"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

RD = sys.argv[1]
src = decode.decode(os.path.join(RD, "581c6773-b245-4c93-96f8-bd4c9695198c_game_1.replay26"))
wer = decode.decode(os.path.join(RD, "f01739e7-b4c2-4c3e-8b52-317b1e404e0f_game_2.replay26"))
ref = [r["B"]["titanium_collected"] for r in src["rounds"]]
for name, d, t in (("Coreflood 581c6773 g1", src, "B"), ("WER f01739e7 g2", wer, "A")):
    l = d["rounds"][-1][t]
    print("%s seat %s: collected %d, harvesters %d, stored Ti %d" % (name, t, l["titanium_collected"], l["kinds"].get("harvester", 0),
                                                                   l["titanium"]))
for seat in "AB":
    a, b = ("bots/v4b/c_report.py", "bots/starter") if seat == "A" else ("bots/starter", "bots/v4b/c_report.py")
    with tempfile.TemporaryDirectory() as tmp:
        rp = os.path.join(tmp, "r.replay26")
        cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/oresund.map26", "--seed", "1", "--tle", "10",
               "--json", "--mark", "0", "--replay", rp]
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print("$ fcode " + " ".join(cmd[2:-2]) + " --replay <tmp>")
        if p.returncode:
            print("EXIT %d" % p.returncode)
            continue
        out = decode.decode(rp)
    mine = [r[seat]["titanium_collected"] for r in out["rounds"]]
    diff = [r for r in range(len(ref)) if mine[r] != ref[r]]
    l = out["rounds"][-1][seat]
    print("  v4b seat %s: collected %d, harvesters %d, stored Ti %d; rounds whose collected differs from Coreflood's: %d %s" % (
        seat, l["titanium_collected"], l["kinds"].get("harvester", 0), l["titanium"], len(diff), diff[:8]))
