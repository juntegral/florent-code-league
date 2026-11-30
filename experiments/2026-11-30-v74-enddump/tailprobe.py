#!/usr/bin/env python3
"""Race-tail probe for end.dump (docs/build-v74-endgame-harvesters-2026-11-30.md): copies BOTDIR once per variant, appends
the variant's edits of race_sched_data.SCHEDS to the copy's race_sched_data.py, and plays it on varanger against OPP
(seat A: core (2,2)) with --tle 10; prints collected Ti / stock / harvesters (from the replay) of both sides.
  python3 -I experiments/2026-11-30-v74-enddump/tailprobe.py BOTDIR OPPDIR OUTDIR MAP SEAT [VARIANT ...]"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps/"
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
bot, opp, out, m, seat = sys.argv[1:6]
names = sys.argv[6:]
os.makedirs(out, exist_ok=True)
VAR = {
    # varanger seat A, builder 4: the r983 pulse dropped, alive to r1000
    "v_nodie": "s=SCHEDS['varanger'][(2,2)]; s['ops'][4]=s['ops'][4][:-1]; s['deaths'][4]=None",
    # TF seat-B tail (puppet tf_varanger_A): builder 4 pulses to r970, once at r975, alive to r1000
    "v_tfb": "s=SCHEDS['varanger'][(2,2)]; s['ops'][4]=s['ops'][4][:-2]+[('p',921,970,8,1),('p',975,975,8,1)]; s['deaths'][4]=None",
    "v_tfb_die": "s=SCHEDS['varanger'][(2,2)]; s['ops'][4]=s['ops'][4][:-2]+[('p',921,970,8,1),('p',975,975,8,1)]; s['deaths'][4]=976",
    "base": "",
}


def run(name):
    d = os.path.join(out, "bot_" + name)
    if os.path.exists(d):
        shutil.rmtree(d)
    shutil.copytree(bot, d)
    with open(os.path.join(d, "race_sched_data.py"), "a") as f:
        f.write("\n" + VAR.get(name, name if "=" in name else "") + "\n")
    rep = os.path.join(out, "%s_%s.replay26" % (m, name.replace("/", "_")[:20]))
    a, b = (d, opp) if seat == "A" else (opp, d)
    p = subprocess.run([FCODE, "run", a, b, MAPS + m + ".map26", "--seed", "1", "--tle", "10", "--json", "--replay", rep],
                       capture_output=True, text=True)
    r = json.loads(p.stdout)
    dj = rep + ".json"
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/replay/decode.py"), rep, "--out", dj], capture_output=True)
    last = json.load(open(dj))["rounds"][-1]
    us, th = (("a", "A"), ("b", "B")) if seat == "A" else (("b", "B"), ("a", "A"))
    return "%-10s %s %-18s coll %d/%d stock %d/%d harv %d/%d" % (
        name[:10], "us" if r["winner"] == seat else "them", r["win_condition"], r[us[0] + "_titanium_collected"],
        r[th[0] + "_titanium_collected"], r[us[0] + "_titanium"], r[th[0] + "_titanium"],
        last[us[1]]["kinds"].get("harvester", 0), last[th[1]]["kinds"].get("harvester", 0))


with ThreadPoolExecutor(4) as ex:
    for line in ex.map(run, names):
        print(line)
