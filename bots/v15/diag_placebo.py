"""Diagnosis only (loop/selfplay_filter.py placebo arm): the BASE entry named by the environment variable PLACEBO_BASE (a v15
entry module, e.g. main_ship3d) with debug.placebo_from = int(PLACEBO_FROM): from that round each builder re-seeds its
tie-break rng once, as bots/v13 debug.placebo_from does (random.Random((id ^ 0x5bd1e995) + R)); nothing else changes.
PLACEBO_FROM unset or empty = None = identical to the base entry. Not an upload entry."""
import importlib
import os
import random

import botcore
import builder

_pf = os.environ.get("PLACEBO_FROM")
_pf = int(_pf) if _pf else None
_orig_make = botcore.make_player


def _make(cfg):
    cfg["debug"]["placebo_from"] = _pf
    return _orig_make(cfg)


_orig_turn = builder.Builder.turn


def _turn(self, ct):
    pf = self.cfg["debug"].get("placebo_from")
    if pf is not None and ct.get_current_round() >= pf and not getattr(self, "_placebo_done", False):
        self._placebo_done = True
        self.rng = random.Random((ct.get_id() ^ 0x5bd1e995) + pf)
    return _orig_turn(self, ct)


botcore.make_player = _make
builder.Builder.turn = _turn
_base = importlib.import_module(os.environ.get("PLACEBO_BASE", "main_ship3d"))


class Player(_base.Player):
    """The upload check wants a literal top-level `class Player` in main.py."""
