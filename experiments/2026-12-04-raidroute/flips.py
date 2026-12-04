"""Per-game W/L flips of local62.log against a baseline run_set log, with RAID.reroute marks per game.
  python3 -I flips.py BASELINE_LOG local62.log reroute_marks.txt"""
import collections
import sys


def res(p):
    return {l.split()[0]: l.split()[1] for l in open(p) if l.strip() and not l.startswith("SUM")}


b, n = res(sys.argv[1]), res(sys.argv[2])
fired = collections.Counter(l.split()[0][:-4] for l in open(sys.argv[3]) if " RAID.reroute " in l)
wl = [k for k in n if b.get(k) == "W" and n[k] != "W"]
lw = [k for k in n if b.get(k) not in (None, "W") and n[k] == "W"]
print("W->L", len(wl), [(k, fired.get(k, 0)) for k in wl])
print("L->W", len(lw), [(k, fired.get(k, 0)) for k in lw])
print("games with RAID.reroute", len(fired), "of", len(n))
