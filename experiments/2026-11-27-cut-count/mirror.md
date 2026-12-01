$ python3 -I experiments/2026-11-27-cut-count/mirror.py > experiments/2026-11-27-cut-count/mirror.md

## (a) chain shape at the first connection, harvesters connected at some round <= r150, non-oresund games of our 70-game sample

| quantity | us vs EMPEROR Tung | us vs Pantheon | us vs Torsko | us vs Cookie SE | us vs Erebus | us (all) | EMPEROR Tung (own chain) | Pantheon (own chain) | Torsko (own chain) | Cookie SE (own chain) | Erebus (own chain) | five opponents (own chain) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sides (games) | 12 | 12 | 12 | 12 | 12 | 60 | 12 | 12 | 12 | 12 | 12 | 60 |
| Ti harvesters connected <= r150 | 21 | 37 | 53 | 43 | 28 | 182 | 54 | 40 | 59 | 70 | 52 | 275 |
|   per side | 1.75 | 3.08 | 4.42 | 3.58 | 2.33 | 3.03 | 4.50 | 3.33 | 4.92 | 5.83 | 4.33 | 4.58 |
| harvester -> core Chebyshev (median Q1-Q3) | 4 (3-6) | 4 (4-7) | 6 (4-11) | 6 (4-8.5) | 4 (4-7) | 5 (4-7) | 7 (4-11) | 5.5 (4-11) | 6 (4-12) | 8 (4.2-12) | 6 (4-8) | 7 (4-11.5) |
| chain length (tiles to the core) at the first connection (median Q1-Q3) | 6 (5-8) | 7 (6-10) | 12 (6-15) | 10 (6-14) | 7 (6-10) | 8 (6-14) | 10 (6-14) | 8.5 (6-16) | 10 (6-16) | 14 (7-18.8) | 11 (6-16) | 12 (6-16) |
| chain with >= 1 splitter | 0/21 (0%) | 0/37 (0%) | 0/53 (0%) | 0/43 (0%) | 0/28 (0%) | 0/182 (0%) | 0/54 (0%) | 0/40 (0%) | 0/59 (0%) | 0/70 (0%) | 0/52 (0%) | 0/275 (0%) |
| bridges on the chain: 0 (redundant) / 1-2 / >= 3 | 0 / 5 / 16 | 0 / 4 / 33 | 2 / 4 / 47 | 2 / 4 / 37 | 0 / 4 / 24 | 4 / 21 / 157 | 0 / 4 / 50 | 0 / 4 / 36 | 0 / 4 / 55 | 1 / 3 / 66 | 0 / 2 / 50 | 1 / 17 / 257 |
| own mine beside the chain (>= 1) | 6/21 (29%) | 14/37 (38%) | 19/53 (36%) | 15/43 (35%) | 9/28 (32%) | 63/182 (35%) | 24/54 (44%) | 10/40 (25%) | 0/59 (0%) | 43/70 (61%) | 20/52 (38%) | 97/275 (35%) |
| own barrier beside the chain (>= 1) | 0/21 (0%) | 0/37 (0%) | 0/53 (0%) | 0/43 (0%) | 0/28 (0%) | 0/182 (0%) | 6/54 (11%) | 0/40 (0%) | 2/59 (3%) | 0/70 (0%) | 0/52 (0%) | 8/275 (3%) |
| own turret / spike within Chebyshev 2 of the chain (>= 1) | 4/21 (19%) | 3/37 (8%) | 4/53 (8%) | 6/43 (14%) | 7/28 (25%) | 24/182 (13%) | 50/54 (93%) | 0/40 (0%) | 57/59 (97%) | 2/70 (3%) | 5/52 (10%) | 114/275 (41%) |
| max chain tile -> core Chebyshev (median Q1-Q3) | 4 (3-5) | 4 (3-8) | 7 (4-10) | 6 (4-9) | 4 (3-7) | 5 (3-8) | 7 (4-11) | 5 (3-10.2) | 6 (4-11.5) | 9 (4-11) | 6 (4-10) | 7 (4-11) |
| first cut <= r150 (of those connected <= r150) | 18/21 (86%) | 24/37 (65%) | 16/53 (30%) | 17/43 (40%) | 26/28 (93%) | 101/182 (55%) | 0/54 (0%) | 0/40 (0%) | 0/59 (0%) | 1/70 (1%) | 0/52 (0%) | 1/275 (0%) |
| first cut any round | 19/21 (90%) | 27/37 (73%) | 35/53 (66%) | 36/43 (84%) | 27/28 (96%) | 144/182 (79%) | 0/54 (0%) | 0/40 (0%) | 0/59 (0%) | 1/70 (1%) | 0/52 (0%) | 1/275 (0%) |
| enemy spikes placed <= r150 / of them beside a live chain belt at placement | 97 / 37 | 72 / 31 | 48 / 16 | 58 / 28 | 108 / 53 | 383 / 165 | 35 / 0 | 17 / 0 | 4 / 0 | 23 / 1 | 32 / 0 | 111 / 1 |
| enemy spikes whole game / beside a live chain belt | 178 / 60 | 160 / 36 | 161 / 41 | 195 / 74 | 256 / 78 | 950 / 289 | 77 / 0 | 36 / 0 | 34 / 0 | 63 / 3 | 56 / 1 | 266 / 4 |
|   spikes beside a live chain belt <= r150 per side | 3.08 | 2.58 | 1.33 | 2.33 | 4.42 | 2.75 | 0.00 | 0.00 | 0.00 | 0.08 | 0.00 | 0.02 |

note: the opponent sides are attacked only by our own spikes (we place few), so the cut rows of the opponent columns are exposure-poor; the shape rows (length, splitters, bridges, mines, barriers) are the comparable part.

## (b) committed rows (arg11-count, rounds <= 300), non-oresund

group b sides 912 (all 946 incl. oresund: 946), group a our sides (version >= 20) 154, window rows our sides 36

### belt cuts by spikes per defender side

| group | sides | Ti harvesters born <= r150 per side | sides with >= 1 cut (live belt killed by spike) <= r150 | cuts <= r150 per side | cuts <= r300 per side | cuts per Ti harvester born <= r150 | cutter spikes (n_cut >= 1) <= r150 per side | killer spike -> core Chebyshev (median Q1-Q3, <= r300) | killer spike tile empty >= 10 rounds before (share) | own barrier beside killer (share) | own mines near harvesters alive at r150 (per harvester) | own barriers near (per harvester) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| top-vs-top, all defenders | 912 | 3.62 | 426/912 (47%) | 1.81 | 2.75 | 0.50 | 0.78 | 4 (2-6) | 949/1045 (91%) | 6/1045 (1%) | 0.62 | 0.01 |
| our sides v>=20 (group a) | 154 | 3.73 | 138/154 (90%) | 5.51 | 6.30 | 1.48 | 1.88 | 2 (2-4) | 319/332 (96%) | 4/332 (1%) | 0.00 | 0.06 |
| our window sides (v20 holdn + v26) | 36 | 4.36 | 29/36 (81%) | 5.42 | 7.00 | 1.24 | 2.08 | 3 (2-6) | 93/96 (97%) | 0/96 (0%) | 0.00 | 0.00 |
| top: we eat rocks | 310 | 3.03 | 106/310 (34%) | 1.22 | 1.90 | 0.40 | 0.44 | 4 (2-6) | 213/217 (98%) | 0/217 (0%) | 0.62 | 0.00 |
| top: Pantheon | 116 | 2.11 | 38/116 (33%) | 0.56 | 1.03 | 0.27 | 0.35 | 4 (3-6) | 52/65 (80%) | 1/65 (2%) | 2.67 | 0.00 |
| top: Merch Trader | 109 | 4.47 | 67/109 (61%) | 3.27 | 4.28 | 0.73 | 1.28 | 3 (2-5) | 158/185 (85%) | 0/185 (0%) | 0.54 | 0.00 |
| top: EMPEROR Tung | 93 | 3.92 | 32/93 (34%) | 1.13 | 2.12 | 0.29 | 0.48 | 5 (3-10) | 81/85 (95%) | 2/85 (2%) | 0.22 | 0.04 |
| top: Coreflood | 57 | 4.23 | 31/57 (54%) | 2.07 | 3.84 | 0.49 | 1.07 | 6 (3-8) | 80/91 (88%) | 0/91 (0%) | 0.08 | 0.00 |
| top: Cookie SE | 54 | 5.31 | 39/54 (72%) | 2.61 | 3.98 | 0.49 | 1.15 | 4 (2-6) | 80/91 (88%) | 0/91 (0%) | 0.69 | 0.01 |
| top: AlphaDuck | 49 | 4.82 | 26/49 (53%) | 1.55 | 2.80 | 0.32 | 0.71 | 2 (2-3) | 59/61 (97%) | 0/61 (0%) | 0.12 | 0.01 |
| top: The Flotte Experience | 39 | 5.85 | 34/39 (87%) | 6.23 | 7.41 | 1.07 | 2.90 | 5 (3-6) | 106/124 (85%) | 0/124 (0%) | 0.07 | 0.00 |
| top: O(1) | 37 | 3.27 | 25/37 (68%) | 2.00 | 3.41 | 0.61 | 1.03 | 3 (2-6) | 58/61 (95%) | 0/61 (0%) | 0.57 | 0.00 |
| top: TF | 33 | 2.91 | 15/33 (45%) | 1.48 | 2.39 | 0.51 | 0.70 | 5 (3.2-7.8) | 37/38 (97%) | 3/38 (8%) | 0.52 | 0.03 |
| top: Erebus | 15 | 3.53 | 13/15 (87%) | 2.93 | 4.87 | 0.83 | 1.27 | 4 (2-9.5) | 25/27 (93%) | 0/27 (0%) | 0.36 | 0.00 |

note: Torsko is not in the top-10 pair rows. 'cuts' = belts killed by a spike that were on a live harvester -> core path the round before (spike_count.py live_line), the same event as a first or later cut here except that a cut by several belts counts each belt.


## (c) attack spikes at a conveyor (contact_at_birth, contact kind conveyor/splitter, born <= r150), by what became of them, per defender

The attacker's rows (topteam-count rows_a / rows_b) give the spike and what it killed; the defender's rows (arg11-count) tell whether the spike cut a live path (killers n_cut). non-oresund. 'neutralised' = the spike died before it killed anything.

| defender | sides | attack spikes on a chain belt <= r150 | per side | cut a live path | killed belts but no cut | killed nothing, spike died | killed nothing, spike stood to the end / unknown |
|---|---|---|---|---|---|---|---|
| us (v>=20, group a) | 154 | 544 | 3.53 | 166/544 (31%) | 369/544 (68%) | 5/544 (1%) | 4/544 (1%) |
| opponent defending vs us (group a) | 834 | 9 | 0.01 | 2/9 (22%) | 7/9 (78%) | 0/9 (0%) | 0/9 (0%) |
| top-vs-top, all | 912 | 1346 | 1.48 | 341/1346 (25%) | 957/1346 (71%) | 48/1346 (4%) | 0/1346 (0%) |
| top: we eat rocks | 310 | 452 | 1.46 | 90/452 (20%) | 338/452 (75%) | 24/452 (5%) | 0/452 (0%) |
| top: Pantheon | 116 | 80 | 0.69 | 4/80 (5%) | 76/80 (95%) | 0/80 (0%) | 0/80 (0%) |
| top: Merch Trader | 109 | 252 | 2.31 | 87/252 (35%) | 161/252 (64%) | 4/252 (2%) | 0/252 (0%) |
| top: EMPEROR Tung | 93 | 154 | 1.66 | 34/154 (22%) | 110/154 (71%) | 10/154 (6%) | 0/154 (0%) |
| top: Coreflood | 57 | 50 | 0.88 | 23/50 (46%) | 26/50 (52%) | 1/50 (2%) | 0/50 (0%) |
| top: Cookie SE | 54 | 92 | 1.70 | 27/92 (29%) | 65/92 (71%) | 0/92 (0%) | 0/92 (0%) |
| top: AlphaDuck | 49 | 84 | 1.71 | 19/84 (23%) | 63/84 (75%) | 2/84 (2%) | 0/84 (0%) |
| top: The Flotte Experience | 39 | 62 | 1.59 | 26/62 (42%) | 36/62 (58%) | 0/62 (0%) | 0/62 (0%) |
| top: O(1) | 37 | 38 | 1.03 | 14/38 (37%) | 17/38 (45%) | 7/38 (18%) | 0/38 (0%) |
| top: TF | 33 | 38 | 1.15 | 7/38 (18%) | 31/38 (82%) | 0/38 (0%) | 0/38 (0%) |
| top: Erebus | 15 | 44 | 2.93 | 10/44 (23%) | 34/44 (77%) | 0/44 (0%) | 0/44 (0%) |
