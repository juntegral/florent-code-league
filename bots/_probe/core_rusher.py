"""Threat bot (never submit): core_rusher, the shape of the Flotte loss (experiments/2026-11-20-v7-diag/diagnosis.md 2):
Voltium harvested first and turned into ammo (R-AMMO-01), then from r60 two sentinels and a gunner within 3-5 tiles
of the enemy core, facing it (R-TUR-02 lines), placed by two builders; core healers at home. No spikes.
A variant of siege_drain.py (class attributes only); not a team copy."""
from fcode import EntityType

from siege_drain import Player as _Base


class Player(_Base):
    SPIKES = False
    TURRET_ROLES = (2, 3)
    TURRET_FROM = 60
    TURRET_TO = 400
    TURRET_KINDS = (EntityType.SENTINEL, EntityType.SENTINEL, EntityType.GUNNER)
    VOLT_FIRST = True
