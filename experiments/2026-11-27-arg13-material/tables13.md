$ python3 -I experiments/2026-11-27-arg13-material/sum13.py > experiments/2026-11-27-arg13-material/tables13.md

## T2a. Fired correctly: the bands (non-oresund games: 60; oresund games 10)

games whose local re-run is not identical to the server game (DL lines not used for them): 0 []

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| games (non-oresund) | 12 | 12 | 12 | 12 | 12 | 60 |
| K1: games with a `cover mine` <= r150 (band >= 49 of 60) | 12 | 9 | 12 | 12 | 6 | 51 |
| K1: mines laid (all rounds) | 49 | 50 | 90 | 69 | 68 | 326 |
| K1: mines <= r150 | 46 | 47 | 86 | 57 | 43 | 279 |
| K1: first mine round (median) | 25.5 | 26 | 24.5 | 28.0 | 18.0 | 25 |
| K1: mine Ti engine price sum / game (median, <= r300) | 45.0 | 45.0 | 91.0 | 64.0 | 13.0 | 68.5 |
| K1: builder job-window rounds <= r150 per game (median) | 50.0 | 22.0 | 49.5 | 28.5 | 8.0 | 36.0 |
| K1: `heard m=` (walk from the builder to the tile, median over all heard lines) | 4.0 | 4 | 4.0 | 4 | 5 | 4 |
| K2: games with a live-upstream `relink alert` <= r150 (band >= 11 of 60) | 4 | 5 | 2 | 4 | 6 | 21 |
| K2: games with any `relink alert` <= r150 | 6 | 6 | 3 | 8 | 11 | 34 |
| K2: alert tiles <= r150 (first alert per tile): live upstream | 22 | 24 | 5 | 17 | 22 | 90 |
| K2: alert tiles <= r150: dead upstream (조건 밖 켜짐) | 28 | 9 | 6 | 27 | 41 | 111 |
| K2: dead-upstream alerts whose dead line ends in a voltium harvester | 4 | 1 | 0 | 5 | 10 | 20 |

the game's FIRST relink alert <= r150 (7.3 "판마다 첫"): EMPEROR 2 live / 4 dead; Pantheon 4 live / 2 dead; Torsko 1 live / 2 dead; Cookie 4 live / 4 dead; Erebus 4 live / 7 dead; all 15 live / 19 dead

## T2b. Wrong fires (0 expected), counts by opponent

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| m1: mines not on a cover tile (d != 2 / in block / no delivering line beside in [r-8, r-1]) | 3 | 4 | 5 | 7 | 9 | 28 |
| m2: our task_drop on a standing K1 mine tile | 0 | 0 | 0 | 0 | 0 | 0 |
| m3: K lines on oresund (all 10 oresund games) | 0 | 0 | 0 | 0 | 0 | 0 |
| m4: `cover after` ti < hv | 0 | 0 | 0 | 0 | 0 | 0 |
| m5: a mine laid with an enemy spike beside it at r-1 (spike tile in core vision) | 0 | 0 | 0 | 0 | 0 | 0 |
| m5': the same with the spike tile outside the core vision | 0 | 0 | 0 | 0 | 0 | 0 |
| repeat: tiles mined twice or more (death cause of the earlier mine in the list below) | 2 | 1 | 12 | 8 | 15 | 38 |
| w1: relink alert with an enemy spike beside the tile at r-1 and the spike tile in core vision | 0 | 0 | 0 | 0 | 0 | 0 |
| w1': the same, spike tile outside the vision (앎 갈래) | 0 | 0 | 0 | 0 | 0 | 0 |
| w2: a building on the tile at r-1 | 0 | 0 | 0 | 0 | 0 | 0 |
| w3: a rebuilt conveyor's direction != the lost conveyor's (all `relink build` lines, each against the latest alert on its tile) | 0 | 0 | 0 | 0 | 0 | 0 |
| w3 compared (builds with a known lost direction) | 57 | 32 | 28 | 46 | 108 | 271 |
| w3 builds with no alert on the tile before them | 0 | 0 | 0 | 0 | 0 | 0 |
| w4: K2 lines on oresund | 0 | 0 | 0 | 0 | 0 | 0 |
- 0a36f020_3 Pantheon fano: m1 = [[203, [10, 9], 2, false, false]]
- 0a36f020_4 Pantheon dovre: m1 = [[47, [26, 25], 2, false, false]]
- 0a36f020_5 Pantheon hallands: k1_repeat = [{"tile": [26, 28], "rounds": [53, 247], "death": ["spike"]}]
- 269dc43e_3 EMPEROR fano: m1 = [[41, [6, 5], 2, false, false]]
- 269dc43e_3 EMPEROR fano: k1_repeat = [{"tile": [6, 2], "rounds": [29, 79], "death": ["spike"]}]
- 280202d3_1 Pantheon senja: m1 = [[66, [21, 3], 2, false, true], [108, [16, 4], 2, false, false]]
- 791826a9_1 Cookie senja: m1 = [[36, [16, 4], 2, false, false], [159, [21, 4], 2, false, false]]
- 791826a9_1 Cookie senja: k1_repeat = [{"tile": [16, 4], "rounds": [36, 206], "death": ["self_removed"]}, {"tile": [21, 3], "rounds": [40, 156], "death": ["self_removed"]}]
- 791826a9_3 Cookie fano: m1 = [[24, [6, 4], 2, false, false]]
- 791826a9_3 Cookie fano: k1_repeat = [{"tile": [6, 4], "rounds": [24, 59], "death": ["self_removed"]}]
- 791826a9_4 Cookie dovre: k1_repeat = [{"tile": [2, 5], "rounds": [31, 130], "death": ["self_removed"]}]
- 791826a9_5 Cookie hallands: m1 = [[60, [4, 4], 2, false, false]]
- 791826a9_6 Cookie tjorn: m1 = [[101, [5, 16], 2, false, false]]
- 90b52915_4 Erebus dovre: k1_repeat = [{"tile": [4, 0], "rounds": [10, 81], "death": ["self_removed"]}, {"tile": [5, 2], "rounds": [44, 70], "death": ["self_removed"]}]
- 90b52915_7 Erebus heimaey: m1 = [[99, [6, 7], 2, false, false], [117, [6, 8], 2, false, false], [290, [2, 3], 2, false, false], [292, [3, 3], 2, false, false], [303, [6, 8], 2, false, false]]
- 90b52915_7 Erebus heimaey: k1_repeat = [{"tile": [2, 8], "rounds": [22, 45, 106], "death": ["self_removed", "self_removed"]}, {"tile": [4, 8], "rounds": [25, 40], "death": ["self_removed"]}, {"tile": [6, 7], "rounds": [99, 323], "death": ["self_removed"]}, {"tile": [6, 8], "rounds": [117, 303], "death": ["self_removed"]}]
- 90f66f93_1 Torsko senja: m1 = [[44, [16, 4], 2, false, false]]
- 90f66f93_3 Torsko fano: k1_repeat = [{"tile": [2, 6], "rounds": [27, 91], "death": ["self_removed"]}]
- 90f66f93_4 Torsko dovre: k1_repeat = [{"tile": [2, 5], "rounds": [31, 191, 574], "death": ["self_removed", "spike"]}, {"tile": [5, 2], "rounds": [44, 90], "death": ["self_removed"]}]
- 90f66f93_5 Torsko hallands: k1_repeat = [{"tile": [4, 1], "rounds": [58, 97], "death": ["self_removed"]}]
- 90f66f93_6 Torsko tjorn: m1 = [[36, [6, 16], 2, false, false]]
- 90f66f93_6 Torsko tjorn: k1_repeat = [{"tile": [6, 15], "rounds": [23, 49], "death": ["self_removed"]}, {"tile": [1, 11], "rounds": [83, 145], "death": ["self_removed"]}]
- 950ad9ac_1 Erebus senja: m1 = [[182, [21, 4], 2, false, false]]
- 950ad9ac_1 Erebus senja: k1_repeat = [{"tile": [21, 1], "rounds": [18, 142, 373, 485, 518, 654], "death": ["self_removed", "self_removed", "self_removed", "self_removed", "self_removed"]}, {"tile": [20, 1], "rounds": [24, 154, 589], "death": ["self_removed", "self_removed"]}, {"tile": [21, 3], "rounds": [66, 144, 272, 370], "death": ["self_removed", "self_removed", "self_removed"]}, {"tile": [18, 1], "rounds": [157, 212, 255, 377], "
- 950ad9ac_4 Erebus dovre: k1_repeat = [{"tile": [4, 0], "rounds": [10, 81], "death": ["self_removed"]}, {"tile": [5, 2], "rounds": [44, 70], "death": ["self_removed"]}]
- 950ad9ac_7 Erebus heimaey: m1 = [[56, [6, 7], 2, false, false], [154, [6, 8], 2, false, false], [278, [6, 7], 2, false, false]]
- 950ad9ac_7 Erebus heimaey: k1_repeat = [{"tile": [2, 8], "rounds": [22, 45, 113, 398], "death": ["self_removed", "self_removed", "self_removed"]}, {"tile": [4, 8], "rounds": [25, 40], "death": ["self_removed"]}, {"tile": [6, 7], "rounds": [56, 278], "death": ["spike"]}]
- 9d60371b_3 Torsko fano: k1_repeat = [{"tile": [10, 9], "rounds": [27, 60], "death": ["self_removed"]}, {"tile": [9, 13], "rounds": [38, 91], "death": ["self_removed"]}]
- 9d60371b_4 Torsko dovre: m1 = [[47, [26, 25], 2, false, false]]
- 9d60371b_4 Torsko dovre: k1_repeat = [{"tile": [30, 26], "rounds": [27, 118], "death": ["self_removed"]}, {"tile": [28, 25], "rounds": [80, 136, 180], "death": ["self_removed", "self_removed"]}]
- 9d60371b_6 Torsko tjorn: m1 = [[27, [15, 16], 2, false, false], [29, [15, 14], 2, false, false]]
- 9d60371b_7 Torsko heimaey: k1_repeat = [{"tile": [21, 11], "rounds": [26, 76], "death": ["self_removed"]}, {"tile": [19, 14], "rounds": [68, 126], "death": ["self_removed"]}]
- a789d8f1_3 Cookie fano: k1_repeat = [{"tile": [9, 12], "rounds": [29, 174], "death": ["self_removed"]}, {"tile": [9, 10], "rounds": [171, 207], "death": ["self_removed"]}]
- a789d8f1_4 Cookie dovre: m1 = [[47, [26, 25], 2, false, false], [68, [26, 25], 2, false, false]]
- a789d8f1_4 Cookie dovre: k1_repeat = [{"tile": [26, 25], "rounds": [47, 68], "death": ["self_removed"]}]
- a789d8f1_6 Cookie tjorn: k1_repeat = [{"tile": [15, 14], "rounds": [42, 160], "death": ["self_removed"]}]
- b8fb2a94_3 EMPEROR fano: m1 = [[41, [6, 5], 2, false, false], [177, [6, 2], 2, false, false]]
- b8fb2a94_3 EMPEROR fano: k1_repeat = [{"tile": [6, 2], "rounds": [29, 79, 177], "death": ["spike", "builder"]}]

## T2c. `pkg4 ... skip why=` and the other DL reasons (all rounds, non-oresund games; the eight of 14.2: outranked spiked refuse queue noidle ti wait untarget)

| step | kind why | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all | listed? |
|---|---|---|---|---|---|---|---|---|
| end | cover dead  | 0 | 0 | 0 | 1 | 3 | 4 |  |
| end | cover done  | 2 | 0 | 1 | 3 | 2 | 8 |  |
| end | cover done enemy | 6 | 7 | 2 | 7 | 2 | 24 |  |
| end | cover done line | 0 | 1 | 2 | 0 | 4 | 7 |  |
| end | cover done mine | 48 | 49 | 85 | 65 | 67 | 314 |  |
| end | cover spiked  | 2 | 0 | 0 | 2 | 2 | 6 |  |
| end | cover untarget  | 19 | 14 | 15 | 42 | 8 | 98 |  |
| end | relink done  | 120 | 65 | 65 | 100 | 222 | 572 |  |
| end | relink gone  | 156 | 137 | 115 | 169 | 278 | 855 |  |
| end | relink occupied  | 8 | 40 | 10 | 19 | 27 | 104 |  |
| refuse | cover nopath | 0 | 1 | 4 | 0 | 0 | 5 |  |
| refuse | cover occupied | 6 | 5 | 4 | 7 | 5 | 27 |  |
| refuse | cover spiked | 2 | 0 | 0 | 1 | 2 | 5 |  |
| refuse | cover untarget | 2 | 0 | 0 | 0 | 0 | 2 |  |
| refuse | relink noharv | 8 | 0 | 10 | 1 | 0 | 19 |  |
| refuse | relink nopath | 0 | 1 | 4 | 0 | 1 | 6 |  |
| refuse | relink occupied | 0 | 8 | 2 | 0 | 10 | 20 |  |
| refuse | relink spike | 1 | 0 | 4 | 2 | 7 | 14 |  |
| skip | cover outranked | 0 | 10 | 5 | 7 | 9 | 31 | in the eight |
| skip | cover queue | 155 | 75 | 89 | 93 | 69 | 481 | in the eight |
| skip | cover refuse | 0 | 0 | 2 | 0 | 0 | 2 | in the eight |
| skip | cover spiked | 19 | 20 | 16 | 37 | 19 | 111 | in the eight |
| skip | cover ti | 12 | 17 | 2 | 8 | 18 | 57 | in the eight |
| skip | cover untarget | 108 | 34 | 19 | 42 | 18 | 221 | in the eight |
| skip | cover wait | 3 | 6 | 4 | 15 | 24 | 52 | in the eight |
| skip | relink nofeed | 0 | 7 | 3 | 0 | 6 | 16 | relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed) |
| skip | relink noidle | 0 | 0 | 0 | 0 | 1 | 1 | in the eight |
| skip | relink occupied | 11 | 5 | 5 | 4 | 11 | 36 | relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed) |
| skip | relink outranked | 34 | 8 | 21 | 20 | 30 | 113 | in the eight |
| skip | relink refuse | 4 | 0 | 3 | 0 | 0 | 7 | in the eight |
| skip | relink spike | 153 | 123 | 110 | 175 | 249 | 810 | relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed) |
| skip | relink ti | 53 | 39 | 5 | 0 | 15 | 112 | in the eight |
| wait | cover st=defend | 22 | 8 | 3 | 17 | 5 | 55 |  |
| wait | cover st=emergency | 12 | 0 | 1 | 18 | 0 | 31 |  |
| wait | cover st=explore kw=bot | 2 | 1 | 2 | 1 | 2 | 8 |  |
| wait | cover st=explore kw=ti | 2 | 2 | 1 | 2 | 2 | 9 |  |
| wait | cover st=guard kw=bot | 0 | 0 | 0 | 1 | 0 | 1 |  |
| wait | cover st=squad | 0 | 1 | 4 | 1 | 0 | 6 |  |
| wait | cover st=task kw=bot | 2 | 0 | 2 | 1 | 2 | 7 |  |
| wait | cover st=task kw=ti | 3 | 1 | 1 | 3 | 8 | 16 |  |
| wait | relink st=defend | 2 | 9 | 2 | 13 | 25 | 51 |  |
| wait | relink st=emergency | 0 | 0 | 2 | 10 | 17 | 29 |  |
| wait | relink st=ld kw=ti | 0 | 2 | 0 | 0 | 0 | 2 |  |
| yield | cover task | 3 | 7 | 4 | 12 | 10 | 36 |  |

## T2d. K2 dead-upstream alerts: the Ti rebuilt (relink build lines of the tile after the alert), <= r150 first alerts

| opponent | dead-upstream alert tiles | built | Ti spent (sum) | live-upstream alert tiles | built | Ti spent (sum) |
|---|---|---|---|---|---|---|
| EMPEROR | 28 | 26 | 224 | 22 | 22 | 158 |
| Pantheon | 9 | 4 | 27 | 24 | 17 | 153 |
| Torsko | 6 | 2 | 21 | 5 | 2 | 34 |
| Cookie | 27 | 24 | 204 | 17 | 14 | 98 |
| Erebus | 41 | 31 | 275 | 22 | 14 | 100 |
| all | 111 | 87 | 751 | 90 | 69 | 543 |

## T2e. K1 / K2 per game (non-oresund)

| game | opp | map | identity | first K1 mine r | K1 mines | K2 live alerts <= r150 | K2 dead alerts <= r150 |
|---|---|---|---|---|---|---|---|
| 269dc43e_4 | EMPEROR | dovre | ok | 10 | 10 | 0 | 0 |
| b8fb2a94_4 | EMPEROR | dovre | ok | 10 | 10 | 0 | 0 |
| 269dc43e_3 | EMPEROR | fano | ok | 29 | 5 | 8 | 2 |
| b8fb2a94_3 | EMPEROR | fano | ok | 29 | 6 | 8 | 2 |
| 269dc43e_5 | EMPEROR | hallands | ok | 54 | 5 | 0 | 0 |
| b8fb2a94_5 | EMPEROR | hallands | ok | 54 | 5 | 0 | 0 |
| 269dc43e_7 | EMPEROR | heimaey | ok | 22 | 1 | 3 | 10 |
| b8fb2a94_7 | EMPEROR | heimaey | ok | 22 | 1 | 3 | 10 |
| 269dc43e_1 | EMPEROR | senja | ok | 22 | 2 | 0 | 0 |
| b8fb2a94_1 | EMPEROR | senja | ok | 22 | 2 | 0 | 0 |
| 269dc43e_6 | EMPEROR | tjorn | ok | 74 | 1 | 0 | 2 |
| b8fb2a94_6 | EMPEROR | tjorn | ok | 79 | 1 | 0 | 2 |
| 0a36f020_4 | Pantheon | dovre | ok | 27 | 10 | 0 | 0 |
| 280202d3_4 | Pantheon | dovre | ok | 10 | 11 | 0 | 0 |
| 0a36f020_3 | Pantheon | fano | ok | 25 | 2 | 7 | 4 |
| 280202d3_3 | Pantheon | fano | ok | 28 | 2 | 0 | 0 |
| 0a36f020_5 | Pantheon | hallands | ok | 47 | 5 | 4 | 3 |
| 280202d3_5 | Pantheon | hallands | ok | None | 0 | 7 | 0 |
| 0a36f020_7 | Pantheon | heimaey | ok | 26 | 2 | 0 | 1 |
| 280202d3_7 | Pantheon | heimaey | ok | 22 | 5 | 0 | 0 |
| 0a36f020_1 | Pantheon | senja | ok | 26 | 6 | 0 | 0 |
| 280202d3_1 | Pantheon | senja | ok | 18 | 7 | 3 | 1 |
| 0a36f020_6 | Pantheon | tjorn | ok | None | 0 | 3 | 0 |
| 280202d3_6 | Pantheon | tjorn | ok | None | 0 | 0 | 0 |
| 90f66f93_4 | Torsko | dovre | ok | 10 | 14 | 0 | 0 |
| 9d60371b_4 | Torsko | dovre | ok | 27 | 13 | 0 | 0 |
| 90f66f93_3 | Torsko | fano | ok | 23 | 5 | 2 | 0 |
| 9d60371b_3 | Torsko | fano | ok | 21 | 6 | 0 | 0 |
| 90f66f93_5 | Torsko | hallands | ok | 54 | 5 | 0 | 0 |
| 9d60371b_5 | Torsko | hallands | ok | 50 | 5 | 0 | 0 |
| 90f66f93_7 | Torsko | heimaey | ok | 22 | 3 | 3 | 5 |
| 9d60371b_7 | Torsko | heimaey | ok | 26 | 7 | 0 | 1 |
| 90f66f93_1 | Torsko | senja | ok | 18 | 10 | 0 | 0 |
| 9d60371b_1 | Torsko | senja | ok | 26 | 6 | 0 | 0 |
| 90f66f93_6 | Torsko | tjorn | ok | 20 | 7 | 0 | 0 |
| 9d60371b_6 | Torsko | tjorn | ok | 27 | 9 | 0 | 0 |
| 791826a9_4 | Cookie | dovre | ok | 10 | 12 | 0 | 0 |
| a789d8f1_4 | Cookie | dovre | ok | 27 | 10 | 0 | 0 |
| 791826a9_3 | Cookie | fano | ok | 24 | 5 | 3 | 0 |
| a789d8f1_3 | Cookie | fano | ok | 29 | 6 | 3 | 2 |
| 791826a9_5 | Cookie | hallands | ok | 54 | 4 | 0 | 0 |
| a789d8f1_5 | Cookie | hallands | ok | 50 | 5 | 0 | 0 |
| 791826a9_7 | Cookie | heimaey | ok | 22 | 2 | 0 | 5 |
| a789d8f1_7 | Cookie | heimaey | ok | 26 | 3 | 0 | 6 |
| 791826a9_1 | Cookie | senja | ok | 18 | 10 | 6 | 4 |
| a789d8f1_1 | Cookie | senja | ok | 35 | 2 | 5 | 1 |
| 791826a9_6 | Cookie | tjorn | ok | 98 | 2 | 0 | 5 |
| a789d8f1_6 | Cookie | tjorn | ok | 37 | 8 | 0 | 4 |
| 90b52915_4 | Erebus | dovre | ok | 10 | 11 | 0 | 6 |
| 950ad9ac_4 | Erebus | dovre | ok | 10 | 11 | 0 | 6 |
| 90b52915_3 | Erebus | fano | ok | None | 0 | 4 | 0 |
| 950ad9ac_3 | Erebus | fano | ok | None | 0 | 4 | 0 |
| 90b52915_5 | Erebus | hallands | ok | None | 0 | 0 | 2 |
| 950ad9ac_5 | Erebus | hallands | ok | None | 0 | 0 | 3 |
| 90b52915_7 | Erebus | heimaey | ok | 22 | 16 | 0 | 0 |
| 950ad9ac_7 | Erebus | heimaey | ok | 22 | 9 | 0 | 2 |
| 90b52915_1 | Erebus | senja | ok | 18 | 2 | 5 | 6 |
| 950ad9ac_1 | Erebus | senja | ok | 18 | 19 | 5 | 5 |
| 90b52915_6 | Erebus | tjorn | ok | None | 0 | 2 | 5 |
| 950ad9ac_6 | Erebus | tjorn | ok | None | 0 | 2 | 6 |

## T3a. (ㄴ) the facts of the PKG4 server games: enemy spikes born <= r150 touching a live tile of ours at rp - 1 (non-oresund games)

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| spikes touching a live tile (all) | 28 | 11 | 12 | 15 | 14 | 80 |
|   d = 2 | 12 | 5 | 4 | 7 | 7 | 35 |
|   d = 3-4 | 2 | 4 | 0 | 3 | 0 | 9 |
|   d > 4 | 14 | 2 | 8 | 5 | 7 | 36 |
|   d = 2: class n1 | 10 | 0 | 0 | 0 | 0 | 10 |
|   d = 2: class n2 | 0 | 2 | 2 | 2 | 1 | 7 |
|   d = 2: class n3 | 2 | 0 | 0 | 3 | 4 | 9 |
|   d = 2: class n4_notbeside_delivering | 0 | 3 | 2 | 2 | 2 | 9 |
| spikes with a cut of a Ti harvester <= 9 rounds after birth | 26 | 10 | 7 | 11 | 10 | 64 |
|   d = 2 and cutting | 12 | 4 | 3 | 5 | 7 | 31 |

n1 = a K1 mine on the tile earlier, erased by an enemy builder attack or spike hit (ctx.cause), then the spike; n2 = tile a cover tile >= 8 rounds before rp (no n1); n3 = a cover tile < 8 rounds; n4 = d != 2, or the tile no cover tile of the delivering line at rp - 1.

### n2 / n3 branches (the explained list of 12.6 (나); anything starting with U_ is unexplained)

| class branch | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| n2 U_heard_no_mine[wait kw=bot] | 0 | 0 | 1 | 0 | 0 | 1 |
| n2 U_no_reason | 0 | 0 | 0 | 1 | 0 | 1 |
| n2 a3_ti | 0 | 1 | 0 | 0 | 0 | 1 |
| n2 q_queue | 0 | 1 | 1 | 1 | 1 | 4 |
| n3 a2_late | 2 | 0 | 0 | 2 | 2 | 6 |
| n3 q_queue | 0 | 0 | 0 | 1 | 2 | 3 |
- 0a36f020_3 Pantheon fano: rp=64 tile=(9, 14) cls=n2 branch=a3_ti window=[54, 63] heard=[] skips=['ti'] waits=[] alert_in_window=False mines_before=[]
- 269dc43e_7 EMPEROR heimaey: rp=26 tile=(4, 8) cls=n3 branch=a2_late window=[20, 25] heard=[[24, '4']] skips=['queue'] waits=[] alert_in_window=True mines_before=[]
- 280202d3_1 Pantheon senja: rp=34 tile=(20, 6) cls=n2 branch=q_queue window=[22, 33] heard=[] skips=['queue'] waits=[] alert_in_window=True mines_before=[]
- 791826a9_1 Cookie senja: rp=26 tile=(19, 6) cls=n3 branch=q_queue window=[22, 25] heard=[] skips=['queue'] waits=[] alert_in_window=False mines_before=[]
- 90b52915_1 Erebus senja: rp=57 tile=(18, 1) cls=n2 branch=q_queue window=[17, 56] heard=[] skips=['queue'] waits=[] alert_in_window=False mines_before=[]
- 90b52915_4 Erebus dovre: rp=49 tile=(2, 5) cls=n3 branch=q_queue window=[45, 48] heard=[] skips=['queue'] waits=[] alert_in_window=False mines_before=[[31, 45, 'self_removed']]
- 90b52915_5 Erebus hallands: rp=54 tile=(4, 3) cls=n3 branch=a2_late window=[48, 53] heard=[[49, '6'], [50, '8']] skips=[] waits=[] alert_in_window=True mines_before=[]
- 90f66f93_3 Torsko fano: rp=40 tile=(6, 3) cls=n2 branch=q_queue window=[27, 39] heard=[] skips=['queue'] waits=[] alert_in_window=False mines_before=[]
- 950ad9ac_4 Erebus dovre: rp=49 tile=(2, 5) cls=n3 branch=q_queue window=[45, 48] heard=[] skips=['queue'] waits=[] alert_in_window=False mines_before=[[31, 45, 'self_removed']]
- 950ad9ac_5 Erebus hallands: rp=54 tile=(4, 3) cls=n3 branch=a2_late window=[48, 53] heard=[[49, '6'], [50, '8']] skips=[] waits=[] alert_in_window=True mines_before=[]
- 9d60371b_5 Torsko hallands: rp=103 tile=(29, 26) cls=n2 branch=U_heard_no_mine[wait kw=bot] window=[78, 102] heard=[[80, '8'], [88, '10']] skips=[] waits=[['task', 'bot']] alert_in_window=True mines_before=[[61, 78, 'self_removed']]
- a789d8f1_1 Cookie senja: rp=25 tile=(21, 19) cls=n3 branch=a2_late window=[23, 24] heard=[[24, '3']] skips=[] waits=[] alert_in_window=True mines_before=[]
- a789d8f1_3 Cookie fano: rp=58 tile=(13, 9) cls=n3 branch=a2_late window=[55, 57] heard=[[57, '4']] skips=['ti'] waits=[] alert_in_window=True mines_before=[]
- a789d8f1_4 Cookie dovre: rp=54 tile=(28, 25) cls=n2 branch=q_queue window=[7, 53] heard=[] skips=['queue'] waits=[] alert_in_window=False mines_before=[]
- a789d8f1_7 Cookie heimaey: rp=109 tile=(19, 15) cls=n2 branch=U_no_reason window=[97, 108] heard=[] skips=[] waits=[] alert_in_window=False mines_before=[]
- b8fb2a94_7 EMPEROR heimaey: rp=26 tile=(4, 8) cls=n3 branch=a2_late window=[20, 25] heard=[[24, '4']] skips=['queue'] waits=[] alert_in_window=True mines_before=[]

## T3b. (ㄴ) scenes, mine kills, conditions (i) and (ii), the n6 check of 14.1 (non-oresund games)

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| scenes (an enemy builder ends a turn orthogonally beside a standing K1 mine <= r150) | 18 | 24 | 24 | 10 | 21 | 97 |
| approach form (>= 5 rounds within Chebyshev 3 ending at s) and beside live tiles (n) | 6 | 6 | 9 | 4 | 11 | 36 |
|   n5 (same builder, a spike on another tile cutting the same entry <= 9 rounds, in (s, s+10]) | 2 | 0 | 1 | 1 | 0 | 4 |
|   n6 (any builder, spike in (s, s+40], same entry, cut <= 9 rounds) (k) | 4 | 0 | 2 | 1 | 0 | 7 |
|   (ii) fact: no spike cutting that entry in (s, s+10] | 2 | 6 | 8 | 3 | 11 | 30 |
| n1 spike scenes (class n1 of T3a) | 10 | 0 | 0 | 0 | 0 | 10 |
| n1 + n5 | 12 | 0 | 1 | 1 | 0 | 14 |
| K1 mine killed an enemy builder (R-MIN-08): events | 1 | 0 | 19 | 19 | 28 | 67 |
|   games with such a kill (R3: 15 of 60) | 1 | 0 | 8 | 9 | 6 | 24 |
| (i) games with a round <= r150 where a K1 mine stands at Chebyshev 2 and no cover tile is uncovered | 10 | 9 | 10 | 11 | 5 | 45 |

### the n6 check (14.1): the void rule needs n6 >= 2 and P(X >= k | n, p0) < 0.05; p0 = EMPEROR 0.30, Pantheon 0.07, Torsko 0.70, Cookie SE 0.33 (pooled), Erebus 0.42

| opponent | n (approach scenes) | k = n6 | p0 | P(X >= k) | n6 void condition holds | n1 + n5 | n1 + n5 >= 2 void condition holds | (ii) facts / n | share | threshold b + 0.25 (b = 0.47) | mine kills | (i) games |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 6 | 4 | 0.3 | 0.0705 | no | 12 | yes | 2 / 6 | 0.33 | 0.72 | 1 | 10 |
| Pantheon | 6 | 0 | 0.07 | 1.0000 | no | 0 | no | 6 / 6 | 1.00 | 0.72 | 0 | 9 |
| Torsko | 9 | 2 | 0.7 | 0.9996 | no | 1 | no | 8 / 9 | 0.89 | 0.72 | 19 | 10 |
| Cookie | 4 | 1 | 0.33 | 0.7985 | no | 1 | no | 3 / 4 | 0.75 | 0.72 | 19 | 11 |
| Erebus | 11 | 0 | 0.42 | 1.0000 | no | 0 | no | 11 / 11 | 1.00 | 0.72 | 28 | 5 |

per scene (approach form, beside live tiles):
- 0a36f020_1 Pantheon senja: mine (21, 21) s=109 builder 529575528 entries=[[20, 22]] n5=False n6=False cut10=False
- 0a36f020_4 Pantheon dovre: mine (25, 28) s=71 builder 542553024 entries=[[26, 28]] n5=False n6=False cut10=False
- 269dc43e_1 EMPEROR senja: mine (21, 1) s=36 builder 52273328 entries=[[19, 2]] n5=False n6=True cut10=True
- 269dc43e_4 EMPEROR dovre: mine (5, 2) s=70 builder 857559110 entries=[[3, 1]] n5=True n6=True cut10=True
- 269dc43e_4 EMPEROR dovre: mine (2, 0) s=80 builder 857559110 entries=[[3, 1]] n5=False n6=False cut10=False
- 280202d3_1 Pantheon senja: mine (20, 1) s=46 builder 373100 entries=[[19, 2]] n5=False n6=False cut10=False
- 280202d3_1 Pantheon senja: mine (19, 1) s=105 builder 373100 entries=[[19, 2]] n5=False n6=False cut10=False
- 280202d3_7 Pantheon heimaey: mine (2, 8) s=26 builder 576153392 entries=[[3, 7]] n5=False n6=False cut10=False
- 280202d3_7 Pantheon heimaey: mine (6, 4) s=56 builder 576153392 entries=[[5, 5]] n5=False n6=False cut10=False
- 791826a9_1 Cookie senja: mine (21, 3) s=58 builder 67301715 entries=[[19, 2]] n5=False n6=False cut10=False
- 791826a9_3 Cookie fano: mine (6, 4) s=41 builder 728711955 entries=[[5, 3]] n5=False n6=False cut10=False
- 90b52915_1 Erebus senja: mine (20, 1) s=61 builder 594387773 entries=[[19, 2]] n5=False n6=False cut10=False
- 90b52915_4 Erebus dovre: mine (5, 2) s=50 builder 319717288 entries=[[3, 1]] n5=False n6=False cut10=False
- 90b52915_4 Erebus dovre: mine (4, 0) s=58 builder 900485809 entries=[[3, 1]] n5=False n6=False cut10=False
- 90b52915_4 Erebus dovre: mine (5, 2) s=127 builder 879813286 entries=[[3, 1]] n5=False n6=False cut10=False
- 90b52915_7 Erebus heimaey: mine (4, 8) s=33 builder 412076555 entries=[[3, 7]] n5=False n6=False cut10=False
- 90b52915_7 Erebus heimaey: mine (2, 8) s=61 builder 972438588 entries=[[3, 7]] n5=False n6=False cut10=False
- 90f66f93_3 Torsko fano: mine (2, 6) s=54 builder 355410460 entries=[[3, 5]] n5=False n6=False cut10=False
- 90f66f93_4 Torsko dovre: mine (5, 2) s=70 builder 433266359 entries=[[3, 1]] n5=False n6=False cut10=False
- 90f66f93_6 Torsko tjorn: mine (1, 11) s=138 builder 374538760 entries=[[2, 13]] n5=False n6=False cut10=False
- 950ad9ac_1 Erebus senja: mine (21, 3) s=136 builder 796888500 entries=[[19, 2]] n5=False n6=False cut10=False
- 950ad9ac_4 Erebus dovre: mine (5, 2) s=50 builder 710922137 entries=[[3, 1]] n5=False n6=False cut10=False
- 950ad9ac_4 Erebus dovre: mine (4, 0) s=58 builder 921132461 entries=[[3, 1]] n5=False n6=False cut10=False
- 950ad9ac_4 Erebus dovre: mine (5, 2) s=127 builder 381512481 entries=[[3, 1]] n5=False n6=False cut10=False
- 950ad9ac_7 Erebus heimaey: mine (4, 8) s=33 builder 940242687 entries=[[3, 7]] n5=False n6=False cut10=False
- 9d60371b_3 Torsko fano: mine (10, 9) s=35 builder 551892362 entries=[[11, 10]] n5=False n6=False cut10=False
- 9d60371b_3 Torsko fano: mine (13, 9) s=95 builder 755144485 entries=[[12, 10]] n5=False n6=False cut10=False
- 9d60371b_4 Torsko dovre: mine (30, 26) s=80 builder 446232017 entries=[[29, 27]] n5=False n6=False cut10=False
- 9d60371b_5 Torsko hallands: mine (28, 26) s=93 builder 768153073 entries=[[28, 27]] n5=True n6=True cut10=True
- 9d60371b_7 Torsko heimaey: mine (21, 11) s=57 builder 633255741 entries=[[22, 12]] n5=False n6=True cut10=False
- 9d60371b_7 Torsko heimaey: mine (19, 14) s=114 builder 73993352 entries=[[20, 14]] n5=False n6=False cut10=False
- a789d8f1_1 Cookie senja: mine (21, 24) s=40 builder 642190521 entries=[[20, 22]] n5=True n6=True cut10=True
- a789d8f1_6 Cookie tjorn: mine (15, 14) s=135 builder 100637825 entries=[[17, 15]] n5=False n6=False cut10=False
- b8fb2a94_1 EMPEROR senja: mine (21, 1) s=36 builder 200761215 entries=[[19, 2]] n5=False n6=True cut10=True
- b8fb2a94_4 EMPEROR dovre: mine (5, 2) s=70 builder 415479494 entries=[[3, 1]] n5=True n6=True cut10=True
- b8fb2a94_4 EMPEROR dovre: mine (2, 0) s=80 builder 415479494 entries=[[3, 1]] n5=False n6=False cut10=False
- mine kill 791826a9_1 Cookie senja: [[73, [21, 3], 'builder_bot'], [161, [16, 4], 'builder_bot'], [220, [21, 3], 'builder_bot'], [237, [16, 4], 'builder_bot'], [287, [21, 4], 'builder_bot']]
- mine kill 791826a9_3 Cookie fano: [[42, [6, 4], 'builder_bot'], [196, [6, 4], 'builder_bot']]
- mine kill 791826a9_4 Cookie dovre: [[105, [2, 5], 'builder_bot']]
- mine kill 791826a9_6 Cookie tjorn: [[202, [6, 13], 'builder_bot'], [243, [5, 16], 'builder_bot']]
- mine kill 791826a9_7 Cookie heimaey: [[203, [4, 8], 'builder_bot']]
- mine kill 90b52915_1 Erebus senja: [[37, [21, 1], 'builder_bot']]
- mine kill 90b52915_4 Erebus dovre: [[45, [2, 5], 'builder_bot'], [51, [5, 2], 'builder_bot'], [60, [4, 0], 'builder_bot'], [160, [3, 0], 'builder_bot'], [168, [4, 0], 'builder_bot'], [172, [2, 0], 'builder_bot']]
- mine kill 90b52915_7 Erebus heimaey: [[34, [4, 8], 'builder_bot'], [40, [2, 8], 'builder_bot'], [62, [2, 8], 'builder_bot'], [136, [6, 6], 'builder_bot'], [165, [6, 7], 'builder_bot'], [286, [6, 8], 'builder_bot']]
- mine kill 90f66f93_3 Torsko fano: [[37, [5, 6], 'builder_bot'], [55, [2, 6], 'builder_bot']]
- mine kill 90f66f93_4 Torsko dovre: [[79, [5, 2], 'builder_bot'], [185, [2, 5], 'builder_bot']]
- mine kill 90f66f93_5 Torsko hallands: [[87, [4, 1], 'builder_bot'], [165, [4, 1], 'builder_bot']]
- mine kill 90f66f93_6 Torsko tjorn: [[47, [6, 15], 'builder_bot'], [139, [1, 11], 'builder_bot']]
- mine kill 950ad9ac_1 Erebus senja: [[37, [21, 1], 'builder_bot'], [138, [21, 3], 'builder_bot'], [152, [20, 1], 'builder_bot'], [200, [18, 1], 'builder_bot'], [235, [18, 1], 'builder_bot'], [242, [21, 3], 'builder_bot'], [305, [21, 3], 'builder_bot']]
- mine kill 950ad9ac_4 Erebus dovre: [[45, [2, 5], 'builder_bot'], [51, [5, 2], 'builder_bot'], [60, [4, 0], 'builder_bot'], [160, [3, 0], 'builder_bot'], [213, [4, 0], 'builder_bot']]
- mine kill 950ad9ac_7 Erebus heimaey: [[34, [4, 8], 'builder_bot'], [40, [2, 8], 'builder_bot'], [56, [2, 8], 'builder_bot']]
- mine kill 9d60371b_3 Torsko fano: [[36, [10, 9], 'builder_bot'], [50, [9, 13], 'builder_bot'], [96, [13, 9], 'builder_bot']]
- mine kill 9d60371b_4 Torsko dovre: [[98, [30, 26], 'builder_bot'], [127, [28, 25], 'builder_bot'], [161, [28, 25], 'builder_bot']]
- mine kill 9d60371b_5 Torsko hallands: [[78, [29, 26], 'builder_bot'], [294, [27, 26], 'builder_bot']]
- mine kill 9d60371b_7 Torsko heimaey: [[66, [21, 11], 'builder_bot'], [115, [19, 14], 'builder_bot'], [141, [19, 14], 'builder_bot']]
- mine kill a789d8f1_3 Cookie fano: [[162, [9, 12], 'builder_bot'], [200, [9, 10], 'builder_bot']]
- mine kill a789d8f1_4 Cookie dovre: [[64, [26, 25], 'builder_bot'], [228, [26, 25], 'builder_bot']]
- mine kill a789d8f1_5 Cookie hallands: [[247, [27, 26], 'builder_bot']]
- mine kill a789d8f1_6 Cookie tjorn: [[141, [15, 14], 'builder_bot'], [238, [17, 16], 'builder_bot'], [305, [15, 14], 'builder_bot']]
- mine kill b8fb2a94_6 EMPEROR tjorn: [[239, [6, 16], 'builder_bot']]

## T5. K2 same-game counterfactual (non-oresund games 60; arm pkg4log vs K2 off nok2log, react puppet from the earlier divergence - 1)

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 12 | 12 | 12 | 60 |
| games where K2 off leaves the server game (a K2 action) | 6 | 7 | 5 | 8 | 12 | 38 |
| games with a live-upstream first scene (alert <= r150) | 4 | 5 | 2 | 4 | 6 | 21 |
|   fidelity ok (arm's H-connected series = server's over [r_a, r_a+40]) | 4 | 5 | 2 | 4 | 6 | 21 |
|   hit facts, all H (arm sustained > 4 rounds, cf never connected) | 2 | 1 | 0 | 0 | 0 | 3 |
|   hit facts, any H | 2 | 1 | 0 | 0 | 0 | 3 |
|   undistinguishable (the counterfactual connects H too) | 2 | 1 | 0 | 2 | 0 | 5 |
|   miss (arm does not hold H connected > 4 rounds in the window) | 0 | 3 | 2 | 2 | 6 | 13 |

miss branches:

| branch | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| U_built_not_connected | 0 | 2 | 0 | 1 | 4 | 7 |
| design_allowed_no_build | 0 | 0 | 1 | 0 | 0 | 1 |
| x2_H_died_unconnected | 0 | 1 | 1 | 1 | 2 | 5 |

notes of games without a scene: 0a36f020_1 K2 off never leaves the server game (no K2 action); 0a36f020_4 K2 off never leaves the server game (no K2 action); 0a36f020_7 no live-upstream alert <= r150 in the arm; 269dc43e_1 K2 off never leaves the server game (no K2 action); 269dc43e_4 K2 off never leaves the server game (no K2 action); 269dc43e_5 K2 off never leaves the server game (no K2 action); 269dc43e_6 no live-upstream alert <= r150 in the arm; 280202d3_3 K2 off never leaves the server game (no K2 action); 280202d3_4 no relink alert <= r150 in the arm; 280202d3_6 K2 off never leaves the server game (no K2 action); 280202d3_7 K2 off never leaves the server game (no K2 action); 791826a9_4 K2 off never leaves the server game (no K2 action); 791826a9_5 K2 off never leaves the server game (no K2 action); 791826a9_6 no live-upstream alert <= r150 in the arm; 791826a9_7 no live-upstream alert <= r150 in the arm; 90b52915_4 no live-upstream alert <= r150 in the arm; 90b52915_5 no live-upstream alert <= r150 in the arm; 90b52915_7 no relink alert <= r150 in the arm; 90f66f93_1 K2 off never leaves the server game (no K2 action); 90f66f93_4 no relink alert <= r150 in the arm; 90f66f93_5 K2 off never leaves the server game (no K2 action); 90f66f93_6 K2 off never leaves the server game (no K2 action); 950ad9ac_4 no live-upstream alert <= r150 in the arm; 950ad9ac_5 no live-upstream alert <= r150 in the arm; 950ad9ac_7 no live-upstream alert <= r150 in the arm; 9d60371b_1 K2 off never leaves the server game (no K2 action); 9d60371b_3 K2 off never leaves the server game (no K2 action); 9d60371b_4 K2 off never leaves the server game (no K2 action); 9d60371b_5 no relink alert <= r150 in the arm; 9d60371b_6 K2 off never leaves the server game (no K2 action); 9d60371b_7 no live-upstream alert <= r150 in the arm; a789d8f1_4 K2 off never leaves the server game (no K2 action); a789d8f1_5 K2 off never leaves the server game (no K2 action); a789d8f1_6 no live-upstream alert <= r150 in the arm; a789d8f1_7 no live-upstream alert <= r150 in the arm; b8fb2a94_1 K2 off never leaves the server game (no K2 action); b8fb2a94_4 K2 off never leaves the server game (no K2 action); b8fb2a94_5 K2 off never leaves the server game (no K2 action); b8fb2a94_6 no live-upstream alert <= r150 in the arm

per scene (first live-upstream alert of the game):

| game | opp | map | id | r_a | tile T | H | window complete | fidelity | result | gain (Ti) | cost (Ti) | cost rule | live alerts <= r150 | dead alerts |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 269dc43e_3 | EMPEROR | fano | ok | 32 | (4, 5) | [[4, 10]] | True | True | undist | -37.5 | 32.47 |  | 8 | 2 |
| b8fb2a94_3 | EMPEROR | fano | ok | 32 | (4, 5) | [[4, 10]] | True | True | undist | -37.5 | 32.47 |  | 8 | 2 |
| 269dc43e_7 | EMPEROR | heimaey | ok | 84 | (3, 7) | [[0, 10]] | True | True | hit | 30.0 | 70.45 | cost-miss | 3 | 10 |
| b8fb2a94_7 | EMPEROR | heimaey | ok | 84 | (3, 7) | [[0, 10]] | True | True | hit | 30.0 | 70.45 | cost-miss | 3 | 10 |
| 0a36f020_3 | Pantheon | fano | ok | 36 | (8, 13) | [[7, 14]] | True | True | undist | -7.5 | 6.59 |  | 7 | 4 |
| 0a36f020_5 | Pantheon | hallands | ok | 60 | (25, 24) | [[25, 21]] | True | True | U_built_not_connected | 0.0 | 7.27 |  | 4 | 3 |
| 280202d3_5 | Pantheon | hallands | ok | 66 | (4, 2) | [[9, 5], [13, 5]] | True | True | U_built_not_connected | 0.0 | 29.8 |  | 7 | 0 |
| 280202d3_1 | Pantheon | senja | ok | 41 | (19, 5) | [[23, 7]] | True | True | hit | 12.5 | 26.65 | cost-miss | 3 | 1 |
| 0a36f020_6 | Pantheon | tjorn | ok | 86 | (13, 15) | [[13, 16]] | True | True | x2_H_died_unconnected | 0.0 | 5.95 |  | 3 | 0 |
| 90f66f93_3 | Torsko | fano | ok | 78 | (6, 5) | [[8, 1]] | True | True | design_allowed_no_build | 0.0 | 0.0 |  | 2 | 0 |
| 90f66f93_7 | Torsko | heimaey | ok | 103 | (6, 2) | [[12, 0]] | True | True | x2_H_died_unconnected | 0.0 | 9.49 |  | 3 | 5 |
| 791826a9_3 | Cookie | fano | ok | 33 | (4, 5) | [[4, 10]] | True | True | x2_H_died_unconnected | 0.0 | 7.03 |  | 3 | 0 |
| a789d8f1_3 | Cookie | fano | ok | 30 | (11, 7) | [[11, 5]] | True | True | undist | 30.0 | 23.16 |  | 3 | 2 |
| 791826a9_1 | Cookie | senja | ok | 33 | (18, 5) | [[23, 7]] | True | True | U_built_not_connected | -37.5 | 71.26 |  | 6 | 4 |
| a789d8f1_1 | Cookie | senja | ok | 39 | (20, 18) | [[22, 17], [23, 18]] | True | True | undist | 55.0 | 28.14 |  | 5 | 1 |
| 90b52915_3 | Erebus | fano | ok | 31 | (4, 6) | [[4, 10]] | True | True | U_built_not_connected | 0.0 | 25.16 |  | 4 | 0 |
| 950ad9ac_3 | Erebus | fano | ok | 31 | (4, 6) | [[4, 10]] | True | True | U_built_not_connected | 0.0 | 25.16 |  | 4 | 0 |
| 90b52915_1 | Erebus | senja | ok | 29 | (20, 5) | [[23, 7]] | True | True | x2_H_died_unconnected | 0.0 | 23.98 |  | 5 | 6 |
| 950ad9ac_1 | Erebus | senja | ok | 29 | (20, 5) | [[23, 7]] | True | True | x2_H_died_unconnected | 0.0 | 50.39 |  | 5 | 5 |
| 90b52915_6 | Erebus | tjorn | ok | 122 | (1, 11) | [[0, 1]] | True | True | U_built_not_connected | 0.0 | 12.15 |  | 2 | 5 |
| 950ad9ac_6 | Erebus | tjorn | ok | 113 | (1, 11) | [[0, 1]] | True | True | U_built_not_connected | 0.0 | 12.67 |  | 2 | 6 |

miss branches with their DL lines (design-allowed ones: skip / heard / wait; `heard m=` = walk):

- 0a36f020_5 Pantheon hallands r_a=60 T=(25, 24) H=[[25, 21]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[] waits=[] heard=[[61, '2']] builds=[[62, [25, 24], '2']]
    DL: relink alert r60 n=0 lost_r=49 dir=2 | relink heard r61 m=2 | relink build r62 dir=2 ti0=197 ti=191 | relink end r62 why=done | relink end r63 why=done lost_r=49 | relink end r75 why=gone lost_r=75
    line end at the window's last round: [{"h": [25, 21], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [26, 24], "points_at": [26, 25], "m_in_core_vision": true, "m_building": "barrier", "m_building_team": "A", "spike_beside_m": false, "our_conveyor_ever_on_m": true}, {"kind": "dead_end", "tile": [25, 22], "points_at": [25, 23], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]
- 0a36f020_6 Pantheon tjorn r_a=86 T=(13, 15) H=[[13, 16]] branch=x2_H_died_unconnected fidelity=True recut=[] H_died=[116] refuse=[] skips=[[115, 'spike']] waits=[] heard=[[87, '5']] builds=[[105, [13, 15], '1']]
    DL: relink alert r86 n=3 lost_r=70 dir=1 | relink heard r87 m=5 | relink build r105 dir=1 ti0=364 ti=359 | relink end r105 why=done | relink end r106 why=done lost_r=70 | relink skip r115 why=spike lost_r=115 | relink end r117 why=gone lost_r=115
    line end at the window's last round: [{"h": [13, 16], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [13, 16], "points_at": null}]}]
- 280202d3_5 Pantheon hallands r_a=66 T=(4, 2) H=[[9, 5], [13, 5]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[[77, 'spike']] waits=[] heard=[[67, '4'], [85, '2']] builds=[[70, [4, 2], '3'], [70, [5, 2], '3'], [86, [4, 2], '3'], [88, [5, 2], '3']]
    DL: relink alert r66 n=0 lost_r=53 dir=3 | relink heard r67 m=4 | relink build r70 dir=3 ti0=89 ti=82 | relink end r70 why=done | relink end r71 why=done lost_r=53 | relink skip r77 why=spike lost_r=77 | relink alert r84 n=1 lost_r=77 dir=3 | relink heard r85 m=2 | relink build r86 dir=3 ti0=79 ti=72 | relink end r86 why=done | relink end r87 why=done lost_r=77 | relink end r100 why=gone lost_r=100
    line end at the window's last round: [{"h": [9, 5], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [4, 7], "points_at": [4, 6], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": false, "our_conveyor_ever_on_m": true}, {"kind": "dead_end", "tile": [7, 2], "points_at": [6, 2], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": true, "our_conveyor_ever_on_m": true}]}, {"h": [13, 5], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [7, 2], "points_at": [6, 2], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": true, "our_conveyor_ever_on_m": true}, {"kind": "dead_end", "tile": [4, 7], "points_at": [4, 6], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]
- 791826a9_1 Cookie senja r_a=33 T=(18, 5) H=[[23, 7]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[[32, 'spike']] waits=[] heard=[[35, '1']] builds=[[35, [18, 5], '0'], [48, [20, 5], '3'], [48, [21, 5], '3'], [51, [22, 7], '0'], [54, [22, 5], '3'], [60, [22, 6], '0'], [67, [23, 3], '0'], [68, [24, 3], '3'], [72, [23, 2], '3']]
    DL: relink skip r32 why=spike lost_r=32 | relink alert r33 n=3 lost_r=32 dir=0 | relink heard r35 m=1 | relink build r35 dir=0 ti0=54 ti=47 | relink end r35 why=done | relink end r36 why=done lost_r=32
    line end at the window's last round: [{"h": [23, 7], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [20, 5], "points_at": [19, 5], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]
- 791826a9_3 Cookie fano r_a=33 T=(4, 5) H=[[4, 10]] branch=x2_H_died_unconnected fidelity=True recut=[] H_died=[33] refuse=[] skips=[] waits=[] heard=[] builds=[[34, [4, 6], '0']]
    DL: relink alert r33 n=2 lost_r=21 dir=0 | relink end r34 why=gone lost_r=21
    line end at the window's last round: [{"h": [4, 10], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [4, 10], "points_at": null}]}]
- 90b52915_1 Erebus senja r_a=29 T=(20, 5) H=[[23, 7]] branch=x2_H_died_unconnected fidelity=True recut=[] H_died=[33] refuse=[] skips=[] waits=[[33, 'defend', None]] heard=[[30, '8']] builds=[[35, [21, 5], '3'], [48, [16, 5], '1'], [53, [18, 5], '0']]
    DL: relink alert r29 n=1 lost_r=26 dir=3 | relink heard r30 m=8 | relink wait r33 st=defend | relink end r34 why=gone lost_r=26
    line end at the window's last round: [{"h": [23, 7], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [23, 7], "points_at": null}]}]
- 90b52915_3 Erebus fano r_a=31 T=(4, 6) H=[[4, 10]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[] waits=[] heard=[[33, '3']] builds=[[35, [4, 6], '0'], [48, [4, 9], '0'], [50, [4, 8], '0'], [62, [4, 7], '0']]
    DL: relink alert r31 n=2 lost_r=17 dir=0 | relink heard r33 m=3 | relink build r35 dir=0 ti0=110 ti=104 | relink end r35 why=done | relink end r36 why=done lost_r=17
    line end at the window's last round: [{"h": [4, 10], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [4, 6], "points_at": [4, 5], "m_in_core_vision": true, "m_building": "barrier", "m_building_team": "B", "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]
- 90b52915_6 Erebus tjorn r_a=122 T=(1, 11) H=[[0, 1]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[] waits=[] heard=[[123, '5']] builds=[[127, [1, 11], '1'], [146, [2, 11], '1']]
    DL: relink alert r122 n=0 lost_r=115 dir=1 | relink heard r123 m=5 | relink build r127 dir=1 ti0=90 ti=84 | relink end r127 why=done | relink end r128 why=done lost_r=115
    line end at the window's last round: [{"h": [0, 1], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [5, 11], "points_at": [5, 12], "m_in_core_vision": true, "m_building": "barrier", "m_building_team": "B", "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]
- 90f66f93_3 Torsko fano r_a=78 T=(6, 5) H=[[8, 1]] branch=design_allowed_no_build fidelity=True recut=[] H_died=[] refuse=[[79, 'spike'], [96, 'spike']] skips=[[79, 'spike'], [88, 'spike'], [97, 'spike'], [106, 'spike']] waits=[] heard=[[79, '5'], [95, '5']] builds=[]
    DL: relink alert r78 n=4 lost_r=66 dir=3 | relink skip r79 why=spike lost_r=66 | relink heard r79 m=5 | relink refuse r79 why=spike | relink alert r84 n=4 lost_r=66 dir=3 | relink skip r88 why=spike lost_r=66 | relink alert r93 n=3 lost_r=66 dir=3 | relink heard r95 m=5 | relink refuse r96 why=spike | relink skip r97 why=spike lost_r=66 | relink alert r104 n=3 lost_r=66 dir=3 | relink skip r106 why=spike lost_r=66
    line end at the window's last round: [{"h": [8, 1], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [8, 5], "points_at": [7, 5], "m_in_core_vision": true, "m_building": null, "m_building_team": null, "spike_beside_m": true, "our_conveyor_ever_on_m": true}, {"kind": "dead_end", "tile": [5, 1], "points_at": [5, 2], "m_in_core_vision": true, "m_building": "spike", "m_building_team": "A", "spike_beside_m": true, "our_conveyor_ever_on_m": true}]}]
- 90f66f93_7 Torsko heimaey r_a=103 T=(6, 2) H=[[12, 0]] branch=x2_H_died_unconnected fidelity=True recut=[] H_died=[129] refuse=[] skips=[] waits=[] heard=[[106, '1']] builds=[[106, [6, 2], '3']]
    DL: relink alert r103 n=4 lost_r=98 dir=3 | relink end r106 why=gone lost_r=98 | relink heard r106 m=1 | relink build r106 dir=3 ti0=231 ti=222 | relink end r106 why=done | relink end r120 why=gone lost_r=120
    line end at the window's last round: [{"h": [12, 0], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [12, 0], "points_at": null}]}]
- 950ad9ac_1 Erebus senja r_a=29 T=(20, 5) H=[[23, 7]] branch=x2_H_died_unconnected fidelity=True recut=[] H_died=[33] refuse=[] skips=[] waits=[[33, 'defend', None]] heard=[[30, '8']] builds=[[35, [21, 5], '3'], [48, [16, 5], '1'], [53, [18, 5], '0'], [60, [16, 6], '0'], [62, [14, 6], '1'], [63, [15, 6], '1']]
    DL: relink alert r29 n=1 lost_r=26 dir=3 | relink heard r30 m=8 | relink wait r33 st=defend | relink end r34 why=gone lost_r=26
    line end at the window's last round: [{"h": [23, 7], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [23, 7], "points_at": null}]}]
- 950ad9ac_3 Erebus fano r_a=31 T=(4, 6) H=[[4, 10]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[] waits=[] heard=[[33, '3']] builds=[[35, [4, 6], '0'], [48, [4, 9], '0'], [50, [4, 8], '0'], [62, [4, 7], '0']]
    DL: relink alert r31 n=2 lost_r=17 dir=0 | relink heard r33 m=3 | relink build r35 dir=0 ti0=110 ti=104 | relink end r35 why=done | relink end r36 why=done lost_r=17
    line end at the window's last round: [{"h": [4, 10], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [4, 6], "points_at": [4, 5], "m_in_core_vision": true, "m_building": "barrier", "m_building_team": "B", "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]
- 950ad9ac_6 Erebus tjorn r_a=113 T=(1, 11) H=[[0, 1]] branch=U_built_not_connected fidelity=True recut=[] H_died=[] refuse=[] skips=[] waits=[] heard=[[114, '10']] builds=[[126, [2, 11], '1'], [127, [1, 11], '1']]
    DL: relink alert r113 n=1 lost_r=106 dir=1 | relink heard r114 m=10 | relink build r127 dir=1 ti0=33 ti=27 | relink end r127 why=done | relink end r128 why=done lost_r=106
    line end at the window's last round: [{"h": [0, 1], "H_in_reach": false, "ends": [{"kind": "dead_end", "tile": [5, 11], "points_at": [5, 12], "m_in_core_vision": true, "m_building": "barrier", "m_building_team": "B", "spike_beside_m": false, "our_conveyor_ever_on_m": true}]}]

## T5h. Harm cells (7.5, 12.8), non-oresund games with a part action (arm = PKG4 react, cf = the part off, same puppet)

### K1 (cf = PKG4_NOK1 = K2 only): games with a divergence 56

| opponent | games | arm < cf at r150 | arm > cf | equal | fewer and first divergence = part | fewer and (나1) | fewer and (나2) | harm cell (fewer, first div, (나1) or (나2)) | arm sum r150 conn Ti | cf sum |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 12 | 3 | 0 | 9 | 3 | 1 | 0 | 1 | 12 | 20 |
| Pantheon | 12 | 5 | 1 | 6 | 5 | 0 | 1 | 1 | 15 | 27 |
| Torsko | 12 | 2 | 6 | 4 | 2 | 0 | 0 | 0 | 42 | 31 |
| Cookie | 12 | 7 | 1 | 4 | 7 | 3 | 1 | 4 | 35 | 58 |
| Erebus | 8 | 6 | 0 | 2 | 6 | 2 | 4 | 4 | 5 | 32 |
| all | 56 | 23 | 8 | 25 | 23 | 6 | 6 | 10 | 109 | 168 |

- 0a36f020_3 Pantheon fano fewer: conn150 [0, 1] r_part=19 first_part_line=18 first_div_is_part=True earlier=[] n1=False n2=False
- 0a36f020_4 Pantheon dovre fewer: conn150 [6, 7] r_part=7 first_part_line=7 first_div_is_part=True earlier=[{"h": [23, 15], "cf_conn": 54, "arm_conn": 91, "cf_built": 54, "builder": 459314471, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [19, 19], "cf_conn": 74, "arm_conn": null, "cf_built": 74, "builder": 164426382, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [15, 23], "cf_conn": 117, "arm_conn": null, "cf_built": 117, "builder": 459314471, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 269dc43e_4 EMPEROR dovre fewer: conn150 [0, 1] r_part=7 first_part_line=7 first_div_is_part=True earlier=[] n1=False n2=False
- 269dc43e_6 EMPEROR tjorn fewer: conn150 [0, 6] r_part=72 first_part_line=72 first_div_is_part=True earlier=[{"h": [5, 0], "cf_conn": 89, "arm_conn": null, "cf_built": 89, "builder": 602285550, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [5, 1], "cf_conn": 117, "arm_conn": null, "cf_built": 117, "builder": 602285550, "builder_in_arm": true, "held_part_job": [[1, 12]], "arm_T_below_C_at_build": false}] n1=True n2=False
- 280202d3_3 Pantheon fano fewer: conn150 [0, 1] r_part=27 first_part_line=26 first_div_is_part=True earlier=[] n1=False n2=False
- 280202d3_4 Pantheon dovre fewer: conn150 [4, 6] r_part=7 first_part_line=7 first_div_is_part=True earlier=[{"h": [7, 15], "cf_conn": 67, "arm_conn": 73, "cf_built": 67, "builder": 857156729, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [11, 11], "cf_conn": 81, "arm_conn": 95, "cf_built": 81, "builder": 213657262, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 280202d3_7 Pantheon heimaey fewer: conn150 [0, 8] r_part=20 first_part_line=20 first_div_is_part=True earlier=[{"h": [12, 0], "cf_conn": 43, "arm_conn": null, "cf_built": 43, "builder": 67868472, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [10, 1], "cf_conn": 114, "arm_conn": null, "cf_built": 114, "builder": 525126618, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [1, 18], "cf_conn": 116, "arm_conn": null, "cf_built": 116, "builder": 516547289, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [2, 18], "cf_conn": 121, "arm_conn": null, "cf_built": 121, "builder": 516547289, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}] n1=False n2=True
- 791826a9_1 Cookie senja fewer: conn150 [4, 7] r_part=17 first_part_line=17 first_div_is_part=True earlier=[{"h": [23, 1], "cf_conn": 21, "arm_conn": 30, "cf_built": 21, "builder": 212553834, "builder_in_arm": true, "held_part_job": [[20, 1]], "arm_T_below_C_at_build": false}, {"h": [4, 7], "cf_conn": 90, "arm_conn": null, "cf_built": 90, "builder": 38970031, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=True n2=False
- 791826a9_3 Cookie fano fewer: conn150 [2, 3] r_part=19 first_part_line=18 first_div_is_part=True earlier=[{"h": [8, 1], "cf_conn": 22, "arm_conn": 29, "cf_built": 22, "builder": 635474143, "builder_in_arm": true, "held_part_job": [[6, 4]], "arm_T_below_C_at_build": false}, {"h": [14, 7], "cf_conn": 90, "arm_conn": null, "cf_built": 90, "builder": 635474143, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=True n2=False
- 791826a9_5 Cookie hallands fewer: conn150 [3, 5] r_part=48 first_part_line=48 first_div_is_part=True earlier=[{"h": [5, 13], "cf_conn": 74, "arm_conn": 83, "cf_built": 74, "builder": 540334817, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 90b52915_1 Erebus senja fewer: conn150 [0, 5] r_part=17 first_part_line=17 first_div_is_part=True earlier=[{"h": [23, 1], "cf_conn": 25, "arm_conn": null, "cf_built": 25, "builder": 994801816, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [4, 7], "cf_conn": 96, "arm_conn": null, "cf_built": 96, "builder": 279610636, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}] n1=False n2=True
- 90b52915_4 Erebus dovre fewer: conn150 [0, 6] r_part=7 first_part_line=7 first_div_is_part=True earlier=[{"h": [7, 15], "cf_conn": 67, "arm_conn": null, "cf_built": 67, "builder": 333084242, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [11, 11], "cf_conn": 98, "arm_conn": null, "cf_built": 98, "builder": 362781982, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 90b52915_7 Erebus heimaey fewer: conn150 [1, 3] r_part=20 first_part_line=20 first_div_is_part=True earlier=[{"h": [1, 18], "cf_conn": 137, "arm_conn": null, "cf_built": 137, "builder": 299433589, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [2, 18], "cf_conn": 148, "arm_conn": 224, "cf_built": 148, "builder": 299433589, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=True
- 950ad9ac_1 Erebus senja fewer: conn150 [2, 6] r_part=17 first_part_line=17 first_div_is_part=True earlier=[{"h": [23, 1], "cf_conn": 25, "arm_conn": 104, "cf_built": 25, "builder": 99635197, "builder_in_arm": true, "held_part_job": [[21, 1]], "arm_T_below_C_at_build": false}, {"h": [4, 7], "cf_conn": 110, "arm_conn": null, "cf_built": 110, "builder": 986645591, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [3, 6], "cf_conn": 127, "arm_conn": null, "cf_built": 127, "builder": 99635197, "builder_in_arm": true, "held_part_job": [[21, 1]], "arm_T_below_C_at_build": true}] n1=True n2=True
- 950ad9ac_4 Erebus dovre fewer: conn150 [0, 6] r_part=7 first_part_line=7 first_div_is_part=True earlier=[{"h": [7, 15], "cf_conn": 67, "arm_conn": null, "cf_built": 67, "builder": 425924161, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [11, 11], "cf_conn": 98, "arm_conn": null, "cf_built": 98, "builder": 120598151, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 950ad9ac_7 Erebus heimaey fewer: conn150 [2, 6] r_part=20 first_part_line=20 first_div_is_part=True earlier=[{"h": [12, 0], "cf_conn": 87, "arm_conn": null, "cf_built": 56, "builder": 611953580, "builder_in_arm": true, "held_part_job": [[6, 7]], "arm_T_below_C_at_build": false}, {"h": [2, 18], "cf_conn": 91, "arm_conn": 97, "cf_built": 91, "builder": 835955025, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [1, 18], "cf_conn": 108, "arm_conn": 172, "cf_built": 108, "builder": 835955025, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}] n1=True n2=True
- 9d60371b_5 Torsko hallands fewer: conn150 [3, 5] r_part=43 first_part_line=43 first_div_is_part=True earlier=[{"h": [17, 25], "cf_conn": 83, "arm_conn": 128, "cf_built": 83, "builder": 116324482, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [13, 21], "cf_conn": 104, "arm_conn": 107, "cf_built": 104, "builder": 116324482, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [21, 21], "cf_conn": 146, "arm_conn": null, "cf_built": 125, "builder": 909189191, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 9d60371b_7 Torsko heimaey fewer: conn150 [4, 5] r_part=20 first_part_line=20 first_div_is_part=True earlier=[{"h": [22, 2], "cf_conn": 43, "arm_conn": 52, "cf_built": 43, "builder": 716072162, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [23, 1], "cf_conn": 50, "arm_conn": 59, "cf_built": 50, "builder": 716072162, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [13, 19], "cf_conn": 84, "arm_conn": null, "cf_built": 84, "builder": 407033220, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- a789d8f1_1 Cookie senja fewer: conn150 [0, 4] r_part=23 first_part_line=23 first_div_is_part=True earlier=[{"h": [23, 24], "cf_conn": 33, "arm_conn": null, "cf_built": 33, "builder": 54554536, "builder_in_arm": true, "held_part_job": [[21, 24]], "arm_T_below_C_at_build": false}, {"h": [23, 18], "cf_conn": 50, "arm_conn": 52, "cf_built": 46, "builder": 542522177, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=True n2=False
- a789d8f1_4 Cookie dovre fewer: conn150 [1, 6] r_part=7 first_part_line=7 first_div_is_part=True earlier=[{"h": [23, 15], "cf_conn": 54, "arm_conn": null, "cf_built": 54, "builder": 161262274, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [19, 19], "cf_conn": 74, "arm_conn": null, "cf_built": 74, "builder": 392217623, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- a789d8f1_5 Cookie hallands fewer: conn150 [5, 7] r_part=43 first_part_line=43 first_div_is_part=True earlier=[{"h": [17, 25], "cf_conn": 85, "arm_conn": 162, "cf_built": 85, "builder": 403119184, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- a789d8f1_7 Cookie heimaey fewer: conn150 [5, 12] r_part=20 first_part_line=20 first_div_is_part=True earlier=[{"h": [13, 19], "cf_conn": 69, "arm_conn": 144, "cf_built": 69, "builder": 15579034, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [16, 18], "cf_conn": 69, "arm_conn": 89, "cf_built": 69, "builder": 415847278, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [22, 2], "cf_conn": 74, "arm_conn": 92, "cf_built": 74, "builder": 695294869, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [15, 18], "cf_conn": 101, "arm_conn": null, "cf_built": 101, "builder": 415847278, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [24, 1], "cf_conn": 104, "arm_conn": null, "cf_built": 104, "builder": 15579034, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [19, 2], "cf_conn": 121, "arm_conn": null, "cf_built": 121, "builder": 648183576, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [21, 2], "cf_conn": 137, "arm_conn": null, "cf_built": 137, "builder": 648183576, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [20, 2], "cf_conn": 142, "arm_conn": null, "cf_built": 142, "builder": 648183576, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=True
- b8fb2a94_4 EMPEROR dovre fewer: conn150 [0, 1] r_part=7 first_part_line=7 first_div_is_part=True earlier=[] n1=False n2=False

### K2 (cf = PKG4_NOK2 = K1 only): games with a divergence 38

| opponent | games | arm < cf at r150 | arm > cf | equal | fewer and first divergence = part | fewer and (나1) | fewer and (나2) | harm cell (fewer, first div, (나1) or (나2)) | arm sum r150 conn Ti | cf sum |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 6 | 3 | 3 | 0 | 3 | 0 | 0 | 0 | 8 | 13 |
| Pantheon | 7 | 2 | 1 | 4 | 2 | 0 | 0 | 0 | 7 | 8 |
| Torsko | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 12 | 12 |
| Cookie | 8 | 4 | 2 | 2 | 4 | 2 | 1 | 3 | 24 | 29 |
| Erebus | 12 | 5 | 0 | 7 | 5 | 1 | 1 | 2 | 5 | 12 |
| all | 38 | 14 | 6 | 18 | 14 | 3 | 2 | 5 | 56 | 74 |

- 0a36f020_7 Pantheon heimaey fewer: conn150 [0, 1] r_part=49 first_part_line=47 first_div_is_part=True earlier=[] n1=False n2=False
- 269dc43e_3 EMPEROR fano fewer: conn150 [0, 2] r_part=32 first_part_line=32 first_div_is_part=True earlier=[{"h": [1, 8], "cf_conn": 37, "arm_conn": 40, "cf_built": 37, "builder": 127536570, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 269dc43e_6 EMPEROR tjorn fewer: conn150 [0, 5] r_part=30 first_part_line=30 first_div_is_part=True earlier=[{"h": [0, 1], "cf_conn": 55, "arm_conn": 72, "cf_built": 55, "builder": 77361552, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [8, 16], "cf_conn": 65, "arm_conn": 67, "cf_built": 65, "builder": 847791652, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [0, 0], "cf_conn": 65, "arm_conn": 83, "cf_built": 65, "builder": 77361552, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [5, 0], "cf_conn": 142, "arm_conn": null, "cf_built": 142, "builder": 602285550, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 280202d3_5 Pantheon hallands fewer: conn150 [0, 2] r_part=66 first_part_line=66 first_div_is_part=True earlier=[] n1=False n2=False
- 90b52915_3 Erebus fano fewer: conn150 [0, 1] r_part=32 first_part_line=31 first_div_is_part=True earlier=[{"h": [1, 8], "cf_conn": 43, "arm_conn": null, "cf_built": 43, "builder": 966337114, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [8, 1], "cf_conn": 113, "arm_conn": null, "cf_built": 36, "builder": 298271995, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 90b52915_4 Erebus dovre fewer: conn150 [0, 2] r_part=74 first_part_line=74 first_div_is_part=True earlier=[{"h": [7, 15], "cf_conn": 128, "arm_conn": null, "cf_built": 128, "builder": 25930812, "builder_in_arm": true, "held_part_job": [[3, 5]], "arm_T_below_C_at_build": false}] n1=True n2=False
- 950ad9ac_1 Erebus senja fewer: conn150 [2, 3] r_part=29 first_part_line=29 first_div_is_part=True earlier=[{"h": [23, 1], "cf_conn": 46, "arm_conn": 104, "cf_built": 46, "builder": 99635197, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}, {"h": [3, 6], "cf_conn": 128, "arm_conn": null, "cf_built": 128, "builder": 99635197, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}] n1=False n2=True
- 950ad9ac_3 Erebus fano fewer: conn150 [0, 1] r_part=32 first_part_line=31 first_div_is_part=True earlier=[{"h": [1, 8], "cf_conn": 43, "arm_conn": null, "cf_built": 43, "builder": 831186859, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [8, 1], "cf_conn": 113, "arm_conn": null, "cf_built": 36, "builder": 506731037, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- 950ad9ac_4 Erebus dovre fewer: conn150 [0, 2] r_part=74 first_part_line=74 first_div_is_part=True earlier=[{"h": [7, 15], "cf_conn": 128, "arm_conn": null, "cf_built": 128, "builder": 531567091, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- a789d8f1_1 Cookie senja fewer: conn150 [0, 5] r_part=39 first_part_line=39 first_div_is_part=True earlier=[{"h": [23, 24], "cf_conn": 43, "arm_conn": null, "cf_built": 43, "builder": 54554536, "builder_in_arm": true, "held_part_job": [[21, 18]], "arm_T_below_C_at_build": false}, {"h": [23, 18], "cf_conn": 48, "arm_conn": 52, "cf_built": 31, "builder": 542522177, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [23, 10], "cf_conn": 97, "arm_conn": null, "cf_built": 97, "builder": 797808704, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=True n2=False
- a789d8f1_3 Cookie fano fewer: conn150 [2, 3] r_part=30 first_part_line=30 first_div_is_part=True earlier=[{"h": [1, 8], "cf_conn": 56, "arm_conn": null, "cf_built": 56, "builder": 409511702, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": true}] n1=False n2=True
- a789d8f1_6 Cookie tjorn fewer: conn150 [4, 5] r_part=72 first_part_line=72 first_div_is_part=True earlier=[{"h": [21, 1], "cf_conn": 140, "arm_conn": 174, "cf_built": 140, "builder": 558732974, "builder_in_arm": false, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False
- a789d8f1_7 Cookie heimaey fewer: conn150 [5, 6] r_part=45 first_part_line=45 first_div_is_part=True earlier=[{"h": [22, 2], "cf_conn": 52, "arm_conn": 92, "cf_built": 52, "builder": 695294869, "builder_in_arm": true, "held_part_job": [[19, 17]], "arm_T_below_C_at_build": false}, {"h": [23, 1], "cf_conn": 59, "arm_conn": 105, "cf_built": 59, "builder": 695294869, "builder_in_arm": true, "held_part_job": [[19, 17]], "arm_T_below_C_at_build": false}, {"h": [13, 19], "cf_conn": 81, "arm_conn": 144, "cf_built": 81, "builder": 15579034, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [24, 1], "cf_conn": 94, "arm_conn": null, "cf_built": 94, "builder": 695294869, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [19, 2], "cf_conn": 110, "arm_conn": null, "cf_built": 110, "builder": 648183576, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}, {"h": [21, 2], "cf_conn": 124, "arm_conn": null, "cf_built": 124, "builder": 648183576, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=True n2=False
- b8fb2a94_3 EMPEROR fano fewer: conn150 [0, 2] r_part=32 first_part_line=32 first_div_is_part=True earlier=[{"h": [1, 8], "cf_conn": 37, "arm_conn": 40, "cf_built": 37, "builder": 408997288, "builder_in_arm": true, "held_part_job": [], "arm_T_below_C_at_build": false}] n1=False n2=False


## T3c. (ㄱ) on the fresh sample (14.4): inclusion and the classes

inclusion (finished, readable map, held-out filter pass, identity of the local re-run = server): ok: 56; scored frame = the identical, non-oresund games: 48

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 6 | 12 | 6 | 48 |
| dividing spike | 10 | 2 | 3 | 5 | 4 | 24 |
| no dividing spike | 2 | 10 | 3 | 7 | 2 | 24 |
| U_other_cut | 0 | 0 | 1 | 0 | 0 | 1 |
| a1 | 2 | 0 | 0 | 2 | 0 | 4 |
| a2 | 4 | 0 | 0 | 0 | 0 | 4 |
| a4 | 0 | 1 | 0 | 0 | 0 | 1 |
| hit | 3 | 0 | 2 | 2 | 4 | 11 |
| nt | 0 | 1 | 0 | 0 | 0 | 1 |
| q_queue | 1 | 0 | 0 | 1 | 0 | 2 |

classes: hit = no enemy spike on the tile in [r_p, r_p+9] in the arm and every H connected at r_p+9, the base not; undist = the base connects H too; gone_in_arm = the arm's play built other harvesters after the react round (not a scene); a1..a5, q_*, nt = explained misses (pre4.py docstring); U_* = unexplained; an `a1` = the arm's opponent puppet placed elsewhere.

per game with a dividing spike:

| game | opp | map | r_p | tile | H | H in arm | class | spike in arm | H conn arm | H conn base | mine on tile at r_p-1 | placer killed by mine | react from | window / DL |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| c3c5a9ab_4 | EMPEROR | dovre | 60 | (28, 25) | 2 | 1 | hit | False | True | False | True | True | 6 |  |
| ea974095_4 | EMPEROR | dovre | 44 | (2, 5) | 1 | 1 | hit | False | True | False | True | False | 6 |  |
| c3c5a9ab_3 | EMPEROR | fano | 36 | (9, 12) | 1 | 1 | a1 | False | False | False | True | False | 18 | window=[35, 35] heard=[] skips=[] waits=[] retry=1 |
| ea974095_3 | EMPEROR | fano | 36 | (6, 3) | 1 | 1 | hit | False | True | False | True | True | 26 |  |
| c3c5a9ab_5 | EMPEROR | hallands | 47 | (27, 26) | 3 | 3 | a2 | True | False | False | False | False | 42 | window=[43, 46] heard=[[44, '6']] skips=[] waits=[] retry=0 |
| c3c5a9ab_7 | EMPEROR | heimaey | 22 | (21, 11) | 1 | 1 | a2 | True | False | False | False | False | 19 | window=[20, 21] heard=[[21, '12']] skips=[] waits=[] retry=0 |
| ea974095_7 | EMPEROR | heimaey | 26 | (4, 8) | 1 | 1 | a2 | True | False | False | False | False | 19 | window=[20, 25] heard=[[24, '4']] skips=['queue'] waits=[] retry=0 |
| c3c5a9ab_1 | EMPEROR | senja | 32 | (18, 19) | 1 | 1 | q_queue | True | False | False | False | False | 22 | window=[30, 31] heard=[] skips=['queue'] waits=[] retry=0 |
| ea974095_1 | EMPEROR | senja | 28 | (21, 1) | 2 | 1 | a1 | False | False | False | True | False | 16 | window=[27, 27] heard=[] skips=[] waits=[] retry=1 |
| ea974095_6 | EMPEROR | tjorn | 76 | (1, 12) | 2 | 2 | a2 | True | False | False | False | False | 68 | window=[69, 75] heard=[[70, '5']] skips=[] waits=[] retry=0 |
| 2e768752_4 | Pantheon | dovre | 85 | (4, 5) | 1 | 1 | nt | True | False | False | False | False | 6 | window=[84, 84] heard=[] skips=[] waits=[] retry=0 |
| 2e768752_6 | Pantheon | tjorn | 83 | (1, 11) | 2 | 2 | a4 | True | False | False | False | False | 66 | window=[76, 82] heard=[] skips=[] waits=[[81, 'emergency', None]] retry=0 |
| 79374a83_4 | Torsko | dovre | 91 | (30, 26) | 1 | 1 | hit | False | True | False | True | False | 6 |  |
| 79374a83_5 | Torsko | hallands | 87 | (28, 26) | 2 | 2 | U_other_cut | False | False | False | True | True | 42 | window=[86, 86] heard=[] skips=[] waits=[] retry=0 |
| 79374a83_7 | Torsko | heimaey | 66 | (21, 11) | 3 | 3 | hit | False | True | False | True | True | 19 |  |
| 262544b2_4 | Cookie | dovre | 104 | (5, 2) | 1 | 1 | hit | False | True | False | True | False | 6 |  |
| 72d8c19f_4 | Cookie | dovre | 53 | (2, 5) | 1 | 1 | hit | False | True | False | True | False | 6 |  |
| 72d8c19f_5 | Cookie | hallands | 64 | (4, 3) | 2 | 2 | a1 | False | False | False | True | False | 47 | window=[63, 63] heard=[] skips=[] waits=[] retry=1 |
| 262544b2_1 | Cookie | senja | 23 | (21, 6) | 1 | 1 | q_queue | True | False | False | False | False | 16 | window=[22, 22] heard=[] skips=['queue'] waits=[] retry=0 |
| 72d8c19f_1 | Cookie | senja | 29 | (21, 1) | 2 | 1 | a1 | False | False | False | True | False | 16 | window=[28, 28] heard=[] skips=[] waits=[] retry=1 |
| bb152508_4 | Erebus | dovre | 45 | (28, 25) | 1 | 1 | hit | False | True | False | False | True | 6 |  |
| bb152508_5 | Erebus | hallands | 52 | (27, 26) | 2 | 2 | hit | False | True | False | True | False | 42 |  |
| bb152508_7 | Erebus | heimaey | 30 | (21, 11) | 1 | 1 | hit | False | True | False | False | False | 19 |  |
| bb152508_1 | Erebus | senja | 122 | (21, 24) | 2 | 2 | hit | False | True | False | True | False | 23 |  |

## T4. K1 cost rule (FIRST, r300, 12.2, 12.7) on the fresh sample's hit games; gain = 2.5 x (arm - base connected rounds of the dividing spike's harvesters in [r_p, 300]); cost = arm K1 mines <= r300 (engine price + 0.01 x base price of our builds after the mine)

| opponent | hit games | gain < cost | gain sum (Ti) | cost sum (Ti) |
|---|---|---|---|---|
| EMPEROR | 3 | 0 | 1420.0 | 475.5 |
| Pantheon | 0 | 0 | 0 | 0 |
| Torsko | 2 | 0 | 780.0 | 347.8 |
| Cookie | 2 | 0 | 847.5 | 335.6 |
| Erebus | 4 | 1 | 1412.5 | 521.4 |
| all | 11 | 1 | 4460.0 | 1680.2 |

per hit game:

| game | opp | map | gain | cost | mines <= r300 | last round of the arm |
|---|---|---|---|---|---|---|
| c3c5a9ab_4 | EMPEROR | dovre | 590.0 | 186.92 | 11 | 310 |
| bb152508_1 | Erebus | senja | 200.0 | 142.16 | 8 | 165 |
| bb152508_4 | Erebus | dovre | 627.5 | 190.45 | 13 | 310 |
| bb152508_5 | Erebus | hallands | 567.5 | 116.68 | 6 | 290 |
| bb152508_7 | Erebus | heimaey | 17.5 | 72.06 | 4 | 310 |
| 262544b2_4 | Cookie | dovre | 480.0 | 147.22 | 11 | 310 |
| 79374a83_4 | Torsko | dovre | 512.5 | 197.25 | 11 | 310 |
| 79374a83_7 | Torsko | heimaey | 267.5 | 150.56 | 8 | 171 |
| ea974095_3 | EMPEROR | fano | 200.0 | 128.65 | 8 | 120 |
| ea974095_4 | EMPEROR | dovre | 630.0 | 159.94 | 11 | 310 |
| 72d8c19f_4 | Cookie | dovre | 367.5 | 188.34 | 11 | 204 |

K1 value per game over the 48 scored games (all, <= r300): median 97.68 Ti (prediction 14.3: 72.6), mines median 5.5

(ㄱ)-frame precision/recall of the arm's alerts (12.6 (마)): precision 304 / 339, recall16 122 / 132; m4 0

the frame's r150 connected Ti harvesters, arm (PKG4_K1B26) vs base (BASE26), games with a K1 divergence: 
| opponent | games | arm < base | arm > base | equal | arm sum | base sum |
|---|---|---|---|---|---|---|
| EMPEROR | 12 | 0 | 5 | 7 | 20 | 1 |
| Pantheon | 9 | 0 | 7 | 2 | 22 | 9 |
| Torsko | 6 | 0 | 3 | 3 | 15 | 10 |
| Cookie | 11 | 2 | 6 | 3 | 38 | 21 |
| Erebus | 5 | 0 | 5 | 0 | 12 | 2 |
| all | 43 | 2 | 26 | 15 | 107 | 43 |

## T7. Lever narrative (descriptive): our r150 connected Ti harvesters (flow_features connected_ti) and the first spike cuts <= r150, v29 (PKG4) vs the fresh v20 tickets (same opponents)

| opponent | maps | window | games | games that reach r150 | sum r150 connected Ti | mean (over the games that reach r150) | first cuts <= r150 (connected Ti harvesters, all games) | per game | cause spike | spike band d = 2 | d = 3-4 | d > 4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | without oresund | v29 | 12 | 9 | 11 | 1.22 | 28 | 2.33 | 25 | 12 | 3 | 10 |
| EMPEROR | without oresund | fresh v20 | 12 | 11 | 1 | 0.09 | 29 | 2.42 | 29 | 23 | 2 | 4 |
| EMPEROR | all maps | v29 | 14 | 11 | 27 | 2.45 | 28 | 2.00 | 25 | 12 | 3 | 10 |
| EMPEROR | all maps | fresh v20 | 14 | 13 | 17 | 1.31 | 29 | 2.07 | 29 | 23 | 2 | 4 |
| Pantheon | without oresund | v29 | 12 | 12 | 9 | 0.75 | 23 | 1.92 | 15 | 7 | 5 | 3 |
| Pantheon | without oresund | fresh v20 | 12 | 10 | 7 | 0.70 | 25 | 2.08 | 20 | 8 | 7 | 5 |
| Pantheon | all maps | v29 | 14 | 14 | 25 | 1.79 | 23 | 1.64 | 15 | 7 | 5 | 3 |
| Pantheon | all maps | fresh v20 | 14 | 12 | 23 | 1.92 | 25 | 1.79 | 20 | 8 | 7 | 5 |
| Torsko | without oresund | v29 | 12 | 10 | 32 | 3.20 | 8 | 0.67 | 8 | 2 | 0 | 6 |
| Torsko | without oresund | fresh v20 | 6 | 5 | 7 | 1.40 | 13 | 2.17 | 13 | 6 | 4 | 3 |
| Torsko | all maps | v29 | 14 | 12 | 48 | 4.00 | 8 | 0.57 | 8 | 2 | 0 | 6 |
| Torsko | all maps | fresh v20 | 7 | 6 | 15 | 2.50 | 13 | 1.86 | 13 | 6 | 4 | 3 |
| Cookie | without oresund | v29 | 12 | 12 | 24 | 2.00 | 15 | 1.25 | 14 | 5 | 2 | 7 |
| Cookie | without oresund | fresh v20 | 12 | 11 | 15 | 1.36 | 23 | 1.92 | 21 | 15 | 3 | 3 |
| Cookie | all maps | v29 | 14 | 14 | 40 | 2.86 | 15 | 1.07 | 14 | 5 | 2 | 7 |
| Cookie | all maps | fresh v20 | 14 | 13 | 31 | 2.38 | 23 | 1.64 | 21 | 15 | 3 | 3 |
| Erebus | without oresund | v29 | 12 | 12 | 5 | 0.42 | 14 | 1.17 | 14 | 11 | 0 | 3 |
| Erebus | without oresund | fresh v20 | 6 | 5 | 2 | 0.40 | 13 | 2.17 | 11 | 7 | 3 | 1 |
| Erebus | all maps | v29 | 14 | 14 | 21 | 1.50 | 14 | 1.00 | 14 | 11 | 0 | 3 |
| Erebus | all maps | fresh v20 | 7 | 6 | 10 | 1.67 | 13 | 1.86 | 11 | 7 | 3 | 1 |
| all | without oresund | v29 | 60 | 55 | 81 | 1.47 | 88 | 1.47 | 76 | 37 | 10 | 29 |
| all | without oresund | fresh v20 | 48 | 42 | 32 | 0.76 | 103 | 2.15 | 94 | 59 | 19 | 16 |
| all | all maps | v29 | 70 | 65 | 161 | 2.48 | 88 | 1.26 | 76 | 37 | 10 | 29 |
| all | all maps | fresh v20 | 56 | 50 | 96 | 1.92 | 103 | 1.84 | 94 | 59 | 19 | 16 |

### same opponent and map (non-oresund) pairs, v29 vs fresh v20 (seats may differ): sums over the pairs

| opponent | pairs (each v29 game x each fresh game of the same map) | v29 r150 conn Ti sum | fresh sum | v29 first cuts | fresh first cuts |
|---|---|---|---|---|---|
| EMPEROR | 24 | 22 | 2 | 56 | 58 |
| Pantheon | 24 | 18 | 14 | 46 | 50 |
| Torsko | 12 | 32 | 14 | 8 | 26 |
| Cookie | 24 | 48 | 30 | 30 | 46 |
| Erebus | 12 | 5 | 4 | 14 | 26 |

## T6. Opponent reaction (7.6; the per-opponent predictions of 12.3 (다), 14.3)

### R1 target move: spikes <= r150 touching a live tile of ours, by Chebyshev band of the spike tile to our core (non-oresund games); windows: v29 (PKG4), fresh v20 (14.4), v20 holdn (argument 9, the selection window)

| opponent | window | games | spikes | d = 2 | d = 3-4 | d > 4 | share d 3-4 | share d = 2 |
|---|---|---|---|---|---|---|---|---|
| EMPEROR | v29 | 12 | 28 | 12 | 2 | 14 | 0.07 | 0.43 |
| EMPEROR | fresh v20 | 12 | 23 | 16 | 2 | 5 | 0.09 | 0.70 |
| EMPEROR | v20 holdn | 6 | 8 | 6 | 1 | 1 | 0.12 | 0.75 |
| Pantheon | v29 | 12 | 11 | 5 | 4 | 2 | 0.36 | 0.45 |
| Pantheon | fresh v20 | 12 | 10 | 3 | 4 | 3 | 0.40 | 0.30 |
| Pantheon | v20 holdn | 6 | 4 | 2 | 1 | 1 | 0.25 | 0.50 |
| Torsko | v29 | 12 | 12 | 4 | 0 | 8 | 0.00 | 0.33 |
| Torsko | fresh v20 | 6 | 15 | 3 | 5 | 7 | 0.33 | 0.20 |
| Torsko | v20 holdn | 6 | 7 | 4 | 3 | 0 | 0.43 | 0.57 |
| Cookie | v29 | 12 | 15 | 7 | 3 | 5 | 0.20 | 0.47 |
| Cookie | fresh v20 | 12 | 20 | 10 | 3 | 7 | 0.15 | 0.50 |
| Cookie | v20 holdn | 6 | 10 | 3 | 2 | 5 | 0.20 | 0.30 |
| Erebus | v29 | 12 | 14 | 7 | 0 | 7 | 0.00 | 0.50 |
| Erebus | fresh v20 | 6 | 11 | 5 | 4 | 2 | 0.36 | 0.45 |
| Erebus | v20 holdn | 6 | 10 | 4 | 5 | 1 | 0.50 | 0.40 |
| all | v29 | 60 | 80 | 35 | 9 | 36 | 0.11 | 0.44 |
| all | fresh v20 | 48 | 79 | 37 | 18 | 24 | 0.23 | 0.47 |
| all | v20 holdn | 30 | 39 | 19 | 12 | 8 | 0.31 | 0.49 |

### R2 clear and place (n1 spikes per opponent), R3 mine deaths, R4 re-cut of the relinked line, R5 delay (n6)

| opponent | R2: n1 spikes | R3: games with a mine kill | of games | R4: relinked tiles with a new spike beside <= 40 rounds / tiles rebuilt (all builds, live and dead upstream) | R5: n6 / approach scenes |
|---|---|---|---|---|---|
| EMPEROR | 10 | 1 | 12 | 21 / 57 | 4 / 6 |
| Pantheon | 0 | 0 | 12 | 17 / 32 | 0 / 6 |
| Torsko | 0 | 8 | 12 | 12 / 28 | 2 / 9 |
| Cookie | 0 | 9 | 12 | 11 / 46 | 1 / 4 |
| Erebus | 0 | 6 | 12 | 34 / 108 | 0 / 11 |
| all | 10 | 24 | 60 | 95 / 271 | 7 / 36 |
