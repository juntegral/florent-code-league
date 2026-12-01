"""v91: switch fires per local replay — our 'DL land.intercept spike' / 'go' lines and land.mines lines on the claim
tiles, and how the intercept spikes did: enemy builders that died within Chebyshev 1 of one of those spikes within 20
rounds of its build, winner and end.
  python3 -I cnt91.py REPLAY ...   (our team = the one whose stdout carries the marks)"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

CLAIM = {(18, 9), (17, 10), (22, 7), (23, 5), (22, 5)}
tot = {"spike": 0, "go": 0, "claim": 0, "kills": 0, "games": 0, "fired": 0}
for f in sys.argv[1:]:
    d = decode.decode(f, with_entities=True)
    sp, go, cl = [], 0, 0
    team = None
    for e in d["events"]:
        if e[1] != "stdout":
            continue
        for ln in e[5].splitlines():
            if ln.startswith("DL land.intercept spike"):
                m = re.search(r"at=(\d+),(\d+)", ln)
                sp.append((e[0], int(m.group(1)), int(m.group(2))))
                team = e[3]
            elif ln.startswith("DL land.intercept go"):
                go += 1
                team = e[3]
            elif ln.startswith("DL land.mines mine"):
                m = re.search(r"at=(\d+),(\d+)", ln)
                if m and (int(m.group(1)), int(m.group(2))) in CLAIM:
                    cl += 1
    kills = 0
    if team:
        th = "B" if team == "A" else "A"
        for e in d["lifetimes"]:
            if e["team"] == th and e["kind"] == "builder_bot" and e["died"] is not None:
                x, y = e.get("last_x", e["x"]), e.get("last_y", e["y"])
                if any(r <= e["died"] <= r + 20 and max(abs(x - a), abs(y - b)) <= 1 for (r, a, b) in sp):
                    kills += 1
    tot["games"] += 1
    tot["fired"] += 1 if sp else 0
    tot["spike"] += len(sp)
    tot["go"] += go
    tot["claim"] += cl
    tot["kills"] += kills
    print("%-48s win %s %s r%d | icpt spikes %d (first %s) go %d | foe builders killed by them %d | claim mines %d" % (
        os.path.basename(f)[:48], d["result"]["winner"], d["result"]["win_condition"], d["result"]["turns"], len(sp),
        sp[0] if sp else "-", go, kills, cl))
print("total", tot)
