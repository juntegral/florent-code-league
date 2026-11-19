"""Run local matches with `fcode run` and keep the replay (used by test_decode.py and example runs).
Usage as a module: from matchrun import run_games. Each game: dict(a, b, map, seed, env=None). Always --tle 10, at most 4
processes at once. Replays go to a scratch folder outside the repo (FLORENT_SCRATCH, default <tmp>/florent-replays)."""
import json
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
SCRATCH = os.environ.get("FLORENT_SCRATCH") or os.path.join(tempfile.gettempdir(), "florent-replays")


def tag(g):
    return "%s_vs_%s_%s_s%d" % (os.path.basename(g["a"]).replace(".py", ""), os.path.basename(g["b"]).replace(".py", ""),
                                g["map"].replace("/", "_"), g["seed"])


def run_game(g):
    os.makedirs(SCRATCH, exist_ok=True)
    replay = os.path.join(SCRATCH, tag(g) + ".replay26")
    cmd = [FCODE, "run", g["a"], g["b"], "maps/%s.map26" % g["map"], "--seed", str(g["seed"]), "--tle", "10",
           "--mark", "0", "--json", "--replay", replay]
    env = dict(os.environ)
    env.update(g.get("env") or {})
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    out = {"game": g, "cmd": " ".join(cmd).replace(ROOT + "/", ""), "exit": p.returncode, "replay": replay,
           "wall_s": round(time.perf_counter() - t0, 1)}
    try:
        res = json.loads(p.stdout.strip().splitlines()[-1])
        res.pop("replay", None)
        out["result"] = res
    except (ValueError, IndexError):
        out["result"] = None
        out["stderr"] = p.stderr[-400:]
    return out


def run_games(games, procs=4):
    procs = min(procs, 4)  # operating rule: at most 4 processes
    with ThreadPoolExecutor(procs) as ex:
        return list(ex.map(run_game, games))
