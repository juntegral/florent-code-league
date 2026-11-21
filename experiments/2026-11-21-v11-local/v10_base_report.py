"""Comparison entry for the identity check (docs/selection-argument-2.md 11, check 1): bots/v10's code, not modified, run
with v10's first candidate less gate.reserve (home.sense + line.heal + line.rebuild) plus the report lines. bots/v10 has
no entry with these settings; this file sits in the experiment folder so bots/v10 stays as it is."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bots", "v10"))
from botcore import make_player  # noqa: E402
from config import merged  # noqa: E402
from entries import V4D, plus  # noqa: E402

_Base = make_player(merged(plus(V4D, {"home": {"sense": True}, "line": {"heal": True, "rebuild": True},
                                      "debug": {"report": True}})))


class Player(_Base):
    pass
