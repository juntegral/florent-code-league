"""Florent adapter for the judge core (harness/eval, vendored from judgment-node-tree; DESIGN: harness/eval/DESIGN.md).

Everything game-specific lives here: the engine command, where maps are, how a result is read, and the engine's
identity. A game is `fcode run A B MAP --seed S --tle 10 --json --mark 0 --replay SCRATCH/r.replay26` (CLAUDE.md
"로컬 대전"), run with FCODE_NO_UPDATE_CHECK=1 so the CLI never goes to the network, in a private scratch folder (so no
fcode.toml is found and the replay never lands in the repo). The replay is read back, reduced to its per-turn state hash
(tools/fastrun/statehash.py: every recorded change except the measured CPU time) and deleted.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools", "fastrun"))
from harness.eval.adapter import Adapter, GameSpec, Outcome  # noqa: E402
import statehash  # noqa: E402

TLE_MS = 10            # the server's turn limit (fcode run --help: "server uses 10"); CLAUDE.md "--tle 10"
REPLAY = "r.replay26"
# A bot can play differently from run to run by itself when its source
#  - reads machine time: calls the CPU-time API, or imports time or datetime in any form (`import time`,
#    `import os, time`, `from time import`, `import datetime`), since the engine measures thread CPU time per turn and
#    bots/v15 and bots/v16 decide how much to compute from it, or
#  - draws from an unseeded generator: the module-level one (random.shuffle, from random import ...; bots/starter does
#    this, and check e found all 42 of its replays differed while every winner matched), `random` imported under another
#    name (`import random as r`: the alias's calls cannot be told apart, so the import itself counts), a private
#    generator made without a seed (`random.Random()`), or OS entropy (SystemRandom, os.urandom, secrets, uuid1/uuid4).
#    A private random.Random(<seed>) is fine.
# Such games are not reproducible move for move. The pattern errs on the side of "may vary": a false positive only
# keeps a game out of same-play trust (DESIGN 5.3), a false negative would let an unchecked game be trusted.
MAY_VARY = re.compile(
    rb"get_cpu_time_elapsed"
    rb"|^[ \t]*import[ \t][^#\n]*\b(time|datetime)\b"                # import time / import os, time / import datetime
    rb"|^[ \t]*from[ \t]+(time|datetime|random)[ \t]+import\b"
    rb"|^[ \t]*import[ \t][^#\n]*\brandom[ \t]+as\b"                # import random as r
    rb"|\brandom\.(?!Random\b)[A-Za-z_]+[ \t]*\("                    # random.shuffle(...), random.seed(...)
    rb"|\bRandom[ \t]*\([ \t]*\)"                                  # random.Random() without a seed
    rb"|\b(SystemRandom|urandom|secrets|uuid1|uuid4)\b", re.M)


def _venv():
    """The fcode virtualenv: $FCODE_VENV, this checkout's .venv, or the main clone's .venv (worktrees have none)."""
    cands = [os.environ.get("FCODE_VENV"), os.path.join(ROOT, ".venv")]
    try:
        common = subprocess.run(["git", "-C", ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True).stdout.strip()
        if common:
            cands.append(os.path.join(os.path.dirname(common), ".venv"))
    except OSError:
        pass
    for c in cands:
        if c and os.path.isfile(os.path.join(c, "bin", "fcode")):
            return os.path.abspath(c)
    raise RuntimeError("no fcode virtualenv found (set FCODE_VENV)")


class FlorentAdapter(Adapter):
    name = "florent"
    default_bot_path = "bots/v16"          # the active line (CLAUDE.md "새 코드는 bots/v16")
    time_sensitive = True                  # turn limit in thread CPU time, and bots that read it (DESIGN 7)

    def __init__(self):
        self.venv = _venv()
        self.fcode = os.path.join(self.venv, "bin", "fcode")
        pk = glob.glob(os.path.join(self.venv, "lib", "python3.*", "site-packages", "fcode"))
        if len(pk) != 1:
            raise RuntimeError("fcode package not found in %s" % self.venv)
        self.pkg = pk[0]
        self._engine = None
        self.timeout_s = self._timeout()

    def repo_root(self):
        return ROOT

    def ledger_path(self):
        return os.path.join(HERE, "same-play.jsonl")

    def engine_identity(self):
        """fcode version (dist-info name and its METADATA Version) + sha256 of every file of the installed fcode package
        (the Rust engine .so, _types.py, CLI) + the interpreter the venv runs on (full sys.version and a sha256 of the
        executable's bytes: bots run on it and turns are timed in CPU time). Any change there is a new engine."""
        if self._engine is None:
            h = hashlib.sha256()
            for base, dirs, files in os.walk(self.pkg):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                for f in sorted(files):
                    p = os.path.join(base, f)
                    with open(p, "rb") as fh:
                        h.update(os.path.relpath(p, self.pkg).encode() + b"\0" + fh.read() + b"\0")
            dist = sorted(glob.glob(os.path.join(os.path.dirname(self.pkg), "fcode-*.dist-info")))
            versions = []
            for d in dist:
                with open(os.path.join(d, "METADATA"), encoding="utf-8") as f:
                    versions += [ln.split(":", 1)[1].strip() for ln in f if ln.startswith("Version:")][:1]
            py = os.path.realpath(os.path.join(self.venv, "bin", "python"))
            with open(py, "rb") as f:
                py_sha = hashlib.sha256(f.read()).hexdigest()
            py_ver = subprocess.run([py, "-I", "-c", "import sys; print(sys.version)"], capture_output=True, text=True,
                                    check=True).stdout.strip()
            self._engine = {"fcode": [os.path.basename(d) for d in dist], "fcode_version": versions,
                            "files": h.hexdigest(), "python": os.path.basename(py), "python_version": py_ver,
                            "python_sha256": py_sha}
        return self._engine

    def source_files(self):
        return [os.path.abspath(__file__), os.path.join(ROOT, "tools", "fastrun", "statehash.py")]

    def maps(self):
        """Generated maps only (CLAUDE.md "판정은 생성 지도(maps/bank, maps/dev)에서 한다"), from the judge's checkout."""
        return sorted(glob.glob(os.path.join(ROOT, "maps", "bank", "*.map26")) +
                      glob.glob(os.path.join(ROOT, "maps", "dev", "*.map26")))

    def game_params(self):
        return {"tle_ms": TLE_MS}

    def _timeout(self):
        """Wall-clock limit of one game, from the engine's own bounds: at most MAX_TURNS turns, each with at most
        2 * MAX_TEAM_UNITS units, each held to TLE_MS of CPU -> 1000 * 100 * 10 ms = 1000 s, about 100x a real game
        (~9 s). A game still running then is hung (the limit did not hold), so killing it loses no real game."""
        with open(os.path.join(self.pkg, "_types.py"), encoding="utf-8") as f:
            src = f.read()
        turns = int(re.search(r"MAX_TURNS\s*=\s*(\d+)", src).group(1))
        units = int(re.search(r"MAX_TEAM_UNITS\s*=\s*(\d+)", src).group(1))
        return turns * 2 * units * TLE_MS / 1000.0

    def may_vary(self, bot_dir):
        for base, _, files in os.walk(bot_dir):
            for f in files:
                if f.endswith(".py"):
                    with open(os.path.join(base, f), "rb") as fh:
                        if MAY_VARY.search(fh.read()):
                            return True
        return False

    def spec(self, a_dir, b_dir, map_path, seed, scratch):
        argv = [self.fcode, "run", os.path.join(a_dir, "main.py"), os.path.join(b_dir, "main.py"), map_path,
                "--seed", str(seed), "--tle", str(TLE_MS), "--json", "--mark", "0",
                "--replay", os.path.join(scratch, REPLAY)]
        return GameSpec(argv=argv, env={"FCODE_NO_UPDATE_CHECK": "1"}, cwd=scratch, timeout_s=self.timeout_s,
                        scratch=scratch, collect=[REPLAY])

    def parse(self, rr):
        if rr.returncode != 0:
            return Outcome(winner=None, error="fcode exit %s: %s" % (rr.returncode, (rr.stderr or rr.stdout)[-300:]))
        try:
            d = json.loads(rr.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return Outcome(winner=None, error="unreadable fcode output: %r" % rr.stdout[-200:])
        if "error" in d:
            return Outcome(winner=None, error="fcode error: %s" % d["error"])
        w = d.get("winner")
        if w not in ("A", "B"):
            if d.get("win_condition") != "timeout":
                return Outcome(winner=None, error="unknown result %r / %r" % (w, d.get("win_condition")))
            w = "draw"
        rp = rr.artifacts.get(REPLAY)
        if not rp:
            return Outcome(winner=None, error="no replay written")
        s = statehash.summarize(rp)
        tle = s["tle"]
        info = {"turns": d.get("turns"), "cond": d.get("win_condition"), "tle_a": tle.get("A", 0),
                "tle_b": tle.get("B", 0), "tracebacks": s["tb"], "a_ti": d.get("a_titanium_collected"),
                "b_ti": d.get("b_titanium_collected")}
        return Outcome(winner=w, digest=s["final"], time_events=tle.get("A", 0) + tle.get("B", 0), info=info)
