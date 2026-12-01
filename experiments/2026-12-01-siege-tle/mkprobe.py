"""siege-tle timing probe: patch a copy of an upload folder's throwraid.py so each Raider turn from round FROM prints
`PROBE r<round> calls=<step_to calls> bfs_ms=<time in step_to> turn_ms=<whole Raider.turn> <result:nodes ...>`
(stdout only; the bot's moves are unchanged). Works on the pre-fix and the fixed step_to (`finally` is refused by the
engine's validator, so no try/finally).
  python3 -I experiments/2026-12-01-siege-tle/mkprobe.py UPDIR/v75 UPDIR/v75probe [FROM=560]"""
import os, shutil, sys
src, dst = sys.argv[1], sys.argv[2]
r0 = int(sys.argv[3]) if len(sys.argv) > 3 else 560
shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
p = os.path.join(dst, "throwraid.py")
s = open(p).read()
head = "    def step_to(self, ct, goals):\n"
assert s.count(head) == 1
s = s.replace(head, head + """        import time as _t
        _t0 = _t.perf_counter()
        res = self._step_to(ct, goals)
        pr = self.__dict__.setdefault("_probe", [ct.get_current_round(), 0, 0, 0.0, []])
        if pr[0] != ct.get_current_round():
            pr[:] = [ct.get_current_round(), 0, 0, 0.0, []]
        B = self.__dict__.get("_bfs")
        pr[1] += 1; pr[3] += _t.perf_counter() - _t0; pr[4].append(res + ":" + str(B[4] if B else "-"))
        return res

    def _step_to(self, ct, goals):
""")
t = """    def turn(self, ct):
        r = ct.get_current_round()
        pos = ct.get_position()
        keep"""
assert s.count(t) == 1
s = s.replace(t, """    def turn(self, ct):
        import time as _t
        _t0 = _t.perf_counter()
        self._turn(ct)
        pr = self.__dict__.get("_probe")
        if pr and pr[0] == ct.get_current_round() and ct.get_current_round() >= %d:
            print("PROBE r%%d calls=%%d bfs_ms=%%.2f turn_ms=%%.2f %%s" %% (pr[0], pr[1], pr[3] * 1000,
                  (_t.perf_counter() - _t0) * 1000, " ".join(pr[4])))

    def _turn(self, ct):
        r = ct.get_current_round()
        pos = ct.get_position()
        keep""" % r0)
open(p, "w").write(s)
print("probe ->", dst)
