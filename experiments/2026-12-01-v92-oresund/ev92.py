"""v92 oresund: play an oresund race order (one seat dict per core) vs an idle bot, or vs OPP, and read the tiebreak
tuple at r1000 (Ti collected, live harvesters, Ti stored) and the per-round tail (docs/build-v92-oresund-2026-12-01.md).
The order is written into a copy of BASE (an mkup.py folder of bots/v15) as race_sched_v90.py (SCHEDS_V90 is read
last by race_sched.py; inari/varanger entries of that copy are not used on oresund).
Library: Ev(BASE, SCR, par).run([(core, seat, opp, seed, tail), ...]) -> [(us, them, tracebacks, winner, tail_rows)]."""
import hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
SEAT_A = (3, 9)
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def load(path, m="oresund"):
    g = {}
    exec(open(path).read(), g)
    k = [x for x in g if x.startswith("SCHEDS")][0]
    return g[k][m]


def row(d, side, i):
    x = d["rounds"][i][side]
    return (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"])


class Ev:
    def __init__(self, base, scr, par=4):
        self.base, self.scr, self.par = base, scr, par
        os.makedirs(scr, exist_ok=True)
        self.idle = os.path.join(scr, "idle")
        os.makedirs(self.idle, exist_ok=True)
        open(os.path.join(self.idle, "main.py"), "w").write(IDLE)

    def one(self, core, seat, opp=None, seed=1, tail=0, keep=None):
        key = hashlib.sha256(repr((core, seat, opp, seed)).encode()).hexdigest()[:16]
        d = os.path.join(self.scr, "c", key)
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.base, d)
        if seat is not None:
            open(os.path.join(d, "race_sched_v90.py"), "w").write("SCHEDS_V90 = %r\n" % ({"oresund": {tuple(core): seat}},))
        a_seat = tuple(core) == SEAT_A
        o = opp or self.idle
        a, b = (d, o) if a_seat else (o, d)
        rep = keep or os.path.join(self.scr, "r_%s.replay26" % key)
        p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, "oresund.map26"), "--seed", str(seed), "--tle", "10",
                            "--json", "--replay", rep], capture_output=True, text=True, timeout=900)
        err = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
        us_s, th_s = ("A", "B") if a_seat else ("B", "A")
        rows = []
        try:
            dd = decode.decode(rep, with_entities=True)
            us, th = row(dd, us_s, -1), row(dd, th_s, -1)
            rows = [(i, row(dd, us_s, i)) for i in range(len(dd["rounds"]) - tail, len(dd["rounds"]))] if tail else []
            js = json.loads(p.stdout)
            w = js.get("winner")
        except Exception as e:  # noqa: BLE001
            us, th, w = (-1, -1, -1), (-1, -1, -1), repr(e)[:80]
        if not keep and os.path.exists(rep):
            os.remove(rep)
        shutil.rmtree(d, ignore_errors=True)
        return us, th, err, w, rows

    def run(self, cands):
        with ThreadPoolExecutor(self.par) as ex:
            return list(ex.map(lambda c: self.one(*c), cands))
