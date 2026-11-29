"""Wins per opponent from measure.py lines (the v49 seat is the entry whose name starts with v49). Usage: python3 -I tally.py MEASURE_TXT..."""
import sys, re
# per file: who is v49, win/loss
for f in sys.argv[1:]:
    W = {}
    for line in open(f):
        name = line.split(" |")[0]
        m = re.match(r"(\S+)-(\S+)-(\S+)-s(\d)\.replay", name)
        a, b, mp, sd = m.groups()
        w = re.search(r"win=(\w) r=(\d+)", line)
        seat = "A" if a.startswith("v49") else "B"
        opp = b if seat == "A" else a
        res = ("W" if w.group(1) == seat else "L") + w.group(2)
        W.setdefault(opp, []).append("%s%s:%s" % (mp[:4], seat, res))
    for o, v in W.items():
        print(f.split("/")[-2], o, sum(1 for x in v if ":W" in x), "/", len(v), " ".join(sorted(v)))
