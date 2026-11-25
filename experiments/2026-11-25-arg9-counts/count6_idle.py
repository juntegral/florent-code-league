"""Count 6 (empirical check beside the doc quotes): is there any per-round holding cost on stored titanium or units?
For rounds where our team placed nothing, healed nothing, attacked nothing (the Ti-spending actions in the replay),
residual = d(stored Ti) - passive(10 on rounds r%4==phase; phase tried 0..3: the replay round index may be offset from R-PASS-01's) - d(titanium_collected). Holding costs would
show as residual < 0 in quiet rounds. Games: common.load() (held-out and forbidden maps already removed)."""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, scene

gs, _ = common.load()
step = max(1, len(gs) // 60)
sample = gs[::step]
hist = {o: collections.Counter() for o in range(4)}
quiet = 0
n_games = 0
neg_examples = []
for g in sample:
    G = scene.track(g["path"], with_acts=False)
    me = g["seat"]
    n_games += 1
    ti = [x[me] for x in G.ti]
    tc = [x[me] for x in G.tic]
    for r in range(2, G.n):
        ev = G.ev[r]
        prev = G.snaps[r - 1]
        if any(p[4] == me for p in ev["placed"]):
            continue
        if any(prev.get(i, (None,) * 5)[4] == me for (i, *_x) in ev["heals"] + ev["attacks"]):
            continue
        for o in range(4):
            res = (ti[r] - ti[r - 1]) - (10 if r % 4 == o else 0) - (tc[r] - tc[r - 1])
            hist[o][res] += 1
            if o == 3 and res < 0 and len(neg_examples) < 5:
                neg_examples.append((g["gid"], r, res))
        quiet += 1
print("games", n_games, "quiet rounds", quiet)
for o in range(4):
    print("passive phase r%%4==%d residual histogram (Ti):" % o, dict(sorted(hist[o].items())))
print("negative examples:", neg_examples)
