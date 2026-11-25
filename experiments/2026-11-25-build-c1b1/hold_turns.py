"""Which branch of Builder.turn used each turn of a builder while it held a harvester (line.hold), from the diagnostic
copy's DIAG events (scratch c1b1/diag_hold: ship3d_hold_log + one event per branch in Builder.turn, behaviour equal:
fidelity null vs the server games). Per take: rounds held, turns by branch, heals.
  python3 -I experiments/2026-11-25-build-c1b1/hold_turns.py TAG"""
import collections, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "2026-11-25-arg8-material"))
import common  # noqa

tag = sys.argv[1]
print("$ python3 -I experiments/2026-11-25-build-c1b1/hold_turns.py %s" % tag)
gs, _ = common.load()
tot = collections.Counter()
for g in sorted(gs, key=lambda g: g["gid"]):
    p = os.path.join(common.WORK, g["gid"], tag + ".err")
    if g["arm"] != "hold" or not os.path.isfile(p):
        continue
    cur = {}
    for ln in open(p, errors="replace"):
        m = re.match(r"V3LOG r=(\d+) id=(\d+) num=(\S+) pos=\((\d+),(\d+)\) (.*)", ln)
        if not m:
            continue
        r, i, ev = int(m.group(1)), m.group(2), m.group(6)
        for part in ev.split("; "):
            mt = re.match(r"ld hold take \((\d+),(\d+)\) m=(\d+)", part)
            if mt:
                cur[i] = {"r0": r, "H": (int(mt.group(1)), int(mt.group(2))), "m": int(mt.group(3)), "br": collections.Counter()}
            md = re.match(r"DIAG holdturn (\S+)", part)
            if md and i in cur:
                cur[i]["br"][md.group(1)] += 1
            mr = re.match(r"ld release \((\d+),(\d+)\) (.*)", part)
            if mr and i in cur:
                c = cur.pop(i)
                print("%s %-8s %-9s take r%d H%s m=%d -> r%d %-22s turns %s" % (g["gid"][:8], g["team"][:8], g["map"], c["r0"], c["H"], c["m"], r, mr.group(3), dict(c["br"])))
                tot.update(c["br"])
    for i, c in cur.items():
        print("%s %-8s %-9s take r%d H%s m=%d -> (no release) turns %s" % (g["gid"][:8], g["team"][:8], g["map"], c["r0"], c["H"], c["m"], dict(c["br"])))
        tot.update(c["br"])
print("total turns by branch while holding:", dict(tot))
