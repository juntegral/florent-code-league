"""How our raider dies (raid domain): for each game in a run_set.py output, the raider (the builder that wrote the first
RAID.pick), its death round and the damage it took by source in the 12 rounds before (mine / spike / sentinel / gunner /
other), and what it was doing (its last DL tag).
  python3 -I experiments/2026-12-02-v16/raiddeath.py OUT_DIR"""
import glob
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

tot = Counter()
n = dead = 0
for p in sorted(glob.glob(os.path.join(sys.argv[1], "*.r26"))):
    name = os.path.basename(p)[:-4]
    seat = name.split("_")[-3]
    d = decode.decode(p)
    ov = decode.overlays(p)
    raider = None
    last = {}
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
            continue
        for ln in text.splitlines():
            q = ln.split()
            if len(q) > 3 and q[0] == "DL":
                if raider is None and q[3] == "RAID.pick":
                    raider = int(q[2])
                last[int(q[2])] = (int(q[1]), q[3], q[4] if len(q) > 4 else "")
    if raider is None:
        continue
    n += 1
    died = None
    pos = None
    for e in d["events"]:
        if e[1] == "remove" and e[4] == "builder_bot" and e[2] == raider:
            died, pos = e[0], (e[5], e[6])
            break
    if died is None:
        continue
    dead += 1
    src = Counter()
    for e in d["events"]:
        if died - 12 <= e[0] <= died:
            if e[1] == "mine" and e[3] == raider:
                src["mine"] += 40
            elif e[1] == "fire" and e[2] != seat and (e[6], e[7]) == pos:
                src[e[3]] += 1
    # the fire rows give shooter kind and target tile; damage rows give the victim
    dmg = sum(-e[7] for e in d["events"] if e[1] == "damage" and e[2] == raider and died - 12 <= e[0] <= died)
    cause = "mine" if src.get("mine") else (src.most_common(1)[0][0] if src else "builder/other")
    tot[cause] += 1
    print("%-34s died r%d at %s cause=%s dmg12=%d last=%s" % (name, died, pos, cause, dmg, last.get(raider)))
print("raiders %d dead %d causes %s" % (n, dead, dict(tot)))
