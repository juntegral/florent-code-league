# arg11 count tables (rows.jsonl.gz; window r0-300, column r150 = state after round 150)

sides: {'U': 994, 'U20': 178, 'W': 70, 'W_v20holdn': 35, 'W_v26': 35, 'T': 946, 'O': 994}

## 1. side level (sides that reached r150)

| set | sides | harv born <=150 | spike-killed harv <=150 | sides with >=1 | belts spike-killed <=150 | cut (live line) <=150 | spike-killed harv <=300 |
|---|---|---|---|---|---|---|---|
| U | 905 | 6.07 | 1.56 | 561/905 (62%) | 15.55 | 4.39 | 2.48 |
| U20 | 166 | 5.73 | 1.74 | 108/166 (65%) | 15.89 | 4.95 | 2.78 |
| W | 63 | 6.06 | 1.95 | 41/63 (65%) | 16.90 | 4.89 | 3.25 |
| W_v20holdn | 31 | 6.13 | 1.71 | 19/31 (61%) | 14.45 | 4.32 | 2.87 |
| W_v26 | 32 | 6.00 | 2.19 | 22/32 (69%) | 19.28 | 5.44 | 3.62 |
| T | 888 | 4.91 | 0.87 | 363/888 (41%) | 5.35 | 1.83 | 1.39 |
| O | 905 | 8.68 | 0.01 | 12/905 (1%) | 0.04 | 0.01 | 0.03 |

## 2. harvesters born <= r150: an enemy spike at Chebyshev 1 during the harvester's life (to r300), and what followed

| set | harv | with adj spike | of those killed by spike | adj spike stood before the harvester | adj spike on a tile free at the harvester's birth | kill delay q1/med/q3 | heal>0 | heals per exposed | spike died before H | builder attacks on spike>0 | turret shots on spike>0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| U | 5947 | 2309/5947 (39%) | 2212/2309 (96%) | 88/2309 (4%) | 1897/2309 (82%) | 9/9/9 | 137/2309 (6%) | 0.61 | 80/2309 (3%) | 0/2309 (0%) | 477/2309 (21%) |
| U20 | 1007 | 469/1007 (47%) | 453/469 (97%) | 18/469 (4%) | 388/469 (83%) | 9/9/9 | 35/469 (7%) | 0.81 | 26/469 (6%) | 0/469 (0%) | 148/469 (32%) |
| W | 424 | 203/424 (48%) | 199/203 (98%) | 7/203 (3%) | 164/203 (81%) | 9/9/9 | 18/203 (9%) | 1.10 | 15/203 (7%) | 0/203 (0%) | 64/203 (32%) |
| W_v20holdn | 211 | 90/211 (43%) | 88/90 (98%) | 2/90 (2%) | 72/90 (80%) | 9/9/9 | 6/90 (7%) | 0.32 | 5/90 (6%) | 0/90 (0%) | 23/90 (26%) |
| W_v26 | 213 | 113/213 (53%) | 111/113 (98%) | 5/113 (4%) | 92/113 (81%) | 9/9/9 | 12/113 (11%) | 1.73 | 10/113 (9%) | 0/113 (0%) | 41/113 (36%) |
| T | 4582 | 1228/4582 (27%) | 1136/1228 (93%) | 18/1228 (1%) | 1080/1228 (88%) | 9/9/9 | 182/1228 (15%) | 1.39 | 120/1228 (10%) | 24/1228 (2%) | 481/1228 (39%) |
| O | 8466 | 42/8466 (0%) | 27/42 (64%) | 3/42 (7%) | 36/42 (86%) | 9/9/9 | 16/42 (38%) | 2.67 | 16/42 (38%) | 0/42 (0%) | 35/42 (83%) |

exposed and survived to r300 or the game end (not killed by spike), by first response seen:
- U: survived 97 of 2309 exposed: {'+other_death:builder': 43, 'outlived_window': 31, '+other_death:turret': 5, 'spike_died': 5, '+heal': 3, 'spike_died+other_death:builder': 3, '+heal+other_death:builder': 2, 'spike_died+other_death:turret': 2, 'spike_died+heal': 2, 'spike_died+heal+other_death:turret': 1}
  spike death cause when the spike died first: {'self_removed': 1, 'turret': 56, 'spike': 23}
- T: survived 92 of 1228 exposed: {'spike_died+heal': 42, 'spike_died': 23, 'outlived_window': 16, '+other_death:builder': 6, '+heal': 4, '+other_death:turret': 1}
  spike death cause when the spike died first: {'spike': 89, 'self_removed': 16, 'builder': 12, 'turret': 3}

## 3. free ring tiles (spike-able, R-SPK-02 block excluded, ore counted) at the harvester's birth, by Chebyshev distance to its own core

| set | band | harv | free0 q1/med/q3 | free0 = 0 | mean free0 | own barriers in ring at birth+10 (mean) | exposed | killed by spike |
|---|---|---|---|---|---|---|---|---|
| U | 0-3 | 722 | 4/5/7 | 8/722 (1%) | 5.21 | 0.06 | 417/722 (58%) | 410/722 (57%) |
| U | 4-6 | 2344 | 4/5/7 | 47/2344 (2%) | 5.03 | 0.00 | 1036/2344 (44%) | 998/2344 (43%) |
| U | 7-10 | 1338 | 4/6/7 | 119/1338 (9%) | 5.14 | 0.00 | 335/1338 (25%) | 314/1338 (23%) |
| U | 11-99 | 1543 | 1/5/7 | 222/1543 (14%) | 4.10 | 0.00 | 521/1543 (34%) | 490/1543 (32%) |
| U20 | 0-3 | 136 | 4/6/7 | 8/136 (6%) | 5.28 | 0.24 | 94/136 (69%) | 93/136 (68%) |
| U20 | 4-6 | 409 | 4/5/7 | 10/409 (2%) | 4.91 | 0.00 | 194/409 (47%) | 190/409 (46%) |
| U20 | 7-10 | 224 | 4/6/7 | 20/224 (9%) | 5.04 | 0.00 | 71/224 (32%) | 66/224 (29%) |
| U20 | 11-99 | 238 | 1/5/7 | 36/238 (15%) | 4.03 | 0.00 | 110/238 (46%) | 104/238 (44%) |
| T | 0-3 | 648 | 3/4/7 | 0/648 (0%) | 4.92 | 0.00 | 197/648 (30%) | 176/648 (27%) |
| T | 4-6 | 2236 | 4/5/6 | 48/2236 (2%) | 4.89 | 0.00 | 730/2236 (33%) | 673/2236 (30%) |
| T | 7-10 | 569 | 3/6/7 | 87/569 (15%) | 4.93 | 0.00 | 127/569 (22%) | 122/569 (21%) |
| T | 11-99 | 1129 | 3/5/7 | 171/1129 (15%) | 4.58 | 0.00 | 174/1129 (15%) | 165/1129 (15%) |
| O | 0-3 | 655 | 3/5/8 | 0/655 (0%) | 5.25 | 0.01 | 18/655 (3%) | 11/655 (2%) |
| O | 4-6 | 4688 | 5/5/6 | 28/4688 (1%) | 5.26 | 0.00 | 17/4688 (0%) | 11/4688 (0%) |
| O | 7-10 | 1488 | 5/6/8 | 115/1488 (8%) | 5.61 | 0.01 | 5/1488 (0%) | 3/1488 (0%) |
| O | 11-99 | 1635 | 4/6/7 | 145/1635 (9%) | 5.08 | 0.01 | 2/1635 (0%) | 2/1635 (0%) |

## 4. enemy spikes that killed our harvester or our belt (U, spike born <= r300)

### U: killer spikes 7485 (killed a harvester 2031, cut a live line 1693, both 673)

- builder found by the build event: 7485/7485 (100%)
- spike tile Chebyshev to our core q1/med/q3: all 3/4/8, harvester killers 3/5/9, cut killers 2/3/4
- killed harvester Chebyshev to our core q1/med/q3: 4/5/8; within 6: 1227/2031 (60%)
- harvester age at the spike's birth q1/med/q3: 15/47/100
- spike tile free at the killed harvester's birth (a ring then would have covered it): 1677/2031 (83%)
- free ring tiles of the killed harvester the round before the spike q1/med/q3: 3/4/6; =1 (only the spike's tile): 211/2031 (10%)
- our barriers in that ring the round before: >0 5/2031 (0%)
- our barrier beside the spike tile: 7/7485 (0%)
- spike tile empty all 10 rounds before: 6703/7485 (90%)
- placing builder ever in our vision before placing: 7372/7485 (98%); lead (b - first seen) q1/med/q3: 24/63/116; lead >= 7: 7027/7485 (94%)
- at first sight: Chebyshev to our core q1/med/q3 6/8/12, to the spike tile 5/7/10
- rounds in our vision in [b-30, b] q1/med/q3: 12/24/31
- builder stand Chebyshev to our core q1/med/q3: 3/4/8
- on an existing gunner line (first seen..b) >0: 916/7485 (12%), sentinel line >0: 19/7485 (0%), beside our spike >0: 1157/7485 (15%)
- on a gunner line >= 6 rounds: 73/7485 (1%); sentinel line >= 3 rounds: 7/7485 (0%)
- dwell within Chebyshev 2 of the spike tile ending at b, q1/med/q3: 4/5/10; >= 7: 3123/7485 (42%)
- our nearest builder, Manhattan to a build stand of the spike tile, at first sight q1/med/q3 1/2/5, at b-10 1/3/6; <= lead at first sight: 7322/7372 (99%)
- our ammo at b >= 24 (six gunner shots): 1955/7485 (26%); >= 30 (three sentinel shots): 1913/7485 (26%); Ti at b q1/med/q3 44/173/313

by opponent (killer spikes, dwell2 med, lead med, on gun>0):
- Cookie SE: 1521, dwell2 4/5/13, lead 35/77/134, gun>0 260/1521 (17%)
- Pantheon: 1159, dwell2 4/6/11, lead 20/59/117, gun>0 133/1159 (11%)
- Erebus: 1155, dwell2 4/5/7, lead 21/68/132, gun>0 193/1155 (17%)
- AlphaDuck: 752, dwell2 4/5/9, lead 20/46/89, gun>0 49/752 (7%)
- EMPEROR Tung: 654, dwell2 4/5/8, lead 22/50/82, gun>0 19/654 (3%)
- O(1): 652, dwell2 5/7/15, lead 28/67/124, gun>0 70/652 (11%)
- Merch Trader: 628, dwell2 4/7/16, lead 32/73/125, gun>0 114/628 (18%)
- we eat rocks: 362, dwell2 4/5/9, lead 27/58/91, gun>0 27/362 (7%)
- The Flotte Experience: 259, dwell2 4/6/11, lead 11/38/85, gun>0 29/259 (11%)
- TF: 160, dwell2 4/5/9, lead 22/52/93, gun>0 1/160 (1%)
- Coreflood: 133, dwell2 4/7/11, lead 35/71/112, gun>0 2/133 (2%)
- Gemini 4 Braincells: 50, dwell2 5/7/14, lead 50/103/147, gun>0 19/50 (38%)

### U20: killer spikes 1399 (killed a harvester 424, cut a live line 332, both 144)

- builder found by the build event: 1399/1399 (100%)
- spike tile Chebyshev to our core q1/med/q3: all 2/4/8, harvester killers 3/5/10, cut killers 2/2/4
- killed harvester Chebyshev to our core q1/med/q3: 4/5/11; within 6: 250/424 (59%)
- harvester age at the spike's birth q1/med/q3: 16/47/86
- spike tile free at the killed harvester's birth (a ring then would have covered it): 350/424 (83%)
- free ring tiles of the killed harvester the round before the spike q1/med/q3: 3/4/6; =1 (only the spike's tile): 48/424 (11%)
- our barriers in that ring the round before: >0 0/424 (0%)
- our barrier beside the spike tile: 5/1399 (0%)
- spike tile empty all 10 rounds before: 1257/1399 (90%)
- placing builder ever in our vision before placing: 1383/1399 (99%); lead (b - first seen) q1/med/q3: 23/63/116; lead >= 7: 1313/1399 (94%)
- at first sight: Chebyshev to our core q1/med/q3 6/8/12, to the spike tile 4/7/10
- rounds in our vision in [b-30, b] q1/med/q3: 11/24/31
- builder stand Chebyshev to our core q1/med/q3: 3/4/8
- on an existing gunner line (first seen..b) >0: 215/1399 (15%), sentinel line >0: 6/1399 (0%), beside our spike >0: 331/1399 (24%)
- on a gunner line >= 6 rounds: 8/1399 (1%); sentinel line >= 3 rounds: 6/1399 (0%)
- dwell within Chebyshev 2 of the spike tile ending at b, q1/med/q3: 4/5/9; >= 7: 508/1399 (36%)
- our nearest builder, Manhattan to a build stand of the spike tile, at first sight q1/med/q3 1/2/4, at b-10 1/3/6; <= lead at first sight: 1377/1383 (100%)
- our ammo at b >= 24 (six gunner shots): 443/1399 (32%); >= 30 (three sentinel shots): 434/1399 (31%); Ti at b q1/med/q3 45/159/301

### W: killer spikes 624 (killed a harvester 189, cut a live line 147, both 67)

- builder found by the build event: 624/624 (100%)
- spike tile Chebyshev to our core q1/med/q3: all 3/5/8, harvester killers 3/5/9, cut killers 2/3/5
- killed harvester Chebyshev to our core q1/med/q3: 4/5/8; within 6: 108/189 (57%)
- harvester age at the spike's birth q1/med/q3: 22/55/86
- spike tile free at the killed harvester's birth (a ring then would have covered it): 153/189 (81%)
- free ring tiles of the killed harvester the round before the spike q1/med/q3: 3/4/6; =1 (only the spike's tile): 18/189 (10%)
- our barriers in that ring the round before: >0 0/189 (0%)
- our barrier beside the spike tile: 0/624 (0%)
- spike tile empty all 10 rounds before: 560/624 (90%)
- placing builder ever in our vision before placing: 610/624 (98%); lead (b - first seen) q1/med/q3: 31/72/130; lead >= 7: 583/624 (93%)
- at first sight: Chebyshev to our core q1/med/q3 7/9/12, to the spike tile 5/7/10
- rounds in our vision in [b-30, b] q1/med/q3: 12/24/31
- builder stand Chebyshev to our core q1/med/q3: 3/5/8
- on an existing gunner line (first seen..b) >0: 87/624 (14%), sentinel line >0: 1/624 (0%), beside our spike >0: 128/624 (21%)
- on a gunner line >= 6 rounds: 10/624 (2%); sentinel line >= 3 rounds: 1/624 (0%)
- dwell within Chebyshev 2 of the spike tile ending at b, q1/med/q3: 4/5/8; >= 7: 209/624 (33%)
- our nearest builder, Manhattan to a build stand of the spike tile, at first sight q1/med/q3 1/2/5, at b-10 1/3/6; <= lead at first sight: 605/610 (99%)
- our ammo at b >= 24 (six gunner shots): 214/624 (34%); >= 30 (three sentinel shots): 209/624 (33%); Ti at b q1/med/q3 35/162/350

### T: killer spikes 3266 (killed a harvester 1002, cut a live line 1045, both 472)

- builder found by the build event: 3266/3266 (100%)
- spike tile Chebyshev to our core q1/med/q3: all 2/4/7, harvester killers 4/5/7, cut killers 2/4/6
- killed harvester Chebyshev to our core q1/med/q3: 4/5/7; within 6: 701/1002 (70%)
- harvester age at the spike's birth q1/med/q3: 19/45/92
- spike tile free at the killed harvester's birth (a ring then would have covered it): 906/1002 (90%)
- free ring tiles of the killed harvester the round before the spike q1/med/q3: 2/4/6; =1 (only the spike's tile): 80/1002 (8%)
- our barriers in that ring the round before: >0 5/1002 (0%)
- our barrier beside the spike tile: 26/3266 (1%)
- spike tile empty all 10 rounds before: 2928/3266 (90%)
- placing builder ever in our vision before placing: 3239/3266 (99%); lead (b - first seen) q1/med/q3: 27/69/128; lead >= 7: 3164/3266 (97%)
- at first sight: Chebyshev to our core q1/med/q3 7/10/14, to the spike tile 6/9/13
- rounds in our vision in [b-30, b] q1/med/q3: 16/27/31
- builder stand Chebyshev to our core q1/med/q3: 3/4/7
- on an existing gunner line (first seen..b) >0: 27/3266 (1%), sentinel line >0: 55/3266 (2%), beside our spike >0: 1475/3266 (45%)
- on a gunner line >= 6 rounds: 0/3266 (0%); sentinel line >= 3 rounds: 19/3266 (1%)
- dwell within Chebyshev 2 of the spike tile ending at b, q1/med/q3: 4/6/12; >= 7: 1476/3266 (45%)
- our nearest builder, Manhattan to a build stand of the spike tile, at first sight q1/med/q3 1/2/5, at b-10 1/2/5; <= lead at first sight: 3215/3239 (99%)
- our ammo at b >= 24 (six gunner shots): 912/3266 (28%); >= 30 (three sentinel shots): 912/3266 (28%); Ti at b q1/med/q3 34/76/154


## 5. tiles of harvesters killed by spikes (died <= r300)

| set | killed | Ti ore | killing spikes gone (none at Cheb 1) in window | rounds to gone q1/med/q3 | rebuilt by us on the tile | enemy building on the tile later | our builder beside the empty tile after gone | rounds gone->beside q1/med/q3 |
|---|---|---|---|---|---|---|---|---|
| U | 2340 | 1603/2340 (69%) | 1160/2340 (50%) | 6/12/20 | 134/2340 (6%) | 932/2340 (40%) | 565/2340 (24%) | 2/7/27 |
| U20 | 473 | 308/473 (65%) | 295/473 (62%) | 5/12/22 | 27/473 (6%) | 203/473 (43%) | 147/473 (31%) | 1/6/32 |
| W | 211 | 137/211 (65%) | 136/211 (64%) | 6/12/19 | 22/211 (10%) | 93/211 (44%) | 69/211 (33%) | 2/13/32 |
| T | 1257 | 932/1257 (74%) | 763/1257 (61%) | 7/12/26 | 329/1257 (26%) | 249/1257 (20%) | 516/1257 (41%) | 2/5/17 |

## 6. what stands near the harvesters (Chebyshev 2 of a harvester alive at r150), per side that reached r150

| set | sides | harv alive | barrier | mine | spike | gunner | sentinel | all barriers | all mines | all spikes | self-removed harv with adj enemy spike (r300) | without |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U | 905 | 4.26 | 0.04 | 0.00 | 0.16 | 0.07 | 0.00 | 0.05 | 0.00 | 0.83 | 0.00 | 6.90 |
| U20 | 166 | 3.77 | 0.17 | 0.00 | 0.28 | 0.05 | 0.00 | 0.17 | 0.00 | 1.43 | 0.00 | 6.07 |
| W | 63 | 4.02 | 0.00 | 0.00 | 0.21 | 0.10 | 0.00 | 0.00 | 0.00 | 1.21 | 0.00 | 6.67 |
| W_v20holdn | 31 | 4.26 | 0.00 | 0.00 | 0.13 | 0.06 | 0.00 | 0.00 | 0.00 | 1.00 | 0.00 | 6.77 |
| W_v26 | 32 | 3.78 | 0.00 | 0.00 | 0.28 | 0.12 | 0.00 | 0.00 | 0.00 | 1.41 | 0.00 | 6.56 |
| T | 888 | 3.77 | 0.02 | 2.16 | 0.65 | 0.00 | 0.02 | 0.87 | 6.83 | 3.76 | 0.00 | 2.09 |
| O | 905 | 6.08 | 0.17 | 2.16 | 0.45 | 0.02 | 0.05 | 4.93 | 4.75 | 3.85 | 0.00 | 10.92 |

per top team as defender (T and O together; team id prefix), near-harvester barriers / mines / spikes at r150, and harvester spike exposure / kill:
- 8b5932b1 (517 sides): barrier 0.06, mine 2.08, spike 0.93; exposed 241/2437 (10%), killed given exposed 226/241 (94%)
- 0bf8b248 (293 sides): barrier 0.13, mine 3.96, spike 0.39; exposed 140/1187 (12%), killed given exposed 104/140 (74%)
- 4691bd56 (211 sides): barrier 0.05, mine 1.90, spike 0.30; exposed 142/1130 (13%), killed given exposed 134/142 (94%)
- de8e7efa (199 sides): barrier 0.16, mine 3.74, spike 0.42; exposed 131/3808 (3%), killed given exposed 127/131 (97%)
- 3a7b78b8 (133 sides): barrier 0.38, mine 0.31, spike 0.11; exposed 87/841 (10%), killed given exposed 76/87 (87%)
- 9810ba35 (125 sides): barrier 0.02, mine 1.12, spike 0.74; exposed 32/714 (4%), killed given exposed 28/32 (88%)
- 7419695b (102 sides): barrier 0.02, mine 1.41, spike 0.33; exposed 87/612 (14%), killed given exposed 72/87 (83%)
- 78b72cb2 (99 sides): barrier 0.00, mine 0.51, spike 0.19; exposed 203/789 (26%), killed given exposed 199/203 (98%)
- ea0d33c8 (62 sides): barrier 0.00, mine 0.48, spike 1.05; exposed 130/436 (30%), killed given exposed 129/130 (99%)
- 383aecea (52 sides): barrier 0.13, mine 1.63, spike 0.21; exposed 48/256 (19%), killed given exposed 46/48 (96%)

## 7. firing frequency per game (our side, sides that reached r150; per game = per our side)

### U (905 games)

- ring at birth (harvester born <= r150, core Chebyshev <= 6, free ring tiles > 0): per game mean 2.95, games with >= 1: 758/905 (84%); barriers needed per game mean 15.42 (any distance: 5.68 harvesters, 29.66 barriers)
- spike-killed harvesters (<= r150) whose first adjacent spike stood on a tile free at the harvester's birth: 1172/1411 (83%) (core <= 6: 885)
- killer spikes (born <= r150) whose builder dwelt >= 7 rounds within Chebyshev 2 before placing: per game 2.16, games >= 1: 604/905 (67%)
- killer spikes (born <= r150) whose builder stood >= 6 rounds on an existing gunner line: per game 0.04, games >= 1: 17/905 (2%)
- killed harvester tiles (<= r150) with the killing spikes gone by r150 and not rebuilt: per game 0.74 (games >= 1: 362/905 (40%)); of those with our builder beside by r150: 0.33 (games >= 1: 209/905 (23%))

### U20 (166 games)

- ring at birth (harvester born <= r150, core Chebyshev <= 6, free ring tiles > 0): per game mean 2.91, games with >= 1: 141/166 (85%); barriers needed per game mean 15.23 (any distance: 5.32 harvesters, 27.65 barriers)
- spike-killed harvesters (<= r150) whose first adjacent spike stood on a tile free at the harvester's birth: 245/289 (85%) (core <= 6: 197)
- killer spikes (born <= r150) whose builder dwelt >= 7 rounds within Chebyshev 2 before placing: per game 1.80, games >= 1: 114/166 (69%)
- killer spikes (born <= r150) whose builder stood >= 6 rounds on an existing gunner line: per game 0.02, games >= 1: 3/166 (2%)
- killed harvester tiles (<= r150) with the killing spikes gone by r150 and not rebuilt: per game 1.07 (games >= 1: 90/166 (54%)); of those with our builder beside by r150: 0.47 (games >= 1: 51/166 (31%))

### W (63 games)

- ring at birth (harvester born <= r150, core Chebyshev <= 6, free ring tiles > 0): per game mean 2.92, games with >= 1: 52/63 (83%); barriers needed per game mean 15.22 (any distance: 5.60 harvesters, 29.40 barriers)
- spike-killed harvesters (<= r150) whose first adjacent spike stood on a tile free at the harvester's birth: 105/123 (85%) (core <= 6: 77)
- killer spikes (born <= r150) whose builder dwelt >= 7 rounds within Chebyshev 2 before placing: per game 1.86, games >= 1: 44/63 (70%)
- killer spikes (born <= r150) whose builder stood >= 6 rounds on an existing gunner line: per game 0.03, games >= 1: 2/63 (3%)
- killed harvester tiles (<= r150) with the killing spikes gone by r150 and not rebuilt: per game 1.19 (games >= 1: 33/63 (52%)); of those with our builder beside by r150: 0.49 (games >= 1: 20/63 (32%))

