"""v65 diagnostic entry (local only, copied as main.py into a scratch copy of the v60log folder): V60 + MARK + LOG, plus
  - every garbage-collector pass that takes >= 300 us prints `GCX gen=<g> us=<dur> r=<round> id=<unit> pid=<pid>
    objs=<len(gc.get_objects())> ` on stderr (gc.callbacks), so a slow unit turn can be matched with a collection;
  - every unit turn >= 4000 us prints `SLOWX r=<round> id=<unit> kind=<kind> us=<us> gc_us=<gc time inside the turn>
    wall=<perf_counter us> proc=<process_time us> thr=<thread_time us>` (which clock the engine's number follows);
  - once per process `GCSTATE enabled=<gc.isenabled()> thr=<gc.get_threshold()>`.
Folder: copy the v60log folder of experiments/2026-11-29-v37/mkup.py and put this file in as main.py.
What it showed (v65 build): every unit interpreter has the collector off (GCSTATE enabled=False; the engine turns it off),
and slow turns came with gc_us=0. The engine's sandbox makes time.perf_counter / process_time / thread_time return 0, so
the GCX durations and the wall / proc / thr fields do not measure anything inside a unit's turn; only ct's clock does."""
import gc
import os
import sys
import time

from botcore import make_player
from mapid import make_map_player
from params import as_cfg
from entries import *  # noqa: F401,F403

_Base = make_map_player(make_player, as_cfg, (V60, MARK, LOG), MAPCFG)
_S = {"r": -1, "id": -1, "t0": 0.0, "gc_us": 0}


def _cb(phase, info):
    if phase == "start":
        _S["t0"] = time.perf_counter()
        return
    us = int((time.perf_counter() - _S["t0"]) * 1e6)
    _S["gc_us"] += us
    if us >= 300:
        print("GCX gen=%d us=%d r=%d id=%d pid=%d objs=%d" % (info.get("generation", -1), us, _S["r"], _S["id"],
                                                            os.getpid(), len(gc.get_objects())), file=sys.stderr)


gc.callbacks.append(_cb)
print("GCSTATE enabled=%s thr=%s pid=%d" % (gc.isenabled(), gc.get_threshold(), os.getpid()), file=sys.stderr)


class Player(_Base):
    def run(self, ct):
        _S["r"] = ct.get_current_round()
        _S["id"] = ct.get_id()
        _S["gc_us"] = 0
        w0, p0, t0 = time.perf_counter(), time.process_time(), time.thread_time()
        super().run(ct)
        us = ct.get_cpu_time_elapsed()
        if us >= 4000:
            print("SLOWX r=%d id=%d kind=%s us=%d gc_us=%d wall=%d proc=%d thr=%d" % (
                _S["r"], _S["id"], ct.get_entity_type().value, us, _S["gc_us"], (time.perf_counter() - w0) * 1e6,
                (time.process_time() - p0) * 1e6, (time.thread_time() - t0) * 1e6), file=sys.stderr)
