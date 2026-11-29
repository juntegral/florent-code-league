"""Per-map override sets (v57, docs/build-v57-2026-11-29.md): map name -> a flat params set {"<section>.<key>": value},
laid on the entry's sets once mapid.py has identified the map (mapid.make_map_player: as_cfg(*sets, MAPCFG[name])).
A map not listed here, or an unidentified map, plays the entry's own settings. Names are the rotation's 15 map names
(mapid_data.FP). Each override line says why and where its evidence is (an experiment folder or a decision entry).

  aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn varanger"""

MAPCFG = {
    # the example of the v57 build (no play change): the CPU / error summary lines on stderr (debug.report) on fano only,
    # to prove that an override takes effect on its map and nowhere else (docs/build-v57-2026-11-29.md). Remove it when
    # the first real override lands.
    "fano": {"debug.report": True},
}
