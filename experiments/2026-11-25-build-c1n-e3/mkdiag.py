"""Diagnosis copy of the fold entry (scratch only, never uploaded): dec_strike.fold_step prints one stderr line
`FOLDDIAG r=<r> state=<start|end> mine=<n> theirs=<n> core_eti=<n> hb=<[w eh ...]> ti_done=<tiles>` each time the fold
state changes (the bot's own view of the counts at a fold start). Prints only; the play is unchanged.
  python3 -I experiments/2026-11-25-build-c1n-e3/mkdiag.py TREE/v15"""
import os, sys
p = os.path.join(sys.argv[1], "dec_strike.py")
s = open(p).read()
a = '''            dl(self.cfg, ct, "strike", "fold", "fold_start" if f else "fold_end")
'''
b = a + '''            mem = core.mem
            print("FOLDDIAG r=%d state=%s mine=%d theirs=%d core_eti=%d hb=%s ti_done=%s" % (
                core.r, "start" if f else "end", mine, theirs, sum(1 for i in mem.eharv if mem.env[i] == 3),
                sorted(w.get("eh", 0) for w in core.workers.values()),
                sorted((i % core.W, i // core.W) for i in core.ti_done)), file=sys.stderr)
'''
assert s.count(a) == 1
open(p, "w").write(s.replace(a, b))
print("patched", p)
