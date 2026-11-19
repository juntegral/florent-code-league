"""M5: rule checks the design depends on and the doc leaves open, on dev_open12 with scripted bots.

bots/_probe/lab.py, scenario by environment variable LAB. Output: the bots' LAB lines.
  chain  A: harvester at (1,6) + 3 conveyors into the core.  B: the mirror image, and from round
         200 a barrier on a second side of its harvester.  A's second bot hits B's core from
         round 60; B's second bot heals its core from round 150.
         Settles: when passive income arrives; whether delivered titanium counts as "collected"
         and passive does not; delivery rate of a chain; whether a second (non-accepting)
         neighbour halves a harvester's delivery; bot attack and heal on a core.
  steal  B builds the chain. A puts its own conveyor on another side of B's harvester (round 100),
         watches it, destroys it (round 160), then hits B's harvester (round 200) and a conveyor.
         Settles: does an enemy conveyor next to a harvester take half its output; does destroying
         a loaded conveyor pay its owner; bot attack on harvester and conveyor.
  misc   A: barrier on an ore tile; a mine on an empty tile and on a conveyor tile; two bots write
         the same store slot in the same round (111 by the earlier-spawned bot, 222 by the later);
         u32 bounds of a slot; is the own core tile passable. B: a bot walks onto A's mine.
Run: python3 experiments/2026-11-19-env/m5_rules.py > experiments/2026-11-19-env/m5_rules.txt
"""
import json
from _lib import run_one

for lab in ("chain", "steal", "misc"):
    r = run_one("bots/_probe/lab.py", "bots/_probe/lab.py", "dev_open12", 1, tle=10, env={"LAB": lab})
    print(f"## LAB={lab}")
    print(f"$ LAB={lab} " + r["cmd"])
    for ln in r.get("lab", []):
        print("LAB " + ln)
    print(json.dumps(r["result"]) + f"   # wall {r['wall_s']} s")
    if r["exit"] != 0 or r.get("tracebacks"):
        print(f"EXIT {r['exit']} tracebacks={r.get('tracebacks', 0)} {r.get('stderr', '')!r}")
