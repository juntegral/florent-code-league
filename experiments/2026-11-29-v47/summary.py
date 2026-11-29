"""v47 build: per arm, the test bot's side (the bot named TEST in the replay file name tag A-B-map-sN) and its enemy,
means over games. Usage: python3 -I summary.py TEST MEASURE_OUTPUT.txt (lines of measure.py)."""
import re
import sys

test = sys.argv[1]
rows = []
for l in open(sys.argv[2]):
    parts = l.strip().split(" | ")
    tag = parts[0].split("-")
    a, b = tag[0], tag[1]
    if test not in (a, b):
        continue
    me = "A" if a == test else "B"
    win = parts[1].split()[0].split("=")[1] == me
    d = {}
    for p in parts[2:]:
        side = p[0]
        for k, v in re.findall(r"(\w+)=([\w/]+)", p[2:]):
            d[(side, k)] = v
    op = "B" if me == "A" else "A"
    rows.append((me, win, d, op))


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


n = len(rows)
print("games %d  wins %d (A %d/%d, B %d/%d)" % (n, sum(r[1] for r in rows), sum(r[1] for r in rows if r[0] == "A"),
      sum(1 for r in rows if r[0] == "A"), sum(r[1] for r in rows if r[0] == "B"), sum(1 for r in rows if r[0] == "B")))
for k in ("c3by200", "siege200", "c3n", "conn150", "conn200", "ti200", "tiEnd"):
    m = sum(num(r[2].get((r[0], k))) for r in rows) / max(n, 1)
    e = sum(num(r[2].get((r[3], k))) for r in rows) / max(n, 1)
    print("  %-9s test %8.1f   enemy %8.1f" % (k, m, e))
print("  games with test c3by200 >= 5: %d/%d" % (sum(1 for r in rows if num(r[2].get((r[0], "c3by200"))) >= 5), n))
