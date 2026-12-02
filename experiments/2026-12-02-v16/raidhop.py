"""Raider vision-hop facts (raid R8), paired base vs arm (run_set.py outputs, same games):
first HOP.build round, symmetry settled (RAID.symok, arm only), first RAID.pick (= the raider knows an enemy line piece),
first RAID.spike, our Ti collected r50, enemy Ti collected r100 / r200.
  python3 -I experiments/2026-12-02-v16/raidhop.py BASE_OUT ARM_OUT"""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402


def marks(ov, seat):
    out = {}
    for r, uid, text in ov["stdout"]:
        if str(ov["team"].get(uid)).upper() not in (seat, "TEAM." + seat):
            continue
        for ln in text.splitlines():
            p = ln.split()
            if len(p) > 3 and p[0] == "DL" and p[3] in ("HOP.build", "RAID.symok", "RAID.pick", "RAID.spike"):
                out.setdefault(p[3], int(p[1]))
    return out


def facts(path, seat):
    d = decode.decode(path)
    ov = decode.overlays(path)
    them = "B" if seat == "A" else "A"
    rows = d["rounds"]

    def at(t, r, k):
        return rows[min(r, len(rows) - 1)][t][k]
    mk = marks(ov, seat)
    return mk, at(seat, 50, "titanium_collected"), at(them, 100, "titanium_collected"), at(them, 200, "titanium_collected")


base, arm = sys.argv[1], sys.argv[2]
agg = {k: [] for k in ("hop", "symok", "pick_b", "pick_a", "spike_b", "spike_a", "us50_b", "us50_a", "e100_b", "e100_a",
                       "e200_b", "e200_a")}
nh = 0
for p in sorted(glob.glob(os.path.join(arm, "*.r26"))):
    name = os.path.basename(p)[:-4]
    bp = os.path.join(base, name + ".r26")
    if not os.path.exists(bp):
        continue
    seat = name.split("_")[-3]
    ma, ua, e1a, e2a = facts(p, seat)
    mb, ub, e1b, e2b = facts(bp, seat)
    if "HOP.build" in ma:
        nh += 1
        agg["hop"].append(ma["HOP.build"])
    if "RAID.symok" in ma:
        agg["symok"].append(ma["RAID.symok"])
    if "RAID.pick" in ma and "RAID.pick" in mb:
        agg["pick_a"].append(ma["RAID.pick"])
        agg["pick_b"].append(mb["RAID.pick"])
    if "RAID.spike" in ma and "RAID.spike" in mb:
        agg["spike_a"].append(ma["RAID.spike"])
        agg["spike_b"].append(mb["RAID.spike"])
    agg["us50_a"].append(ua)
    agg["us50_b"].append(ub)
    agg["e100_a"].append(e1a)
    agg["e100_b"].append(e1b)
    agg["e200_a"].append(e2a)
    agg["e200_b"].append(e2b)
    print("%-34s hop=%s symok=%s pick %s->%s spike %s->%s us50 %d->%d e100 %d->%d" % (
        name, ma.get("HOP.build", "-"), ma.get("RAID.symok", "-"), mb.get("RAID.pick", "-"), ma.get("RAID.pick", "-"),
        mb.get("RAID.spike", "-"), ma.get("RAID.spike", "-"), ub, ua, e1b, e1a))


def mean(v):
    return sum(v) / float(len(v)) if v else float("nan")


print("games with a hop %d; hop round %.1f; symmetry settled (arm) %.1f (n %d)" % (nh, mean(agg["hop"]),
                                                                                 mean(agg["symok"]), len(agg["symok"])))
print("first pick base %.1f arm %.1f (n %d); first spike base %.1f arm %.1f (n %d)" % (
    mean(agg["pick_b"]), mean(agg["pick_a"]), len(agg["pick_a"]), mean(agg["spike_b"]), mean(agg["spike_a"]),
    len(agg["spike_a"])))
print("our Ti r50 base %.0f arm %.0f; enemy Ti r100 base %.0f arm %.0f; r200 base %.0f arm %.0f" % (
    mean(agg["us50_b"]), mean(agg["us50_a"]), mean(agg["e100_b"]), mean(agg["e100_a"]), mean(agg["e200_b"]),
    mean(agg["e200_a"])))
