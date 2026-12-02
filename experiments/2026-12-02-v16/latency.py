"""Defence reaction time per game of a run_set.py folder (sector measure, user ruling 2026-12-02 17:xx):
  t0 = first round an enemy builder stands within Chebyshev 2 of one of our living harvesters or within 6 of our core;
  answer = first round after t0 that we place a spike or sentinel within Chebyshev 2 of where that builder stands;
  also the first core-line enemy sentinel/gunner and its death round, and core HP lost.
  python3 -I experiments/2026-12-02-v16/latency.py OUT_DIR"""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402


def reaches(tx, ty, core, kind):
    st, dg = (5, 4) if kind == "sentinel" else (3, 2)
    for cx in (core[0], core[0] + 1):
        for cy in (core[1], core[1] + 1):
            dx, dy = cx - tx, cy - ty
            if dx == 0 or dy == 0:
                if max(abs(dx), abs(dy)) <= st:
                    return True
            elif abs(dx) == abs(dy) and abs(dx) <= dg:
                return True
    return False


lat, kills, hplost, n = [], [], [], 0
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.r26"))):
    nm = os.path.basename(f)[:-4]
    us = nm.split("_")[-3]
    th = "B" if us == "A" else "A"
    dd = decode.decode(f, with_entities=True)
    n += 1
    lt = dd["lifetimes"]
    core = next(tuple(c["pos"]) for c in dd["header"]["cores"] if c["team"] == us)
    harv = [x for x in lt if x["team"] == us and x["kind"] == "harvester"]

    def near_ours(r, x, y):
        if max(abs(x - core[0]), abs(x - core[0] - 1)) <= 6 and max(abs(y - core[1]), abs(y - core[1] - 1)) <= 6:
            return True
        for h in harv:
            if h["born"] <= r and (h["died"] is None or h["died"] > r) and max(abs(h["x"] - x), abs(h["y"] - y)) <= 2:
                return True
        return False
    t0 = None
    for x in lt:
        if x["team"] != th or x["kind"] != "builder_bot":
            continue
        for r, px, py in [[x["born"], x["x"], x["y"]]] + x.get("path", []):
            if near_ours(r, px, py):
                if t0 is None or r < t0[0]:
                    t0 = (r, px, py)
                break
    ans = None
    if t0:
        for x in lt:
            if x["team"] == us and x["kind"] in ("spike", "sentinel") and x["born"] >= t0[0] and \
                    max(abs(x["x"] - t0[1]), abs(x["y"] - t0[2])) <= 3:
                if ans is None or x["born"] < ans:
                    ans = x["born"]
    tur = None
    for x in lt:
        if x["team"] == th and x["kind"] in ("sentinel", "gunner") and reaches(x["x"], x["y"], core, x["kind"]):
            if tur is None or x["born"] < tur["born"]:
                tur = x
    rs = dd["rounds"]
    lost = 500 - min(r[us]["core_hp"] for r in rs)
    hplost.append(lost)
    if t0 and ans is not None:
        lat.append(ans - t0[0])
    if tur:
        kills.append(None if tur["died"] is None else tur["died"] - tur["born"])
    print("%-30s intruder=%s answer=%s turret=%s life=%s core_lost=%d" % (
        nm, ("r%d@%d,%d" % t0) if t0 else None, (ans - t0[0]) if (t0 and ans is not None) else None,
        ("%s@%d,%d r%d" % (tur["kind"], tur["x"], tur["y"], tur["born"])) if tur else None,
        (None if tur["died"] is None else tur["died"] - tur["born"]) if tur else None, lost), flush=True)
k = [x for x in kills if x is not None]
print("GAMES %d  answered %d, mean latency %.1f | core-line turret killed %d/%d mean life %.1f | mean core HP lost %.0f" % (
    n, len(lat), sum(lat) / max(1, len(lat)), len(k), len(kills), sum(k) / max(1, len(k)), sum(hplost) / max(1, n)))
