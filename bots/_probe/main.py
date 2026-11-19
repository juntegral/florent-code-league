"""Measurement copy of the starter bot (not a competition bot; never submit).

Behaviour is the starter's (`starter_copy.py` is a byte-for-byte copy of `bots/starter/main.py`,
checked by `experiments/2026-11-19-env/m0_check_probe.py`). This wrapper adds two things,
both switched by environment variables so one file serves every measurement:

  PROBE_SEED=<int>   replace the starter's unseeded `random` by a per-unit generator seeded from
                     (PROBE_SEED, team, first round, first position). Units do not share Python
                     state (each unit has its own module instance), so the seed has to be
                     derived per unit from things that are the same in a replayed game.
  PROBE_CPU=1        record `ct.get_cpu_time_elapsed()` at the end of every run() and print a
                     cumulative summary line per unit to stderr every 100 rounds:
                     PROBE {"team","id","type","round","n","sum_us","max_us","over5","over8","over10","interrupted"}
                     `interrupted` counts rounds whose run() did not reach its end (time limit).

The sandbox rejects `finally` and bare `except`, so the wrapper uses neither.
"""
import json
import os
import random
import sys

import starter_copy as base
from fcode import Controller, Team

_SEED = os.environ.get("PROBE_SEED")
_CPU = os.environ.get("PROBE_CPU") == "1"


class Player:
    def __init__(self):
        self.inner = base.Player()
        self.seeded = False
        self.in_run = False
        self.n = 0
        self.sum_us = 0
        self.max_us = 0
        self.over5 = 0
        self.over8 = 0
        self.over10 = 0
        self.interrupted = 0

    def run(self, ct: Controller) -> None:
        if self.in_run:
            self.interrupted += 1
        self.in_run = True
        if _SEED is not None and not self.seeded:
            p = ct.get_position()
            t = 0 if ct.get_team() == Team.A else 1
            s = (((int(_SEED) * 1000 + ct.get_current_round()) * 2 + t) * 64 + p.x) * 64 + p.y
            base.random = random.Random(s)
            self.seeded = True
        self.inner.run(ct)
        if _CPU:
            us = ct.get_cpu_time_elapsed()
            self.n += 1
            self.sum_us += us
            if us > self.max_us:
                self.max_us = us
            if us > 5000:
                self.over5 += 1
            if us > 8000:
                self.over8 += 1
            if us > 10000:
                self.over10 += 1
            r = ct.get_current_round()
            if r % 100 == 99:
                print("PROBE " + json.dumps({
                    "team": "A" if ct.get_team() == Team.A else "B", "id": ct.get_id(),
                    "type": ct.get_entity_type().value, "round": r, "n": self.n,
                    "sum_us": self.sum_us, "max_us": self.max_us, "over5": self.over5,
                    "over8": self.over8, "over10": self.over10, "interrupted": self.interrupted,
                }), file=sys.stderr)
        self.in_run = False
