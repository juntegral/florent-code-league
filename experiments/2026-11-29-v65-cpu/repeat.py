"""Same game played several times (same map, seed, bots): for every unit turn >= MIN_US in any run, the same (unit id,
round) in the other runs. Games are deterministic (same rounds, same unit ids), so a turn that is slow in one run only
was not slow because of the bot's work.
  python3 -I repeat.py MIN_US GROUP...   (each argument: a comma-separated list of replays of one game, or @FILE with one
  such list per line)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run

lim = int(sys.argv[1])
n_slow = n_alone = 0
groups = []
for a in sys.argv[2:]:
    groups += [l.strip() for l in open(a[1:]) if l.strip()] if a.startswith("@") else [a]
for grp in groups:
    reps = grp.split(",")
    tabs = []
    for rep in reps:
        d, al = run.times(rep)
        tabs.append(({(x[3], x[0]): (x[2], x[4]) for x in al}, len(d["rounds"])))
    print(os.path.basename(reps[0]), "rounds", [t[1] for t in tabs])
    for i, (tab, _) in enumerate(tabs):
        for k, (kind, us) in sorted(tab.items(), key=lambda kv: kv[0][1]):
            if us >= lim:
                other = [t[0].get(k, (None, None))[1] for j, t in enumerate(tabs) if j != i]
                n_slow += 1
                med = sorted(o for o in other if o is not None)
                alone = bool(med) and med[len(med) // 2] * 3 < us
                n_alone += alone
                print("  run%d r%d %s id%d us=%d others=%s %s" % (i, k[1], kind, k[0], us, other, "ALONE" if alone else ""))
print("turns >= %d us: %d, slow in this run only (>3x the others' median): %d" % (lim, n_slow, n_alone))
