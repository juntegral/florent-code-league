"""Per-map override sets (v57, docs/build-v57-2026-11-29.md): map name -> a flat params set {"<section>.<key>": value},
laid on the entry's sets once mapid.py has identified the map (mapid.make_map_player: as_cfg(*sets, MAPCFG[name])).
A map not listed here, or an unidentified map, plays the entry's own settings. Names are the rotation's 15 map names
(mapid_data.FP). Each override line says why and where its evidence is (an experiment folder or a decision entry).

  aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn varanger"""

MAPCFG = {
    # v61 (docs/build-v61-choke-2026-11-29.md): the width-2 pit maps are a throwing war (map-plans README 5, 6: Pantheon
    # 26-3 on andoya, the winners throw); raid.ferry (v52) throws the raider across instead of no crossing at all. Off
    # globally (it lost the core vs RUSHT on heimaey / samso, V58), here only. The ferry now takes a side neighbour when
    # the facing one cannot hold the launcher (lau.ferry_step; before, it never fired on andoya).
    "andoya": {"raid.ferry": 60},
    "sognefjord": {"raid.ferry": 60},
    # v61: aland's narrowest crossing is two 1-wide corridors 3-6 steps from each core (map-plans mapfeat cut 2); the
    # enemy siege spikes that killed seat B's two pocket harvesters (r93 / r112, local V60 self-play) came through them.
    # A mine on each corridor tile (choke.mines; builder 3, the last of the opening four: builder 1 cost seat A its
    # opening lines). Per seat: the core's top-left, then its corridor tiles.
    "aland": {"choke.mines": (150, ((3, 3), ((9, 4), (10, 4), (4, 9), (4, 10))),
                              ((27, 27), ((22, 27), (21, 27), (27, 22), (27, 21)))), "choke.n": 3},
    # v61: hallands / lofoten blackout (r100-r450 income 0): the enemy's siege and raid spikes within Chebyshev 2-5 of my
    # core cut each line within ~20 rounds; the lambda gate then skipped every K1 cover mine (DL cover skip; no
    # ring.cover mine at all on hallands in V60 self-play), while the stock went to counter spikes and half chains.
    # The cover mines (6 Ti, an enemy cannot build a spike on them, R-MIN-07) leave the gate here: lam.gate keeps
    # pulse and raid only.
    # v63 (docs/build-v63-adopt-2026-11-29.md): + the v62 opening (race_open_data.OPENS) to round 10, then normal play
    # adopts what it built (race.adopt). Local, both seats v V60: r50 connected Ti 8/4 (A) and 6/2 (B), r100 0/0 and 4/0;
    # v RUSHT / CUTT no game lost that V60 won (seat A won two V60 lost). Cap 14 and the other contact maps: dropped.
    "hallands": {"lam.gate": ("pulse", "raid"), "race.sched": "hallands", "race.sched_cap": 10, "race.adopt": True},
    "lofoten": {"lam.gate": ("pulse", "raid")},
    # v61 race maps (docs/build-v61-race-2026-11-29.md): no enemy reaches us; play the best team's observed order for our
    # seat (race.sched, race_sched_data.SCHEDS from experiments/2026-11-29-v61-race/). TF: varanger 64,430, oresund
    # 25,330, inari 75,260 delivered in both seats; ours before 25,900 / 25,080 / 71,500.
    "varanger": {"race.sched": "varanger"},
    "oresund": {"race.sched": "oresund"},
    "inari": {"race.sched": "inari"},
    # gotland is contested (106 top games, 10 core kills): Clankers' order (46,910 / 45,950, pure harvester + conveyor),
    # the whole team back to normal play at the first enemy seen or when the order is done.
    # v63 (docs/build-v62-race-opt-2026-11-29.md): race.sched_hold 100 - up to r100 an enemy seen ends the core's order
    # only; the builders keep theirs (seat A met the enemy at r49: 15,960 -> 29,360 vs V60 a70af8b, seed 1).
    "gotland": {"race.sched": "gotland", "race.sched_fallback": "end", "race.sched_hold": 100},
    # v64 (docs/build-v64-close-maps-2026-11-29.md): TF's first core-hitting sentinel stands on the same tile in every TF
    # core-kill win of a map and seat (decoded, experiments/2026-11-29-v64-close/mkproxy.py SPOTS). choke.mines lays a mine
    # on that tile (no enemy building on a mined tile, R-MIN-07; hidden, so TF's choice does not change) and on its
    # orthogonal non-wall neighbours, the only tiles a builder can build it from (40 = a builder's HP, R-MIN-06). Per seat:
    # my core's top-left, then the tiles; a seat not listed plays the base. Kept only where the local test (both seats,
    # seeds 1-2 vs the TF proxy, RUSHT, CUTT, V60) lost no game more than V60: senja seat B (builder 3; TF's sentinel
    # there r63) and fano seat A (builder 0; TF's r23-46, the mines by r8). Dropped: heimaey, samso, fano seat B (more
    # losses to RUSHT / the proxy / V60), tjorn and senja seat A (the tile is behind a wall: choke skip r35, no mine).
    "senja": {"choke.mines": (200, ((18, 21), ((22, 25), (22, 24), (21, 25), (23, 25)))), "choke.n": 3},
    "fano": {"choke.mines": (200, ((3, 3), ((9, 4), (8, 4), (9, 3), (10, 4)))), "choke.n": 0},
}

# v68 (docs/build-v68-fano-tjorn-lofoten-2026-11-30.md, experiments/2026-11-30-v68-ftl/): our server losses here (v46-49,
# top 7: fano 0-12, tjorn 2-14, lofoten 2-11) are Clankers Ti races (20 of 37; our Ti collected by r200: fano 0-280,
# tjorn 0-40, lofoten 160-1510, Clankers 10.9k-26.4k by r1000) and TF seat-A sentinel kills of seat B (12). Clankers' siege
# spikes stand beside our first harvester / its belt by r11-45 (fano (8,10) (10,9), tjorn (9,16) (11,16), lofoten (24,21)).
# fano / lofoten: titanium ores before Voltium (volt.first off; the first harvester was a Voltium one on fano (9,8)).
#   Local, both seats, seeds 1-2: fano vs V65 4/4 (base 2/4), RUSHT 4/4 (2/4), CUTT 2/4 (1/4), TFX 0/4 (1/4); lofoten the
#   same wins as the base on every opponent, mean Ti vs V65 6,625 (3,800), vs TFX 8,512 (1,715).
# tjorn: a mine on the first harvester's 8-tile ring (chain.ring "mine"; an enemy cannot build a spike on a mined tile,
#   R-MIN-07) and the cover mines out of the lambda gate (as hallands / lofoten). Local: vs V65 4/4 (2/4), CUTT 4/4 (3/4),
#   RUSHT 2/4 (2/4), TFX 2/4 (3/4; seat B, the server's TF seat, won as before).
MAPCFG["fano"] = dict(MAPCFG["fano"], **{"volt.first": False})
MAPCFG["lofoten"] = dict(MAPCFG["lofoten"], **{"volt.first": False})
MAPCFG["tjorn"] = {"chain.ring": "mine", "lam.gate": ("pulse", "raid")}

# v63 adopt, five maps run by the main session (scratchpad v63five, 8 games per map vs base V60 / RUSHT / CUTT, both seats):
# aland new 6/8, mean Ti 5,414 vs base mirror 3,552; andoya new 6/8, 18,479 vs 17,465. Kept: opening to r14 + race.adopt.
# Dropped: sognefjord (5/8, Ti equal), lofoten (4/8, Ti lower), samso (2/8, Ti lower). (docs/decisions.md 2026-11-29 20:5x)
for _m in ("aland", "andoya"):
    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{"race.sched": _m, "race.sched_cap": 14, "race.adopt": True})
