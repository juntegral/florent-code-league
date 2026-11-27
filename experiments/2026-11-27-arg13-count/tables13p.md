$ ARG13_H=150 python3 -I experiments/2026-11-27-arg13-count/tables13p.py > experiments/2026-11-27-arg13-count/tables13p.md

horizon H = r150 (first cuts <= H, saved rounds to H, mines laid <= H; read r150 as H below)

## 1. Live cover set EL (empty, Chebyshev <= 4, 8-adjacent to delivering Ti paths) and the cutting spikes

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| |EL| over rounds with a live path, median of game medians | 5.5 (4-9) | 5.5 (4-8) | 10 (5-10.75) | 9 (5.25-10) | 5 (4-8) | 6 (4-10) |
| cutting spikes' harvester cuts (first cut <= r150) | 18 | 14 | 16 | 16 | 25 | 89 |
|   spike touched a live path at rp-1 | 14/18 (78%) | 12/14 (86%) | 16/16 (100%) | 16/16 (100%) | 23/25 (92%) | 81/89 (91%) |
|   spike tile in EL at rp-1 | 14/18 (78%) | 10/14 (71%) | 16/16 (100%) | 11/16 (69%) | 18/25 (72%) | 69/89 (78%) |
|   spike band d = 2 / 3 / 4 / > 4 | 12/2/0/0 | 8/0/2/2 | 12/4/0/0 | 7/4/0/5 | 8/4/6/5 | 47/14/8/12 |

## 2. Policies: harvester cuts (first, <= r150) whose spike tile was mined by rp-1, and the cost per game

lay delay L = 0 (pre policies; react has its own lag model)
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: blocked cuts | 12/18 (67%) | 8/14 (57%) | 12/16 (75%) | 7/16 (44%) | 8/25 (32%) | 47/89 (53%) |
| pre3: blocked cuts | 14/18 (78%) | 8/14 (57%) | 16/16 (100%) | 11/16 (69%) | 12/25 (48%) | 61/89 (69%) |
| pre4: blocked cuts | 14/18 (78%) | 10/14 (71%) | 16/16 (100%) | 11/16 (69%) | 18/25 (72%) | 69/89 (78%) |
| react: blocked cuts | 12/18 (67%) | 6/14 (43%) | 15/16 (94%) | 5/16 (31%) | 8/25 (32%) | 46/89 (52%) |
| pre2+react: blocked cuts | 14/18 (78%) | 9/14 (64%) | 16/16 (100%) | 9/16 (56%) | 15/25 (60%) | 63/89 (71%) |

lay delay L = 5 (pre policies; react has its own lag model)
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: blocked cuts | 9/18 (50%) | 7/14 (50%) | 11/16 (69%) | 6/16 (38%) | 7/25 (28%) | 40/89 (45%) |
| pre3: blocked cuts | 11/18 (61%) | 7/14 (50%) | 15/16 (94%) | 10/16 (62%) | 11/25 (44%) | 54/89 (61%) |
| pre4: blocked cuts | 11/18 (61%) | 9/14 (64%) | 15/16 (94%) | 10/16 (62%) | 17/25 (68%) | 62/89 (70%) |
| react: blocked cuts | 12/18 (67%) | 6/14 (43%) | 15/16 (94%) | 5/16 (31%) | 8/25 (32%) | 46/89 (52%) |
| pre2+react: blocked cuts | 14/18 (78%) | 8/14 (57%) | 15/16 (94%) | 8/16 (50%) | 14/25 (56%) | 59/89 (66%) |

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: mines per game, median (Q1-Q3) | 3 (2-6) | 5 (4.25-6) | 7 (4-9.25) | 7 (4.25-8) | 5 (2.25-7.5) | 5.5 (3-7) |
| pre2: of them later built on by us (yield) | 1 (1-2) | 2 (0.25-3) | 1 (0-2) | 2 (1-3) | 1.5 (0.25-2) | 1 (1-2) |
| pre2: mine Ti + scale term per game, median | 41.5 (28-88) | 74.5 (61.25-97.25) | 106.5 (64.25-153.75) | 108.5 (70.5-117.75) | 70 (32.75-108.5) | 81 (44-112.75) |
| pre3: mines per game, median (Q1-Q3) | 4 (3-10) | 9 (6.25-10.75) | 12 (7.25-14.5) | 9.5 (7.25-14) | 7.5 (5.25-11.5) | 8 (5-12) |
| pre3: of them later built on by us (yield) | 2 (1-2.75) | 2 (1-5.75) | 2 (0.25-3) | 3 (1-6.25) | 2 (0.25-3.75) | 2 (1-4) |
| pre3: mine Ti + scale term per game, median | 57 (42.25-142.5) | 131 (93-159.25) | 184.5 (109.75-228.5) | 148.5 (108-221.25) | 108.5 (76.75-170.5) | 130 (75-187) |
| pre4: mines per game, median (Q1-Q3) | 6.5 (4-11.25) | 12.5 (7.5-16) | 17 (8.5-20) | 14.5 (8-19.75) | 9.5 (5.25-17) | 12 (6.25-18) |
| pre4: of them later built on by us (yield) | 2.5 (1.25-3.75) | 3.5 (1-8) | 3 (0.25-7.25) | 3.5 (2.25-8.75) | 2.5 (1-5.5) | 3 (1-7) |
| pre4: mine Ti + scale term per game, median | 90 (55.75-160.75) | 180 (111.75-245.75) | 277.5 (124-330) | 242.5 (121.75-304.25) | 134.5 (76.75-259) | 173.5 (90-274) |
| react: mines per game, median (Q1-Q3) | 5 (3-9.5) | 8 (4.25-10) | 5.5 (0-10.75) | 3.5 (0.75-12.25) | 7.5 (4.25-13) | 6 (3-10) |
| react: of them later built on by us (yield) | 1.5 (1-2.75) | 1 (0-5) | 0 (0-1) | 0.5 (0-3.25) | 2 (0.25-2.75) | 1 (0-2) |
| react: mine Ti + scale term per game, median | 76 (44.5-142.5) | 116.5 (62.5-149.75) | 92 (0-192.25) | 61 (11.75-204) | 108 (65.25-202.25) | 87.5 (47.25-165) |
| pre2+react: mines per game, median (Q1-Q3) | 6.5 (4-11) | 9.5 (7.5-12) | 10.5 (7.25-13.5) | 8.5 (5-14.25) | 9.5 (5.25-16) | 9 (5-12) |
| pre2+react: of them later built on by us (yield) | 2 (1-3) | 2 (0.25-5) | 1.5 (0.25-2) | 2 (1-4.5) | 2 (1-3.75) | 2 (1-3) |
| pre2+react: mine Ti + scale term per game, median | 93 (56.25-157.75) | 148 (112.5-174) | 168 (110-233.25) | 131 (80.25-217.25) | 136.5 (75-240.75) | 133 (80.25-200) |

## 3. Cost-rule check before results (per game): benefit 2.5 x saved connected rounds of blocked first cuts (to r150 or base death),
cost = mine Ti + scale term of the policy. 'pass' = benefit >= cost. Upper bound for benefit: no clearing, no target shift.

L = 0
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: sum benefit / sum cost | 1292 / 713 | 1477 / 947 | 1165 / 1255 | 652 / 1268 | 577 / 872 | 5165 / 5058 |
| pre2: games pass / games with a blocked cut | 8 / 9 | 3 / 5 | 5 / 6 | 2 / 6 | 3 / 5 | 21 / 31 |
| pre3: sum benefit / sum cost | 1312 / 1073 | 1477 / 1538 | 1310 / 2034 | 1072 / 2132 | 972 / 1408 | 6145 / 8187 |
| pre3: games pass / games with a blocked cut | 6 / 9 | 3 / 5 | 2 / 7 | 2 / 7 | 4 / 8 | 17 / 36 |
| pre4: sum benefit / sum cost | 1312 / 1446 | 1827 / 2182 | 1310 / 2885 | 1072 / 2922 | 1502 / 1922 | 7025 / 11358 |
| pre4: games pass / games with a blocked cut | 6 / 9 | 3 / 5 | 0 / 7 | 2 / 7 | 3 / 9 | 14 / 37 |
| react: sum benefit / sum cost | 1082 / 1213 | 757 / 1375 | 1160 / 1239 | 810 / 1143 | 465 / 1551 | 4275 / 6523 |
| react: games pass / games with a blocked cut | 4 / 7 | 1 / 4 | 4 / 7 | 2 / 2 | 1 / 4 | 12 / 24 |
| pre2+react: sum benefit / sum cost | 1312 / 1325 | 1570 / 1697 | 1310 / 1958 | 997 / 1815 | 1032 / 1773 | 6222 / 8569 |
| pre2+react: games pass / games with a blocked cut | 6 / 9 | 3 / 5 | 3 / 7 | 2 / 6 | 2 / 7 | 16 / 34 |

L = 5
| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| pre2: sum benefit / sum cost | 872 / 713 | 1155 / 947 | 1015 / 1255 | 597 / 1268 | 557 / 872 | 4197 / 5058 |
| pre2: games pass / games with a blocked cut | 6 / 7 | 3 / 5 | 5 / 6 | 2 / 5 | 3 / 5 | 19 / 28 |
| pre3: sum benefit / sum cost | 892 / 1073 | 1155 / 1538 | 1160 / 2034 | 1017 / 2132 | 952 / 1408 | 5177 / 8187 |
| pre3: games pass / games with a blocked cut | 4 / 7 | 2 / 5 | 2 / 7 | 2 / 6 | 4 / 8 | 14 / 33 |
| pre4: sum benefit / sum cost | 892 / 1446 | 1505 / 2182 | 1160 / 2885 | 1017 / 2922 | 1482 / 1922 | 6057 / 11358 |
| pre4: games pass / games with a blocked cut | 4 / 7 | 2 / 5 | 0 / 7 | 2 / 6 | 3 / 9 | 11 / 34 |
| react: sum benefit / sum cost | 1082 / 1213 | 757 / 1375 | 1160 / 1239 | 810 / 1143 | 465 / 1551 | 4275 / 6523 |
| react: games pass / games with a blocked cut | 4 / 7 | 1 / 4 | 4 / 7 | 2 / 2 | 1 / 4 | 12 / 24 |
| pre2+react: sum benefit / sum cost | 1312 / 1325 | 1247 / 1697 | 1160 / 1958 | 942 / 1815 | 1012 / 1773 | 5675 / 8569 |
| pre2+react: games pass / games with a blocked cut | 6 / 9 | 2 / 5 | 3 / 7 | 2 / 5 | 2 / 7 | 15 / 33 |

## 4. React policy: firing (trigger rounds / events per game <= r150) and the share of live-contact spikes it mined first

| | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games with >= 1 trigger | 12/12 (100%) | 12/12 (100%) | 7/12 (58%) | 9/12 (75%) | 11/12 (92%) | 51/60 (85%) |
| trigger events per game, median (Q1-Q3) | 1.5 (1-2) | 1 (1-2) | 1 (0-1.75) | 1.5 (0.25-3) | 1.5 (1-3) | 1 (1-2) |
| trigger rounds per game, median | 21 (6.25-38.75) | 20 (15.25-27) | 28 (0-49.75) | 10.5 (1.25-30.75) | 13 (8.25-41.25) | 16.5 (7-37.25) |
| live-contact spikes <= r150 | 14 | 12 | 12 | 17 | 22 | 77 |
|   react mined by rp-1 | 11/14 (79%) | 6/12 (50%) | 11/12 (92%) | 4/17 (24%) | 7/22 (32%) | 39/77 (51%) |
|   pre2 mined by rp-1 | 11/14 (79%) | 7/12 (58%) | 8/12 (67%) | 8/17 (47%) | 7/22 (32%) | 41/77 (53%) |
|   marked but laid too late (react) | 2 | 3 | 1 | 6 | 9 | 21 |
|   never marked (react) | 1 | 3 | 0 | 7 | 6 | 17 |
| pre2: (enemy builder, mined tile) pairs with the builder ending a turn orthogonally next to the still-empty tile, per game | 2 (1-5.25) | 4 (3-6) | 1 (0-8.5) | 1 (0-3) | 6 (2.5-9.5) | 3 (1-6) |
|   games with >= 1 such pair | 11/12 (92%) | 12/12 (100%) | 7/12 (58%) | 8/12 (67%) | 11/12 (92%) | 49/60 (82%) |
| pre2: enemy builders ending a turn on a mined (still empty) tile, per game | 1 (0-1) | 1 (1-1.75) | 1 (0-1.75) | 0 (0-1) | 2 (1.25-3) | 1 (0-2) |
|   games with >= 1 | 8/12 (67%) | 10/12 (83%) | 7/12 (58%) | 4/12 (33%) | 10/12 (83%) | 39/60 (65%) |

oresund: 10 games; react trigger games 0; pre2 mines median 7 (7-7)
all 70: react trigger games 51 (pkg2 25, v20holdn 26); pre2 games with >= 1 mine 69
