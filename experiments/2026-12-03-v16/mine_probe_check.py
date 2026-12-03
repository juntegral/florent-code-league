"""Hidden enemy mine detection (builder.probe_mines, 2026-12-03): each 'MINE.seen x y' DL mark is checked against the
enemy's mines in the replay ('place' of kind mine by the other team, still standing at that round). Also counts our
builders killed by enemy mines ('mine' events) and our 'MINE.hit' marks / enemy mines removed by our hits.
  python3 -I mine_probe_check.py OUT_DIR [OUT_DIR...]   (local run_set folders: <map>_<seat>_<opp>_<seed>.r26)"""
import collections
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402
from render import Game  # noqa: E402

tot = collections.Counter()
for d in sys.argv[1:]:
    for p in sorted(glob.glob(os.path.join(d, "*.r26"))):
        us = os.path.basename(p).split("_")[1]
        if us not in "AB":
            continue
        g = Game(p)
        n = len(g.d["rounds"])
        place, gone = {}, {}
        for e in g.d["events"]:
            if e[1] == "place":
                place[e[2]] = e
            elif e[1] == "remove":
                gone[e[2]] = e[0]
        emines = [(q[5], q[6], q[0], gone.get(q[2], n)) for q in place.values() if q[4] == "mine" and q[3] != us]
        # 'mine' event: [r, 'mine', mine_id, victim_id, x, y]
        deaths = [e for e in g.d["events"] if e[1] == "mine" and any(q[2] == e[2] and q[3] != us for q in place.values())]
        tot["enemy_mines"] += len(emines)
        tot["our_mine_deaths"] += len(deaths)
        ov = decode.overlays(p)
        seen = set()
        for r, uid, text in ov["stdout"]:
            if str(ov["team"].get(uid)).upper()[-1:] != us:
                continue
            for ln in text.splitlines():
                f = ln.split()
                if len(f) < 7 or f[0] != "DL" or f[3] not in ("MINE.seen", "MINE.hit"):
                    continue
                rr, x, y = int(f[1]), int(f[5]), int(f[6])
                real = any(mx == x and my == y and r0 <= rr <= r1 for mx, my, r0, r1 in emines)
                tag = f[3]
                tot[tag + (".true" if real else ".false")] += 1
                if tag == "MINE.seen" and not real and len(seen) < 400:
                    seen.add((os.path.basename(p), rr, x, y))
        for s in sorted(seen)[:3]:
            print("false?", *s)
for k in sorted(tot):
    print(k, tot[k])
