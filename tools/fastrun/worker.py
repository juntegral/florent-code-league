"""Warm game worker: imports the fcode engine once and plays many games in one process.

Run with the venv python (the engine is a CPython 3.13 extension): .venv/bin/python tools/fastrun/worker.py
Protocol: one JSON job per stdin line {"a", "b", "map_path", "seed", "tle", "keep_replay": path|null, ...};
one JSON reply per line on the original stdout {"res", "summary", "wall_s", "cpu_s", "err"}. The engine's own
prints (and anything else written to fd 1) go to stderr, so they cannot break the protocol.

The game itself is the official engine call, unchanged: fcode.fcode_engine.run_game(a, b, engine_root, map, replay,
seed, tle, mark) with the same arguments `fcode run` passes (.venv/.../fcode/commands/run.py:173), mark=0.
The replay is written to tmpfs (/dev/shm) and read back for the state hash, then deleted unless keep_replay is set.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # started with `python -P` so this folder is not in the startup path the engine's
#                            subinterpreters copy (they take the startup sys.path, not this runtime one)


def main():
    cpu = os.environ.get("FASTRUN_CPU")
    if cpu:                             # one worker per core (batch.py --pin): no migration between cores
        os.sched_setaffinity(0, {int(cpu)})
    proto = os.fdopen(os.dup(1), "w", buffering=1)
    os.dup2(2, 1)                       # engine/bot prints on fd 1 -> stderr
    sys.stdout = sys.stderr
    if not os.environ.get("FASTRUN_NO_MEMO"):
        import patches
        patches.apply()
    import fcode
    from fcode.fcode_engine import run_game
    from statehash import summarize
    # as run.py:150: str(Path(fcode/commands/run.py).resolve().parent.parent) = the fcode package folder
    engine_root = os.path.dirname(os.path.realpath(fcode.__file__))
    tmpdir = "/dev/shm" if os.path.isdir("/dev/shm") and os.access("/dev/shm", os.W_OK) else "/tmp"
    tmp = os.path.join(tmpdir, "fastrun-%d.replay26" % os.getpid())
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        job = json.loads(line)
        rp = job.get("keep_replay") or tmp
        out = {"key": job.get("key")}
        t0, c0 = time.perf_counter(), time.process_time()
        try:
            res = run_game(job["a"], job["b"], engine_root, job["map_path"], rp, int(job["seed"]), int(job["tle"]), 0)
            out["res"] = res
        except Exception as e:      # the engine raises for load/validation errors, as `fcode run` would print
            out["res"] = None
            out["err"] = repr(e)[:400]
        out["wall_s"] = round(time.perf_counter() - t0, 3)
        out["cpu_s"] = round(time.process_time() - c0, 3)
        if out["res"] is not None and os.path.exists(rp):
            with open(rp, "rb") as fh:
                s = summarize(fh.read())
            out["summary"] = {"final": s["final"], "turns": s["turns"], "tle": s["tle"], "tb": s["tb"],
                              "turn_hashes": s["turn_hashes"] if job.get("turn_hashes") else None}
        if rp == tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
        proto.write(json.dumps(out) + "\n")
        proto.flush()
    proto.close()
    os._exit(0)     # as fcode run: skip Py_Finalize (subinterpreter teardown abort, run.py:189-192)


if __name__ == "__main__":
    main()
