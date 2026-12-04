"""Enemy spikes that hit our pieces, per server replay, up to round LAST: per spike its tile, life, first hit, our pieces
it killed (harvester h / conveyor c / other), our heals on tiles it reaches during its life, and our answer (first our
spike placed beside it after its first hit: rounds after the first hit; '-' none while it stood). Totals per game.
  python3 -I spk.py LAST REPLAY...  (file name opponent_map_ourSeat.r26)"""
import os, sys
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
last = int(sys.argv[1])
def cheb(a, b, c, d): return max(abs(a - c), abs(b - d))
for p in sys.argv[2:]:
    nm = os.path.basename(p)[:-4]; us = nm.split("_")[-1]; th = "B" if us == "A" else "A"
    d = D.decode(p); ev = [e for e in d["events"] if e[0] <= last]
    life = {}
    for e in ev:
        if e[1] == "place" and e[3] == th and e[4] == "spike": life.setdefault((e[5], e[6]), []).append([e[0], 10 ** 9])
        elif e[1] == "remove" and e[3] == th and e[4] == "spike" and (e[5], e[6]) in life: life[(e[5], e[6])][-1][1] = e[0]
    hits = defaultdict(list)
    for e in ev:
        if e[1] == "fire" and e[2] == th and e[3] == "spike": hits[(e[4], e[5])].append((e[0], e[6], e[7]))
    tot = defaultdict(int); rows = []
    for (x, y), ls in life.items():
        for a, b in ls:
            hs = [h for h in hits[(x, y)] if a <= h[0] <= b]
            ours = [h for h in hs if any(True for _ in [0])]
            # which of the hit tiles held our piece: damage events on our side at that tile that round
            dm = [e for e in ev if e[1] == "damage" and e[3] == us and a <= e[0] <= b and cheb(e[5], e[6], x, y) <= 1 and (e[0], e[5], e[6]) in {(h[0], h[1], h[2]) for h in hs}]
            if not dm: continue
            f = dm[0][0]
            kill = defaultdict(int)
            for e in dm:
                if e[8] <= 0: kill[e[4][0] if e[4] in ("harvester", "conveyor") else "o"] += 1
            heals = sum(1 for e in ev if e[1] == "heal" and e[3] == us and a <= e[0] <= b and cheb(e[6], e[7], x, y) <= 1)
            ans = [e[0] for e in ev if e[1] == "place" and e[3] == us and e[4] == "spike" and e[0] >= a and e[0] <= b and cheb(e[5], e[6], x, y) <= 1]
            ad = ans[0] - f if ans else None
            rows.append((f, x, y, a, b if b < 10 ** 9 else None, dict(kill), heals, ad, len(dm)))
            tot["spikes"] += 1; tot["dmg_hits"] += len(dm); tot["heals"] += heals
            for k, v in kill.items(): tot["kill_" + k] += v
            if ad is None: tot["no_answer"] += 1
            else: tot["ans_sum"] += ad; tot["ans_n"] += 1
    print("== %s (to r%d) %s" % (nm, last, " ".join("%s=%s" % kv for kv in sorted(tot.items()))))
    for row in sorted(rows):
        print("   hit r%-4d (%2d,%2d) life %s-%s kill %s heals %d answer %s hits %d" % (row[0], row[1], row[2], row[3], row[4] if row[4] else "", row[5], row[6], "+%d" % row[7] if row[7] is not None else "-", row[8]))
