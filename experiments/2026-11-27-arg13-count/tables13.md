$ python3 -I experiments/2026-11-27-arg13-count/tables13.py > experiments/2026-11-27-arg13-count/tables13.md

first spike cuts <= r150 (harvester units) matched from the cut count: 89 

distinct cutting spikes: 71 

## 1. Cutting spikes (first cut <= r150, spike unit): tile in E(rp-1), the run of rounds in E before rp

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| cutting spikes | 17 | 12 | 10 | 13 | 19 | 71 |
| tile in E at rp-1 | 17/17 (100%) | 10/12 (83%) | 10/10 (100%) | 8/13 (62%) | 15/19 (79%) | 60/71 (85%) |
|   E run >= 2 / >= 6 / >= 11 / >= 21 rounds | 17/16/13/10 | 10/10/9/7 | 10/8/8/8 | 8/8/8/4 | 15/15/14/10 | 60/57/52/39 |
|   E run median (Q1-Q3) | 26 (11-32) | 28.5 (15-51.75) | 59 (23-76.25) | 21 (17.25-44.25) | 28 (16-47) | 27 (16.25-47.75) |
| tile in E58 at rp-1 (Chebyshev 5-8) | 0 | 2 | 0 | 2 | 4 | 8 |
| |E| at rp-1 median | 10 (5-17.5) | 9.5 (6-15) | 13.5 (13-18.5) | 16 (11.5-19) | 11 (8-15) | 13 (9-16) |
| |E58| at rp-1 median | 4 (1.5-5.5) | 6.5 (2-13.75) | 10.5 (6.75-20.5) | 6 (3-14) | 5 (3-12) | 5 (3-12) |

## 2. The placer of the cutting spike: approach window tau, stand tile, steps on E tiles

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| placer found | 17 | 12 | 10 | 13 | 19 | 71 |
| tau = rounds within Chebyshev 3 of the tile before placing, median (Q1-Q3) | 10 (6-14.5) | 7 (5.5-10.5) | 15 (10-15) | 5 (4-15) | 6 (5-6) | 7 (5-11) |
|   tau >= 2 / >= 4 / >= 6 | 17/17/16 | 12/12/9 | 10/10/9 | 13/11/6 | 19/17/10 | 71/67/50 |
| stand tile: block (ring) / E / our belt / other | 5/2/8/2 | 1/4/5/2 | 3/3/2/2 | 1/0/9/3 | 0/5/8/6 | 10/14/32/15 |
| ended a turn on an E tile in [a, rp] | 8/17 (47%) | 8/12 (67%) | 8/10 (80%) | 5/13 (38%) | 12/19 (63%) | 41/71 (58%) |
|   ... in [rp-15, rp] | 10/17 (59%) | 8/12 (67%) | 8/10 (80%) | 6/13 (46%) | 12/19 (63%) | 44/71 (62%) |
|   first such round before rp: median | 5 (3.5-9.25) | 6 (1.5-7.75) | 12.5 (6-15) | 4 (2.75-8.5) | 3.5 (2-5.75) | 5 (3-9.75) |
| placer in core vision at a | 17/17 (100%) | 5/12 (42%) | 10/10 (100%) | 7/13 (54%) | 14/19 (74%) | 53/71 (75%) |
| placer in our builders' vision at a | 17/17 (100%) | 12/12 (100%) | 7/10 (70%) | 11/13 (85%) | 15/19 (79%) | 62/71 (87%) |
| E tiles within Chebyshev 2 of the placer at a, median | 2 (1.5-6) | 1 (0-2) | 4.5 (2.75-6) | 3 (0-5.5) | 2 (0-3) | 2 (0-5) |

## 3. Our nearest builder: moves to a build stand of the spike tile (Manhattan, walls/buildings ignored)

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| moves at a, median (Q1-Q3) | 2 (1-5) | 1 (0-1) | 2.5 (0.75-7.25) | 1 (0-4) | 3 (1-5) | 2 (1-4) |
| moves at rp-1, median | 2 (1-3) | 1 (1-2) | 3 (1.75-11) | 2 (1-4.5) | 2 (1-4) | 2 (1-4) |
| reach + build before rp (moves_a + 1 <= tau) | 16/17 (94%) | 12/12 (100%) | 10/10 (100%) | 10/13 (77%) | 13/19 (68%) | 61/71 (86%) |
|   with a 2-round alert lag (moves_a + 3 <= tau) | 14/17 (82%) | 12/12 (100%) | 10/10 (100%) | 9/13 (69%) | 10/19 (53%) | 55/71 (77%) |
| a builder of ours within 3 moves at rp-1 | 14/17 (82%) | 11/12 (92%) | 6/10 (60%) | 9/13 (69%) | 13/19 (68%) | 53/71 (75%) |
| our spike/gunner/sentinel built within Chebyshev 3 in [rp, rp+20] | 15/17 (88%) | 9/12 (75%) | 6/10 (60%) | 11/13 (85%) | 15/19 (79%) | 56/71 (79%) |
|   first such, rounds after rp: median | 4 (3-9) | 9 (2.5-11.5) | 5 (2.25-12.25) | 7 (4-12) | 8 (4-11) | 6 (3-11) |
| cutting spike died <= rp+20 | 12/17 (71%) | 5/12 (42%) | 5/10 (50%) | 4/13 (31%) | 10/19 (53%) | 36/71 (51%) |

## 4. All enemy spikes born <= r150 touching our core-reach chain at placement (contact), per opponent

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 12 | 12 | 12 | 60 |
| contact spikes <= r150 | 38 | 31 | 16 | 28 | 54 | 167 |
|   in E at rp-1 | 34/38 (89%) | 26/31 (84%) | 15/16 (94%) | 19/28 (68%) | 44/54 (81%) | 138/167 (83%) |
|   in E58 at rp-1 | 3/38 (8%) | 5/31 (16%) | 0/16 (0%) | 6/28 (21%) | 9/54 (17%) | 23/167 (14%) |
| games with >= 1 contact spike in E <= r150 | 12/12 (100%) | 8/12 (67%) | 7/12 (58%) | 9/12 (75%) | 12/12 (100%) | 48/60 (80%) |
| games with a chain (E defined) at some round <= r150 | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) | 60/60 (100%) |
| games with |union E| >= 1 <= r150 | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) | 12/12 (100%) | 60/60 (100%) |

## 5. Cover economics per game (non-oresund): union of E over r <= 150 = mines a full cover lays if nothing is cleared

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| |union E| per game, median (Q1-Q3) | 32 (28-42.5) | 33 (23.25-45) | 36.5 (27-44.25) | 36.5 (27-40.5) | 32.5 (25.5-40.75) | 35 (26.25-42) |
| |E| over rounds with a chain, median of game medians | 7.5 (5.25-8.875) | 8.5 (5.25-10.75) | 13.75 (13-16) | 13.5 (9-15.75) | 8 (5-10) | 9.5 (6.25-13.375) |
| first E round of the union, median | 1 (1-1) | 1 (1-1) | 1 (1-1) | 1 (1-1) | 1 (1-1) | 1 (1-1) |
| union tiles later built on by us <= r150 (yield) per game, median | 19.5 (17.25-23.5) | 21.5 (13.75-28.5) | 21.5 (15.25-24.75) | 20.5 (16.5-27.25) | 21 (15-23.75) | 20 (16-25) |
| union tiles on ore per game, median | 1.5 (1-4) | 1.5 (1-5) | 1.5 (1-5) | 1.5 (1-5) | 1.5 (1-4) | 1.5 (1-5) |
| mine Ti (6 x scale at first E) per game, median | 374.5 (314-497.75) | 371.5 (261.5-513.5) | 418 (289.5-528) | 419 (321.5-460.5) | 367.5 (278.25-467.25) | 391.5 (294.75-485.25) |
| scale term (1% x our base build cost after, to r150) per game, median | 66.6 (61.65-101.85) | 102.1 (72.675-128.55) | 116.85 (91.25-200.95) | 122.1 (87.175-147.6) | 87.5 (70.075-121.5) | 99.3 (73.05-129.475) |

## 6. Cost-rule check before results: benefit of a perfect cover vs its cost, per game (delivery 2.5 Ti a round, HARV_OUT)

Benefit = 2.5 x the connected rounds the base lost to first spike cuts <= r150 whose spike tile was in E for >= L rounds before
placement (to r150 or the harvester's base death, whichever first; a later cut of the same harvester is not credited).
Cost = the game's mine Ti + scale term (section 5; every union tile mined at its first E round, none cleared).

L = 1
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 12 | 12 | 12 | 60 |
| benefit per game, median (Q1-Q3) | 138.75 (28.75-236.25) | 5 (0-384.375) | 141.25 (0-205) | 30 (0-74.375) | 63.75 (10-283.125) | 56.25 (0-216.25) |
| cost per game, median (Q1-Q3) | 435 (380-599.25) | 489.5 (338-639) | 540 (382.75-690.75) | 537.5 (415.75-637) | 446.5 (350.25-598.25) | 491.5 (372-629.25) |
| sum benefit / sum cost | 1665 / 5517 | 1960 / 5719 | 1310 / 6589 | 1072 / 6580 | 1592 / 5517 | 7600 / 29923 |
| games benefit >= cost / games with benefit > 0 | 0 / 10 | 2 / 6 | 0 / 7 | 0 / 7 | 1 / 10 | 3 / 40 |

L = 6
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 12 | 12 | 12 | 60 |
| benefit per game, median (Q1-Q3) | 138.75 (21.25-236.25) | 5 (0-384.375) | 5 (0-196.875) | 30 (0-74.375) | 63.75 (10-283.125) | 52.5 (0-205) |
| cost per game, median (Q1-Q3) | 435 (380-599.25) | 489.5 (338-639) | 540 (382.75-690.75) | 537.5 (415.75-637) | 446.5 (350.25-598.25) | 491.5 (372-629.25) |
| sum benefit / sum cost | 1655 / 5517 | 1960 / 5719 | 935 / 6589 | 1072 / 6580 | 1592 / 5517 | 7215 / 29923 |
| games benefit >= cost / games with benefit > 0 | 0 / 10 | 2 / 6 | 0 / 6 | 0 / 7 | 1 / 10 | 3 / 39 |

L = 11
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 12 | 12 | 12 | 60 |
| benefit per game, median (Q1-Q3) | 116.25 (21.25-181.25) | 5 (0-352.5) | 5 (0-196.875) | 30 (0-74.375) | 28.75 (10-283.125) | 43.75 (0-183.75) |
| cost per game, median (Q1-Q3) | 435 (380-599.25) | 489.5 (338-639) | 540 (382.75-690.75) | 537.5 (415.75-637) | 446.5 (350.25-598.25) | 491.5 (372-629.25) |
| sum benefit / sum cost | 1397 / 5517 | 1917 / 5719 | 935 / 6589 | 1072 / 6580 | 1522 / 5517 | 6845 / 29923 |
| games benefit >= cost / games with benefit > 0 | 0 / 10 | 2 / 6 | 0 / 6 | 0 / 7 | 1 / 10 | 3 / 39 |

saved rounds per first cut (harvester unit), all 89: 29 (4-55); zero: 0

## 7. Mirror: the five opponents' own cover in these 60 games (their side, <= r150)

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| own mines born <= r150 per side, median (Q1-Q3) | 8 (2.5-9.5) | 18.5 (15.5-21.75) | 0 (0-0) | 11 (10-17) | 5.5 (3-10.25) | 8 (1-14.75) |
|   of them 8-adjacent to own core-reach belts at Chebyshev <= 4 of own core, per side | 0 (0-2) | 10.5 (1-16.75) | 0 (0-0) | 9 (6-11) | 1.5 (1-2) | 1.5 (0-6.75) |
|   sum entry / sum all | 20 / 104 | 111 / 211 | 0 / 0 | 99 / 178 | 19 / 75 | 249 / 568 |
| own spikes/gunners/sentinels born <= r150 per side, median | 10 (9-11.75) | 8.5 (7-10.5) | 4.5 (2.25-5) | 5.5 (3-8) | 8.5 (7.25-12.25) | 8 (5-10) |

## 8. Re-cuts after a reconnection (cut count rows, whole game) and the later cuts' cover

later cuts (idx >= 1): 11 by spike: 9 spike tile in E at placement-1: 7 | spike core Chebyshev: [2, 2, 2, 2, 2, 2, 3, 7, 11]

## 9. oresund games: 10, with |union E| >= 1: 10, contact spikes: 0
all 70 games with |union E| >= 1 <= r150: 70; per window pkg2 35 / v20holdn 35
