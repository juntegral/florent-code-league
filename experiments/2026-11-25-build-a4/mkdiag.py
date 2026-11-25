#!/usr/bin/env python3
"""Diagnosis copy of a bots/v15 tree (scratch, outside the repo) for the A4 log fix check (experiments/2026-11-25-build-a4):
defend.py additionally prints, EVERY turn the switch's choice differs from the base's pick (not only the first turn of a
run, as the decision log does), one stdout line
  SFX <why> t=x,y g=x,y|- k=g|s|- bt=x,y bg=x,y|- bk=g|s|- here=<switch>/<base>
(why: focus/spot/stand; here: whether the builder already stands on a stand tile of that pick). Prints only; no
decision reads it.   python3 -I mkdiag.py TREE/v15"""
import os
import sys

d = sys.argv[1]
p = os.path.join(d, "defend.py")
s = open(p).read()
A = '''    bbest = _pick(b, pos, bsp, keep, None, dist_box)[0] if bsp else None
'''
B = '''    bbest = _pick(b, pos, bsp, keep, None, dist_box)[0] if bsp else None
    b._sfx_b = (bt, bbest)
'''
C = '''        sf_chg = _sf_changed(b, pos, t, best, t0, use_gunner, ti, ct, keep, dist_box)
'''
D = '''        sf_chg = _sf_changed(b, pos, t, best, t0, use_gunner, ti, ct, keep, dist_box)
        if sf_chg is not None:
            _W = b.W
            _xy = lambda i: "-" if i is None else "%d,%d" % (i % _W, i // _W)  # noqa: E731
            _bt, _bb = b._sfx_b
            _pi = pos.y * _W + pos.x
            print("SFX %s t=%s g=%s k=%s bt=%s bg=%s bk=%s here=%d/%d" % (
                sf_chg, _xy(t), _xy(best[0] if best else None), best[2] if best else "-", _xy(_bt),
                _xy(_bb[0] if _bb else None), _bb[2] if _bb else "-", int(bool(best) and _pi in best[3]),
                int(bool(_bb) and _pi in _bb[3])))
'''
for a, b in ((A, B), (C, D)):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(p, "w").write(s)
print("patched", p)
