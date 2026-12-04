"""H9 local check: enemy spikes whose 8 tiles touch an inlet tile of our core (the 8 tiles orthogonally beside the 2x2
core) or a core tile; our side spike (ours placed at Chebyshev 1 during its life) and its delay; and every
DEF.inletspike mark checked against the replay (an enemy spike alive on that tile that round, touching an inlet / the
core). Local run_set replays: <map>_<ourseat>_<opp>_<seed>.r26.
  python3 -I experiments/2026-12-04-h9/delay.py DIR [DIR...]"""
import collections
import glob
import os
import re
import statistics as st
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
from decode import decode, overlays  # noqa: E402

MK = re.compile(r"DL (\d+) (\d+) DEF\.inletspike @\S+ \((\d+), (\d+)\) pick=1 was=(\d+) held=(\S+)")
for D in sys.argv[1:]:
    life = collections.defaultdict(list)
    side = collections.defaultdict(list)
    marks = collections.Counter()
    held = collections.Counter()
    for p in sorted(glob.glob(os.path.join(D, "*.r26"))):
        T = os.path.basename(p)[:-4].split("_")[-3]
        E = "B" if T == "A" else "A"
        d = decode(p)
        ev = d["events"]
        n = len(d["rounds"])
        res = d["result"]
        cx, cy = [c for c in d["header"]["cores"] if c["team"] == T][0]["pos"]
        foot = {(cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1)}
        inl = {(x + dx, y + dy) for x, y in foot for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - foot
        ring = inl | foot

        def hits(x, y):
            return any(max(abs(x - a), abs(y - b)) <= 1 and (x, y) != (a, b) for a, b in ring)
        ours = [(e[0], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == T and e[4] == "spike"]
        w = "W" if res["winner"] == T else "L"
        cur = {}
        done = []
        for e in ev:
            if e[1] == "place" and e[3] == E and e[4] == "spike" and hits(e[5], e[6]):
                cur[e[2]] = (e[0], e[5], e[6])
            if e[1] == "remove" and e[2] in cur:
                r0, x, y = cur.pop(e[2])
                done.append((r0, e[0], x, y))
        done += [(r0, n, x, y) for (r0, x, y) in cur.values()]
        for r0, r1, x, y in done:
            life[w].append(r1 - r0)
            sb = [r for r, a, b in ours if r0 <= r <= r1 and max(abs(a - x), abs(b - y)) == 1]
            side[w].append(sb[0] - r0 if sb else None)
        o = overlays(p)
        for r, uid, txt in o["stdout"]:
            if o["team"].get(uid) != T:
                continue
            for mm in MK.finditer(txt):
                rr, x, y = int(mm.group(1)), int(mm.group(3)), int(mm.group(4))
                ok = any(r0 <= rr + 1 and rr <= r1 + 1 and (a, b) == (x, y) for r0, r1, a, b in done)
                marks["ok" if ok else "BAD"] += 1
                held[mm.group(6)] += 1
                if not ok:
                    print("BAD mark", os.path.basename(p), rr, (x, y))
    print("==", D)
    for w in sorted(life):
        S = [s for s in side[w] if s is not None]
        N = len(life[w])
        n30 = sum(1 for s in side[w] if s is not None and s <= 30)
        print(" %s inlet spikes %d, median life %s, side spike ever %d (%.0f%%), median delay %s, answered <=30r %d "
              "(%.0f%%), not within 30r %d" % (w, N, st.median(life[w]) if N else "-", len(S), 100.0 * len(S) / max(N, 1),
                                                st.median(S) if S else "-", n30, 100.0 * n30 / max(N, 1), N - n30))
    allS = [s for w in side for s in side[w] if s is not None]
    allN = sum(len(side[w]) for w in side)
    print(" ALL inlet spikes %d, side spike %d, median delay %s, mean delay %.1f" % (
        allN, len(allS), st.median(allS) if allS else "-", st.mean(allS) if allS else 0))
    print(" DEF.inletspike marks", dict(marks), "held (old filter)", dict(held))
