$ ARG13_H=300 python3 -I experiments/2026-11-27-arg13-count/tables13p.py > experiments/2026-11-27-arg13-count/tables13p_h300.md

horizon H = r300 (first cuts <= H, saved rounds to H, mines laid <= H; read r150 as H below)

## 1. Live cover set EL (empty, Chebyshev <= 4, 8-adjacent to delivering Ti paths) and the cutting spikes

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| |EL| over rounds with a live path, median of game medians | 5.5 (4-8.25) | 7 (4-8.75) | 6.5 (4-10.75) | 8.5 (5.25-10) | 6 (4-9) | 6 (4-9) |
| cutting spikes' harvester cuts (first cut <= r150) | 19 | 14 | 29 | 34 | 26 | 122 |
|   spike touched a live path at rp-1 | 15/19 (79%) | 12/14 (86%) | 29/29 (100%) | 34/34 (100%) | 24/26 (92%) | 114/122 (93%) |
|   spike tile in EL at rp-1 | 15/19 (79%) | 10/14 (71%) | 21/29 (72%) | 20/34 (59%) | 19/26 (73%) | 85/122 (70%) |
|   spike band d = 2 / 3 / 4 / > 4 | 13/2/0/0 | 8/0/2/2 | 17/4/0/8 | 10/6/4/14 | 9/4/6/5 | 57/16/12/29 |

## 2. Policies: harvester cuts (first, <= r150) whose spike tile was mined by rp-1, and the cost per game

lay delay L = 0 (pre policies; react has its own lag model)
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: blocked cuts | 13/19 (68%) | 8/14 (57%) | 17/29 (59%) | 10/34 (29%) | 9/26 (35%) | 57/122 (47%) |
| pre3: blocked cuts | 15/19 (79%) | 8/14 (57%) | 21/29 (72%) | 16/34 (47%) | 13/26 (50%) | 73/122 (60%) |
| pre4: blocked cuts | 15/19 (79%) | 10/14 (71%) | 21/29 (72%) | 20/34 (59%) | 19/26 (73%) | 85/122 (70%) |
| react: blocked cuts | 13/19 (68%) | 6/14 (43%) | 20/29 (69%) | 8/34 (24%) | 9/26 (35%) | 56/122 (46%) |
| pre2+react: blocked cuts | 15/19 (79%) | 9/14 (64%) | 21/29 (72%) | 14/34 (41%) | 16/26 (62%) | 75/122 (61%) |

lay delay L = 5 (pre policies; react has its own lag model)
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: blocked cuts | 10/19 (53%) | 7/14 (50%) | 16/29 (55%) | 9/34 (26%) | 8/26 (31%) | 50/122 (41%) |
| pre3: blocked cuts | 12/19 (63%) | 7/14 (50%) | 20/29 (69%) | 15/34 (44%) | 12/26 (46%) | 66/122 (54%) |
| pre4: blocked cuts | 12/19 (63%) | 9/14 (64%) | 20/29 (69%) | 19/34 (56%) | 18/26 (69%) | 78/122 (64%) |
| react: blocked cuts | 13/19 (68%) | 6/14 (43%) | 20/29 (69%) | 8/34 (24%) | 9/26 (35%) | 56/122 (46%) |
| pre2+react: blocked cuts | 15/19 (79%) | 8/14 (57%) | 20/29 (69%) | 13/34 (38%) | 15/26 (58%) | 71/122 (58%) |

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: mines per game, median (Q1-Q3) | 3 (2-7.5) | 5.5 (4.25-6.75) | 7 (4-9.25) | 7 (5.25-8) | 5 (2.25-8.25) | 6 (3-8) |
| pre2: of them later built on by us (yield) | 1 (1-2.75) | 2 (1-3) | 1 (0-2) | 2.5 (1-4) | 2 (1-3.75) | 2 (1-3) |
| pre2: mine Ti + scale term per game, median | 44 (28-122.75) | 85 (65.75-107.5) | 107.5 (75.25-161.25) | 127.5 (88.25-146) | 79 (35-131) | 95 (47.5-132.5) |
| pre3: mines per game, median (Q1-Q3) | 4 (3-10.25) | 10 (6.25-11) | 12 (7.25-14.5) | 12.5 (8.5-14.75) | 8 (5.25-11.5) | 10 (5.25-13) |
| pre3: of them later built on by us (yield) | 2 (1-3.75) | 3 (1.25-5.75) | 2.5 (0.25-3) | 3.5 (1.25-7.5) | 3.5 (1.25-5.75) | 3 (1-4) |
| pre3: mine Ti + scale term per game, median | 66 (42.25-158) | 150.5 (96.75-185.75) | 196.5 (118-228.5) | 242.5 (133.75-274.25) | 126 (81.5-186.25) | 155.5 (87.5-219.5) |
| pre4: mines per game, median (Q1-Q3) | 6.5 (4.25-11.25) | 13.5 (7.5-16.75) | 17.5 (8.5-20) | 19.5 (8.5-20.75) | 9.5 (5.25-17) | 12.5 (7-19) |
| pre4: of them later built on by us (yield) | 3 (2-4) | 5 (2-8.75) | 3.5 (0.5-7.5) | 5 (3-10) | 4.5 (1.25-8) | 4 (2-8) |
| pre4: mine Ti + scale term per game, median | 94.5 (62-171.5) | 211.5 (117.25-266.25) | 306 (129.25-333.75) | 351.5 (143.5-405) | 148 (81.5-284) | 192 (98.25-330) |
| react: mines per game, median (Q1-Q3) | 6.5 (3-9.5) | 9 (4.25-10) | 7.5 (1.75-14.5) | 7 (5-14.75) | 7.5 (5.25-15.25) | 7 (4-11.5) |
| react: of them later built on by us (yield) | 2 (1.25-3) | 1.5 (0.25-5) | 0 (0-2) | 1 (0-5.5) | 3 (1.25-7.75) | 2 (0-4.75) |
| react: mine Ti + scale term per game, median | 93 (46.5-151.5) | 147 (66.75-164.75) | 133 (39.25-257.5) | 164 (77.75-260.75) | 115.5 (77.25-250.25) | 130 (74.25-196) |
| pre2+react: mines per game, median (Q1-Q3) | 6.5 (4-11) | 10.5 (7.5-12) | 11 (7.25-16.75) | 11.5 (7.25-16.75) | 9.5 (5.25-16) | 10 (6.25-13.75) |
| pre2+react: of them later built on by us (yield) | 2.5 (1.25-3) | 3 (1.25-5) | 2 (0.25-2) | 3 (2-6.25) | 4.5 (1.25-7.75) | 2 (1.25-5) |
| pre2+react: mine Ti + scale term per game, median | 93 (58.5-170) | 162 (117.75-196) | 199 (116.5-259.5) | 231.5 (120.25-298.5) | 149.5 (79.75-262) | 153.5 (96.5-242) |

## 3. Cost-rule check before results (per game): benefit 2.5 x saved connected rounds of blocked first cuts (to r150 or base death),
cost = mine Ti + scale term of the policy. 'pass' = benefit >= cost. Upper bound for benefit: no clearing, no target shift.

L = 0
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: sum benefit / sum cost | 1552 / 822 | 2887 / 1034 | 4295 / 1315 | 1277 / 1550 | 597 / 1032 | 10610 / 5756 |
| pre2: games pass / games with a blocked cut | 9 / 9 | 3 / 5 | 8 / 8 | 2 / 8 | 3 / 5 | 25 / 35 |
| pre3: sum benefit / sum cost | 1572 / 1245 | 2887 / 1734 | 4717 / 2133 | 1820 / 2723 | 1642 / 1742 | 12640 / 9579 |
| pre3: games pass / games with a blocked cut | 7 / 9 | 3 / 5 | 7 / 9 | 2 / 9 | 3 / 8 | 22 / 40 |
| pre4: sum benefit / sum cost | 1572 / 1699 | 3472 / 2436 | 4717 / 3051 | 2085 / 3723 | 3522 / 2349 | 15370 / 13260 |
| pre4: games pass / games with a blocked cut | 6 / 9 | 3 / 5 | 7 / 9 | 2 / 10 | 4 / 9 | 22 / 42 |
| react: sum benefit / sum cost | 1342 / 1423 | 1192 / 1542 | 4192 / 1734 | 1537 / 2096 | 1725 / 1849 | 9990 / 8647 |
| react: games pass / games with a blocked cut | 5 / 7 | 1 / 4 | 7 / 9 | 2 / 5 | 3 / 4 | 18 / 29 |
| pre2+react: sum benefit / sum cost | 1572 / 1515 | 2980 / 1887 | 4717 / 2316 | 1745 / 2711 | 2302 / 2101 | 13317 / 10532 |
| pre2+react: games pass / games with a blocked cut | 7 / 9 | 3 / 5 | 8 / 9 | 2 / 9 | 3 / 7 | 23 / 39 |

L = 5
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: sum benefit / sum cost | 1132 / 822 | 2340 / 1034 | 3770 / 1315 | 1222 / 1550 | 577 / 1032 | 9042 / 5756 |
| pre2: games pass / games with a blocked cut | 7 / 7 | 3 / 5 | 7 / 8 | 2 / 7 | 3 / 5 | 22 / 32 |
| pre3: sum benefit / sum cost | 1152 / 1245 | 2340 / 1734 | 4192 / 2133 | 1765 / 2723 | 1622 / 1742 | 11072 / 9579 |
| pre3: games pass / games with a blocked cut | 5 / 7 | 2 / 5 | 6 / 9 | 2 / 8 | 3 / 8 | 18 / 37 |
| pre4: sum benefit / sum cost | 1152 / 1699 | 2925 / 2436 | 4192 / 3051 | 2030 / 3723 | 3502 / 2349 | 13802 / 13260 |
| pre4: games pass / games with a blocked cut | 4 / 7 | 2 / 5 | 6 / 9 | 2 / 9 | 4 / 9 | 18 / 39 |
| react: sum benefit / sum cost | 1342 / 1423 | 1192 / 1542 | 4192 / 1734 | 1537 / 2096 | 1725 / 1849 | 9990 / 8647 |
| react: games pass / games with a blocked cut | 5 / 7 | 1 / 4 | 7 / 9 | 2 / 5 | 3 / 4 | 18 / 29 |
| pre2+react: sum benefit / sum cost | 1572 / 1515 | 2432 / 1887 | 4192 / 2316 | 1690 / 2711 | 2282 / 2101 | 12170 / 10532 |
| pre2+react: games pass / games with a blocked cut | 7 / 9 | 2 / 5 | 7 / 9 | 2 / 8 | 3 / 7 | 21 / 38 |

## 4. React policy: firing (trigger rounds / events per game <= r150) and the share of live-contact spikes it mined first

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games with >= 1 trigger | 12/12 (100%) | 12/12 (100%) | 11/12 (92%) | 12/12 (100%) | 11/12 (92%) | 58/60 (97%) |
| trigger events per game, median (Q1-Q3) | 2 (1-2.75) | 1 (1-2) | 2 (1-3) | 2 (1.25-3) | 2 (1-3.75) | 2 (1-3) |
| trigger rounds per game, median | 21 (6.25-51.75) | 21.5 (16.25-27) | 42 (14-61.75) | 31 (21.5-64) | 16.5 (9-41.25) | 23 (12.5-48.25) |
| live-contact spikes <= r150 | 15 | 13 | 23 | 40 | 23 | 114 |
|   react mined by rp-1 | 12/15 (80%) | 6/13 (46%) | 15/23 (65%) | 7/40 (18%) | 8/23 (35%) | 48/114 (42%) |
|   pre2 mined by rp-1 | 12/15 (80%) | 7/13 (54%) | 13/23 (57%) | 13/40 (32%) | 8/23 (35%) | 53/114 (46%) |
|   marked but laid too late (react) | 2 | 3 | 2 | 13 | 9 | 29 |
|   never marked (react) | 1 | 4 | 6 | 20 | 6 | 37 |
| pre2: (enemy builder, mined tile) pairs with the builder ending a turn orthogonally next to the still-empty tile, per game | 3 (1.25-10) | 4 (3-9.75) | 3 (1.25-9) | 4 (1.25-12) | 9.5 (5.25-18.75) | 4 (2-11) |
|   games with >= 1 such pair | 12/12 (100%) | 12/12 (100%) | 10/12 (83%) | 10/12 (83%) | 11/12 (92%) | 55/60 (92%) |
| pre2: enemy builders ending a turn on a mined (still empty) tile, per game | 1 (0.25-1.75) | 1 (1-1.75) | 1 (0-2) | 1 (0-2.5) | 3 (2-4) | 1 (0-2) |
|   games with >= 1 | 9/12 (75%) | 10/12 (83%) | 7/12 (58%) | 7/12 (58%) | 11/12 (92%) | 44/60 (73%) |

oresund: 10 games; react trigger games 0; pre2 mines median 7 (7-7)
all 70: react trigger games 58 (pkg2 29, v20holdn 29); pre2 games with >= 1 mine 69
