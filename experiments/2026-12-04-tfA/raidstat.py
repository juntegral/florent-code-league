"""Our raid on the enemy half per server replay: per 100-round window our spikes / launchers / mines placed on the enemy
half (closer to their core than to ours), our heals there, our builders' attacks, and the enemy core HP at the window
end; plus the first builder (spawned r0, the raider) build actions and heals.
  python3 -I raidstat.py REPLAY..."""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D  # noqa: E402

for p in sys.argv[1:]:
    nm = os.path.basename(p)[:-4]
    us = nm.split("_")[-1]
    th = "B" if us == "A" else "A"
    d = D.decode(p)
    cores = {c["team"]: c["pos"] for c in d["header"]["cores"]}
    (ox, oy), (ex, ey) = cores[us], cores[th]

    def far(x, y):
        return max(abs(x - ex), abs(y - ey)) < max(abs(x - ox), abs(y - oy))
    ev, R = d["events"], d["rounds"]
    raider = next(e[2] for e in ev if e[1] == "place" and e[3] == us and e[4] == "builder_bot")
    print("== %s %s %s turns %d" % (nm, "W" if d["result"]["winner"] == us else "L", d["result"]["win_condition"], d["result"]["turns"]))
    for lo in range(0, min(len(R) - 1, 600), 100):
        hi = min(lo + 100, len(R) - 1)
        c = Counter()
        for e in ev:
            if not (lo <= e[0] < hi):
                continue
            if e[1] == "place" and e[3] == us and e[4] in ("spike", "launcher", "mine", "barrier") and far(e[5], e[6]):
                c[e[4][:4]] += 1
            elif e[1] == "heal" and e[3] == us and far(e[6], e[7]):
                c["heal"] += 1
            elif e[1] == "attack" and e[3] == us:
                c["atk"] += 1
            if e[1] == "build_action" and e[2] == raider:
                c["R.build"] += 1
            elif e[1] == "heal" and e[2] == raider:
                c["R.heal"] += 1
        print("  r%3d-%3d %s | enemy core hp %d" % (lo, hi, " ".join("%s%d" % kv for kv in sorted(c.items())), R[hi][th]["core_hp"]))
