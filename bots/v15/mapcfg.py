"""Per-map override sets (v57, docs/build-v57-2026-11-29.md): map name -> a flat params set {"<section>.<key>": value},
laid on the entry's sets once mapid.py has identified the map (mapid.make_map_player: as_cfg(*sets, MAPCFG[name])).
A map not listed here, or an unidentified map, plays the entry's own settings. Names are the rotation's 15 map names
(mapid_data.FP). Each override line says why and where its evidence is (an experiment folder or a decision entry).

  aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn varanger"""

MAPCFG = {
    # v61 race maps (docs/build-v61-race-2026-11-29.md): no enemy reaches us; play the best team's observed order for our
    # seat (race.sched, race_sched_data.SCHEDS from experiments/2026-11-29-v61-race/). TF: varanger 64,430, oresund
    # 25,330, inari 75,260 delivered in both seats; ours before 25,900 / 25,080 / 71,500.
    "varanger": {"race.sched": "varanger"},
    "oresund": {"race.sched": "oresund"},
    "inari": {"race.sched": "inari"},
    # gotland is contested (106 top games, 10 core kills): Clankers' order (46,910 / 45,950, pure harvester + conveyor),
    # the whole team back to normal play at the first enemy seen or when the order is done.
    "gotland": {"race.sched": "gotland", "race.sched_fallback": "end"},
}
