#!/usr/bin/env python3
"""Cheap-alarm pilot (preregistered in PREREG.md, commit 12ea8fb): do graph alarms (G) or a proximity
baseline (B) light up at the scenes the user flagged, and how often do they light up in our won games?

Usage (from the repo root):
  python3 -I experiments/2026-12-10-cheap-alarm/alarm.py REPLAY_DIR > experiments/2026-12-10-cheap-alarm/out.txt

REPLAY_DIR holds the server replays <match>_game_<n>.replay26 (scratch, not committed).
Standard library only; reuses tools/replay/graphfeat.py unchanged.
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402

# (id, match prefix, game, our seat, f, window after f) -- PREREG.md section 1
FLAGS = [
    ("M1", "3a8dc32c", 2, "B", 16, 5),
    ("M2", "8eb799a5", 4, "A", 8, 5),
    ("M3", "8a850dd8", 7, "B", 9, 5),
    ("M4", "8a850dd8", 7, "B", 331, 5),
    ("M5", "d85551c5", 6, "B", 50, 5),
    ("M6", "d85551c5", 6, "B", 390, 10),
]
# won games of the same four matches -- PREREG.md section 1
CONTROLS = [("3a8dc32c", 5, "B"), ("8eb799a5", 1, "A"), ("8a850dd8", 3, "B"), ("8a850dd8", 4, "B"),
            ("8a850dd8", 6, "B"), ("d85551c5", 1, "B"), ("d85551c5", 4, "B"), ("d85551c5", 5, "B")]
MIL = ("spike", "sentinel", "gunner", "launcher", "barrier")
LEAD = 10


def find(rdir, mid, g):
    p = glob.glob(os.path.join(rdir, "%s*_game_%d.replay26" % (mid, g)))
    if len(p) != 1:
        raise SystemExit("replay not found: %s g%d" % (mid, g))
    return p[0]


def baseline(st, us):
    them = G.other(us)
    mine = set(st.core_tiles(us))
    mine |= {(e["x"], e["y"]) for e in st.ents if e["team"] == us and e["kind"] == "harvester"}
    if not mine:
        return False
    threats = [(e["x"], e["y"]) for e in st.ents if e["team"] == them and (e["kind"] == "builder_bot" or e["kind"] in MIL)]
    return any(max(abs(tx - mx), abs(ty - my)) <= 2 for tx, ty in threats for mx, my in mine)


def run(path, us):
    """Per round: (r, G, A1, A2, A3, B)."""
    G.refuse_holdout(path)
    out, conn_hist = [], []
    for st in G.iter_states(path):
        c = G.compact(G.features(st, us))
        a1 = bool(c["cut_cov"] or c["harv_cov"])
        a2 = c["min_atk"] is not None and c["min_atk"] <= 2
        prev = conn_hist[-LEAD:]
        a3 = bool(prev) and c["conn"] < max(prev)
        conn_hist.append(c["conn"])
        out.append((st.r, a1 or a2 or a3, a1, a2, a3, baseline(st, us)))
    return out


def onsets(rows, k):
    n, last = 0, False
    for row in rows:
        if row[k] and not last:
            n += 1
        last = row[k]
    return n


def main():
    rdir = sys.argv[1]
    names = ("G", "A1", "A2", "A3", "B")
    cache = {}
    print("$ python3 -I experiments/2026-12-10-cheap-alarm/alarm.py <replay dir>")
    print("== T scenes: is the alarm on at some round in [f-10, f+after]?")
    hits = {n: 0 for n in names}
    for fid, mid, g, us, f, after in FLAGS:
        key = (mid, g)
        if key not in cache:
            cache[key] = run(find(rdir, mid, g), us)
        rows = [r for r in cache[key] if f - 10 <= r[0] <= f + after]
        line = []
        for i, n in enumerate(names, start=1):
            on = [r[0] for r in rows if r[i]]
            hit = bool(on)
            hits[n] += hit
            line.append("%s=%s%s" % (n, "hit" if hit else "miss", "@%d" % on[0] if on else ""))
        print("%s %s g%d us=%s f=%d  %s" % (fid, mid, g, us, f, "  ".join(line)))
    print("hits: " + "  ".join("%s %d/6" % (n, hits[n]) for n in names))

    print("== flagged games: onsets outside every flag window")
    for key, rows in cache.items():
        wins = [(f - 10, f + after) for fid, mid, g, us, f, after in FLAGS if (mid, g) == key]
        out = []
        for i, n in enumerate(names, start=1):
            last, cnt = False, 0
            for r in rows:
                if r[i] and not last and not any(a <= r[0] <= b for a, b in wins):
                    cnt += 1
                last = r[i]
            out.append("%s %d" % (n, cnt))
        print("%s g%d rounds=%d  %s" % (key[0], key[1], len(rows), "  ".join(out)))

    print("== control (won) games: on-fraction of rounds, onsets per 100 rounds")
    tot_on = {n: 0 for n in names}
    tot_ons = {n: 0 for n in names}
    tot_r = 0
    for mid, g, us in CONTROLS:
        rows = run(find(rdir, mid, g), us)
        tot_r += len(rows)
        parts = []
        for i, n in enumerate(names, start=1):
            on = sum(1 for r in rows if r[i])
            o = onsets(rows, i)
            tot_on[n] += on
            tot_ons[n] += o
            parts.append("%s %.3f/%d" % (n, on / len(rows), o))
        print("%s g%d us=%s rounds=%d  %s" % (mid, g, us, len(rows), "  ".join(parts)))
    print("control total rounds=%d  " % tot_r + "  ".join(
        "%s on=%.3f onsets/100r=%.2f" % (n, tot_on[n] / tot_r, 100.0 * tot_ons[n] / tot_r) for n in names))

    fG, fB = tot_on["G"] / tot_r, tot_on["B"] / tot_r
    hG, hB = hits["G"], hits["B"]
    if hG >= 5 and hG >= hB and fG <= 0.75 * fB:
        verdict = "continue"
    elif hG <= 3 or (hG <= hB and fG >= fB):
        verdict = "stop"
    else:
        verdict = "undecided"
    print("== verdict (PREREG.md section 4): %s  [G hits %d, B hits %d, control on-fraction G %.3f, B %.3f]"
          % (verdict, hG, hB, fG, fB))


if __name__ == "__main__":
    main()
