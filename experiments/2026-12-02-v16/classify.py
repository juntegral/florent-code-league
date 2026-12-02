"""One line per loss of a run_set.py folder for the loss log: the first enemy sentinel / gunner on a core line, our
ammo and titanium then, and which of our answers fired in the 30 rounds after it (from the DL lines).
  python3 -I experiments/2026-12-02-v16/classify.py OUT_DIR
Classes: no-ammo (ammo < 30 when it came: the counter-sentinel cannot fire), no-ti (ammo, but titanium below a
sentinel), late (counter-sentinel built more than 15 rounds after), fired (a counter-sentinel or turret spike within 15
rounds, and the core still fell), econ (no turret on the core: lost on titanium)."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402

D8 = ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1))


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


d = sys.argv[1]
counts = {}
lives = []
for f in sorted(glob.glob(os.path.join(d, "*.r26"))):
    n = os.path.basename(f)[:-4]
    seat = n.split("_")[-3]
    them = "B" if seat == "A" else "A"
    dd = decode.decode(f, with_entities=True)
    if dd["result"]["winner"] == seat:
        continue
    rs = dd["rounds"]
    core = next(tuple(c["pos"]) for c in dd["header"]["cores"] if c["team"] == seat)
    tur = None
    nt = 0
    for x in dd["lifetimes"]:
        if x["team"] == them and x["kind"] in ("sentinel", "gunner") and reaches(x["x"], x["y"], core, x["kind"]):
            nt += 1
            if tur is None or x["born"] < tur["born"]:
                tur = x
    ov = decode.overlays(f)
    marks = []
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper().endswith(seat):
            for ln in text.splitlines():
                p = ln.split()
                if len(p) > 3 and p[0] == "DL":
                    marks.append((int(p[1]), p[3]))
    if tur is None:
        cls = "econ"
        line = "%-30s %s end=%d" % (n, cls, len(rs))
    else:
        b = tur["born"]
        st = rs[min(b, len(rs) - 1)][seat]
        ans = [r for r, t in marks if b <= r <= b + 30 and t in ("HIT.sentinel", "DEF.spike_by_turret")]
        heal = sum(1 for r, t in marks if b <= r <= b + 30 and t == "HEAL.join")
        if ans and ans[0] - b <= 15:
            cls = "fired"
        elif ans:
            cls = "late"
        elif st["ammo"] < 30:
            cls = "no-ammo"
        else:
            cls = "no-ti"
        lived = (tur["died"] - b) if tur["died"] is not None else -1
        line = "%-30s %-7s turret=%s@%d,%d r%d lived=%d (%d on core lines) ammo=%d ti=%d answers=%s heal_joins=%d end=%d" % (
            n, cls, tur["kind"], tur["x"], tur["y"], b, lived, nt, st["ammo"], st["titanium"],
            ",".join(str(r - b) for r in ans[:4]) or "-", heal, len(rs))
        lives.append(lived)
    counts[cls] = counts.get(cls, 0) + 1
    print(line, flush=True)
print("CLASSES", " ".join("%s=%d" % kv for kv in sorted(counts.items())))
alive = [x for x in lives if x >= 0]
print("FIRST_CORE_LINE_TURRET lived: killed %d / %d, mean rounds %.1f" % (len(alive), len(lives),
      sum(alive) / max(1, len(alive))))
