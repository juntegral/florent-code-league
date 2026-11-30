"""v70 race orders (race.sched; same layout as race_sched_data.SCHEDS, which these entries extend). Written by hand
(docs/build-v70-tf-seatb-2026-11-30.md), not taken from a replay.

tjorn core (17, 13) (seat B): the first builder lays the line (17,15)N <- (16,15)E <- (15,15)E <- (14,15)E <- (13,15)E
and the two harvesters that feed its tail: (12,15) (Voltium, the ammo of the counter-sentinel) and (13,16) (titanium),
by r12. 왜: v TF (server v40-v49, 5 of 5 core losses) my titanium collected was 0 to r434: TF's thrown sentinel (14,10)
shoots my core from r17 and my builders healed the core and walked to the walled pocket instead of building any
harvester; the best seat-B team's opening lays the same line by r14 (race_open_data.OPENS tjorn (17,13), 48b459f5 game 3:
conveyors (17,15)..(13,15)), the harvesters at its tail are the nearest ores of my side (map: (12,15) Voltium,
(13,16) titanium). Seat A has no entry (seat_for gives None there: the map's MAPCFG keeps normal play for it).
"""

SCHEDS_V70 = {"tjorn": {(17, 13): {
    "src": "v70 hand order (tjorn seat B line + harvesters)", "team": "B", "final": 0,
    "spawns": [(0, 16, 15)],
    "deaths": [None],
    "ops": {0: [("b", 1, "conveyor", 17, 15, "north"), ("m", 2, 15, 15), ("b", 3, "conveyor", 16, 15, "east"),
                ("m", 4, 14, 15), ("b", 5, "conveyor", 15, 15, "east"), ("m", 6, 13, 15),
                ("b", 7, "conveyor", 14, 15, "east"), ("m", 8, 13, 16), ("b", 9, "conveyor", 13, 15, "east"),
                ("m", 10, 12, 16), ("b", 11, "harvester", 12, 15, None), ("b", 12, "harvester", 13, 16, None)]},
}}}
