"""v62 race-schedule optimiser: evaluate candidate seat schedules by local games (docs/build-v62-race-opt-2026-11-29.md).
A candidate is one seat of one map (SCHEDS[map][core]); it is written into a copy of the bot folder BASE (an mkup.py
v60log folder of bots/v15) as race_sched_data.py and played vs an idle bot (no contact: the economy alone) in its seat.
The score is our titanium collected at r1000 from the result JSON. At most 3 games run at once.
  from evalsched import Evaluator; ev = Evaluator(BASE, SCR); ev.run([(map, core, seat), ...]) -> [ti, ...]"""
import hashlib
import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
SEAT_A = {"varanger": (2, 2), "oresund": (3, 9), "inari": (2, 11), "gotland": (2, 2)}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def load_scheds(path):
    g = {}
    exec(open(path).read(), g)
    return g["SCHEDS"]


def write_data(path, scheds, header):
    with open(path, "w") as fo:
        fo.write('"""%s"""\n\nSCHEDS = %r\n' % (header, scheds))


class Evaluator:
    def __init__(self, base, scr, scheds, seed=1, opp=None):
        self.base, self.scr, self.scheds, self.seed = base, scr, scheds, seed
        os.makedirs(scr, exist_ok=True)
        self.idle = opp or os.path.join(scr, "idle")
        if opp is None:
            os.makedirs(self.idle, exist_ok=True)
            open(os.path.join(self.idle, "main.py"), "w").write(IDLE)
        self.cache = {}
        self.n = 0

    def _folder(self, key, m, core, seat):
        d = os.path.join(self.scr, "c", key)
        if not os.path.exists(os.path.join(d, "main.py")):
            os.makedirs(d, exist_ok=True)
            for n in os.listdir(self.base):
                if n != "race_sched_data.py" and n.endswith(".py"):
                    shutil.copyfile(os.path.join(self.base, n), os.path.join(d, n))
            sc = {mm: dict(v) for mm, v in self.scheds.items()}
            sc[m][core] = seat
            write_data(os.path.join(d, "race_sched_data.py"), sc, "v62 optimiser candidate")
        return d

    def one(self, m, core, seat):
        key = hashlib.sha256(repr((m, core, seat, self.seed)).encode()).hexdigest()[:16]
        if key in self.cache:
            return self.cache[key]
        d = self._folder(key, m, core, seat)
        a_seat = tuple(core) == SEAT_A[m]
        a, b = (d, self.idle) if a_seat else (self.idle, d)
        rep = os.path.join(self.scr, "r_%s.replay26" % key)
        p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(self.seed), "--tle", "10",
                            "--json", "--replay", rep], capture_output=True, text=True, timeout=600)
        try:
            res = json.loads(p.stdout)
            ti = res["a_titanium_collected" if a_seat else "b_titanium_collected"]
            stock = res["a_titanium" if a_seat else "b_titanium"]
        except Exception:
            ti, stock = -1, -1
        err = sum(1 for x in p.stderr.splitlines() if "Traceback" in x)
        if os.path.exists(rep):
            os.remove(rep)
        shutil.rmtree(d, ignore_errors=True)
        out = (ti, stock, err)
        self.cache[key] = out
        self.n += 1
        return out

    def run(self, cands):
        with ThreadPoolExecutor(3) as ex:
            return list(ex.map(lambda c: self.one(*c), cands))
