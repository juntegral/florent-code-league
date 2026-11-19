"""Example dissection (docs/operations-v1.md K3): bots/v1 (side B) against the rush probe (RUSH_K=6) on dev/gen_my_16x16.
Plays seeds 300..335 (--tle 10, 4 processes), splits them by outcome (v1 wins = reference games, the first three v1 losses = targets),
runs tools/replay/dissect.py on them, and writes example_games.txt, example_report.md and example_dissection.json here.
Run from the repo root: FLORENT_SCRATCH=<folder outside the repo> python3 -I experiments/2026-11-19-replay/example.py
Games are not deterministic: another run gives other outcomes; the written files list the run they come from."""
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import matchrun  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
games = [dict(a="bots/_probe/rush.py", b="bots/v1", map="dev/gen_my_16x16", seed=300 + i, env={"RUSH_K": "6"}) for i in range(36)]
runs = matchrun.run_games(games, procs=4)
lines = ["# v1 (side B) vs bots/_probe/rush.py (side A, RUSH_K=6) on maps/dev/gen_my_16x16.map26, seeds 300..335, --tle 10",
         "# seed result win_condition rounds v1_core_hp_min v1_first_heal_round v1_heals rush_units_lost"]
wins, losses = [], []
for r in runs:
    D = decode.decode(r["replay"])
    res = D["result"]
    ev = D["events"]
    heals = [e[0] for e in ev if e[1] == "heal" and e[3] == "B"]
    hpmin = min(x["B"]["core_hp"] for x in D["rounds"])
    out = "win" if res["winner"] == "B" else "loss"
    (wins if out == "win" else losses).append(r["replay"])
    lines.append("%d %s %s %d %d %s %d %s" % (r["game"]["seed"], out, res["win_condition"], res["turns"], hpmin,
                                             heals[0] if heals else "-", len(heals), json.dumps(res["lost"]["A"])))
lines.append("SUMMARY games=%d v1_wins=%d v1_losses=%d" % (len(runs), len(wins), len(losses)))
open(os.path.join(HERE, "example_games.txt"), "w").write("\n".join(lines) + "\n")
out_dir = os.path.join(matchrun.SCRATCH, "example_out")
cmd = [sys.executable, "-I", os.path.join(ROOT, "tools", "replay", "dissect.py"), "--us", "B", "--out-dir", out_dir]
for t in losses[:3]:
    cmd += ["--target", t]
for w in wins:
    cmd += ["--ref", w]
print(subprocess.run(cmd, capture_output=True, text=True, cwd=ROOT).stdout.strip())
for fn, dst in (("report.md", "example_report.md"), ("dissection.json", "example_dissection.json")):
    s = open(os.path.join(out_dir, fn)).read().replace(matchrun.SCRATCH, "<scratch>")
    open(os.path.join(HERE, dst), "w").write(s)
print("\n".join(lines[-3:]))
