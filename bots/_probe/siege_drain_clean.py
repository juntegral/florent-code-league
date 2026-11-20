"""Threat bot (never submit), variant of siege_drain.py for plan.md change 1 scene test (나): the same bot with no
spikes and no turrets (economy and core healers only), so a salvo that does not fire against it is not held up by
titanium spent against them."""
from siege_drain import Player as _Base


class Player(_Base):
    SPIKES = False
    TURRETS = False
