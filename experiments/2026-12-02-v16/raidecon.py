"""Income during the first raid and the defenders' arrival, OUR seat, from a tempo_lag.py `local` jsonl and its run
folder: the first intrusion (tempo_lag `intr`: an enemy builder ending rounds within Chebyshev 4 of our harvester or
core for 2+ rounds) -> our titanium collected from r0 to r0 + 50, and the first hostile answer (attack or turret build
within 3 of the intruder, tempo_lag `host`) lag.
  python3 -I experiments/2026-12-02-tempo-lag/tempo_lag.py local OUT.jsonl RUN_DIR
  python3 -I experiments/2026-12-02-v16/raidecon.py OUT.jsonl RUN_DIR"""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

inc, host, none = [], [], 0
for line in open(sys.argv[1]):
    g = json.loads(line)
    us = g["us"]
    intr = [i for i in g["sides"][us].get("intr", []) if i.get("dur", 0) >= 2]
    if not intr:
        continue
    i0 = min(intr, key=lambda i: i["r0"])
    r0 = i0["r0"]
    dd = decode.decode(os.path.join(sys.argv[2], g["gid"] + ".r26"))
    R = dd["rounds"]
    if r0 + 50 >= len(R):
        continue
    inc.append(R[r0 + 50][us]["titanium_collected"] - R[r0][us]["titanium_collected"])
    if i0.get("host") is None:
        none += 1
    else:
        host.append(i0["host"])
print("first raids %d: Ti collected r0..r0+50 median %s mean %.0f; hostile answer lag median %s (n=%d), none %d" % (
    len(inc), statistics.median(inc) if inc else "-", statistics.mean(inc) if inc else 0,
    statistics.median(host) if host else "-", len(host), none))
