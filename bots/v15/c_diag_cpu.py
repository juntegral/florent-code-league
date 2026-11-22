"""Diagnosis only (never submit): c_report_base (v13 SHIP3 + report lines) with the CPU branches fixed: cpu.soft_us = 10**9, so no
`get_cpu_time_elapsed() > soft_us` (or // 2) branch can fire. experiments/2026-11-22-rng-test."""
from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

_Base = make_player(merged(plus(SHIP, REPORT, {"cpu": {"soft_us": 10 ** 9}})))


class Player(_Base):
    pass
