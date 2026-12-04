"""Defence speed buckets for enemy spikes touching our core inlets (as H9 delay.py): appear r0 -> first DEF.pick of it
by one of ours (A: nobody assigned) -> our side spike (B: assigned, walking / waiting Ti); with the picking builder's
distance at the pick, our Ti at the pick, CPU.skip s_defend marks of our builders in [r0, side], DEF.far/noact on it.
  python3 -I experiments/2026-12-04-dspeed/buckets.py DIR [DIR...]"""
import collections
import glob
import os
import re
import statistics as st
import sys
sys.path.insert(0, "/home/user/florent-code-league/tools/replay")
from decode import decode, overlays  # noqa: E402

PK = re.compile(r"DL (\d+) (\d+) DEF\.pick @(\d+),(\d+) (\w+) \((\d+), (\d+)\)")
OT = re.compile(r"DL (\d+) (\d+) DEF\.(far|noact) @\S+ \w+ \((\d+), (\d+)\)")
SK = re.compile(r"DL (\d+) (\d+) CPU\.skip @\S+ s_defend")
for D in sys.argv[1:]:
    rows = []
    for p in sorted(glob.glob(os.path.join(D, "*.r26"))):
        T = os.path.basename(p)[:-4].split("_")[-3]
        E = "B" if T == "A" else "A"
        d = decode(p)
        ev = d["events"]
        n = len(d["rounds"])
        cx, cy = [c for c in d["header"]["cores"] if c["team"] == T][0]["pos"]
        foot = {(cx, cy), (cx + 1, cy), (cx, cy + 1), (cx + 1, cy + 1)}
        ring = foot | ({(x + dx, y + dy) for x, y in foot for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - foot)

        def hits(x, y):
            return any(max(abs(x - a), abs(y - b)) <= 1 and (x, y) != (a, b) for a, b in ring)
        ours = [(e[0], e[5], e[6]) for e in ev if e[1] == "place" and e[3] == T and e[4] == "spike"]
        cur, done = {}, []
        for e in ev:
            if e[1] == "place" and e[3] == E and e[4] == "spike" and hits(e[5], e[6]):
                cur[e[2]] = (e[0], e[5], e[6])
            if e[1] == "remove" and e[2] in cur:
                r0, x, y = cur.pop(e[2])
                done.append((r0, e[0], x, y))
        done += [(r0, n, x, y) for (r0, x, y) in cur.values()]
        o = overlays(p)
        picks, other, skips = collections.defaultdict(list), collections.defaultdict(list), []
        for r, uid, txt in o["stdout"]:
            if o["team"].get(uid) != T:
                continue
            for mm in PK.finditer(txt):
                picks[(int(mm.group(6)), int(mm.group(7)))].append((int(mm.group(1)), int(mm.group(3)), int(mm.group(4))))
            for mm in OT.finditer(txt):
                other[(int(mm.group(4)), int(mm.group(5)))].append((int(mm.group(1)), mm.group(3)))
            for mm in SK.finditer(txt):
                skips.append(int(mm.group(1)))
        for r0, r1, x, y in done:
            sb = [r for r, a, b in ours if r0 <= r <= r1 and max(abs(a - x), abs(b - y)) == 1]
            side = sb[0] if sb else None
            end = side if side is not None else r1
            pk = sorted(q for q in picks[(x, y)] if r0 <= q[0] <= end)
            fp = pk[0] if pk else None
            dist = abs(fp[1] - x) + abs(fp[2] - y) if fp else None
            ti = d["rounds"][min(fp[0], n - 1)][T]["titanium"] if fp else None
            nsk = sum(1 for s in skips if r0 <= s <= end)
            ot = collections.Counter(k for rr, k in other[(x, y)] if r0 <= rr <= end)
            rows.append((os.path.basename(p)[:-4], (x, y), r0, r1 - r0, side - r0 if side is not None else None,
                         fp[0] - r0 if fp else None, (side - fp[0]) if (fp and side is not None) else None, dist, ti, nsk,
                         dict(ot)))
    print("==", D)
    print("game tile r0 life side_delay A_unassigned B_pick_to_side pick_dist ti_at_pick cpu_skip_sdef far/noact")
    for rw in rows:
        print(" ".join(str(c) for c in rw))
    sd = [rw[4] for rw in rows if rw[4] is not None]
    A = [rw[5] for rw in rows if rw[5] is not None]
    B = [rw[6] for rw in rows if rw[6] is not None]
    print("N=%d side=%d median side_delay=%s <=30: %d | picked=%d median A=%s | median B=%s | never picked=%d | "
          "cpu skips=%d" % (len(rows), len(sd), st.median(sd) if sd else "-", sum(1 for s in sd if s <= 30), len(A),
                            st.median(A) if A else "-", st.median(B) if B else "-", sum(1 for rw in rows if rw[5] is None),
                            sum(rw[9] for rw in rows)))
