"""Per side: a unit's first turn against its later turns (is the slow turn a newborn's set-up?). For each replay and side:
first-turn us quantiles (50/90/max) of builders, later-turn max, and the slow (>= MIN_US) turns as (round, kind, age).
  python3 -I firstturn.py MIN_US REPLAY..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run

lim = int(sys.argv[1])
for rep in sys.argv[2:]:
    d, al = run.times(rep)
    for t in "AB":
        born = {}
        first, later, slow = [], [], []
        for x in sorted((x for x in al if x[1] == t), key=lambda x: x[0]):
            age = x[0] - born.setdefault(x[3], x[0])
            if x[2] == "builder_bot":
                (first if age == 0 else later).append(x[4])
            if x[4] >= lim:
                slow.append((x[0], x[2], age, x[4]))
        first.sort()
        if first:
            print(os.path.basename(rep)[:44], t, "builders", len(first), "first-turn us 50/90/max", first[len(first) // 2],
                  first[int(len(first) * .9)], first[-1], "later max", max(later or [0]), "slow", slow[:8])
