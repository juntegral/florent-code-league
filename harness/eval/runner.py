"""Runners: where games are played (DESIGN.md section 6).

Runner interface:
  submit(job_id, spec)       start a game (a GameSpec) when a slot is free
  submit_value(job_id, v)    hand back an already-known value through the same channel (used only by --debug-delay,
                             so that cached results also arrive in a shuffled order)
  get(timeout) -> (job_id, RunResult or value) or None
  cancel_all()               kill every running game (its RunResult comes back with killed=True)
  close()
LocalRunner plays on this machine with N threads, one child process each. A remote runner (other cloud sessions) would
implement the same five calls; it is not built yet.
"""
import os
import queue
import random
import shutil
import signal
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from .adapter import RunResult


def default_workers():
    """One worker per core, minus one core kept for the orchestrator (and the machine's other tenants)."""
    return max(1, (os.cpu_count() or 2) - 1)


class LocalRunner:
    def __init__(self, workers, debug_delay=0.0, debug_seed=0):
        self.workers = workers
        self.pool = ThreadPoolExecutor(max_workers=workers)
        self.q = queue.Queue()
        self.lock = threading.Lock()
        self.procs = {}
        self.cancelled = False
        self.debug_delay = debug_delay
        self.debug_seed = debug_seed

    def _delay(self, job_id):
        if self.debug_delay > 0:
            time.sleep(random.Random("%s/%s" % (self.debug_seed, job_id)).uniform(0, self.debug_delay))

    def submit(self, job_id, spec):
        self.pool.submit(self._run, job_id, spec)

    def submit_value(self, job_id, value):
        def f():
            self._delay(job_id)
            self.q.put((job_id, value))
        self.pool.submit(f)

    def _run(self, job_id, spec):
        try:
            self._delay(job_id)
            self.q.put((job_id, self._play(job_id, spec)))
        except BaseException as e:      # never lose a job silently
            self.q.put((job_id, RunResult(returncode=None, spawn_error="%s: %s" % (type(e).__name__, e))))

    def _play(self, job_id, spec):
        with self.lock:
            if self.cancelled:
                shutil.rmtree(spec.scratch, ignore_errors=True)
                return RunResult(returncode=None, killed=True)
        env = dict(os.environ)
        env.update(spec.env)
        t0 = time.time()
        try:
            p = subprocess.Popen(spec.argv, cwd=spec.cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, text=True, start_new_session=True)
        except OSError as e:
            shutil.rmtree(spec.scratch, ignore_errors=True)
            return RunResult(returncode=None, spawn_error=str(e))
        with self.lock:
            # cancel_all may have run between the check above and Popen; it could not see this process, so kill it
            # here (otherwise close() would wait for the whole game, up to its time limit)
            if self.cancelled:
                _killpg(p)
            self.procs[job_id] = p
        timed_out = False
        try:
            out, err = p.communicate(timeout=spec.timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            _killpg(p)
            out, err = p.communicate()
        finally:
            with self.lock:
                self.procs.pop(job_id, None)
                killed = self.cancelled
        rr = RunResult(returncode=p.returncode, stdout=out, stderr=err[-4000:], wall_s=time.time() - t0,
                       timed_out=timed_out, killed=killed)
        if not killed and not timed_out:
            for name in spec.collect:
                fp = os.path.join(spec.scratch, name)
                if os.path.isfile(fp):
                    with open(fp, "rb") as fh:
                        rr.artifacts[name] = fh.read()
        shutil.rmtree(spec.scratch, ignore_errors=True)
        return rr

    def get(self, timeout):
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            return None

    def cancel_all(self):
        with self.lock:
            self.cancelled = True
            procs = list(self.procs.values())
        for p in procs:
            _killpg(p)

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)


def _killpg(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
