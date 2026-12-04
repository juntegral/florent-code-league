"""Per-turn CPU recorder for a scratch copy of a bot (never the repo bot).
  python3 -I experiments/2026-12-04-perf/perfwrap.py SRC_BOT DST_BOT
Copies SRC_BOT to DST_BOT and wraps main.Player.run. Env at run time:
  PERF_OUT=<dir>   one file per process: <dir>/t_<pid>.tsv lines "kind id round cpu_us"
  PERF_DL=1        decision marks (log.dl) to <dir>/dl_<pid>.txt
  PERF_PROF=<us>   also run cProfile on every turn and add turns over <us> (profiled cpu) to <dir>/p_<pid>.prof"""
import os
import shutil
import sys

src, dst = sys.argv[1], sys.argv[2]
if os.path.exists(dst):
    shutil.rmtree(dst)
shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
main = open(os.path.join(dst, "main.py")).read()
main += '''

import os as _os
_OUT = _os.environ.get("PERF_OUT")
_PROF = int(_os.environ.get("PERF_PROF", "0") or 0)
if _OUT:
    import atexit as _ax
    import cProfile as _cp
    import pstats as _ps
    _f = open(_os.path.join(_OUT, "t_%d.tsv" % _os.getpid()), "a", buffering=1 << 16)
    _agg = [None]
    _run0 = Player.run
    if _os.environ.get("PERF_DL"):
        import log as _log

        class _Sh:
            stdout = open(_os.path.join(_OUT, "dl_%d.txt" % _os.getpid()), "a")
        _log.sys = _Sh

    def _run(self, ct):
        if _PROF:
            pr = _cp.Profile()
            pr.enable()
            _run0(self, ct)
            pr.disable()
        else:
            _run0(self, ct)
        try:
            us = ct.get_cpu_time_elapsed()
        except Exception:
            us = -1
        _f.write("%s %d %d %d\\n" % (self.kind, ct.get_id(), ct.get_current_round(), us))
        if _PROF and us > _PROF:
            if _agg[0] is None:
                _agg[0] = _ps.Stats(pr)
            else:
                _agg[0].add(pr)

    Player.run = _run

    def _fin():
        _f.flush()
        if _agg[0] is not None:
            _agg[0].dump_stats(_os.path.join(_OUT, "p_%d.prof" % _os.getpid()))
    _ax.register(_fin)
'''
open(os.path.join(dst, "main.py"), "w").write(main)
