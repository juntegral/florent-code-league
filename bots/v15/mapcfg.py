"""Per-map override sets (v57, docs/build-v57-2026-11-29.md): map name -> a flat params set {"<section>.<key>": value},
laid on the entry's sets once mapid.py has identified the map (mapid.make_map_player: as_cfg(*sets, MAPCFG[name])).
A map not listed here, or an unidentified map, plays the entry's own settings. Names are the rotation's 15 map names
(mapid_data.FP). Each override line says why and where its evidence is (an experiment folder or a decision entry).
A key "<map>@<core x>,<core y>" (v103) holds one seat's keys, laid on that map's set for the seat whose core is there.

  aland andoya dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn varanger"""

MAPCFG = {
    # v61 (docs/build-v61-choke-2026-11-29.md): the width-2 pit maps are a throwing war (map-plans README 5, 6: Pantheon
    # 26-3 on andoya, the winners throw); raid.ferry (v52) throws the raider across instead of no crossing at all. Off
    # globally (it lost the core vs RUSHT on heimaey / samso, V58), here only. The ferry now takes a side neighbour when
    # the facing one cannot hold the launcher (lau.ferry_step; before, it never fired on andoya).
    # v67 (docs/build-v67-throwmaps-2026-11-30.md): server v43-v49 vs the top 7 lost every game here (andoya 0-15,
    # sognefjord 0-14): the top teams throw builder after builder onto a few tiles of my side and the landed builders
    # spike my lines (30-40 conveyors lost by r200, 0-2 harvesters at r150). land.mines keeps a mine on each landing tile
    # (ordered by how often the top teams landed there, decoded server games; again after it goes off; land.watch adds
    # the tiles it sees enemy builders land on); throw.raid throws raiders of mine the same way (their copy, thx, beat
    # V65 16 of 16 locally). Local, both seats, seeds 1-2: v the thx copies 14/16 (this map set before: 0/16), v RUSHT /
    # CUTT / V65 24/24 (before 18/24). The andoya opening (race.sched + race.adopt, v63) is dropped: its r1 launchers
    # died to the first landed builder on the server, and locally the mines without it won 2/8 v thx (with it 0/8).
    "andoya": {"raid.ferry": 60, "land.watch": 3,
               "land.mines": (1000, ((2, 5), ((9, 5), (10, 5), (10, 2), (10, 6), (9, 4), (10, 4), (8, 4), (10, 9), (9, 3),
                                              (10, 8), (9, 6), (9, 7), (8, 7), (10, 12))),
                              ((20, 5), ((14, 5), (13, 5), (13, 2), (13, 6), (14, 4), (13, 4), (15, 4), (13, 9), (14, 3),
                                         (13, 8), (14, 6), (14, 7), (15, 7), (13, 12)))),
               "throw.raid": (40, 40, 10,
                              ((2, 5), (10, 10), (9, 10), ((14, 10), (13, 10), (14, 8), (13, 12), (14, 11), (13, 8), (14, 9),
                                                           (15, 10))),
                              ((20, 5), (13, 10), (14, 10), ((9, 10), (10, 10), (9, 8), (10, 12), (9, 11), (10, 8), (9, 9),
                                                             (8, 10))))},
    "sognefjord": {"raid.ferry": 60, "land.watch": 3, "race.sched": "sognefjord", "race.adopt": True,
                   "land.mines": (1000, ((2, 11), ((14, 11), (14, 12), (14, 10), (16, 8), (16, 11), (16, 10), (15, 11),
                                                   (15, 12), (15, 10), (15, 13), (15, 9), (16, 9), (16, 13), (14, 8))),
                                  ((32, 11), ((21, 11), (21, 12), (21, 10), (19, 8), (19, 11), (19, 10), (20, 11), (20, 12),
                                              (20, 10), (20, 13), (20, 9), (19, 9), (19, 13), (21, 8)))),
                   "throw.raid": (40, 40, 10,
                                  ((2, 11), (16, 15), (15, 15), ((19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14),
                                                                 (20, 15), (19, 14))),
                                  ((32, 11), (19, 15), (20, 15), ((16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14),
                                                                  (15, 15), (16, 14))))},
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
# v67: andoya's opening dropped (above).
for _m in ("aland",):
    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **{"race.sched": _m, "race.sched_cap": 14, "race.adopt": True})

# v70 (docs/build-v70-tf-seatb-2026-11-30.md, experiments/2026-11-30-v70-tfb/): TF beat seat B here 12 of 12 (server
# v40-v49), the same game every time: its builders walk fixed routes into my side and build sentinels whose line reaches
# my core (fano (8,9) r9, (11,6) r20, (15,7) r47, ...; lofoten spikes on my ores (22,21) r43, (21,22) r46, sentinels
# r188-224; tjorn a thrown sentinel (14,10) r9 and walkers down the east edge x=21 from r55); my titanium collected by
# the kill round was 0 (fano r118, tjorn r434) / 350 (lofoten r232). TFP, a puppet that plays TF's decoded seat-A game
# back (v the server's version of us it repeats the server game: fano core r118, TF Ti 250), beat my v68 MAPCFG on all
# three maps. Seat B only (the lists name my seat-B core; seat A keeps its play).
# fano: a mine on each tile TF's builders stepped on just before building, (8,8) r7 and (11,4) r18 (its sentinel
#   walker), then its later stand tiles (land.mines by the first builder; a mine kills a builder, 40 = its HP, R-MIN-06;
#   hidden, so TF's walk does not change). TFP: both walkers die r7 / r18, no TF sentinel; I win r114 (v68: lost r563).
MAPCFG["fano"] = dict(MAPCFG["fano"], **{
    "land.mines": (400, ((11, 11), ((8, 8), (11, 4), (12, 5), (13, 10), (14, 8), (8, 12), (11, 14), (14, 14)))),
    "land.n": 0})
# tjorn: the hand order race_sched_v70 (the line (17,15)..(13,15) and the harvesters (12,15) Voltium / (13,16) titanium
#   by r12; the core back to normal play at the first enemy seen, the builder's order kept to r40), mines on the south
#   edge in front of that line ((14,17), (12,17): without them a walking raider's spike (14,16) cut it, local v RUSHT /
#   CUTT / TFX seat B 0/6) and on TF's east-edge route (x=21). TFP: I win 4/4 (v68: lost; Ti r434 1,870 vs 0-300).
MAPCFG["tjorn"] = dict(MAPCFG["tjorn"], **{
    "land.mines": (500, ((17, 13), ((14, 17), (12, 17), (21, 5), (21, 3), (21, 7), (20, 8), (19, 8), (21, 10),
                                    (21, 12), (19, 17)))),
    "land.n": 1, "race.sched": "tjorn", "race.sched_cap": 40, "race.sched_hold": 40, "race.adopt": True})
# lofoten: mines on the five ways into my corner (x=22 / x=25 down the east, y=22 / y=25 along the south, the centre
#   channel (19,20)) and two tiles further out on TF's walks ((22,17), (17,22)). TFP: 5 TF builders killed, no TF
#   sentinel by r232, my titanium collected at r232 2,080 (v68: 650-760).
MAPCFG["lofoten"] = dict(MAPCFG["lofoten"], **{
    "land.mines": (600, ((25, 25), ((22, 19), (19, 22), (25, 19), (19, 25), (19, 20), (22, 17), (17, 22)))),
    "land.n": 2})
# v71 (docs/build-v71-midmaps-2026-11-30.md, experiments/2026-11-30-v71-midmaps/): gotland server v46-49 vs the top 7
# 0-15 (Ti losses: TF 9 without contact, Clankers / Fable / O(1) 6 by siege spikes at d2-8 of my core from r45-75; our
# harvesters 17 -> 0-6 by r400, collected Ti flat from r200 at 2.6-6.7k). TF never gets reached: by r9-75 it seals the
# two 3-wide corridors of its triangle (17 Ti ores inside) with a spike between two barriers and a row of mines on each
# side (decoded, tfmines.py). Seat A (core (2,2)) copies that seal: land.mines with kinds; land.first: race builder 0
# (a raider walk in Clankers' order) leaves the order at birth for the list and is never named the raider. Local,
# seeds 1-2, seat A: v CLXT 4/4 (base 0/4; Ti 42.4k vs 21.4-22.5k), v V65 / RUSHT / CUTT / TF proxy 4/4 each as before,
# Ti +6-16k. Seat B keeps the base: its seal (builder 0 has 34 scheduled builds there) cost 7-20k Ti and lost to CUTT.
MAPCFG["gotland"] = dict(MAPCFG["gotland"], **{
    "land.mines": (1000, ((2, 2), ((12, 0), (2, 14), (1, 14), (12, 1), (0, 14), (12, 2), (1, 13, 's'), (11, 1, 's'),
                                   (2, 13, 'b'), (11, 0, 'b'), (0, 13, 'b'), (0, 12), (2, 12), (1, 12), (11, 2, 'b'),
                                   (10, 1), (10, 0), (10, 2)))),
    "land.first": True, "land.n": 0, "land.keep": 0})


# v72 (docs/build-v72-blackout-2026-11-30.md, experiments/2026-11-30-v72-blackout/): the senja blackout. Clankers /
# Coreflood builders walk to my core and spike my first harvesters / lines from r21-75 (server v46+: senja seat B lost 6
# of 8; our harvesters r400 0-2). Every walk between senja's cores crosses the wall band y12-13 at x 0, 22, 23 or 25
# (cuts.py), and the server entries of their builders are there (blk.py: seat B (22,13) 13 + (25,13) 11 + (23,13) 4 of
# 29). land.mines keeps a mine on each of those tiles, two rows (laid again after it goes off): Clankers / Coreflood step
# on our mines (69 went off under them on the server, minefate.py), 40 damage = a builder's HP. Seat A: builder 1; seat B:
# builder 3 (its own option, landmine.seat_opts; builder 1 / 2 there lost to RUSHT / CUTT / V65 games the base won).
# Local, seeds 1-2: v the Clankers proxy CLXB (CLXT that answers turrets with spikes and steps on mines) with the
# squad-off device (without it our squad kills the proxy's core by r91-163, unlike the server): seat B 2/2, 17.5-20.7k
# (base 0/2, 2.96k, harvesters r400 1), seat A 2/2, 23.2k (base 1/2); with the squad v V65 / CLXT / CLXB / RUSHT / CUTT /
# TF proxy 24/24 (base 19/24, the V65 mirror counted 2/4). Tried and left out (TF proxy / RUSHT / CUTT losses the
# base did not have): samso both gaps (seat B builder 3: TF proxy -2), gotland seat B corridors (TF proxy -2, CUTT -1).
MAPCFG["senja"] = dict(MAPCFG["senja"], **{
    "land.mines": (1000, ((18, 3), ((22, 12), (23, 12), (25, 12), (22, 13), (23, 13), (25, 13), (0, 12), (0, 13))),
                         ((18, 21), ((22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (0, 13), (0, 12)),
                          {"n": 3})),
    "land.n": 1})

# v76 (docs/build-v76-hallands-samso-2026-11-30.md, experiments/2026-11-30-v76-hallands-samso/): the hallands / samso
# blackout. Server v46+ vs the top 7 (dec76.py, dec_server.txt): Clankers / Coreflood / Merch / TF builders stand beside
# my first harvesters and spike their rings by r30-45 (samso B: Coreflood (17,17) r36 kills (17,16) r45, Clankers stand
# (18,13) -> (18,14) r36-44; samso A: Coreflood stand (8,11) -> spike on my Voltium ore (9,11) r30, Clankers (9,4) /
# (10,4) / (11,4) r67-88; hallands A: Clankers (9,3) r64, Merch (6,13) r36). land.mines keeps a mine on those stand /
# spike tiles (laid again after it goes off; Clankers step on mines, v72 minefate.py), none on a tile my own lines use in
# >= 5 of ~17 base games (lines76.py: a mine there sent my chain plan round it; every hr1 / hr3 game lost to V75 / RUSHT /
# CUTT), plus on samso seat A TF's core-hitting sentinel tile (8,1) and its neighbours (mkproxy SPOTS).
# samso: seat A builder 3, seat B builder 2 (builder 2 in seat A lost the V75 mirror twice; builder 3 in seat B lost
#   RUSHT twice). Local, seeds 1-4: v CLXB 6/8 (V75 4/8), CLXB + squad-off device 4/4 20.7-23.1k (V75 1/4, 0.9-15.7k),
#   RUSHT 6/8 (2/8), CUTT 8/8 (8/8), TF proxy 8/8 (4/8: seat A 0/4 -> 4/4), the V75 mirror 8/8 (V75: seat A only, 4/8);
#   puppets clankers_samso_A 2/2, clankers_samso_B 2/2 (1/2), tf_samso_A 2/2.
# hallands seat A only: builder 2 from r42 (landmine "from": after my first harvesters; from r12 it cost the (13,5) line
#   and lost CUTT / V75 games). Local, seeds 1-6, seat A: v CLXB / CUTT / RUSHT / V75 24/24 as V75; squad-off v CLXB
#   15.4-17.5k (11.6-12.2k); puppet clankers_hallands_A 2/2 (V75 0/2, 320-900 Ti), merch_hallands_A 1/2 (1/2). Seat B
#   left out: every seat-B list that beat the puppets (clankers / tf_hallands_B 0/2 -> 2/2) lost one more RUSHT game
#   (best: builder 1 from r46, RUSHT 3/6 vs 4/6).
# hallands seat B (main session 2026-11-30: real-team puppets outweigh the synthetic RUSHT): builder 1 from r46 (htB146),
#   build note table: CLXB B 2/2 (0/2), CUTT 6/6, puppets clankers / merch / tf_hallands_B 6/6 (V75 2/6), RUSHT B 3/6 (4/6).
MAPCFG["samso"] = dict(MAPCFG.get("samso", {}), **{
    "land.mines": (1000, ((3, 5), ((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)),
                          {"n": 3}),
                         ((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)),
                          {"n": 2}))})
MAPCFG["hallands"] = dict(MAPCFG["hallands"], **{
    "land.mines": (1000, ((1, 1), ((9, 3), (6, 13), (6, 14), (4, 12), (5, 3)), {"n": 2, "from": 42}),
                         ((28, 28), ((20, 24), (26, 18), (26, 17), (24, 16), (20, 25)), {"n": 1, "from": 46}))})

# v77 (docs/build-v77-new-tf-2026-11-30.md, experiments/2026-11-30-v77-newtf/): the new TF (server from 2026-11-29
# 22:58 UTC). inari / oresund: race_sched_data takes the new TF orders, and race.die_now (a builder whose order ended
# goes in that turn, as TF does: oresund stock 225 -> 231 = TF). The server losses by collected +10 (inari) / stock +5
# (oresund) become ties on all three tiebreaks (a coin flip; nothing beyond found, opt2.py). heimaey seat A: TF
# builders 2 / 4 walk (10,3)-(10,4)-(9,4)-(8,4) r26-31 to the r47 sentinel (8,6) that killed our core at r152 in every
# server game; mines there (builder 1) kill both (r26, r30): puppet tf_heimaey_A 2/2 (r135 core kill; V75 0/2),
# clankers / o1 heimaey A puppets 4/4 (4/4), V75 mirror 2/2 (0/2), RUSHT / CUTT 4/4 (4/4). gotland: TF's new order
# (44,810 collected, 17 harvesters, pulse) in both seats (seat A its point mirror), its idle builders gone after their
# last op, the late pulse budgeted: 45,550 v the new TF puppets 4/4 (V75 40.7-41.0k, 0/4), the old gotland puppets 12/12
# (9/12), V75 mirror / RUSHT / CUTT both seats 12/12 (10/12). It replaces the v71 seal of seat A (TF's order has its own).
MAPCFG["oresund"] = dict(MAPCFG["oresund"], **{"race.die_now": True})
MAPCFG["inari"] = dict(MAPCFG["inari"], **{"race.die_now": True})
MAPCFG["heimaey"] = dict(MAPCFG.get("heimaey", {}), **{
    "land.mines": (1000, ((3, 5), ((10, 4), (9, 4), (10, 3), (8, 4), (8, 6), (8, 7)), {"n": 1}))})
MAPCFG["gotland"] = {"race.sched": "gotland", "race.sched_fallback": "end", "race.sched_hold": 100, "race.die_now": True,
                     "end.sched_blk": True}

# v78 (docs/build-v78-cells-2026-11-30.md, experiments/2026-11-30-v78-cells/): seat-only openings, no MAPCFG key changes.
# The orders and their own race settings live in race_sched_v78.SCHEDS_V78 (seat["race"], race_sched.rp) and play under
# each map's existing race.sched "aland" / "hallands" + race.adopt; the other seat keeps its v62 opening.
# aland seat A (core (3,3)): Clankers' seat-B order (server 7184a3a4_g1, 17,810 Ti), point mirror, to r14, then adopt.
#   Local, seeds 1-2: puppets clankers_aland_A old + new 4/4 (V75 0/4: 2,680 v 13,960 Ti), merch_aland_A 2/2 (2/2);
#   seat A v RUSHT 2/2 (2/2), CUTT 2/2 (2/2), V75 mirror 1/2 (0/2).
# hallands seat B (core (28,28)): the new TF's seat-A order (server f6a1591d_g4), point mirror, to r14 (cap 14 for that
#   seat). Local, seeds 1-2: puppet tf_hallands_B (new TF) 2/2, TF core killed r292 (V75 0/2, our core lost r506);
#   clankers / merch / old tf hallands_B 6/6 (6/6); seat B v RUSHT 1/2 (1/2), CUTT 2/2 (2/2), V75 mirror 2/2 (0/2).

# v79 (docs/build-v79-senja-tf-2026-11-30.md, experiments/2026-11-30-v79-senja-tf/): senja v TF. TF seals its side of the
# y12-13 gaps by r12-17 and throws builders from one launcher by the wall ((21,14) as seat B, (21,11) as seat A) onto my
# side; the thrown builders' sentinels tie my builders to the rush answer and their harvesters take my side's ores.
# antilau.tiles: once a builder knows an enemy launcher on the line of (21,9) facing south (seat A) / (21,16) facing north
# (seat B), it builds a sentinel there (seen r21, built r21-22; the launcher dies r24-25 in the puppet games).
# antilau.mode: the same sighting switches the team (S_NEWNUM bit 12): no econ.tier reserve, no more landing mines (TF's
# gaps are sealed), the rush answer by spikes only (no counter-sentinel), the squad never departs (no way through).
# A game with no enemy launcher on that line plays as V75 (the opening up to the sighting is V75's own).
# Local, seeds 1-2: old TF puppets (experiments/2026-11-30-gauntlet) tf_senja_B 2/2 (20,410 v 20,110; V75 0/2),
# tf_senja_A 0/2 (17,150 v 17,780; V75 13,760 v 17,710); new TF puppets (experiments/2026-11-30-v78-cells) A 2/2
# (17,6xx v 17,580; V75 0/2), B 2/2 (V75 0/2); clankers_senja_B as V75; senja v V75 / RUSHT / CUTT 12 games equal to V75's.
MAPCFG["senja"] = dict(MAPCFG["senja"], **{
    "antilau.tiles": (((18, 3), (21, 9, "south")), ((18, 21), (21, 16, "north"))),
    "antilau.mode": (("lam.tier", False), ("land.mines", False), ("defense.rush_ammo", 10 ** 6),
                     ("strike.depart_volt", 10 ** 6))})

# v82 variant G70n (experiments/2026-12-01-v82-sognefjord/mk82.py)
MAPCFG["sognefjord"].update({'land.mines': False})

# v85 (docs/build-v85-rstar-2026-12-01.md, experiments/2026-12-01-v85-rstar/): lam.size on tjorn only — R* by what the
# threat can destroy (only enemy spikes near my core: one spike; a sentinel / gunner or the core's threat bit: two), on
# at a spike within r2 64 of my core, kept on within r2 100, off 40 rounds after the last. Local paired seeds, seat A:
# CUTT 6/6 both, end Ti 4,170 -> 7,193; clankers_tjorn_A puppet 5/6 -> 6/6; mirror / RUSHT / other puppets same. Not on
# every map: hallands B mirror 6/6 -> 0/6, andoya B mirror 2/6 -> 0/6.
MAPCFG["tjorn"] = dict(MAPCFG["tjorn"], **{"lam.size": (1, 64, 100, 40, 100)})

# v86 arm S1F3t (experiments/2026-12-01-v86-tf-rush/mk86.py)
# 2026-12-01 off (docs/self-check-2026-12-01.md 검증: samso A vs TF 0-10 before and after): MAPCFG["samso"] = dict(MAPCFG["samso"], **{"land.mines": (1000, ((3, 5), ((4, 10), (4, 11), (4, 9), (8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)), {"n": 3}), ((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)), {"n": 2}))})
MAPCFG["fano"] = dict(MAPCFG["fano"], **{"land.mines": (400, ((11, 11), ((8, 8), (11, 4), (12, 5), (13, 10), (14, 8), (8, 12), (11, 14), (14, 14))), ((3, 3), ((4, 11), (5, 11), (6, 11), (3, 10), (3, 9), (7, 1), (6, 1), (9, 1), (5, 1)), {"n": 3, "trig": (20, 36)}))})

# v87 arm S3 (experiments/2026-12-01-v87-sognefjord-clankers/mk87.py, docs/build-v87-sognefjord-clankers-2026-12-01.md):
# lam.starve (3, ()) on sognefjord — while a builder knows < 3 of my Ti harvesters its harvester / chain builds keep no
# R*. Server v62-64: Clankers' thrown-builder spikes killed every Ti harvester by r500 in all 7 losses and we stayed at
# 0-3 for hundreds of rounds (builders held the relink for R* 122-158 while raid / unspike spikes spent the stock).
# Local paired seeds 1-6, the 14 new puppet cells: 42/84 -> 59/84 (L->W 17, W->L 0); old puppets, RUSHT, CUTT, mirror same.
# 2026-12-01 off (docs/self-check-2026-12-01.md 검증: sognefjord vs Clankers 0-17 before, 0-9 after): MAPCFG["sognefjord"] = dict(MAPCFG["sognefjord"], **{'lam.starve': (3, ())})

# v88 arm K (experiments/2026-12-01-v88-hallands-b/mk88.py, docs/build-v88-hallands-b-2026-12-01.md): hallands seat B
# land.mines puts the enemy siege-sentinel tiles north of my core first ((28,24) (28,25) (29,24) (28,23) (29,25) (29,26):
# server TF r225-250 core kill 6eb1edb4, TF v55 r93-106, local v75 seat A r222-249); same builder 1 from r46, then the
# v76 list. Seat A unchanged (its tuple copied). Local paired seeds 1-6, seat B: new v60-v63 puppets 19/54 -> 29/54
# (L->W 10, W->L 0), RUSHT 4/6 -> 6/6, CUTT / V75 mirror / old and new-TF puppets same wins; seat A games identical.
MAPCFG["hallands"] = dict(MAPCFG["hallands"], **{'land.mines': (1000, ((1, 1), ((9, 3), (6, 13), (6, 14), (4, 12), (5, 3)), {'n': 2, 'from': 42}), ((28, 28), ((28, 24), (28, 25), (29, 24), (28, 23), (29, 25), (29, 26), (20, 24), (26, 18), (26, 17), (24, 16), (20, 25)), {'n': 1, 'from': 46}))})

# v89 arm K1 (experiments/2026-12-01-v89-dovre/mk89.py, docs/build-v89-dovre-2026-12-01.md): dovre seat B (core (27,27))
# keeps a mine on (24,29), the corridor-mouth tile west of my opening harvester (25,29) (walls above and below it: the
# only tile outside my corner from which a spike reaches that harvester, R-SPK-01; an enemy cannot build on a mined
# tile, R-MIN-07). Server v55-v63 seat B: TF (9 games, r51; the harvester died r60) and Merch (8 games, r93) built a
# spike there; my own lines used it in 0 of 36 server and 0 of 16 local games (spk89.py, use89.py). Builder 1 from r10
# (laid r19, mark DL land.mines mine at=24,29). Seat A not listed (unchanged). (26,25) (TF r48, Merch r81) left out: my
# western lines enter the corner there (7 of 16 local games) and with that mine CUTT beat seat B 2 of 3 (arm K2).
MAPCFG["dovre"] = dict(MAPCFG.get("dovre", {}), **{"land.mines": (1000, ((27, 27), ((24, 29),), {"n": 1, "from": 10}))})

# v90 (docs/build-v90-tf-inari-varanger-2026-12-01.md): varanger plays TF's newest order (race_sched_v90) and, as TF,
# a builder whose order ended goes in the same turn (race.die_now): our copy's stock 226 -> 231 = TF's, so the r1000
# tiebreak (64,440 / 27 harvesters / 231) is a coin flip instead of a sure stock loss.
MAPCFG["varanger"] = dict(MAPCFG["varanger"], **{"race.die_now": True})

# v91 arm IA (experiments/2026-12-01-v91-claim/mk91.py, docs/build-v91-claim-intercept-2026-12-01.md): andoya seat A only
# (core (2,5)) - land.intercept (icpt.py): a home builder builds a spike beside an enemy builder that lingers within r2 50
# of my core (TF's thrown builders stand 5-80 rounds by my core and build the sentinels that kill it: server v58-v66 L
# r127 core, never hit before their first build in 98 % of andoya A losses, ammo 0). Local paired seeds: faithful TF
# puppet tf66_andoya_A (v75 reproduces the server r128 core loss in seeds 1 / 3) 4/6 -> 6/6, fresh seeds 7-12 6/6;
# V75 mirror seat A 2/4 -> 4/4; RUSHT / CUTT seat A identical. Seat B left out: there the switch lost mirror games
# (seat B 2/4 -> 0/4 alone, two r287 core losses).
MAPCFG["andoya"] = dict(MAPCFG.get("andoya", {}), **{"land.intercept": (50, 10, 3, 6, (2, 5))})

# v96 arm RGS (experiments/2026-12-01-v96-fano2/mk96.py)
MAPCFG['fano'] = dict(MAPCFG.get('fano', {}), **{'choke.mines': (200, ((3, 3), ((5, 5, 'S'), (2, 5, 'S'), (5, 2, 'S'), (2, 2, 'S'), (9, 4), (8, 4), (9, 3), (10, 4)), {'gate': (15, 18), 'nosent': True}), ((11, 11), ((10, 10, 'S'), (13, 10, 'S'), (10, 13, 'S'), (13, 13, 'S'), (10, 7, 'M'), (9, 7, 'M')), {'gate': (15, 18), 'n': 1, 'nosent': True})), 'choke.n': 0, 'choke.order': True})
# v94 arm R, seat A only (experiments/2026-12-01-v94-ring/mk94.py, docs/build-v94-ring-intercept-2026-12-01.md):
# heimaey seat A (core (3,5)) - land.ring (ring.py): builder 0 spikes the four diagonal corners of my core from r2
# ((5,4) (2,7) (5,7) (2,4)), then a mine on (7,6); laid again when gone. Pantheon's builder stands by my core from
# r8-13 and spikes the entrance band (server v67 L r129; "we eat rocks" wins heimaey A 12/14 with this ring). Local paired
# seeds: faithful Pantheon puppet pan67_heimaey_A (v75 L r144-160, server r129) 0/6 -> 6/6, fresh seeds 7-12 0/6 -> 6/6;
# V75 mirror / RUSHT / CUTT / clankers / o1 heimaey A puppets: no new loss. Seat B left out (pan68_heimaey_B 0/6 -> 0/6).
MAPCFG["heimaey"] = dict(MAPCFG.get("heimaey", {}), **{"land.ring": (1000, ((3, 5), ((5, 4), (2, 7), (5, 7), (2, 4),
                                                                                    (7, 6, "m"))))})

# v97 arm A2a (experiments/2026-12-01-v97-aland-senja/mk97.py, docs/build-v97-mine-doctrine-2026-12-01.md): aland seat A
# only (core (3,3)) - land.intercept (icpt.py, v91): enemy builders walk in over my own corridor conveyors (my v61
# corridor mines are built over by my lines r39-49; server v60-69 aland A 14-25) and stand by my lines r29-70. A spike
# beside a lingering one within r2 64 of my core. Local: faithful puppets mer61 / fab69 aland A L->W (s1 / s2), fresh
# seeds 7-12 mer61 3/6 -> 6/6, fab69 6/6 = 6/6; RUSHT / CUTT / mirror seeds 1-3 the base's W/L game for game. Mark:
# DL land.intercept spike / go. The stand-tile mines tried with it (A1 / A3a) lost CUTT and the mirror: dropped.
MAPCFG['aland'] = dict(MAPCFG.get('aland', {}), **{'land.intercept': (64, 10, 3, 6, (3, 3))})

# v95 mines.raid on sognefjord only (docs/build-v95-clankers-mines-2026-12-01.md): the race-order / race-tree / throw.raid
# walks check the next tile for a hidden enemy mine and attack it instead of stepping on it. sognefjord vs the V75 mirror
# seat A 0/7 -> 6/7 (fresh seeds 7-12: 5 of 6 flipped), builders killed by mines 41 -> 0; RUSHT / CUTT / SPIKER no new loss.
MAPCFG["sognefjord"] = dict(MAPCFG["sognefjord"], **{"mines.raid": True})

# v99 arm V99F on sognefjord only (docs/build-v99-reactive-mines-2026-12-01.md): mines.react (a mine on the next tile of an
# enemy builder within Chebyshev 8 of my core) + unspike.radius 8 (my spike beside enemy spikes within Chebyshev 8, not 5).
# Faithful Clankers puppet clk62a sognefjord A: V75 0/12 -> 9/9 (fresh seeds 7-12: 6/6); mirror A L->W; RUSHT / CUTT /
# SPIKER both seats the same games. Not global: hallands B lost to RUSHT and the mirror (W->L 2). Tested without the v95
# mines.raid line above (built before it was merged), nor with the v98 G2 line below.
# 2026-12-01 v103 TF seat-B puppet check (docs/build-v103-siege-rollout-2026-12-01.md 5): seat A only (core (2,11)), via
# the seat set "<map>@<core x>,<core y>" (mapid.py, laid on the map's set). Paired with the siege-only set, seeds 1-6:
# tf_sognefjord_B (seat B) 6/6 -> 3/6 (in the 3 losses siege spikes 8-12 -> 1; inferred: the stock went to react mines /
# far unspikes); seat B mirror 4/6 -> 6/6. Seat A: mirror seeds 1-9 4/9 -> 5/9 (L->W 3, W->L 2), TF / Clankers puppets all W both,
# RUSHT / CUTT seeds 1-6 the same games. No TF seat-B puppet is faithful (v71, which lost r165 / r529 there on the server,
# beat all three 6/6), so seat B stays siege-only on the puppet losses alone (the task's rule).
MAPCFG["sognefjord@2,11"] = {"mines.react": (8, 10, 3, 1), "unspike.radius": 8}

# v98 arm G2 (experiments/2026-12-01-v98-others-defence/mk98.py)
MAPCFG['sognefjord'] = dict(MAPCFG['sognefjord'], **{'throw.siege': (3, True, 4), 'throw.raid': (12, 30, 10, ((2, 11), (16, 15), (15, 15), ((19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14), (20, 15), (19, 14))), ((32, 11), (19, 15), (20, 15), ((16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14), (15, 15), (16, 14))))})

# v101 arm T (experiments/2026-12-01-v101-hallands-b-ring/mk101.py, docs/build-v101-hallands-b-ring-2026-12-01.md):
# hallands seat B only (core (28,28)) - land.ring (ring.py) behind a gate. The v94 ring from r16 beat the TF / Clankers
# puppets but lost RUSHT and the V75 mirror: every ring built in r16-40 (one spike, three tiles, keep 120) leaves no stock
# for the r50-100 counter-spikes and relinks against their early raider (local 12 of 12 lost). gate_tur (3, 4): builder 0
# opens the ring once it knows an enemy turret within Chebyshev 3 of my core block, or a sentinel / gunner within 4, by
# r150 (gate_by); RUSHT / CUTT / the mirror never do that (their games are the base's, game for game); TF r104 (sentinel
# (24,24)), Clankers r100, SPIKER r69, SENTRY r105. "orth": build only from an orthogonal neighbour (the engine rule; the
# v94 code stepped back and forth on a diagonal). Marks: DL land.ring gate / spike / mine.
MAPCFG["hallands"] = dict(MAPCFG["hallands"], **{
    "land.ring": (1000, ((28, 28), ((27, 27), (30, 27), (27, 30), (24, 25, "m")),
                         {"orth": True, "gate_tur": (3, 4), "gate_by": 150}))})

# v100 arm T2 (experiments/2026-12-01-v100-senja-a-tf/mk100.py)
MAPCFG['senja'] = dict(MAPCFG.get('senja', {}), **{'land.mines': (1000, ((18, 3), ((22, 12), (23, 12), (25, 12), (22, 13), (23, 13), (25, 13), (0, 12), (0, 13)), {'post': ((), 20, ((22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (21, 14)), ((20, 10), (18, 11), (18, 10), (17, 10)), 40, 1000, True, ((18, 10), (19, 10), (17, 10), (18, 11), (17, 11), (18, 9)))}), ((18, 21), ((22, 13), (23, 13), (25, 13), (22, 12), (23, 12), (25, 12), (0, 13), (0, 12)), {'n': 3}))})

# v103 arm HB5 (experiments/2026-12-01-v103-siege-rollout/mk103.py, docs/build-v103-siege-rollout-2026-12-01.md):
# hallands seat B only (core (28,28)) - walking siege raiders (throwraid.py L None: no launcher, straight to the enemy
# core's Chebyshev-3 ring, then throw.siege), first r8, every 30, at most 4, spawned only when the stock leaves 150 above a
# builder (keep; without it HB lost the mirror: two raiders died at the core with no stock for a spike). On top of the v101
# gated ring (server v78). Local us-W/L, seeds 1-12: faithful clk69_hallands_B 0/1 -> 12/12 (puppet games are near
# identical across seeds), clm71b / tf67 puppets L->W, SPIKER 1/3 -> 9/9, RUSHT / CUTT / mirror / SENTRY 12/12 / 12/12 / 12/12
# / 9/9 (no loss), clk62 L = L; seat A and other maps game for game the same. Marks: DL throw.raid walk, DL throw.siege.
MAPCFG['hallands'] = dict(MAPCFG.get('hallands', {}), **{'throw.raid': (8, 30, 4, ((28, 28), None, (27, 27), (), {'E': (1, 1), 'siege': (3, True, 4), 'sched': (8, 30, 4), 'keep': 150}))})
# v109 (docs/build-v109-raider-tempo-2026-12-01.md; user review of 7d1d4735 g3: our raider walked, landed r27 and walked
# into TF's spikes (28,11)(28,12) at r36-r42 with nothing built, while TF hopped launchers r1-r8): sognefjord both seats,
# the v98 entries plus throwraid v109 "hop" (launcher hopping at TF's cadence: build, thrown the next round, the launcher
# self-destructs; landing at Chebyshev >= 6 of the enemy core), "avoid" (no walk or stand beside a seen enemy spike or
# in a seen turret line) and "nostall" (short of a spike: barriers instead of waiting). Local us-W/L in the build doc.
# Marks: DL throw.hop build / throw / land / stop.
MAPCFG['sognefjord'] = dict(MAPCFG.get('sognefjord', {}), **{'throw.raid': (12, 30, 10, ((2, 11), (16, 15), (15, 15), ((19, 13), (20, 14), (19, 12), (20, 13), (19, 15), (21, 14), (20, 15), (19, 14)), {'hop': (40, 6), 'avoid': True, 'nostall': True}), ((32, 11), (19, 15), (20, 15), ((16, 13), (15, 14), (16, 12), (15, 13), (16, 15), (14, 14), (15, 15), (16, 14)), {'hop': (40, 6), 'avoid': True, 'nostall': True}))})

# v106 N1 (docs/build-v106-trunk-defence-2026-12-01.md, experiments/2026-12-01-v106-trunk-defence/): hallands seat B only
# (core (28,28)) - unspike.trunk 4: the enemy spike on / beside a cut trunk tile (my belt lost within Chebyshev 4 of my core)
# is unspike's first target, a spot beside the builder that heals it first (the fortified post of 6ffd100a g6: a Clankers
# builder at (23,26) against a wall, its spikes on the other three sides), then the cut conveyors are re-laid.
# Local us-W/L: clk78_hallands_B puppet (from 6ffd100a g6; the v78 folder reproduces the server loss) C0 2/6 -> 6/6 (the C0
# losses coincide with the siege raider's 10 ms TLE, see the doc), RUSHT / CUTT / mirror seeds 1-3 and SENTRY 1: 0 flips
# (trunk taken only in mirror s2-3, same games), SPIKER s1 W = W. Seat A: not taken (RUSHT s2-3 and CUTT s2 W -> L).
MAPCFG["hallands@28,28"] = dict(MAPCFG.get("hallands@28,28", {}), **{"unspike.trunk": 4})

# v110 guard.zone + track.share, fano seat A (core (3,3)) and hallands seat B (core (28,28)) only
# (docs/build-v110-zone-guard-2026-12-01.md, experiments/2026-12-01-v110-zone-guard/mk110.py arms Z13 / Z14).
# The user's distance-edge guard (source: user, docs/RULINGS.md 2026-12-01 16:1x): while an enemy builder is on my side
# within r2 100 of my core, up to 2 guards (one per intruder) keep max_t(|me - t|_1 - (|enemy - t|_1 - 1)) low over the
# spike stands that touch 2+ of my harvester / near-core line tiles, spike beside an urgent intruder (not within
# Chebyshev 2 of my core block) or mine its next step; only spare builders walk / hold. The core shares the intruder it
# sees (track.share). Local us-W/L: fano A RUSHT / CUTT / mirror seeds 1-9, 27 games, 0 flips; hallands B 26 games on
# the pre-v81 base + 18 on the v81 base (seeds 1-6), 0 flips. Gain unproven: no faithful puppet the base loses to fires
# here. Not taken: samso A (faithful TF puppet 0/6 -> 4/6 but RUSHT / mirror seed 1 W -> L), sognefjord B (mirror W -> L
# 2). Marks: DL guard.zone spike / mine / go / hold, DL track.share pick.
MAPCFG["fano@3,3"] = dict(MAPCFG.get("fano@3,3", {}), **{"guard.zone": (100, 6, 30, 4, 2, 3, 2, 0),
                                                        "track.share": (100, 3)})
# 2026-12-01 18:5x main: hallands B v110 held until the v81 N1 server games on that cell are scored (no stacking on one
# cell before its last change is judged; gain unproven: the faithful clankers_hallands_B puppet never triggers the guard).
# MAPCFG["hallands@28,28"] = dict(MAPCFG.get("hallands@28,28", {}), **{"guard.zone": (100, 6, 30, 4, 2, 3, 2, 0),
#                                                                     "track.share": (100, 3)})
# v108 arm S5 (experiments/2026-12-01-v108-samso-fano-a-tf/mk108.py, docs/build-v108-samso-fano-a-tf-2026-12-01.md):
# samso seat A only (core (3,5)) - land.intercept (icpt.py, v91) armed per builder (eighth element r_arm 14, v108): a
# builder that saw an enemy builder within r2 64 of my core by r14 spikes beside it whenever it lingers there, while the
# stock keeps 150 after the spike. TF throws one builder to (9,10) r8 (spike (8,10) r9) that walks past my core and
# builds every core-killing sentinel ((8,1) r44, (4,0) r52, (3,4) r60 ...; server v44-v78 all lost). It senses my hidden
# mines beside it (server v69: walked round (4,11); 9 TF games: 109 steps beside a live mine, 0 walked onto one, 62
# attacks on mines), so the v86 walk-path mines never hit it on the server; a spike does. Unarmed (S1) it lost the
# mirror 6/6 and SPIKER 6/6 (it chased their r41+ builders); keep 10 (S3) lost the old v48 TF puppet 2/2 (the r15-20
# spikes took builder 2 off my first Ti harvester). Local us-W/L: new mine-aware TF puppets (V75 L = server L)
# 5/24 -> 24/24 (seeds 1-12), RUSHT / CUTT / mirror / SPIKER / SENTRY seeds 1-6 the base games, no W->L in 7-12.
MAPCFG["samso"] = dict(MAPCFG.get("samso", {}), **{"land.intercept": (64, 150, 3, 6, (3, 5), None, 0, 14)})

# v113 (docs/build-v113-sealed-intake-2026-12-01.md): inari both seats - race.alt "v113" plays race_sched_v113's order
# (the active TF copy with b0 ending after (0,4) and b1 laying (0,5)..(1,11) from r80): 75,310 / 50 / 73,257 against an
# idle bot in both seats, TF's server tuple 75,310 / 50 / 73,253 (third tiebreak +4). OFF here: the main session turns it
# on just before the freeze (TF answered our first inari win within 15 minutes) by un-commenting the two lines below.
# MAPCFG["inari@2,11"] = {"race.alt": "v113"}
# MAPCFG["inari@40,11"] = {"race.alt": "v113"}

# v112 arm A2s, accepted cells dovre:B (experiments/2026-12-01-v112-track-share/mk112.py,
# docs/build-v112-track-share-2026-12-01.md): track.share (+ land.intercept) on that map and seat only.
# main 2026-12-01 20:2x: OFF. Server v85/v87/v88 dovre B vs TF 0-3 (before 9-0): intercept spiked (24,25) at r52 on our
# conveyor path, Ti r200 1,470 -> 1,110, core killed r551 (docs/server-check-v81-v88-2026-12-01.md).
# MAPCFG['dovre@27,27'] = dict(MAPCFG.get('dovre@27,27', {}), **{'track.share': (50, 3, 'still'), 'land.intercept': (50, 10, 3, 6, (27, 27))})

# v112 arm A2s, accepted cells heimaey:B (experiments/2026-12-01-v112-track-share/mk112.py,
# docs/build-v112-track-share-2026-12-01.md): track.share (+ land.intercept) on that map and seat only.
# 2026-12-01 18:3x main: heimaey B held (no server losses there since v70 to win back, no local gain).
# MAPCFG['heimaey@21,13'] = dict(MAPCFG.get('heimaey@21,13', {}), **{'track.share': (50, 3, 'still'), 'land.intercept': (50, 10, 3, 6, (21, 13))})

# v112 arm A2s on tjorn A (main 2026-12-01 18:3x): server tjorn A since v70 is 0-9 vs Clankers / TF, so the downside is
# small; locally no new loss vs RUSHT / CUTT / mirror seeds 1-12, mirror L->W 2; SPIKER s1/s2 W->L (archetype, not a team).
MAPCFG['tjorn@3,13'] = dict(MAPCFG.get('tjorn@3,13', {}), **{'track.share': (50, 3, 'still'), 'land.intercept': (50, 10, 3, 6, (3, 13))})

# v116 (docs/build-v116-ti-hoard-2026-12-01.md, experiments/2026-12-01-v116-ti-hoard/): NOT ON. tjorn seat B (core
# (17,13)) - defense.far_walk ("s", 0, 0): an enemy-spike answer whose stand tiles are reached only by leaving defend's
# own circle (core walk distance <= heal_radius + 6) is skipped, so the four builders leave the defend / task loop at
# core distance 14 <-> 15 behind every server v70-v80 tjorn B loss to Clankers (10/10, 500-2,800 Ti idle from r79).
# Local us-W/L: faithful clk80 / clk78 puppets L -> W, RUSHT / CUTT the base games, but the mirror W -> L 3/9 (the hoard
# was the bank that paid for the answer to the mirror's r212 tl.plan strike). Left off under the "no new loss" rule; the
# line that turns it on:
# main 2026-12-01 19:0x: on. Server tjorn B since v70 is 0-10 vs Clankers and 0-4 vs TF; all 10 Clankers losses are this
# defend far-edge loop (builders at core distance 14-15 for 55-94% of rounds). Faithful clk80 0/9->9/9, clk78 0/5->5/5;
# RUSHT / CUTT unchanged; the mirror (our own bot) 3/9->0/9 is the accepted cost (the hoard was its defence bank).
# v118 (docs/build-v118-stale-defend-2026-12-01.md, experiments/2026-12-01-v118-stale-defend/): REPLACES the v116 far_walk line
# above (kept here as a comment: MAPCFG["tjorn@17,13"] ... {"defense.far_walk": ("s", 0, 0)}). Root cause of the loop: the
# target spike (12,17) touches only our first harvester (13,16), dead at r81-85 in all 10 server losses; builders never see
# that tile again, so their memory keeps it. defense.stale "core": the core names the tiles where it saw my conveyor /
# harvester disappear (S_ENEMY threat kind 3) and a spike touching only such tiles is no defend target. Local us-W/L, seeds
# 1-12: faithful clk80 / clk78 0/12 -> 12/12 (as far_walk), RUSHT / CUTT 12/12 the base games, mirror 1/12 -> 0/12 (as
# far_walk), but the mirror's core falls at r472-869 (base r554-785) instead of far_walk's r245 in 7/12: the hoard that
# answers the mirror's r212 strike is kept, because the mirror's harvester is alive (healed) until that strike.
MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"defense.stale": "core"})

# v115 (docs/build-v115-tf-early-eco-2026-12-01.md, experiments/2026-12-01-v115-tf-early-eco/): TF reaches its 5th
# harvester far earlier on these walkable maps without launcher hops (server lofoten TF r39-60 v ours r118 or never,
# aland TF r57 / 76 v ours r74 / 78) because its 5 builders (by r5-7) each lay one line from the start; our 4 lay mines / raid / walk in
# r15-60 with 230-380 Ti unspent. Each seat plays TF's own order from a server game where TF sat in that seat
# (race_sched_v115.SCHEDS_V115, "full": every TF op up to the cap), then normal play adopts it (race-drop -> race-adopt).
# lofoten: hold = cap (an enemy seen ends the core's order only; each builder keeps its line to the cap, reroute on).
# aland: hold 0 (the first enemy seen drops the whole team; with the hold RUSHT / CUTT beat both seats, seat B also needs
# the short cap 40 against the mirror's r140 sentinels). Marks: "race <map> core r0 src=v115 ...", race-drop /
# race-adopt / race-reroute. Local paired seeds (us W/L) in the doc. lofoten seat B (TF's seat-B order, cap 80) was
# tried and left out: 5th harvester r39 (base 87-145) but Ti r200 v the TF puppet 1,380 (base 1,600), v CUTT 1,180 (1,670).
MAPCFG["lofoten@1,1"] = dict(MAPCFG.get("lofoten@1,1", {}), **{"race.sched": "lofoten", "race.adopt": True,
                                                               "race.sched_hold": 100})
MAPCFG["aland@3,3"] = dict(MAPCFG.get("aland@3,3", {}), **{"race.sched_hold": 0})
# main 2026-12-01 23:2x: off with the v115 aland B order (race_sched_v115.py).
# MAPCFG["aland@27,27"] = dict(MAPCFG.get("aland@27,27", {}), **{"race.sched_hold": 0})

# v117 (docs/build-v117-zone-guard-rollout-2026-12-01.md, experiments/2026-12-01-v117-zone-guard-rollout/): the line-safe
# distance-edge guard (guard.zone ninth element safe = 1) + track.share (100, 3), dovre seat A only (core (2,2)).
# safe: no guard spike / mine on my planned / lost / tip line tiles, my core's 8 entrance tiles or a harvester's last
# outlet; a guard spike only beside an intruder that stood still beside a damaged building of mine (attacking it); a
# spare builder walks / holds only while its intruder is within Manhattan 2 of a threatened tile. Local us-W/L on the
# merged base (server v87 code): RUSHT / CUTT / mirror / SPIKER seeds 1-12 and the clk78 / clk78b dovre A puppets s1-2,
# 52 pairs, 0 W->L, 0 L->W; the guard acted in 14 (mines only; v SPIKER our harvesters lost 31 -> 12). Gain unproven:
# no puppet the base loses to triggers it. Not taken: tjorn A (CUTT s1 W->L), fano B (CUTT s2 W->L), samso B (RUSHT
# s10 / s11 W->L with no guard action; guard alone never fires there), dovre B (never fires).
# Marks: DL guard.zone spike / mine / go / hold / line.
# main 2026-12-01 19:4x: held. dovre A vs TF is 5-0 on the server since v70; the guard showed no gain on any faithful
# puppet (0 kills, mines only), so a small new-loss risk on a won cell buys nothing proven.
# MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"guard.zone": (100, 6, 30, 4, 2, 3, 2, 0, 1),
#                                                          "track.share": (100, 3)})

# v122 (docs/build-v122-sognefjord-tf-2026-12-01.md, experiments/2026-12-01-v122-sognefjord-tf/): sognefjord both seats -
# race.alt "v122": the v82 order with builder 0's idle steps r4-r7 replaced by a walk that lays a mine on TF's first
# landing tile ((8,12) r6 seat A, (27,12) r6 seat B; TF's r0 builder hops r1-r7 and lands there at r8 in all 7 server
# games since v83, then spikes (7,12) / (28,12) at r9 and kills both core-side harvesters by r26). Marks: "race
# sognefjord core r0 src=v122 ...", "race-alt v122 sognefjord core r0".
MAPCFG["sognefjord@2,11"] = dict(MAPCFG.get("sognefjord@2,11", {}), **{"race.alt": "v122"})
# Seat B is held (the order is in race_sched_v122): faithful TF puppet tf85b_B L r158 -> W 3/3 (TF Ti 660 -> 70) and
# tf88b_B TF Ti 4,860 -> 70, but the V75 mirror in seat A beats it 3/3 (base W 3/3): the mirror raider's mines.raid
# probe digs the mine (27,12) out at r24, stands by my core-side harvesters and spikes (28,12) at r26 (doc 4.3). No new
# loss rule -> off; the main session may turn it on with this line:
# main 2026-12-02 04:2x: ON under the new rule (sognefjord B vs TF 0-19 on the server; faithful tf85b 0/3->3/3; the only new loss
# new loss was the mirror). The seat-A twin (v91) killed TF's r8 builder in every v92-v93 server game: 3/3 wins after 0/10.
MAPCFG["sognefjord@32,11"] = dict(MAPCFG.get("sognefjord@32,11", {}), **{"race.alt": "v122"})
# v122 throwraid "commit" (same doc, built and held): the siege raider keeps the job it walks to (no spike <-> barrier
# stand swing, no job it cannot reach picked again for 15 rounds, blocked tiles remembered) and, short of a barrier's
# Ti, holds instead of walking back and forth (server v83-v88 A vs TF: 100+ rounds of it, nothing built). Back-and-forth
# steps fall 10x locally and the TF / Clankers puppets are not hurt, but SENTRY seat B seeds 2 / 5 and SPIKER seat A
# seed 5 go W -> L with it (commit-only arm too, doc 4.4). Off under the no-new-loss rule; per-seat lines to turn it on:
# _TR = MAPCFG["sognefjord"]["throw.raid"]
# MAPCFG["sognefjord@2,11"]["throw.raid"] = _TR[:3] + tuple(e[:4] + (dict(e[4], commit=True),) if tuple(e[0]) == (2, 11)
#                                                           else e for e in _TR[3:])
# MAPCFG["sognefjord@32,11"] = dict(MAPCFG.get("sognefjord@32,11", {}), **{"throw.raid": _TR[:3] + tuple(
#     e[:4] + (dict(e[4], commit=True),) if tuple(e[0]) == (32, 11) else e for e in _TR[3:])})

# v119 (docs/build-v119-samso-b-clankers-2026-12-01.md, experiments/2026-12-01-v119-samso-b/): samso seat B only (core
# (21,19)) - the v117 line-safe guard.zone + track.share (100, 3) + track.word "free". v117 left this cell out because
# track.share lost RUSHT seeds 10 / 11 (W -> L) with no guard action: on odd rounds foetrack.core_word wrote the shared
# intruder over the turret the core reports (S_ENEMY kind 1); RUSHT's sentinel (21,15) (r74-80) was reported only on
# odd rounds, so no builder learned it and the game turned at r108. "free" writes the intruder only on rounds the core
# reports no threat of its own. Local us-W/L (seeds 1-12 paired): faithful clm70b puppet 0/12 -> 12/12 (12 intruders
# killed beside guard mines), 0 W->L over the 6 samso B Clankers puppets, RUSHT, CUTT, mirror, SPIKER (120 pairs).
# Marks: DL guard.zone spike / mine / go / hold / line, DL track.share pick.
MAPCFG["samso@21,19"] = dict(MAPCFG.get("samso@21,19", {}), **{"guard.zone": (100, 6, 30, 4, 2, 3, 2, 0, 1),
                                                               "track.share": (100, 3), "track.word": "free"})

# main 2026-12-01 20:5x: v119 track.word "free" also on the other live track.share cells (fano A, tjorn A): core_word no
# longer displaces a turret report on odd rounds (the samso B RUSHT s10/s11 cause). Locally fano A 12/12 identical games,
# tjorn A same wins (mirror rounds / Ti differ). A bug fix, not a tuning.
MAPCFG["fano@3,3"] = dict(MAPCFG.get("fano@3,3", {}), **{"track.word": "free"})
MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"track.word": "free"})

# v120 (docs/build-v120-dovre-b-ore-2026-12-01.md, experiments/2026-12-01-v120-dovre-b-ore/): dovre seat B (core (27,27)).
# Server dovre B v Clankers fell from 15-9 (v60-v68) to 1-13 (v69-v80): in 13 of 14 games since v69 Clankers' r1 walker
# crosses the row-21 corridor (18..20,21) (walls above and below) at r37-67 (median r55), walks my north line into my
# corner and builds 6-9 spikes round my core at r67-103; my Ti collected stops at 390-450 from r93-97 for 425-903 rounds.
# Clankers never took one of my side's ores (0 of 38 games); the 4 games where that walker died before r200 were all won.
# Clankers never attacks a mine (0 of 465 steps beside one, 17 deaths on one; TF attacks them). choke.mines lays one mine
# on (19,21) by builder 3 from r36 (laid r42 locally: after TF's r36 corridor walker, before Clankers' r45+ crossing in 37
# of 38 server games). Marks: DL choke.mines mine at=19,21 (and the mine at (19,21) in the replay); a kill = an enemy
# builder dying on (19,21). Exit: a tile not laid within 30 rounds is skipped (choke.TRY); my lines may build over it.
# Local us-W/L (arm C8, seeds 1-12 paired): faithful Clankers puppets L->W; RUSHT / CUTT / mirror / SENTRY / SPIKER / TF
# puppets no new loss (doc tables).
# Builder 3 starts the tile only from within Manhattan 6 of it ("near") and not after r70 (the raider is through by r67):
# without the gate it walked 30+ rounds round the corridor v SENTRY (s8 / s10 W->L on the merged base).
# main 2026-12-02 09:xx: off (docs/server-check-v94-v106-2026-12-02.md: TF won cell 3/3 identical -> v98 L, first
# divergence r39 walking out to lay this mine; TF's builder lives, spike (28,25) r113; mine 25/25 laid, 0 kills,
# v Clankers 1-4).
# MAPCFG["dovre@27,27"] = dict(MAPCFG.get("dovre@27,27", {}), **{"choke.mines": (70, ((27, 27), ((19, 21),),
#                                                                                 {"n": 3, "from": 36, "near": 6}))})

# v121 arm L0oa1 (docs/build-v121-samso-a-tf-stop-2026-12-01.md, experiments/2026-12-01-v121-samso-a-tf-stop/mk121.py):
# samso seat A only (core (3,5)). TF throws the builder that does all its samso A damage (spike (8,10) r9, sentinels
# (8,1) r44, (4,0) r52, (6,4) r92 ...) onto (9,10) at r8 in all 12 decoded server games v66-v88; a thrown bot cannot
# pick its tile, and a hidden mine is 40 = its HP. It walks round every spike (server v84-v88: 8 of 794 rounds in our
# spikes' reach, each left the next round) and senses mines beside it (v108), so (1) land.ring: builder 0 lays a mine on
# (9,10) by r7 (local: r7 every game, TF walker dead r8); (2) land.mines seat A in list order (builder 0 away r1-r12
# moves builder 3's spawn; nearest-of-three then picked (9,4) over (8,11): RUSHT 6/6 W->L without it); (3) S5
# land.intercept only on a foe standing on the same tile two turns (ninth element: the v82 S5 spikes on its walk killed
# nobody on the server and cost the (7,9) Ti harvester: Ti collected 0 to r150 in 4/4). Local us-W/L: spike-aware TF
# puppets 0/48 -> 48/48 (seeds 1-12), RUSHT / CUTT / mirror / SPIKER / SENTRY 30/30 = 30/30 (s1-6), 18/18 = 18/18
# (s7-12). Marks: DL land.ring mine at=9,10, DL land.intercept spike / go ... st=1.
# main 2026-12-01 21:2x: HELD for the last upload before freeze (TF-specific hard counter: TF changed inari within 15
# minutes of our first win; this one hinges on TF landing on (9,10) at r8). Un-comment in the final upload.
# MAPCFG['samso@3,5'] = dict(MAPCFG.get('samso@3,5', {}), **{'land.ring': (8, ((3, 5), ((9, 10, 'm'),), {'n': 0, 'orth': True})), 'land.mines': (1000, ((3, 5), ((8, 11), (9, 4), (10, 4), (11, 4), (7, 6), (5, 8), (6, 5), (8, 1), (7, 1), (9, 1), (8, 0)), {'n': 3, 'order': True}), ((21, 19), ((17, 17), (18, 13), (18, 14), (18, 21), (18, 20), (19, 20), (24, 18), (20, 17), (22, 15)), {'n': 2})), 'land.intercept': (64, 150, 3, 6, (3, 5), None, 0, 14, 1)})

# v123 (docs/build-v123-tjorn-b-landing-mine-2026-12-01.md, experiments/2026-12-01-v123-tjorn-fable/): tjorn seat B
# (core (17,13)) - race.alt "v123": the v70 hand order with one mine on (13,15) laid by builder 0 at r4. Fable Maximus'
# r0 builder is thrown onto (13,15) at r4 in all 3 server games since v87 and alone does all its damage (spikes (15,14)
# r9 on my line, (16,16) r13, (14,16) r16; barriers round my core r37-77; sentinels r84-108; my Ti collected 0, core dead
# r132, 3 of 3). Builder 0 destroys the mine at r9 if no throw came (the tile is on my line). Marks: "race tjorn core r0
# src=v123 ...", "race-alt v123 tjorn core r0"; a kill = a Fable builder dying on (13,15) at r4 (mine event).
MAPCFG["tjorn@17,13"] = dict(MAPCFG.get("tjorn@17,13", {}), **{"race.alt": "v123"})

# v125 (docs/build-v125-hallands-b-opening-2026-12-01.md, experiments/2026-12-01-v125-hallands-b-opening/): hallands seat B
# (core (28,28)) - race.alt "v125": Fable Maximus' own seat-B economy opening (server 9b7bcbfe g1: connected harvesters
# 4 at r60, 6 at r100, Ti 610 / 2,320 at r100 / r200; first harvester r10), its launcher raider (b0) left out, builders
# b1-b3 to r100 (cap = hold 100), then race-drop -> race-adopt. Our seat B since server v80: 0-32, harvesters r16 / r16 /
# r34 in every game (connected 1 at r60, 0-1 at r100). Chosen over TF's faster order (05e236fe g1, arm Tx100: mirror
# s6 W->L) and Cookie SE's (RUSHT / clk78 W->L). Keeps v81 unspike.trunk, HB5 walking siege, v88 mines, v101 ring (the
# HB5 raiders start when the core drops the order, r26-r101, not r15). Marks: "race hallands core r0 src=v125
# 9b7bcbfe_g1 Fable seat B x to r100 (Fx100)", "race-alt v125 hallands core r0".
MAPCFG['hallands@28,28'] = dict(MAPCFG.get('hallands@28,28', {}), **{'race.alt': 'v125', 'race.sched_hold': 100})

# v124 arm DA1 (docs/build-v124-clankers-crossing-mines-2026-12-01.md, experiments/2026-12-01-v124-clankers-crossing/):
# dovre seat A only (core (2,2)) - the v120 pattern on the other seat. Server v70-v88 vs Clankers 1-16: its r0 / r3
# builder crosses the column-17 corridor (17,5..8) at r45-50, then (14,5) r51-55 and (13,5) r52-56 (13 of 17 games),
# reaches my core r58-75 and builds 6-10 spikes round it (first r68-72); my Ti collected 390 at r100 and r300 (10/17).
# Clankers never attacks a mine (v120). choke.mines lays one mine on (13,5) by builder 3 from r40, only from within
# Manhattan 6 of it (builder 3 stands at (9,5) r44-48 in server and local games) and not after r52 (laid r48 locally).
# TF's walkers step on (13,5) at r86 / r97 (all 22 decoded TF games v70+), after the mine: they attack it (mine-aware
# TF puppet: no loss). Marks: the mine at (13,5) in the replay; a kill = an enemy builder dying on (13,5). Exit: a tile
# not laid within 30 rounds is skipped (choke.TRY); my lines may build over it.
MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"choke.mines": (52, ((2, 2), ((13, 5),),
                                                                            {"n": 3, "from": 40, "near": 6}))})

# v126 (docs/build-v126-fano-rush-2026-12-01.md, experiments/2026-12-01-v126-fano-rush/): fano seat B only (core (11,11)).
# Fable Maximus throws its r0 builder from a launcher (6,4) r1 onto (9,8) at r2 in all 4 server games since v87; that one
# builder walks my side for 35 rounds (mines (8,6) r5, (7,6) r7, (7,9) r12; (9,11) r17 beside my core) and builds the
# spikes (9,13) r37, (11,9) r54, (13,6) r60, (8,10) r99 that kill my three Ti harvesters by r121 (Ti collected 270-310 at
# r100, then flat; 0-4). A landing mine cannot be in time: a builder acts from the round after its spawn, so the
# earliest mine on (9,8) is r3 (spawned on (10,10) r0, steps r1-r2; tested). Seat A's mirror game (Fable lands (6,7) r2)
# is 4-1: my spikes kill that builder by r41. Here land.intercept arms only a builder that sees an enemy builder within
# r2 36 of my core by r3 - only a thrown builder can be there (walkers are 7+ tiles out at r3: TF / O(1) / Clankers
# puppets, RUSHT / CUTT / mirror / SPIKER / SENTRY play the base game) - and then spikes beside it (no `still`: that
# builder stops one round in four). Locally (faithful-to-r150 Fable puppets, 48 games) the spike (10,7) r4 hits it once
# and my lau.snatch launcher, now on (8,9) r19 (base: (9,12) r17, out of reach), throws it onto my (8,8) mine at r20.
# Marks: DL land.intercept arm (r3) / spike / go, DL lau.snatch kill_mine; replay: my spike (10,7) at r4.
MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **{"land.intercept": (36, 150, 3, 6, (11, 11), None, 0, 3)})

# v128 (docs/build-v128-dovre-a-fable-2026-12-02.md, experiments/2026-12-02-v128-dovre-a-fable/): dovre seat A only (core
# (2,2)). Fable Maximus, server v87-v92 (5 games, 0-5): its r80 builder crosses the map and stands by my core from r190
# ((8,5) r190, (3,5) r200, (5,5) r220), builds barriers (4,3) r197 / (2,4) r199 and the sentinel (4,5) r223 that hits my
# core from r224, then sentinels (5,3) r237-294, (4,5) r274, (2,5) r311: core lost r330-r338 while I led on Ti (2,450-2,510
# vs 1,930-1,990). None of my builders is within Chebyshev 5 of my core block r190-r224. home.guard: from r150 the core
# spawns a builder on the ring tile nearest an enemy builder that lingered within Chebyshev 4 of my core block 3 turns
# while no builder of mine is within 5 (at most 2, 30 rounds apart); land.intercept from r150 (lingering foes within r2 50
# of my core, cap 3, walk 6) with the tenth element hold 30: a builder born from r150 that saw the intruder stays within
# Chebyshev 2 of my core block up to 30 rounds after it last saw it. Locally (Fable puppets whose base repeats the server's
# sentinel r223 / first hit r224) the guard is born r195 on (4,4), spikes (4,3) r197, the r80 builder dies r200; enemy
# sentinels by my core 3-5 -> 0. Marks: DL home.guard see / spawn / hold, DL land.intercept hold / spike / go; replay: my
# builder born on a ring tile at r150+ while my core is at full HP, then my spike beside the intruder.
MAPCFG["dovre@2,2"] = dict(MAPCFG.get("dovre@2,2", {}), **{"home.guard": (150, 4, 3, 10, 2, 30, (2, 2)),
                                                            "land.intercept": (50, 10, 3, 6, (2, 2), None, 150, 0, 0, 30)})

# v133 arm GS4 (docs/build-v133-ore-denial-2026-12-02.md, experiments/2026-12-02-v133-ore-denial/): sognefjord seat B
# only (core (32,11)). Learned from TF (user review docs/RULINGS.md 2026-12-02 00:2x; decoded over 114 distinct TF games
# v80+: a TF barrier stands ON the ore tile, 296 of 297). Every side of sognefjord has only 4 voltium ores, all on the pit
# edge; in the server games v TF here every core loss (37 of 37) had TF V harvesters from r46-54 (V 380-540 -> 53-117
# sentinel / gunner shots) and no game with TF V 0 lost the core (6 of 6). Armed only when my first raider, at its first
# turn (r13), sees an enemy spike on my side of the pit (TF's r9 spike beside my core Ti, every server game since v83);
# then that hop raider, landed on (14,11) about r21, barriers the four V ore tiles from the stands (15,10) and (15,13)
# (never from (16,11)/(16,12): the four barriers close those two tiles against the pit) and hops on; nothing after r46.
# Marks: DL throw.deny gate open|off / build / taken / late; replay: my barriers on (15,11)(16,10)(15,12)(16,13).
# main 2026-12-02 02:3x: v133 GS4 HELD for the last upload before freeze (TF-only counter, gate = TF r9 spike;
# TF adapts fast). Un-comment then.
# _TR133 = MAPCFG["sognefjord"]["throw.raid"]
# MAPCFG["sognefjord@32,11"] = dict(MAPCFG.get("sognefjord@32,11", {}), **{"throw.raid": _TR133[:3] + tuple(
#     e[:4] + (dict(e[4], deny=(46, (("b", 16, 10, (15, 10)), ("b", 15, 11, (15, 10)), ("b", 15, 12, (15, 13)),
#                                    ("b", 16, 13, (15, 13)))), deny_gate=(16, "spike")),)
#     if tuple(e[0]) == (32, 11) else e for e in _TR133[3:])})

# v127 (docs/build-v127-fano-clankers-o1-2026-12-02.md, experiments/2026-12-02-v127-fano-clankers-o1/): a gated snatch
# launcher beside the tile where the early raider always stands (choke.mines "L" tile, v127 choke.py). Clankers' r0
# raider stands (10,7) r13 on seat B (23/23 server games since v75) and (8,5) r7-8 on seat A (16/16); O(1)'s r3 builder
# stands (10,7) r12 on seat B (6/6). That one builder builds the early spikes that cut my lines (seat B (11,7) r14,
# (9,12) r22, (11,14) r31 ...; seat A (7,5) r8, (3,6) r14-16, ...): my Ti collected stops at 50 / 10 by r30 and the
# rest of my passive income goes to the spike war (Ti r1000 50 / 10 against 12,900). Clankers does not walk onto my
# mines (7 walked deaths in 344 games) but is thrown onto them (56 on the server), O(1) too (42).
# Seat B: builder 0 (on (11,5) laying (11,4) / (12,5)) opens a gate on an enemy builder within r2 2 of (10,7) in r10-13
# (server: Clankers (9,6) r11 23/23, O(1) (9,7) r11 6/6; TF first r30, Pantheon r15, Fable's thrown builder r2 < r10)
# and builds a launcher on (11,6); the v96 seat-B entry (builder 1) is kept as it was.
# Seat A: builder 3 (born on (5,5), at (6,4) by r6) opens a gate on an enemy builder within r2 2 of (8,6) by r6
# (server: Clankers (9,7) r4 16/16; TF, Fable, O(1), Cookie never) and builds a launcher on (7,4) (beside (8,5)).
# Marks: DL choke.mines gate / launcher, DL lau.snatch kill_mine.
MAPCFG["fano@11,11"] = dict(MAPCFG.get("fano@11,11", {}), **{"choke.mines": (200, (
    (11, 11), ((10, 10, "S"), (13, 10, "S"), (10, 13, "S"), (13, 13, "S"), (10, 7, "M"), (9, 7, "M")),
    {"gate": (15, 18), "n": 1, "nosent": True}), ((11, 11), ((11, 6, "L"),), {"gate": (13, 2), "at": (10, 7), "n": 0,
                                                                            "from": 10}))})
MAPCFG["fano@3,3"] = dict(MAPCFG.get("fano@3,3", {}), **{"choke.mines": (200, (
    (3, 3), ((5, 5, "S"), (2, 5, "S"), (5, 2, "S"), (2, 2, "S"), (9, 4), (8, 4), (9, 3), (10, 4)),
    {"gate": (15, 18), "nosent": True}), ((3, 3), ((7, 4, "L"),), {"gate": (6, 2), "at": (8, 6), "n": 3, "from": 4}))})

# v130 (docs/build-v130-side-spike-2026-12-02.md, experiments/2026-12-02-v130-side-spike/): side.spike on five seat cells.
# User review 2026-12-02 00:2x UTC (a602e411 g6 sognefjord A): an enemy builder posts beside its own spike on my side and
# mends it while it strikes my lines; my spike goes on the tile that strikes both the builder and its spike, the tile that
# leaves the fewest of the spike's heal tiles (its orthogonal neighbours) out of my reach (the user's (7,10) / (7,8)), my
# healer stands out of the enemy spike's reach, a second spike if the builder steps to an uncovered heal tile; never on a
# line tile of mine (the v117 line-safe set). Server v75+: the post is in 77 of 228 TF losses and 174 of 219 Clankers
# losses. Locally (Clankers / O(1) puppets, seeds 1-12; RUSHT / CUTT / mirror / SPIKER / SENTRY seed 1): 0 new losses.
# Seat keys laid on the existing seat sets (fano A guard.zone / track.*, fano B v126 land.intercept, sognefjord A
# mines.react / race.alt / unspike.radius 8, hallands B v125 race.alt / unspike.trunk, samso B v119 guard.zone / track.*).
# Marks: DL side.spike take / build / hit / end.
# main 2026-12-02 01:4x: fano B left out — main safety: fano B vs CUTT s5 loses on core at r203 (v97 base: on Ti at r1000),
# same shape as the v130 SENTRY note; its only gain was O(1) o192b 0->1/12.
# main 2026-12-02 09:xx: fano A off (docs/server-check-v94-v106-2026-12-02.md: v Fable 7-1 -> 0-3, our play first
# differs at r31 - side spike (1,10) instead of the (3,8) spike that killed Fable's raider r41 in all 8 earlier games).
for _k in ("sognefjord@2,11", "hallands@28,28", "samso@21,19"):
    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"side.spike": (100, 10, 20, 40)})

# v129 (docs/build-v129-tjorn-choke-2026-12-02.md, experiments/2026-12-02-v129-tjorn-choke/; user review 2026-12-02 00:2x):
# tjorn seat A only (core (3,13)). (7,10) is a walled dead end (tools/chokes.py: deg8 4, deg4 1, door (8,10)); a sentinel
# there faces south-west onto my core and only a builder on (8,10) can build, heal or hit it. TF throws its r2 builder
# from (15,13) r3 onto (10,12) r4, stands on (8,10) r8 and builds that sentinel r9 in 19/19 server tjorn A games since
# v76 (alive r9-r60, again r62, 25 shots on my core); Fable 2/2 at r152. Walking to (8,10) takes my builders 30 rounds.
# pocket.spike "late": my race builder 1 on (6,12) sees TF's builder landed at (10,12) at r5 and writes S_CTRL DROP (race
# hold). Only then (DROP read at r6 and my core sees no enemy builder - Fable lands by my core: no) the core spawns a
# builder on (5,14) r6, it builds a launcher on (5,13) r7, is thrown onto the dead end (7,10) r8 - TF is on (8,10) by
# then, but (7,10) is its sentinel tile and only (8,10) touches it: my builder's body takes the tile - and builds my
# spike on the door (8,10) as soon as TF steps off (local TF puppet: r12), heals it, and self-destructs once no enemy
# builder was in sight for 5 rounds. Without DROP nothing happens (game for game the base). Tested and left off: a
# blind r4 spawn with the throw at r6 (flipped CUTT / Fable puppet games the base won: the early builder alone moves
# the game) and "racer" (builder 1 itself: without builder 1's
# order my Ti collected stayed 0 against the TF puppet.) Seat B is left off: there my spike (15,9) r16
# and sentinel (17,10) kill TF's (14,10) sentinel by r25 in 19/19 server games (the B losses come from the north,
# sentinels (17,8)-(18,9) r105-148), and the mirror arm lost local games the base won. Marks: DL pocket.spike
# spawn / launcher / throw / land / spike / heal / free / skip; replay: my builder on (7,10) from r8, my spike (8,10), no enemy building on (7,10).
# NOT ON (v129 test, docs/build-v129-tjorn-choke-2026-12-02.md 4): with the line below on, the SENTRY archetype (a
# TF-like thrower) won 3 of 3 (seeds 1-3) games the base won - its thrown builder, finding (7,10)/(8,10) taken, hops over
# the wall with a launcher (8,8) r13 and builds sentinels on (5,12) r16 / (4,12) r22 by my core (base: it never gets
# there); TF puppets 16/16 won by both; every game without the r5 DROP was the base's game. Kept as a comment:
# MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": (6, (5, 14), (5, 13), (7, 10), (8, 10),
#                                                                              {"late": True, "by": 8, "quiet": 5})})

# v134 (docs/build-v134-tjorn-a-pocket-spike-2026-12-02.md, experiments/2026-12-02-v134-tjorn-a-pocket-spike/): tjorn seat A
# only (core (3,13)) - seat B's own answer to the (7,10) pocket sentinel, given to seat A. Seat B kills TF's mirror
# sentinel (14,10) by r25 in 19/19 server games through defense.rush: a builder the core spawns at r8-10 after the race
# drop opens the rush on it (r9), spikes (15,9) r16 and builds a counter-sentinel (local (16,8) r25). Seat A has neither
# a free builder then (its four race builders keep the v84 order to r71) nor ammo (no Voltium harvester before r60): its
# first spike there came at r50 (server 2bda05fc g5: (6,9) r51), and TF's (7,10) sentinel lived r9-60 in all 18 server
# losses (25 shots, 450 damage on my core, my Ti collected at r100 0). pocket.spike "walk": the first core turn of r6-r30
# on which my core sees an enemy building on (7,10) (TF: its r9 sentinel), it spawns one builder on (5,12); it spikes
# (6,11) from (5,11) / (6,12), then (6,9) from (5,9) - the two tiles of my side that strike (7,10) (r2 2; 6 a round
# against one healer's 4) - unless the pocket is already clear, then plays on as a normal builder. A game with no enemy
# building on (7,10) by r30 is the base's game (RUSHT r77, CUTT r445+, Fable r151 come later; SENTRY's builder only
# passes (8,10) at r25). Marks: DL
# pocket.spike spawn "walk at=5,12", spike "walk at=6,11" / "walk at=6,9", free "walk done|clear|time".
MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": (6, (5, 12), None, (7, 10), (8, 10),
                                                                             {"walk": ((6, 11), (6, 9)), "by": 30})})

# v135 (docs/build-v135-relink-2026-12-02.md, experiments/2026-12-02-v135-relink/): the abandoned harvester's line first,
# dovre seat B (core (27,27)) and samso seat B (core (21,19)) only. reconnect.on: my board task whose Ti ore holds my
# standing harvester (not built by this task) that does not deliver goes before rmine / icpt / sidespike / zguard / land /
# ring / antilau / deny / choke / snatch / unspike / ld / raid, and its builds keep no R*; reconnect.retake: an ore I
# ended with R_DONE that the core gives me again (a reopened cut line) is taken after 20 rounds (no ghost claim);
# reconnect.preempt: a fresh cut Ti line nobody free can take takes an expansion claim; reconnect.seal: home spike spots
# (unspike, duel, side.spike) within Chebyshev 8 of my core never shut a builder's walk. Server v90+ (181 games):
# our cut Ti ores come back in 36% by r500 (opponent 96%); dovre B had my own spikes sealing my core in 9 of 14 losses.
# Local base -> v135 (seeds 1-3, 5 archetypes + 11 puppets): dovre B L->W 1, W->L 0; samso B L->W 7, W->L 1.
for _k in ("dovre@27,27", "samso@21,19"):
    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"reconnect.on": (99, 60, 1), "reconnect.seal": 8, "reconnect.retake": 20,
                                             "reconnect.preempt": True})
# v136 (docs/build-v136-core-apron-2026-12-02.md, experiments/2026-12-02-v136-core-apron/): user review 2026-12-02 02:4x
# (4) (5). On the five seats we lose by core kill (dovre A, tjorn B, hallands B, samso A, fano A):
# - apron.trap: no build that walls the builder in (tjorn B server 3a8dc32c g2: spikes (13,15) r72 / (14,14) r76 around
#   its stand (13,14), stuck there to r186).
# - apron.siege 2: defense.rush's heal-first rule is off while 2+ enemy sentinels / gunners shoot my core (dovre A server
#   8eb799a5 g3 r230-r329: my builders by the core did 100% heals, 0 attacks, against 3 sentinels).
# Local (us-W/L, 121 pairs: puppets of the core-kill cells + RUSHT / CUTT / SPIKER / SENTRY / mirror seeds 1-2 and fresh
# 7-8): L->W 2 (O(1) puppet fano A, mirror tjorn B s8), W->L 0, 103 identical; fano B was dropped (CUTT s2 W->L).
# Marks: DL spike.trap refuse, DL core.siege fight.
for _k in ("dovre@2,2", "tjorn@17,13", "hallands@28,28", "samso@3,5", "fano@3,3"):
    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"apron.trap": True, "apron.siege": 2})
# v136 apron.core, NOT ON (main session decides): dovre A only, from r150 my spikes / barriers on the empty tiles in front
# of my core (entrances allowed, 2 front spikes, 3 apron builders 60 rounds apart). Local dovre A (26 pairs): W->L 0,
# L->W 0; Ti vs the Fable puppets +680 / +3,380 / +720, mirror +450, RUSHT -1,760, SPIKER -1,090..+770; Clankers clk78
# won by Ti at r1000 instead of by core kill at r238.
# MAPCFG["dovre@2,2"] = dict(MAPCFG["dovre@2,2"], **{"apron.core": (150, 2, 200, 3, 60, {"ent": True})})

# v137 (docs/build-v137-builder-count-2026-12-02.md, experiments/2026-12-02-v137-builder-count/): dovre, both seats.
# bots.siege 3: while my core loses HP net, the stock pays the base spawn's keep + two builders + 40 and the builders on
# its 8 orthogonal ring tiles are fewer than the damage needs (loss / 3 + 4 per healer, 4 HP a heal), the core spawns a
# healer without a worker number on a free orthogonal ring tile, above bots.n_max (at most 3 a game). Server v85+ (224
# distinct games): our core died on dovre with 1,240-1,481 Ti in stock while 6 builders (the n_max cap) lived and 0.7-3.1
# of them stood where a heal reaches (dovre B TF r551; dovre A Fable r330-338, now v128's cell). Local: fires only where
# the stock is that rich (mirror dovre B r867-869); W->L 0, the other cells the same game.
# Marks: stdout "siege-spawn r.. at=x,y n=.. ti=.. ...", DL bots.siege spawn, dot (226, 120, 77).
MAPCFG["dovre"] = dict(MAPCFG.get("dovre", {}), **{"bots.siege": 3})

# v140 (docs/build-v140-landing-zone-2026-12-02.md, experiments/2026-12-02-v140-landing-zone/): the landing-tile mines
# were single-tile counters (user 2026-12-02: a TF that lands one tile beside the mine is not stopped). Threat sets from
# the v131 movement graph (threat140.py): every tile an r0 builder can stand on by the observed landing round + 2 with
# 1-4 hops, from which a spike reaches my core-side harvesters / lines. Shifted-landing puppets (the server script with
# the throw moved to a neighbouring threat tile, mine- and spike-aware) beat the live single mine.
# sognefjord seat A: (1) race.alt "v140" = the v122 order with a second mine on (8,11), the other r8 landing of TF's r7
# launcher (13,12) and the most harmful one (its spike (7,11) reaches both core-side harvesters); builder 0 lays (8,11)
# r5 and (8,12) r7, the order one round later than v122. (2) land.intercept armed only by an enemy builder seen within
# r2 53 of my core by r12 (only a thrown builder is there that early; the v126 fano B form): spikes beside the landed
# builder wherever it landed. Marks: "race-alt v140 sognefjord core r0", DL land.intercept arm / spike / go; replay: my
# mines (8,11) r5, (8,12) r7. Results: the doc, section 5.
MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"race.alt": "v140",
                                                                "land.intercept": (53, 150, 3, 6, (2, 11), None, 0, 12)})
# tjorn seat B: the v123 mine (13,15) r4 stays; land.intercept armed only by an enemy builder seen within r2 45 of my
# core (17,13) by r8 (Fable's thrown builder lands r4; walkers come r30+). Fable does not step out of a spike's reach
# (v126): the intercept spikes kill a builder landed on (13,14) / (13,16) / (12,15) / (12,16) by r26-33. Marks: DL
# land.intercept arm / spike / go. Results: the doc, section 6.
MAPCFG["tjorn@17,13"] = dict(MAPCFG["tjorn@17,13"], **{"land.intercept": (45, 150, 3, 6, (17, 13), None, 0, 8)})
# v140, held cells (docs/build-v140-landing-zone-2026-12-02.md 6-7; still for the final upload, lines unchanged):
# - samso A: the v121 line above stays the line to un-comment. No robust variant found: a second ring mine (9,11) lost
#   RUSHT / mirror / SENTRY 6 of 6 (builder 0's opening), v121 without `still` changed nothing that mattered. Shift risk:
#   against TF puppets landed on (9,11) / (9,12) instead of (9,10) the v121 line loses 2 of 2 games the base wins.
# - sognefjord B: the v133 GS4 lines above stay as they are - their gate is "an enemy spike on my side by r13", not a
#   landing tile: it opened in 5 of 5 TF puppets landed on (27,11) / (27,12) / (27,13) / (26,12) / (26,10) and won 5/5
#   (base 2/5). The v122 seat-B mine stays off (won only the observed landing). Fable / Pantheon seat B: no cover found.
# - sognefjord A alternative, off: race.alt "v140e" (an r0 runner builder that also mines (8,13) r5 and (9,12) r8).

# v141 (docs/build-v141-raider-side-2026-12-02.md, experiments/2026-12-02-v141-raider-side/): throw.raid "side" on both
# sognefjord seats. Server v80+ (srv141.py): our enemy-side spike R dies to ONE enemy counter-spike S with a builder on its
# heal tile from the round after S stands (Clankers 192 of 198 pairs; R dead a median 13 rounds after S; that healer died
# within 20 rounds in 4 of 198 - no spike of ours reaches it). The landed raider builds one spike T at Chebyshev 1 from
# both the healer and S (v130 sidespike order: fewest heal tiles of S left out of reach, diagonal to the healer, shortest
# walk), from a stand out of every enemy spike's reach that cannot shut it in, then goes on (tend 0). Local us-W/L
# (seeds 1-6 paired, 7-12 fresh; TF / Clankers puppets, RUSHT, CUTT, mirror, SPIKER, SENTRY): sognefjord A 108 pairs and
# B 96 pairs, 0 W->L, 0 L->W; other maps game for game the same. Marks: DL throw.raid side take / build / end why=...
for _k, _c in (("sognefjord@2,11", (2, 11)), ("sognefjord@32,11", (32, 11))):
    _tr = MAPCFG.get(_k, {}).get("throw.raid", MAPCFG["sognefjord"]["throw.raid"])
    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"throw.raid": _tr[:3] + tuple(
        tuple(e[:4]) + (dict(e[4] if len(e) > 4 else {}, side=(10, 12, 0)),) if tuple(e[0]) == _c else e
        for e in _tr[3:])})
# hallands B (HB5 walking raider) left off: mirror hallands B flips both ways (seeds 1-12: L->W 1/3/4, W->L 6/8/11; the
# base itself wins 6 of 12 there), the v125 puppets show no flip (tf88: 18 builds, 12/12 = 12/12; clk85 / fab87 never
# trigger it), and no faithful hallands B puppet exists to show a gain. The line to turn it on:
# _tr = MAPCFG["hallands@28,28"].get("throw.raid", MAPCFG["hallands"]["throw.raid"])
# MAPCFG["hallands@28,28"] = dict(MAPCFG["hallands@28,28"], **{"throw.raid": _tr[:3] + tuple(
#     tuple(e[:4]) + (dict(e[4] if len(e) > 4 else {}, side=(10, 12, 0)),) for e in _tr[3:])})

# v142 (docs/build-v142-varanger-tf-2026-12-02.md, experiments/2026-12-02-v142-varanger/): varanger both seats - race.alt
# "v142" plays race_sched_v142: TF's order since 2026-12-01 23:26 UTC (server 4d4f8383 g2 ...: 64,480 / 27 / 169; our
# active v100u copy 64,470 / 28 / 253 = a sure loss on collected Ti) with two Ti-neutral changes to builder 4: its r975
# pulse split (remove (27,34) r973, rebuild r974: builder 3's r974 pulse pays 1 less) and its end walk by column 20
# (also removes (20,31) r985 and (21,31) r986, after the last stack that reaches the core left them: scale -1 earlier).
# Against an idle bot, both seats: 64,480 / 27 / 172 (third tiebreak +3 over TF). TF-only hard counter, HELD for the
# final upload: un-comment the two lines below. Marks: "race-alt v142 varanger core r0", "race varanger core r0 src=v142".
# MAPCFG["varanger@2,2"] = dict(MAPCFG.get("varanger@2,2", {}), **{"race.alt": "v142"})  # v142 HELD for final upload
# MAPCFG["varanger@32,32"] = dict(MAPCFG.get("varanger@32,32", {}), **{"race.alt": "v142"})  # v142 HELD for final upload

# v143 (docs/build-v143-sognefjord-a-fable-2026-12-02.md, experiments/2026-12-02-v143-sognefjord-a-fable/; user review F1
# 2026-12-02 11:xx): sognefjord seat A only - (1) front.guard (fguard.py): the core spawns one builder on (4,12) at r0 (434-444
# Ti lay idle r2-r11 while the race order runs) that walls (7,11) / (7,12) - the only empty tiles within spike reach of
# the core-side harvesters (6,11) / (6,12) that my line does not use (the order walled them r20 / r32; Fable spikes (7,11)
# r23-25) - and answers the first enemy builder within Chebyshev 3 of my core-side pieces (a spike beside it, heal),
# counter-spikes an enemy spike that reaches them, rebuilds a lost core-side harvester, then self-destructs (none by r40 /
# 8 quiet rounds / r150). Marks: DL front.guard spawn / wall / see / spike / counter / heal / attack / rebuild / end.
# (2) race.alt "v143w" (race_sched_v143): the v140 order with builder 0's walls (7,11) r8 / (7,12) r10 (v140: r32 / r20);
# the guard's own wall list is the fallback when the order cannot build them. Arms (seeds 1-6): order walls alone W
# L->W 11, guard alone G L->W 13, both L->W 17, W->L 0 each (doc 4).
MAPCFG["sognefjord@2,11"] = dict(MAPCFG["sognefjord@2,11"], **{"front.guard": (0, (4, 12), ((7, 11), (7, 12)), 3, 4, 40, 8,
                                                                               150), "race.alt": "v143w"})

# v144 hardcode cleanup (docs/hardcode-audit-2026-12-02.md, server v100-v107 replays; user 2026-12-02: "하드코딩이 지금
# 레전드 병목", remove what has no reason). Each removed item laid often and killed nothing, or blocked our own line:
#   aland A/B choke.mines: 181 lays, 0 kills, 179 cleared by our own lines.
#   fano A launcher gate L (7,4): 0 enemy builders thrown; fano A trig land.mines: 46 lays, 0 kills.
#   fano B launcher gate L (11,6): 0 thrown; fano B land.mines (11,14) 77 lays / (14,14) / (11,4): 0 kills (kept (8,8) 8 kills).
#   hallands A land.mines: kept (5,3) (all 3 kills); (9,3) 108 / (4,12) 140 / (6,13) / (6,14) lays, 0 kills.
#   hallands B land.mines: 708 lays, 0 kills (566 died beside enemy spikes).
#   lofoten B land.mines: 36 lays, 0 kills, 33 covered by our own lines.
#   samso A land.mines: 518 lays, 1 kill; TF 72 lays 0 kills.
#   tjorn B x=21 mines: 125 lays, 0 kills; (21,3) is our own line tile (user review 2026-12-02 tjorn B).
def _lm_edit(m, core, keep=None):
    """Drop the seat entry of land.mines on map m for my core (keep=None), or keep only the listed tiles."""
    v = MAPCFG.get(m, {}).get("land.mines")
    if not v:
        return
    ents = []
    for e in v[1:]:
        if tuple(e[0]) != core:
            ents.append(e)
        elif keep:
            ents.append((e[0], tuple(t for t in e[1] if tuple(t[:2]) in keep)) + tuple(e[2:]))
    MAPCFG[m] = dict(MAPCFG[m], **{"land.mines": (v[0],) + tuple(ents) if ents else False})


def _choke_drop(key, tile):
    """Drop the choke.mines entry whose tiles include `tile` (a launcher gate) from MAPCFG[key]."""
    v = MAPCFG.get(key, {}).get("choke.mines")
    if not v:
        return
    ents = tuple(e for e in v[1:] if not any(tuple(t[:2]) == tile for t in e[1]))
    MAPCFG[key] = dict(MAPCFG[key], **{"choke.mines": (v[0],) + ents if ents else False})


# Kept after the paired safety check (v144 vs v108, same seeds): dropping aland B choke.mines lost RUSHT s1, the fano B
# items lost CUTT s2, lofoten B land.mines lost CUTT s2 (the turret-beside rule alone won all three) - those stay.
_choke_drop("aland", (4, 9))            # aland A entry only (its tiles (9,4)(10,4)(4,9)(4,10))
_choke_drop("fano@3,3", (7, 4))
_lm_edit("fano", (3, 3))
_lm_edit("hallands", (1, 1), keep={(5, 3)})
_lm_edit("hallands", (28, 28))
_lm_edit("samso", (3, 5))
_lm_edit("tjorn", (17, 13), keep={(14, 17), (12, 17), (19, 17)})

# v145 (docs/build-v145-front-defense-2026-12-02.md, experiments/2026-12-02-v145-front-defense/; user review 2026-12-02,
# docs/RULINGS.md): the defence rules made general. Turned on only where the paired local games (base = 3823626, same
# seeds) gave no new loss and the switch fired:
# (1) reconnect.on "dead" (4th value 1): a core-side titanium ore whose harvester of mine died (my map showed it standing,
#     now empty) is rebuilt by its task before the home-guard branches once no known enemy spike reaches it (the spike
#     first). Server dovre B v107 vs Clankers: (25,29) dead r90 rebuilt r712, (29,25) dead r101 rebuilt r860 - v135
#     reconnect covers only a standing harvester that does not deliver. Mark: DL line.reconnect take "d=<n> dead".
for _k in ("dovre@27,27", "samso@21,19"):
    MAPCFG[_k] = dict(MAPCFG[_k], **{"reconnect.on": (99, 60, 1, 1)})
# (2) race.detach (2, 1): a race builder leaves its order when an enemy builder is within Chebyshev 2 of it or of my
#     core-side line, or an enemy turret within 1 of it (hardcode audit 공통 수정 2: scripted builders walk into enemy
#     spikes). Not on tjorn (W->L CUTT, TF puppet), gotland (W->L RUSHT on the Ti race) or sognefjord A (W->L moved TF
#     landing puppet seed 2; L->W mirror seeds 1-2); hallands A never fired. Mark: DL race.detach drop.
for _k in ("lofoten@1,1", "hallands@28,28"):
    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"race.detach": (2, 1)})
# (3) main 2026-12-02: pocket.spike launcher form on tjorn seat B only: core spawns on (16,12) r1, launcher (16,11), the
#     builder is thrown onto the pocket (14,10) and builds my spike on the door (13,10) (user: "길목에 (13,10) 아니면 (14,10)";
#     walking there is impossible early: the walker's BFS from (16,12) found no path in 43 seen tiles; two walked spikes
#     lost RUSHT and CUTT locally). (the user's 00:2x review: "스파이크를 먼저 그 길목에 배치",
#     "이 자리는 선대칭인 영역에도 해당"; seat B mirror x' = 21 - x: pocket (14,10), door (13,10), spikes (15,11)/(15,9)).
#     Server tjorn B vs TF 0-12 (TF's r9 sentinel on (14,10)); v145 board: tfr puppet never gets its sentinel up. Local
#     W->L tfr / RUSHT on seat B accepted under the v102 rule (a cell we win <= ~10 % vs the top teams: test-bot losses do
#     not block). Seat A keeps its reactive v134 walk (TF 4/4 there on the server). Mark: DL pocket.spike spawn "walk pre".
#     OFF after the main safety check: the launcher form lost RUSHT s1/s2 and CUTT s2 on the core (Ti collected 200-230),
#     the walked mine never moved, two walked spikes lost RUSHT/CUTT. An extra early builder on this scripted seat breaks
#     the economy; fix that first (core spawn while the v123 order runs). The line to turn it on:
# MAPCFG['tjorn@17,13'] = dict(MAPCFG.get('tjorn@17,13', {}), **{'pocket.spike': (1, (16, 12), (16, 11), (14, 10),
#                                                                                (13, 10), {'by': 8})})
# v146 (docs/build-v146-tjorn-b-pocket-2026-12-02.md, experiments/2026-12-02-v146-tjorn-b-pocket/): ON in the "eye" form.
#     Cause of the losses above: not the core's spawn rounds (r15-17 with RUSHT / CUTT, r7-9 with the TF puppet, line on or
#     off) but the stock: the blind r1 spawn costs ~100 Ti at r1 and +30 % cost scale (builder + spike) all game, so the
#     base's raid.pass spike (9,16) r46 / strike sentinels r73-92 never came. "eye" 6: the spawn waits for my core to see an
#     enemy builder (or S_CTRL DROP) in r1-r6 (TF's thrown builder: r6), launcher r7, thrown onto (14,10) r8 (TF on the door
#     r8, its sentinel r9 finds the tile taken), spike (13,10) once TF steps off (r12). Paired with base 7d913a8: RUSHT 1-3,
#     CUTT 1-3, mirror 1-2 and tjorn A / sognefjord A / fano A vs RUSHT s1 game for game equal (no spawn); TF puppet W->L
#     s1-2 (base 2/3, eye 0/3: the puppet's script moves its sentinel elsewhere and its own economy then wins on Ti;
#     server tjorn B vs TF is 0-12). Mark: DL pocket.spike spawn "eye at=16,12".
# main 2026-12-02: OFF - against the only TF stand-in it went 2/3 -> 0/3 (the sentinel moves, not stops), and the sprint is
# likely on unseen maps (organiser, 2026-12-02), so a tjorn-only line buys little. The line:
# MAPCFG['tjorn@17,13'] = dict(MAPCFG.get('tjorn@17,13', {}), **{'pocket.spike': (1, (16, 12), (16, 11), (14, 10),
#                                                                                (13, 10), {'eye': 6})})
