#!/usr/bin/env python3
"""Opening and end-game counts on an economy map for the metrics of docs/strategy-v4.md C1 (8th harvester round,
round from which one builder is left, rounds without a rebuild after the first pulse, harvesters and stored Ti at the
end, titanium collected). Runs the games itself (replays in a temporary folder).
  python3 -I experiments/2026-11-20-v4a-local/eco_stats.py BOT OPPONENT MAP SEED"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

bot, opp, mp, seed = sys.argv[1:5]
for seat in "AB":
    a, b = (bot, opp) if seat == "A" else (opp, bot)
    with tempfile.TemporaryDirectory() as tmp:
        rp = os.path.join(tmp, "r.replay26")
        cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % mp, "--seed", seed, "--tle", "10",
               "--json", "--mark", "0", "--replay", rp]
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print("$ fcode " + " ".join(cmd[2:-2]) + " --replay <tmp>")
        if p.returncode != 0:
            print("EXIT %d" % p.returncode)
            continue
        out = decode.decode(rp, with_entities=True)
    t = seat
    pl = sorted(e[0] for e in out["events"] if e[1] == "place" and e[3] == t and e[4] == "harvester")
    rounds = out["rounds"]
    b1 = next((r["r"] for r in rounds if r["r"] > 5 and r[t]["kinds"].get("builder_bot", 0) <= 1), None)
    pulses = set(pl[8:])
    fp = min(pulses) if pulses else None
    gaps = [r for r in range(fp or 999, 1000) if r not in pulses]
    last = rounds[-1][t]
    print("  seat %s: first 8 harvesters at %s; one builder from r%s; first rebuild r%s; rounds without a rebuild after it "
          "%d %s; harvesters at the end %d; stored Ti %d; titanium collected %d" % (
              t, pl[:8], b1, fp, len(gaps), gaps[-12:], last["kinds"].get("harvester", 0), last["titanium"],
              last["titanium_collected"]))
