"""Backend that runs an external command for each game (spec section 3). No game knowledge in here.

Config (JSON dict):
  run:         command template, split like a shell line, then each token formatted with {a} {b} {map} {seed} {out} {budget}
  maps:        list of map names
  maps_by_phase: optional {"select": [...], "confirm": [...], "score": [...]}; a phase listed here draws its units from its own
               maps instead of `maps` (held-out maps for confirm and score)
  seed_ranges: {"select": [lo, hi], "confirm": [lo, hi], "score": [lo, hi]} inclusive, pairwise disjoint
  result:      {"from": "stdout" | "file", "kind": "json" | "regex", "path": ["key", ...] (json), "pattern": "..." (regex, group 1),
                "table": {"<raw value>": "a" | "b" | "draw"}}
  timeout_s:   per run
  budget_arg:  optional template appended to the command, e.g. "--budget {budget}"
One pair = two runs on the same (map, seed) with the a/b slots swapped. Score: win 1, draw 0.5, loss 0.
Time-out: the run starts in its own process group and the whole group is killed.
Cost currencies: runs (number of runs started) and wall_s (wall clock, kept out of decisions)."""
import json
import os
import re
import shlex
import signal
import subprocess
import tempfile
import time

from ..backend import Backend, PairResult

PHASES = ("select", "confirm", "score")


class CommandBackend(Backend):
    name = "command"
    parallel_safe = True
    timing_currencies = ("wall_s",)

    def __init__(self, config):
        for k in ("run", "maps", "seed_ranges", "result"):
            if k not in config:
                raise ValueError("config lacks %s" % k)
        self.cfg = config
        self.maps = list(config["maps"])
        if not self.maps:
            raise ValueError("maps is empty")
        rng = {p: tuple(config["seed_ranges"][p]) for p in PHASES}
        for p in PHASES:
            if rng[p][0] > rng[p][1]:
                raise ValueError("seed range %s is empty" % p)
        for i, p in enumerate(PHASES):
            for q in PHASES[i + 1:]:
                if not (rng[p][1] < rng[q][0] or rng[q][1] < rng[p][0]):
                    raise ValueError("seed ranges %s and %s overlap" % (p, q))
        self.ranges = rng
        mbp = config.get("maps_by_phase") or {}
        for p in mbp:
            if p not in PHASES or not mbp[p]:
                raise ValueError("bad maps_by_phase entry %r" % p)
        self.maps_by_phase = {p: list(v) for p, v in mbp.items()}
        self.timeout = float(config.get("timeout_s", 60))
        res = config["result"]
        if res.get("kind") not in ("json", "regex") or res.get("from", "stdout") not in ("stdout", "file"):
            raise ValueError("bad result spec")
        self.res = res

    def canonical(self, cand):
        t = " ".join(str(cand).split())
        if not t:
            raise ValueError("empty candidate")
        return t

    def units(self, phase, n, exclude):
        if phase not in self.ranges:
            raise ValueError("unknown phase %r" % phase)
        lo, hi = self.ranges[phase]
        out = []
        for seed in range(lo, hi + 1):
            for m in self.maps_by_phase.get(phase, self.maps):
                u = "%s:%d" % (m, seed)
                if u not in exclude:
                    out.append(u)
                    if len(out) == n:
                        return out
        return out

    def cluster_of(self, unit):
        return unit.rpartition(":")[0]      # the map name

    def _read(self, stdout, outfile):
        res = self.res
        text = stdout
        if res.get("from", "stdout") == "file":
            with open(outfile, encoding="utf-8") as f:
                text = f.read()
        if res["kind"] == "json":
            v = json.loads(text)
            for k in res["path"]:
                v = v[k]
        else:
            mt = re.search(res["pattern"], text)
            if mt is None:
                raise ValueError("no match")
            v = mt.group(1)
        return res["table"][str(v)]      # KeyError if the value is not in the table

    def _run_once(self, a, b, mp, seed, budget):
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "out.txt")
            fm = dict(a=a, b=b, map=mp, seed=seed, out=out, budget=budget)
            toks = [t.format(**fm) for t in shlex.split(self.cfg["run"])]
            if self.cfg.get("budget_arg"):
                toks += [t.format(**fm) for t in shlex.split(self.cfg["budget_arg"])]
            # own session / process group, so a time-out can kill the whole tree of children, not just the first process
            p = subprocess.Popen(toks, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL,
                                 start_new_session=True)
            try:
                stdout, _ = p.communicate(timeout=self.timeout)
            except BaseException:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                p.communicate()
                raise
            if p.returncode != 0:
                raise RuntimeError("exit %d" % p.returncode)
            return self._read(stdout, out)

    def play_pair(self, cand, base, unit, budget):
        mp, _, seed = unit.rpartition(":")
        scores, runs, t0, fail = [], 0, time.perf_counter(), None
        for slot_a, slot_b, cand_is_a in ((cand, base, True), (base, cand, False)):
            runs += 1
            try:
                w = self._run_once(slot_a, slot_b, mp, int(seed), budget)
            except subprocess.TimeoutExpired:
                fail = "timeout"
                break
            except Exception as e:      # exit code, unreadable result, missing file: never skipped silently
                fail = "%s:%s" % (type(e).__name__, e)
                break
            cw = 1.0 if (w == "a") == cand_is_a else 0.0
            scores.append(0.5 if w == "draw" else cw)
        cost = {"runs": runs, "wall_s": time.perf_counter() - t0}
        if fail:
            return PairResult(d=None, cost=cost, flags=["run_failed"], detail=fail)
        return PairResult(d=scores[0] + scores[1] - 1, cost=cost)

    def currencies(self):
        return ["runs", "wall_s"]

    def game_name(self):
        return "command"
