"""Diagnostic copies of the uploaded folders (scratch arg9bmat/up/): same code as scratch up10/<arm>, only main.py gets debug.log (V3LOG lines on
stderr) and the fold copy prints one FOLDDBG stderr line per core round in dec_strike.fold_step (the bot's own installed counts). The relay
diagnostic copy is the REPORT folder up10/relay_report (R3S lines on stderr). Nothing changes what a unit does; the copies are checked against the
server games in run10.py (first_divergence). Prints the hash of each plain folder (sha256 over sorted .py concatenation, first 16 hex).
  python3 -I experiments/2026-11-26-arg9b-material/mklogcopies10.py"""
import hashlib, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common10 as c
print("$ python3 -I experiments/2026-11-26-arg9b-material/mklogcopies10.py")
def h(d):
    x = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            x.update(open(os.path.join(d, n), "rb").read())
    return x.hexdigest()[:16]
for a in ("base", "ring", "fold", "relay"):
    print("plain", a, h(os.path.join(c.UP10, a)))
os.makedirs(c.UPLOG, exist_ok=True)
for a, old, new in (("ring", "as_cfg(RING20, MARK)", 'as_cfg(RING20, MARK, {"debug.log": True})'),
                    ("fold", "as_cfg(FOLD20, MARK)", 'as_cfg(FOLD20, MARK, {"debug.log": True})')):
    src = os.path.join(c.UP10, a); dst = os.path.join(c.UPLOG, a + "_log")
    shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    m = open(os.path.join(dst, "main.py")).read(); assert m.count(old) == 1, (a, m[:400])
    open(os.path.join(dst, "main.py"), "w").write(m.replace(old, new))
    if a == "fold":
        p = os.path.join(dst, "dec_strike.py"); s = open(p).read()
        k = "        f = mine < theirs\n"; assert s.count(k) == 1
        s = s.replace(k, k + "        import sys as _s; print('FOLDDBG r=%d mine=%d theirs=%d f=%d folded=%d run=%d' % (core.r, mine, theirs, 1 if f else 0, 1 if self.folded else 0, self.fold_run), file=_s.stderr)\n")
        open(p, "w").write(s)
    print("log copy", a, "->", dst)
