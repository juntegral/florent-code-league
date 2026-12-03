"""V5 (RULINGS 2026-12-03): what a raid spike actually destroys, against what the raid score saw when it placed it.

For every RAID.spike mark of our bot (DL line in local replays from run_set.py, file name MAP_SEAT_OPP_SEED.r26):
  at placement (replay truth): enemy Ti / V harvesters and conveyors/splitters on its 8 tiles, enemy builders within
  Chebyshev 2 (healers), the most such builders over the next 8 rounds, Chebyshev distance to the enemy core;
  outcome: rounds alive, enemy pieces on its 8 tiles removed at hp <= 0 (damage, not an owner's destroy) while it stood (kills by kind), Ti value of the kills
  (base price: harvester 20, conveyor 3, splitter 6, builder 30) and income denied (2.5 Ti/round per killed harvester
  until the game ended; a rebuild is not seen here, so this is an upper bound).
  python3 -I spike_value.py RUN_DIR [RUN_DIR...] > rows.tsv   (summary on stderr)"""
import glob
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../tools/replay"))
from render import Game  # noqa: E402
import decode  # noqa: E402

PRICE = {"harvester": 20, "conveyor": 3, "splitter": 6, "builder_bot": 30}


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def rows_of(path):
    name = os.path.basename(path)[:-4]
    parts = name.split("_")
    seat = next(p for p in parts if p in ("A", "B"))
    opp = parts[parts.index(seat) + 1]
    ov = decode.overlays(path)
    marks = []
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid, "")).upper().endswith(seat):
            for ln in text.splitlines():
                f = ln.split()
                if len(f) > 3 and f[0] == "DL" and f[3] == "RAID.spike":
                    t = ln.split("(")[1].split(")")[0].split(",")
                    marks.append((int(f[1]), (int(t[0]), int(t[1])), ln))
    if not marks:
        return []
    g = Game(path)
    n = len(g._snap)
    life = g.life
    ecore = None
    for e in g.entities(0):
        if e["kind"] == "core" and e["team"] != seat:
            ecore = (e["x"], e["y"])
    out = []
    for r0, t, ln in marks:
        sid = None
        for rr in range(max(0, r0 - 1), min(n, r0 + 3)):
            for i, (hp, dr, x, y) in g._snap[rr].items():
                lf = life.get(i)
                if lf and lf["kind"] == "spike" and lf["team"] == seat and (x, y) == t:
                    sid, rs = i, rr
                    break
            if sid is not None:
                break
        if sid is None:
            continue
        re_ = rs
        while re_ + 1 < n and sid in g._snap[re_ + 1]:
            re_ += 1

        def around(rr, kinds, rad):
            k = []
            for i, (hp, dr, x, y) in g._snap[rr].items():
                lf = life.get(i)
                if lf and lf["team"] != seat and lf["kind"] in kinds and cheb((x, y), t) <= rad and (x, y) != t:
                    k.append((i, lf["kind"], x, y))
            return k
        prey = around(rs, ("harvester", "conveyor", "splitter"), 1)
        hv = sum(1 for _, k, x, y in prey if k == "harvester" and g.rows[y][x] == "4")
        ht = sum(1 for _, k, x, y in prey if k == "harvester" and g.rows[y][x] != "4")
        cv = sum(1 for _, k, x, y in prey if k in ("conveyor", "splitter"))
        heal0 = len(around(rs, ("builder_bot",), 2))
        heal8 = max(len(around(rr, ("builder_bot",), 2)) for rr in range(rs, min(n, rs + 9)))
        kills = {}
        for rr in range(rs, min(re_ + 1, n - 1)):
            nxt = g._snap[rr + 1]
            for i, k, x, y in around(rr, ("harvester", "conveyor", "splitter", "builder_bot"), 1):
                if i not in nxt and g.removed_hp.get((rr + 1, i), 1) <= 0:
                    kills[i] = (k, rr + 1)          # removed by damage (hp <= 0), not taken down by its owner
        kk = [k for k, _ in kills.values()]
        val = sum(PRICE[k] for k in kk)
        denied = sum(2.5 * (n - rr) for k, rr in kills.values() if k == "harvester")
        out.append(dict(game=name, opp=opp, r=rs, alive=re_ - rs + 1, ended=re_ + 1 >= n, hv=hv, ht=ht, cv=cv,
                        prey=6 * hv + 3 * ht + cv, heal0=heal0, heal8=heal8,
                        dcore=cheb(t, ecore) if ecore else -1, kh=kk.count("harvester"),
                        kc=kk.count("conveyor") + kk.count("splitter"), kb=kk.count("builder_bot"), val=val,
                        denied=denied))
    return out


def main():
    files = []
    for d in sys.argv[1:]:
        files += sorted(glob.glob(os.path.join(d, "*.r26")))
    rows = []
    for f in files:
        try:
            rows += rows_of(f)
        except Exception as e:  # noqa: BLE001
            sys.stderr.write("SKIP %s %s\n" % (os.path.basename(f), e))
    keys = ["game", "opp", "r", "alive", "hv", "ht", "cv", "prey", "heal0", "heal8", "dcore", "kh", "kc", "kb", "val",
            "denied"]
    print("\t".join(keys))
    for x in rows:
        print("\t".join(str(x[k]) for k in keys))
    e = sys.stderr
    e.write("spikes %d in %d games\n" % (len(rows), len(files)))
    if not rows:
        return

    def show(lab, sub):
        if not sub:
            e.write("%-34s n=0\n" % lab)
            return
        e.write("%-34s n=%-4d alive med %-5s kills harv mean %.2f conv %.2f bot %.2f | val mean %.1f | zero-kill %d%%\n" % (
            lab, len(sub), statistics.median(x["alive"] for x in sub), statistics.mean(x["kh"] for x in sub),
            statistics.mean(x["kc"] for x in sub), statistics.mean(x["kb"] for x in sub),
            statistics.mean(x["val"] for x in sub), 100 * sum(1 for x in sub if x["val"] == 0) // len(sub)))
    show("all", rows)
    for lo, hi in ((0, 2), (3, 5), (6, 8), (9, 99)):
        show("prey %d-%d" % (lo, hi), [x for x in rows if lo <= x["prey"] <= hi])
    for h in (0, 1, 2):
        show("healers in 8 rounds %s" % (h if h < 2 else "2+"), [x for x in rows if (x["heal8"] == h if h < 2 else x["heal8"] >= 2)])
    for lo, hi in ((2, 3), (4, 6), (7, 99)):
        show("enemy core cheb %d-%d" % (lo, hi), [x for x in rows if lo <= x["dcore"] <= hi])
    show("prey>=3 and no healer", [x for x in rows if x["prey"] >= 3 and x["heal8"] == 0])
    show("prey>=3 and healer", [x for x in rows if x["prey"] >= 3 and x["heal8"] >= 1])


if __name__ == "__main__":
    main()
