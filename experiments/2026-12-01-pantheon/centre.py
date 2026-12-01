"""Per map and central ore: who builds the first harvester there and when, split by game winner / loser.
Central ore = |d_A - d_B| <= 2 (walking, mapclass rule). Groups: all decoded open-map games (games.json).
python3 -I centre.py > centre.out"""
import collections, json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
F = [json.loads(l) for l in open(os.path.join(HERE, "feats.jsonl"))]
for m in ("fano", "gotland", "hallands", "heimaey", "lofoten"):
    gs = [g for g in F if g["map"] == m]
    cen = [(o[0], o[1], o[2]) for o in gs[0]["ores"] if abs(o[3] - o[4]) <= 2]
    print("==", m, "central ores:", len(cen))
    for (x, y, k) in cen:
        win_r, lose_r, wfirst, n = [], [], 0, 0
        for g in gs:
            fa = min((h[0] for h in g["sides"]["A"]["harv"] if (h[1], h[2]) == (x, y)), default=None)
            fb = min((h[0] for h in g["sides"]["B"]["harv"] if (h[1], h[2]) == (x, y)), default=None)
            W = g["ws"].upper(); Lz = "B" if W == "A" else "A"
            fw, fl = (fa, fb) if W == "A" else (fb, fa)
            if fw is not None: win_r.append(fw)
            if fl is not None: lose_r.append(fl)
            if fw is not None or fl is not None:
                n += 1; wfirst += (fl is None or (fw is not None and fw < fl))
        print("  (%d,%d) %s: games with a harvester %d/%d, winner first %d; winner claim r med %s (n %d), loser claim r med %s (n %d)" % (
            x, y, k, n, len(gs), wfirst, st.median(win_r) if win_r else "-", len(win_r), st.median(lose_r) if lose_r else "-", len(lose_r)))
