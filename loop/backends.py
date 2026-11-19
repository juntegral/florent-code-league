"""Back ends of the loop. A `Kit` bundles what the referee needs from the outside world:
  score_backend(maps, seed_lo, seed_hi) -> harness Backend  (for harness.core.race.score: pairs on units 'map:seed')
  health(cand, opp, map, seed, seat) -> dict(ran, ti, buildings, exceptions, tle, detail)   (one game, the candidate in `seat`)
  version() -> text that goes into the era key
Two kinds: `command` (the real `fcode run`, via harness/core/backends/command.py) and `fake` (a model with known strengths,
used by loop/tests/ and for dry runs). Standard library only."""
import hashlib
import json
import os
import shlex
import signal
import subprocess
import tempfile
import threading
from statistics import NormalDist

from loop import common  # noqa: F401  (puts the repo root on sys.path)
from harness.core.backends.command import CommandBackend  # noqa: E402

_ND = NormalDist()


def _u(*parts):
    h = hashlib.sha256(repr(parts).encode()).digest()
    return (int.from_bytes(h[:8], "big") + 0.5) / 2.0 ** 64


# ---------------------------------------------------------------- real

class GameCounter:
    """Counts `fcode run` processes in a file and refuses to start more than `cap` (a safety belt for dry runs)."""

    def __init__(self, path, cap):
        self.path, self.cap, self.lock = path, cap, threading.Lock()

    def take(self):
        with self.lock:
            try:
                with open(self.path) as f:
                    n = int(f.read().strip() or 0)
            except (FileNotFoundError, ValueError):
                n = 0
            if self.cap is not None and n >= self.cap:
                raise RuntimeError("game cap %d reached" % self.cap)
            with open(self.path, "w") as f:
                f.write(str(n + 1))
            return n + 1


class CountedCommandBackend(CommandBackend):
    def __init__(self, config, counter=None):
        super().__init__(config)
        self.counter = counter

    def _run_once(self, a, b, mp, seed, budget):
        if self.counter:
            self.counter.take()
        return super()._run_once(a, b, mp, seed, budget)


def parse_v1_stderr(stderr):
    """The bots' summary lines `V1 {json}` (cumulative per unit) -> totals of errors, turns over 10 ms, interrupted turns."""
    last = {}
    for ln in stderr.splitlines():
        if ln.startswith("V1 "):
            try:
                d = json.loads(ln[3:])
                last[(d.get("team"), d.get("id"))] = d
            except ValueError:
                pass
    out = {"errors": 0, "over10": 0, "interrupted": 0}
    for d in last.values():
        for k in out:
            out[k] += int(d.get(k, 0))
    return out


class CommandKit:
    kind = "command"

    def __init__(self, cfg, root, counter=None):
        self.cfg, self.root, self.counter = cfg, root, counter

    def score_backend(self, maps, seed_lo, seed_hi):
        c = self.cfg
        conf = {"run": c["run"], "result": c["result"], "timeout_s": c.get("timeout_s", 600),
                "maps": list(maps), "maps_by_phase": {"score": list(maps)},
                "seed_ranges": {"select": [10 ** 6, 10 ** 6], "confirm": [10 ** 6 + 1, 10 ** 6 + 1], "score": [seed_lo, seed_hi]}}
        if c.get("margin"):
            conf["margin"] = c["margin"]          # the second score m (harness core_spec section 10)
        return CountedCommandBackend(conf, self.counter)

    def _entry(self, bot, prefer_report):
        p = bot if os.path.isabs(bot) else os.path.join(self.root, bot)
        if os.path.isdir(p) and prefer_report and os.path.exists(os.path.join(p, "c_report.py")):
            return bot.rstrip("/") + "/c_report.py"
        return bot

    def _play(self, a, b, mp, seed):
        """One game through the run template. -> (res, js, stderr): res has detail / exceptions / tle set when the run failed
        (then js is None), js is the result line parsed."""
        c = self.cfg
        res = {"detail": "", "exceptions": 0, "tle": 0}
        with tempfile.TemporaryDirectory() as td:
            out = os.path.join(td, "out.replay26")
            fm = dict(a=a, b=b, map=mp, seed=seed, out=out, budget="")
            toks = [t.format(**fm) for t in shlex.split(c["run"])]
            if self.counter:
                self.counter.take()
            p = subprocess.Popen(toks, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL,
                                 start_new_session=True, cwd=self.root)
            try:
                so, se = p.communicate(timeout=c.get("timeout_s", 600))
            except BaseException:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                p.communicate()
                res["detail"] = "timeout"
                res["tle"] = 1
                return res, None, ""
        if p.returncode != 0:
            res["detail"] = "exit %d" % p.returncode
            res["exceptions"] = 1
            return res, None, ""
        try:
            js = json.loads(so.strip().splitlines()[-1])
        except (ValueError, IndexError):
            res["detail"] = "unreadable result"
            res["exceptions"] = 1
            return res, None, ""
        return res, js, se

    def health(self, cand, opp, mp, seed, seat):
        """One game, the candidate in `seat` ('A' or 'B') against `opp`; reads the bot's own summary lines on stderr."""
        ce = self._entry(cand, True)
        a, b = (ce, opp) if seat == "A" else (opp, ce)
        res = {"ran": False, "ti": None, "buildings": None, "exceptions": 0, "tle": 0, "detail": ""}
        r, js, se = self._play(a, b, mp, seed)
        if js is None:
            res.update(detail=r["detail"], exceptions=r["exceptions"], tle=r["tle"])
            return res
        me = seat.lower()
        res["ran"] = True
        res["ti"] = js.get(me + "_titanium_collected")
        res["buildings"] = js.get(me + "_buildings")
        # a win by destroying the enemy core is no idle bot, whatever it collected or still stands (docs/rules-audit.md finding 1)
        res["won_decisive"] = js.get("winner") == seat and js.get("win_condition") in ("core_destroyed", "resigned")
        v = parse_v1_stderr(se)
        res["exceptions"] = v["errors"] + se.count("Traceback (most recent call last)")
        res["tle"] = v["over10"] + v["interrupted"]
        return res

    def game(self, bot, opp, mp, seed):
        """One game with `bot` in seat A against `opp` (plain entries, no report wrapper). -> dict(ran, winner, a_ti, b_ti, detail)."""
        r, js, _ = self._play(bot, opp, mp, seed)
        if js is None:
            return {"ran": False, "winner": None, "a_ti": None, "b_ti": None, "detail": r["detail"]}
        return {"ran": True, "winner": js.get("winner"), "a_ti": js.get("a_titanium_collected"), "b_ti": js.get("b_titanium_collected"),
                "detail": ""}

    def version(self):
        toks = shlex.split(self.cfg.get("version_cmd", ".venv/bin/fcode --version"))
        try:
            return subprocess.run(toks, cwd=self.root, capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception as e:      # noqa: BLE001
            return "unknown:%s" % type(e).__name__


# ---------------------------------------------------------------- fake

class FakeBackend(CommandBackend):
    """Pairs of a strength model. Spec -> strength from fake['strengths'] (default fake['default_strength']). One pair has
    E[d] = (s_cand - s_base) + map effects + matchup bonus; each of the two games is a Bernoulli draw from a hash, so the
    result is a pure function of (seed, specs, map, seed number). Map effects (fake['map_sd']) make maps differ per bot, like
    real clusters do. The margin m of a pair (model, an assumption of these tests): each of the two games gives the candidate the share
    clamp(0.5 + m_scale * mu + m_sd * z), z a standard normal drawn from a hash, mu as above; m = (share 1 + share 2) / 2 - 0.5.
    fake['m_scale'] (default 0.25) and fake['m_sd'] (default 0.05) set it; fake['no_margin'] = True gives no m."""

    def __init__(self, config, fake):
        super().__init__(config)
        self.fake = fake

    def _strength(self, spec):
        return float(self.fake.get("strengths", {}).get(spec, self.fake.get("default_strength", 0.0)))

    def _map_eff(self, spec, mp):
        sd = float(self.fake.get("map_sd", 0.0))
        return sd * _ND.inv_cdf(_u(self.fake.get("seed", 0), "eff", spec, mp)) if sd else 0.0

    def _bonus(self, a, b):
        m = self.fake.get("matchups", {})
        return float(m.get(a + "|" + b, 0.0)) - float(m.get(b + "|" + a, 0.0))

    def play_pair(self, cand, base, unit, budget):
        from harness.core.backend import PairResult
        mp, _, seed = unit.rpartition(":")
        mu = self._strength(cand) - self._strength(base) + self._map_eff(cand, mp) - self._map_eff(base, mp) + self._bonus(cand, base)
        p = min(1.0, max(0.0, 0.5 + mu / 2))
        if unit in self.fake.get("fail_units", []):
            return PairResult(d=None, cost={"runs": 1, "wall_s": 0.0}, flags=["run_failed"], detail="fake failure")
        sc = [1.0 if _u(self.fake.get("seed", 0), "g", cand, base, unit, g) < p else 0.0 for g in (0, 1)]
        m = None
        if not self.fake.get("no_margin"):
            ms, sd = float(self.fake.get("m_scale", 0.25)), float(self.fake.get("m_sd", 0.05))
            q = [min(1.0, max(0.0, 0.5 + ms * mu + sd * _ND.inv_cdf(_u(self.fake.get("seed", 0), "q", cand, base, unit, g)))) for g in (0, 1)]
            m = (q[0] + q[1]) / 2 - 0.5
        return PairResult(d=sc[0] + sc[1] - 1, cost={"runs": 2, "wall_s": 0.0}, m=m)


class FakeKit:
    kind = "fake"

    def __init__(self, fake):
        self.fake = fake
        self._calls = {}

    def score_backend(self, maps, seed_lo, seed_hi):
        conf = {"run": "true", "result": {"kind": "json", "path": ["w"], "table": {"a": "a"}}, "maps": list(maps),
                "maps_by_phase": {"score": list(maps)},
                "seed_ranges": {"select": [10 ** 6, 10 ** 6], "confirm": [10 ** 6 + 1, 10 ** 6 + 1], "score": [seed_lo, seed_hi]}}
        return FakeBackend(conf, self.fake)

    def health(self, cand, opp, mp, seed, seat):
        d = self.fake.get("defects", {}).get(cand, {}).get(seat)
        key = (cand, mp, seat)
        self._calls[key] = self._calls.get(key, 0) + 1
        if d == "tle_once":                      # a time cut that shows on the first run only (a loaded machine)
            d = "tle" if self._calls[key] == 1 else None
        ok = {"ran": True, "ti": 4000 + int(_u(cand, mp, seat) * 1000), "buildings": 20, "exceptions": 0, "tle": 0, "detail": ""}
        if d == "ti0":
            ok.update(ti=0, buildings=1)
        elif d == "exc":
            ok.update(exceptions=2)
        elif d == "tle":
            ok.update(tle=3)
        return ok

    def game(self, bot, opp, mp, seed):
        """Result of a game as a function of (the bot's canonical name, opponent, map, seed). `fake["aliases"]` maps a spec to the
        spec it behaves exactly like (an off-switch configuration of the champion); unaliased specs differ at random."""
        al = self.fake.get("aliases", {})
        b0 = al.get(bot, bot)
        n = self._calls.get(("game", bot, mp, seed), 0) + 1
        self._calls[("game", bot, mp, seed)] = n
        tag = (b0, opp, mp, seed) if bot not in self.fake.get("unstable", []) else (b0, opp, mp, seed, n)
        a_ti = 1000 + int(_u(*tag, "a") * 4000) // 10 * 10
        b_ti = 1000 + int(_u(*tag, "b") * 4000) // 10 * 10
        return {"ran": True, "winner": "A" if a_ti > b_ti else "B", "a_ti": a_ti, "b_ti": b_ti, "detail": ""}

    def version(self):
        return self.fake.get("version", "fake 1")


def make_kit(spec, root, counter_path=None, cap=None):
    """spec: {"kind": "command", ...template...} or {"kind": "fake", ...model...}."""
    kind = spec.get("kind", "command")
    if kind == "fake":
        return FakeKit(spec)
    counter = GameCounter(counter_path, cap) if counter_path else None
    return CommandKit(spec, root, counter)
