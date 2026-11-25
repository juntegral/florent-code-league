"""Diagnosis copies of the up10 folders (scratch, never uploaded): main.py gets debug.log (V3LOG on stderr); the fold copy also
prints one FOLDDBG stderr line per core round in dec_strike.fold_step (mine, theirs, state). Prints only; the play is unchanged
(the debug.log switch only prints). Same copy of the upload folder otherwise.
  python3 -I experiments/2026-11-25-build-b1e3fix/mkdiag10.py UP10"""
import os, shutil, sys
up = sys.argv[1]
for name in ("base", "ring", "fold"):
    d = os.path.join(up, name + "_log"); shutil.rmtree(d, ignore_errors=True); shutil.copytree(os.path.join(up, name), d)
    m = os.path.join(d, "main.py"); s = open(m).read()
    assert s.count("MARK)") == 1
    open(m, "w").write(s.replace("MARK)", "MARK, {\"debug.log\": True})"))
    if name == "fold":
        p = os.path.join(d, "dec_strike.py"); s = open(p).read()
        a = "        mine, theirs = core.ti_installed(ct, core.r)\n        f = mine < theirs\n"
        assert s.count(a) == 1
        b = a + "        import sys as _s; print('FOLDDBG r=%d mine=%d theirs=%d f=%d folded=%d run=%d pend=%d done=%d' % (core.r, mine, theirs, 1 if f else 0, 1 if self.folded else 0, self.fold_run, sum(1 for w in core.workers.values() if w.get('pend')), len(core.ti_done)), file=_s.stderr)\n"
        open(p, "w").write(s.replace(a, b))
    print("wrote", d)
