"""v90: play race orders vs an idle bot (the economy alone; the TF races do not touch us) and read the three tiebreak
numbers at r1000 from the replay: (Ti collected, live harvesters, Ti stored, tracebacks).
A candidate is (map, core, seat dict); it is written into a copy of BASE (an mkup.py folder of bots/v15) as
race_sched_v90.py (SCHEDS_V90, read last by race_sched.py).  Library: from eval90 import Ev; Ev(BASE, SCR).run(cands).
CLI:  python3 -I eval90.py BASE SCR DATA.py ...   (make_data outputs: every seat in them, scored)"""
import hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
SEAT_A = {"varanger": (2, 2), "oresund": (3, 9), "inari": (2, 11)}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"


def load(path):
    g = {}
    exec(open(path).read(), g)
    return g["SCHEDS"]


def stats(rep, side):
    d = decode.decode(rep, with_entities=True)
    last = d["rounds"][-1][side]
    return last["titanium_collected"], last["kinds"].get("harvester", 0), last["titanium"]


class Ev:
    def __init__(self, base, scr, par=4, extra=None):
        self.base, self.scr, self.par, self.extra = base, scr, par, extra or {}
        os.makedirs(scr, exist_ok=True)
        self.idle = os.path.join(scr, "idle")
        os.makedirs(self.idle, exist_ok=True)
        open(os.path.join(self.idle, "main.py"), "w").write(IDLE)

    def one(self, m, core, seat, opp=None, seed=1):
        key = hashlib.sha256(repr((m, core, seat, opp, seed, sorted(self.extra.items()))).encode()).hexdigest()[:16]
        d = os.path.join(self.scr, "c", key)
        shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(self.base, d)
        for n, txt in self.extra.items():
            open(os.path.join(d, n), "w").write(txt)
        if seat is not None:
            open(os.path.join(d, "race_sched_v90.py"), "w").write("SCHEDS_V90 = %r\n" % ({m: {tuple(core): seat}},))
        a_seat = tuple(core) == SEAT_A[m]
        o = opp or self.idle
        a, b = (d, o) if a_seat else (o, d)
        rep = os.path.join(self.scr, "r_%s.replay26" % key)
        p = subprocess.run([FCODE, "run", a, b, os.path.join(MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                            "--json", "--replay", rep], capture_output=True, text=True, timeout=900)
        err = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
        try:
            us = stats(rep, "A" if a_seat else "B")
            th = stats(rep, "B" if a_seat else "A")
            w = json.loads(p.stdout).get("winner")
        except Exception as e:  # noqa: BLE001
            us, th, w = (-1, -1, -1), (-1, -1, -1), repr(e)[:80]
        if os.path.exists(rep):
            os.remove(rep)
        shutil.rmtree(d, ignore_errors=True)
        return us, th, err, w

    def run(self, cands):
        with ThreadPoolExecutor(self.par) as ex:
            return list(ex.map(lambda c: self.one(*c), cands))


if __name__ == "__main__":
    base, scr = sys.argv[1], sys.argv[2]
    ev = Ev(base, scr)
    cands = [(m, c, s) for f in sys.argv[3:] for m, dd in load(f).items() for c, s in dd.items()]
    for (m, c, s), r in zip(cands, ev.run(cands)):
        print(m, c, s.get("src"), "server", s.get("final"), "local us", r[0], "tb", r[2])
