"""Collect the SUMMARY lines of every measurement in this folder into record.json.
Run: python3 experiments/2026-11-19-env/make_record.py
"""
import glob
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WHAT = {
    "m0_check_probe": "probe bot wraps an unchanged copy of the starter (run on demand; prints sha256)",
    "m1_walltime": "wall time of one starter-vs-starter game, 1 and 4 processes",
    "m2_determinism": "same map and seed repeated: starter vs seeded copy, --tle 10 vs 0",
    "m3_side_bias": "A/B side bias of starter-vs-starter on the first 3 maps, 24 seeds",
    "m4_cpu": "CPU per unit turn of the starter (probe copy), interruptions",
    "m5_rules": "rule checks with scripted bots (chain, steal, misc)",
    "m6_rush": "builder-bot-only core rush vs the starter",
    "m7_seed_effect": "effect of --seed on games between deterministic bots",
    "m8_pairs": "pair noise, pairs needed, compute time (arithmetic)",
    "m9_new_maps": "the 26 generated maps load, play, and match the generator manifest",
    "m10_side_bias_gen": "side bias of starter-vs-starter on the 26 generated maps",
    "m11_map_split": "select / confirm / score split of the 29 dev maps",
    "m12_api_cost": "CPU cost of sensing calls and of a full-grid search",
    "m13_sandbox": "bot runtime: no shared state between units, first run after spawn, ids per seed, time-limit interruption, validator",
}
rec = {"date": "2026-11-19", "fcode_version": subprocess.run([os.path.join(ROOT, ".venv/bin/fcode"), "--version"],
                                                               capture_output=True, text=True).stdout.strip(),
       "machine": {"cpus": os.cpu_count()}, "replays_kept": False, "measurements": {}}
exit_lines = 0
for name, what in WHAT.items():
    txt = os.path.join(HERE, name + ".txt")
    e = {"what": what, "script": f"experiments/2026-11-19-env/{name}.py", "output": None, "summary": []}
    if os.path.exists(txt):
        e["output"] = f"experiments/2026-11-19-env/{name}.txt"
        lines = open(txt).read().splitlines()
        e["summary"] = [ln for ln in lines if ln.startswith("SUMMARY")]
        e["commands_recorded"] = sum(1 for ln in lines if ln.startswith("$ "))
        e["exit_lines"] = sum(1 for ln in lines if ln.startswith("EXIT"))
        exit_lines += e["exit_lines"]
    rec["measurements"][name] = e
rec["exit_lines_total"] = exit_lines
rec["notes"] = [
    "m1_walltime.txt is the second run of the script; the first run's output was overwritten when the script was rerun "
    "after _lib.py stopped printing the replay path. The first run's 4-process means were higher (not kept).",
    "m5_rules.txt is the run after the misc scenario was added and logging was trimmed; chain and steal results are from this run.",
    "Map-level measurements (m3, m9, m10) used the starter bot only; no candidate bot has been measured on any map yet.",
]
json.dump(rec, open(os.path.join(HERE, "record.json"), "w"), indent=1)
print("record.json written; measurements:", len(rec["measurements"]), "EXIT lines:", exit_lines)
