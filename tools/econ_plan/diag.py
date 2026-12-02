"""Diagnose a seat order in the model: when the harvesters stood, scale, pulse count, collected over time, stalls.
  python3 -I diag.py MAP CX CY (ORDER.json[:index] | module:VAR)"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "bots", "v15"))
import board as B  # noqa: E402
import sim as SM  # noqa: E402


def load(spec, m, core):
    if ".json" in spec:
        f, _, i = spec.partition(":")
        d = json.load(open(f))
        seat = d[int(i or 0)]["seat"] if isinstance(d, list) else d["seat"]
    else:
        mod, var = spec.split(":")
        seat = getattr(__import__(mod), var)[m][tuple(core)]
    seat = dict(seat)
    seat["ops"] = {int(k): [tuple(x) for x in v] for k, v in seat["ops"].items()}
    seat["spawns"] = [tuple(x) for x in seat["spawns"]]
    return seat


class DSim(SM.Sim):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.hbuild = {}
        self.nbuild = {}
        self.scales = []

    def build(self, kind, t, d, r):
        super().build(kind, t, d, r)
        self.nbuild[kind] = self.nbuild.get(kind, 0) + 1
        if kind == "harvester":
            self.hbuild.setdefault(t, []).append(r)


def main():
    m, core, spec = sys.argv[1], (int(sys.argv[2]), int(sys.argv[3])), sys.argv[4]
    b = B.Board(m)
    seat = load(spec, m, core)
    s = DSim(b, core, seat)
    log = []
    for r in range(1000):
        s.core_turn(r)
        for bot in list(s.bots):
            if bot.alive and bot.born < r:
                s.bot_turn(bot, r)
        s.distribute(r)
        if r % 4 == 3:
            s.ti += 10
        log.append((s.col, s.scale, s.ti, sum(1 for bt in s.bots if bt.alive)))
    first = sorted(v[0] for v in s.hbuild.values())
    multi = {t: len(v) for t, v in s.hbuild.items() if len(v) > 1}
    print("harvester first builds (sorted):", first)
    print("pulses per tile:", multi, "total builds", s.nbuild)
    for r in (50, 100, 150, 200, 300, 500, 700, 900, 999):
        print("r%d collected %d scale %d stock %d alive %d" % ((r,) + log[r]))
    print("end", (s.col, sum(1 for bd in s.bld.values() if bd.kind == 'harvester'), s.ti))
    print("spawns", seat["spawns"], "deaths", seat["deaths"])


if __name__ == "__main__":
    main()
