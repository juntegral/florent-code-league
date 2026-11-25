"""The bot's own count of my installed titanium harvesters (FOLDDBG mine) against the truth (harvesters standing on titanium ore in
the replay, m9.ti_counts), per core round over the PREP rounds the lines exist for: rounds with bot < truth (under: the lag and the
standing-but-no-R_DONE harvesters), bot > truth (over: a lost harvester my core has not seen lost), equal. Old = the argument-9
fold arm (server replays, FOLDDBG of its diagnosis copy, scratch arg9mat/); new = this build's FOLD20 reruns.
  python3 -I experiments/2026-11-25-build-b1e3fix/counterr.py"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-25-arg9-material"))
import common9 as common
import m9
RX = re.compile(r"FOLDDBG r=(\d+) mine=(\d+) theirs=(\d+)")
gs, _ = common.load9()
for tag, root, replay in (("old fold arm (server games)", common.WORK9, None), ("new FOLD20 reruns", os.path.join(common.SCRATCH, "b1e3fix", "fold"), "local.replay26")):
    u = o = e = 0; ud = []
    for g in gs:
        if g["arm"] != "fold":
            continue
        rp = g["path"] if replay is None else os.path.join(root, g["gid"], replay)
        errp = os.path.join(root, g["gid"], "armlog.err")
        ga = m9.track(rp, g["seat"]); mine = m9.ti_counts(ga, g["seat"])
        gu = 0
        for ln in open(errp, errors="replace"):
            m = RX.search(ln)
            if m and int(m.group(1)) < ga.n:
                t = mine[int(m.group(1))]; b = int(m.group(2))
                u += b < t; o += b > t; e += b == t; gu += b < t
        ud.append(gu)
    print("%-30s rounds under %d, over %d, exact %d; games with under>0: %d; under rounds per game max %d" % (tag, u, o, e, sum(1 for x in ud if x), max(ud)))
