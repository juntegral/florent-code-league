$ python3 -I experiments/2026-11-27-arg11-material/count27.py > experiments/2026-11-27-arg11-material/count27.md

## games (7 per opponent; oresund is an economy map: no ring)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games | 7 | 7 | 7 | 7 | 7 | 35 |
| with_ring_start | 6 | 6 | 6 | 6 | 6 | 30 |
| with_ring_start_k1plus | 6 | 6 | 6 | 6 | 6 | 30 |
| with_mine_laid | 6 | 6 | 6 | 6 | 5 | 29 |
| with_rekill_open | 1 | 3 | 1 | 1 | 2 | 8 |
| with_wobble_harvester | 2 | 1 | 4 | 2 | 4 | 13 |
| with_ring_early_abandoned | 2 | 2 | 3 | 2 | 2 | 11 |

## counts (sums over the games)

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| end_done | 10 | 15 | 26 | 17 | 12 | 80 |
| end_fail | 0 | 1 | 0 | 0 | 0 | 1 |
| end_h_lost | 0 | 0 | 0 | 1 | 1 | 2 |
| end_nostand | 1 | 0 | 0 | 0 | 0 | 1 |
| end_open | 8 | 1 | 5 | 3 | 2 | 19 |
| end_spiked | 4 | 2 | 2 | 19 | 7 | 34 |
| end_task | 4 | 9 | 6 | 7 | 11 | 37 |
| end_ti | 7 | 8 | 11 | 15 | 10 | 51 |
| gun_blocked | 0 | 0 | 0 | 0 | 0 | 0 |
| harvester_with_2plus_ring_starts | 2 | 1 | 8 | 5 | 4 | 20 |
| harvester_with_2plus_ring_starts_k1plus | 2 | 1 | 5 | 5 | 4 | 17 |
| job_build | 27 | 42 | 68 | 86 | 43 | 266 |
| job_early | 14 | 16 | 21 | 16 | 18 | 85 |
| job_rounds | 104 | 108 | 219 | 227 | 405 | 1063 |
| job_wait | 0 | 0 | 0 | 0 | 1 | 1 |
| job_walk | 63 | 50 | 130 | 125 | 343 | 711 |
| m2_sight | 4 | 1 | 1 | 0 | 4 | 10 |
| m2_sight_early_h0_abandoned_40 | 2 | 0 | 0 | 0 | 0 | 2 |
| m2_sight_early_h0_followed_by_harvester_40 | 2 | 1 | 1 | 0 | 4 | 8 |
| m3_replan_k7 | 0 | 0 | 0 | 0 | 0 | 0 |
| mine_yield | 3 | 14 | 33 | 23 | 13 | 86 |
| mines_early | 14 | 16 | 21 | 16 | 18 | 85 |
| mines_laid | 34 | 47 | 75 | 73 | 51 | 280 |
| n2_loose | 0 | 2 | 1 | 0 | 0 | 3 |
| n3 | 0 | 2 | 2 | 0 | 0 | 4 |
| open_dead | 4 | 0 | 3 | 1 | 2 | 10 |
| open_game_end | 4 | 1 | 2 | 2 | 0 | 9 |
| ores_with_2plus_starts | 6 | 3 | 8 | 8 | 10 | 35 |
| pause_defend | 25 | 6 | 0 | 39 | 30 | 100 |
| pause_emergency | 132 | 0 | 0 | 51 | 11 | 194 |
| pause_ld | 193 | 103 | 184 | 231 | 435 | 1146 |
| pause_rounds | 350 | 109 | 184 | 321 | 476 | 1440 |
| rekill_open | 1 | 8 | 4 | 1 | 4 | 18 |
| rekill_skip_enemy_bld | 3 | 13 | 22 | 0 | 7 | 45 |
| rekill_skip_notclosed | 24 | 6 | 19 | 11 | 25 | 85 |
| rekill_skip_own_bld | 0 | 0 | 0 | 2 | 1 | 3 |
| rekill_skip_spike | 16 | 7 | 7 | 28 | 27 | 85 |
| rekill_skip_unseen | 45 | 28 | 52 | 42 | 50 | 217 |
| report_errors | 0 | 0 | 0 | 0 | 0 | 0 |
| ring_early_abandoned | 4 | 2 | 4 | 3 | 4 | 17 |
| ring_early_abandoned_end_done | 4 | 1 | 4 | 2 | 3 | 14 |
| ring_early_abandoned_end_task | 0 | 1 | 0 | 1 | 1 | 3 |
| ring_starts | 34 | 36 | 50 | 62 | 43 | 225 |
| ring_starts_k0 | 1 | 4 | 7 | 3 | 1 | 16 |
| ring_starts_k1plus | 33 | 32 | 43 | 59 | 42 | 209 |
| v3err | 0 | 0 | 0 | 0 | 0 | 0 |

## misfire detail (each should be empty)

- m1: 0 []
- m2_sight: 10 [('d330ff23_4', [(140, (24, 29), (25, 29)), (240, (24, 29), (25, 29))]), ('d330ff23_5', [(538, (22, 26), (21, 25)), (539, (20, 26), (21, 25))]), ('9b01ccd6_5', [(595, (24, 22), (25, 21))]), ('e54891ce_5', [(289, (10, 9), (9, 9))]), ('2e944f24_1', [(250, (22, 2), (22, 1)), (281, (22, 6), (23, 7))]), ('2e944f24_4', [(517, (4, 0), (5, 1)), (520, (5, 0), (5, 1))])]
- m2_knowledge_branch: 0 []
- m3_replan_k7: 0 []
- m3_buildfail_own_mine: 0 []
- e12_yield_unbuilt: 0 []
- m4: 0 []
- n1_strict: 0 []
- n1_loose: 0 []
- n2_strict: 0 []
- n2_loose: 3 []
- n3: 4 [('9b01ccd6_4', [(123, 124, (19, 19))]), ('9b01ccd6_5', [(348, 480, (25, 21))]), ('e54891ce_5', [(433, 435, (9, 5)), (917, 918, (5, 9))])]

## per game

| game | opponent | map | starts (k=0) | ends | mines (early) | job rounds | pause rounds | yield | rekill open | skip | early abandoned | wobble harvesters |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| d330ff23_1 | EMPEROR Tung | senja | 5 (0) | {'task': 1, 'ti': 1, 'done': 1, 'open': 2} | 3 (1) | 6 | 65 | 0 | 0 | {} | 0 | 0 |
| d330ff23_2 | EMPEROR Tung | oresund | 0 (0) | {} | 0 (0) | 0 | 0 | 0 | 0 | {} | 0 | 0 |
| d330ff23_3 | EMPEROR Tung | fano | 5 (0) | {'ti': 4, 'spiked': 1} | 4 (0) | 11 | 40 | 0 | 0 | {'unseen': 19, 'spike': 6, 'notclosed': 6, 'enemy_bld': 3} | 0 | 1 |
| d330ff23_4 | EMPEROR Tung | dovre | 10 (1) | {'done': 7, 'task': 1, 'spiked': 1, 'nostand': 1} | 11 (8) | 58 | 0 | 1 | 1 | {'spike': 7, 'unseen': 12, 'notclosed': 7} | 3 | 1 |
| d330ff23_5 | EMPEROR Tung | hallands | 9 (0) | {'spiked': 2, 'ti': 1, 'task': 2, 'open': 4} | 12 (3) | 21 | 107 | 2 | 0 | {'unseen': 13, 'spike': 2, 'notclosed': 11} | 0 | 0 |
| d330ff23_6 | EMPEROR Tung | tjorn | 2 (0) | {'done': 1, 'open': 1} | 1 (1) | 1 | 81 | 0 | 0 | {} | 1 | 0 |
| d330ff23_7 | EMPEROR Tung | heimaey | 3 (0) | {'done': 1, 'ti': 1, 'open': 1} | 3 (1) | 7 | 57 | 0 | 0 | {'spike': 1, 'unseen': 1} | 0 | 0 |
| 9b01ccd6_1 | Pantheon | senja | 9 (2) | {'done': 6, 'task': 1, 'ti': 1, 'open': 1} | 11 (3) | 24 | 12 | 3 | 3 | {'unseen': 5, 'notclosed': 3, 'enemy_bld': 2} | 0 | 0 |
| 9b01ccd6_2 | Pantheon | oresund | 0 (0) | {} | 0 (0) | 0 | 0 | 0 | 0 | {} | 0 | 0 |
| 9b01ccd6_3 | Pantheon | fano | 5 (0) | {'ti': 3, 'spiked': 2} | 7 (0) | 16 | 0 | 3 | 0 | {'unseen': 7, 'spike': 5, 'enemy_bld': 3, 'notclosed': 3} | 0 | 0 |
| 9b01ccd6_4 | Pantheon | dovre | 6 (1) | {'done': 5, 'task': 1} | 8 (6) | 21 | 0 | 0 | 2 | {'unseen': 3, 'enemy_bld': 2} | 1 | 0 |
| 9b01ccd6_5 | Pantheon | hallands | 8 (0) | {'fail': 1, 'done': 2, 'ti': 3, 'task': 2} | 13 (3) | 34 | 46 | 8 | 3 | {'unseen': 9, 'spike': 1, 'enemy_bld': 5} | 0 | 1 |
| 9b01ccd6_6 | Pantheon | tjorn | 2 (1) | {'done': 1, 'task': 1} | 2 (2) | 2 | 0 | 0 | 0 | {'unseen': 4, 'spike': 1, 'enemy_bld': 1} | 1 | 0 |
| 9b01ccd6_7 | Pantheon | heimaey | 6 (0) | {'done': 1, 'ti': 1, 'task': 4} | 6 (2) | 11 | 51 | 0 | 0 | {} | 0 | 0 |
| e54891ce_1 | Torsko | senja | 7 (0) | {'done': 4, 'ti': 1, 'task': 2} | 14 (3) | 28 | 0 | 7 | 0 | {} | 1 | 1 |
| e54891ce_2 | Torsko | oresund | 0 (0) | {} | 0 (0) | 0 | 0 | 0 | 0 | {} | 0 | 0 |
| e54891ce_3 | Torsko | fano | 4 (1) | {'done': 2, 'ti': 2} | 11 (3) | 19 | 0 | 4 | 0 | {} | 0 | 1 |
| e54891ce_4 | Torsko | dovre | 5 (0) | {'done': 4, 'task': 1} | 10 (5) | 60 | 0 | 0 | 0 | {} | 2 | 0 |
| e54891ce_5 | Torsko | hallands | 19 (1) | {'ti': 6, 'done': 7, 'spiked': 2, 'task': 1, 'open': 3} | 25 (8) | 84 | 142 | 12 | 4 | {'unseen': 52, 'spike': 7, 'notclosed': 19, 'enemy_bld': 22} | 0 | 4 |
| e54891ce_6 | Torsko | tjorn | 7 (4) | {'task': 1, 'done': 5, 'open': 1} | 7 (0) | 13 | 0 | 7 | 0 | {} | 0 | 2 |
| e54891ce_7 | Torsko | heimaey | 8 (1) | {'done': 4, 'ti': 2, 'open': 1, 'task': 1} | 8 (2) | 15 | 42 | 3 | 0 | {} | 1 | 0 |
| 6fb6ec3e_1 | Cookie SE | senja | 10 (0) | {'done': 1, 'ti': 5, 'task': 2, 'spiked': 1, 'open': 1} | 12 (3) | 45 | 60 | 3 | 0 | {'spike': 6, 'notclosed': 3, 'unseen': 8, 'own_bld': 1} | 0 | 0 |
| 6fb6ec3e_2 | Cookie SE | oresund | 0 (0) | {} | 0 (0) | 0 | 0 | 0 | 0 | {} | 0 | 0 |
| 6fb6ec3e_3 | Cookie SE | fano | 25 (1) | {'done': 2, 'ti': 3, 'h_lost': 1, 'spiked': 18, 'open': 1} | 11 (3) | 40 | 14 | 4 | 0 | {'unseen': 14, 'notclosed': 3, 'spike': 10, 'own_bld': 1} | 0 | 3 |
| 6fb6ec3e_4 | Cookie SE | dovre | 6 (1) | {'done': 5, 'task': 1} | 10 (5) | 60 | 0 | 0 | 1 | {'unseen': 1, 'spike': 1} | 2 | 0 |
| 6fb6ec3e_5 | Cookie SE | hallands | 10 (0) | {'ti': 5, 'done': 4, 'task': 1} | 30 (5) | 63 | 30 | 10 | 0 | {'unseen': 10, 'spike': 5, 'notclosed': 2} | 1 | 2 |
| 6fb6ec3e_6 | Cookie SE | tjorn | 5 (1) | {'done': 2, 'task': 2, 'ti': 1} | 4 (0) | 8 | 94 | 4 | 0 | {} | 0 | 0 |
| 6fb6ec3e_7 | Cookie SE | heimaey | 6 (0) | {'done': 3, 'task': 1, 'ti': 1, 'open': 1} | 6 (0) | 11 | 123 | 2 | 0 | {'unseen': 9, 'spike': 6, 'notclosed': 3} | 0 | 0 |
| 2e944f24_1 | Erebus | senja | 11 (0) | {'task': 4, 'spiked': 1, 'ti': 4, 'done': 1, 'open': 1} | 15 (4) | 143 | 160 | 5 | 2 | {'unseen': 14, 'spike': 6, 'notclosed': 11, 'enemy_bld': 1, 'own_bld': 1} | 0 | 1 |
| 2e944f24_2 | Erebus | oresund | 0 (0) | {} | 0 (0) | 0 | 0 | 0 | 0 | {} | 0 | 0 |
| 2e944f24_3 | Erebus | fano | 5 (0) | {'done': 1, 'spiked': 2, 'ti': 2} | 7 (2) | 15 | 18 | 1 | 0 | {'spike': 7, 'unseen': 8, 'notclosed': 3} | 0 | 1 |
| 2e944f24_4 | Erebus | dovre | 9 (0) | {'done': 5, 'task': 4} | 12 (7) | 213 | 33 | 0 | 2 | {'spike': 5, 'unseen': 11, 'notclosed': 3, 'enemy_bld': 1} | 3 | 1 |
| 2e944f24_5 | Erebus | hallands | 10 (0) | {'spiked': 2, 'task': 2, 'done': 3, 'ti': 1, 'open': 1, 'h_lost': 1} | 13 (5) | 23 | 169 | 6 | 0 | {'spike': 8, 'unseen': 16, 'notclosed': 6, 'enemy_bld': 1} | 1 | 1 |
| 2e944f24_6 | Erebus | tjorn | 2 (0) | {'ti': 1, 'spiked': 1} | 0 (0) | 1 | 0 | 0 | 0 | {} | 0 | 0 |
| 2e944f24_7 | Erebus | heimaey | 6 (1) | {'done': 2, 'ti': 2, 'task': 1, 'spiked': 1} | 4 (0) | 10 | 96 | 1 | 0 | {'spike': 1, 'enemy_bld': 4, 'notclosed': 2, 'unseen': 1} | 0 | 0 |
EXIT 0
