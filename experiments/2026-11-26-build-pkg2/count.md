$ python3 -I experiments/2026-11-26-build-pkg2/count.py > experiments/2026-11-26-build-pkg2/count.md

## check 3 (first divergence PKG2 vs PKG2_BASE before the same puppet)

{'games': 35, 'rec_pkg2_first': 29, 'diverged': 30, 'r_part_eq_first_act': 27}
games where r_part is after the first acting line (the act changed nothing seen yet): [('1304b08d_5', 36, [35, 'ring job']), ('b2739e33_5', 36, [35, 'ring job']), ('ee861731_5', 36, [35, 'ring job'])]

## per game

| game | opponent | map | r_part | first DL pkg2 (any / act) | starts | ends | mines (early) | job rounds | pause rounds | yield | gun_blocked | rekill open | early abandoned | open at end | V3ERR / errors (arm; base) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1304b08d_1 | Pantheon | senja | 14 | [4, 'ring start'] / [14, 'ring mine'] | 8 | 8 | 18 (6) | 30 | 12 | 5 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| 1304b08d_2 | Pantheon | oresund | None | None / None | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| 1304b08d_3 | Pantheon | fano | 13 | [3, 'ring start'] / [13, 'ring mine'] | 5 | 5 | 8 (1) | 19 | 62 | 2 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| 1304b08d_4 | Pantheon | dovre | 2 | [1, 'ring start'] / [2, 'ring mine'] | 8 | 8 | 8 (6) | 21 | 190 | 0 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| 1304b08d_5 | Pantheon | hallands | 36 | [24, 'ring start'] / [35, 'ring job'] | 9 | 9 | 17 (5) | 42 | 105 | 11 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| 1304b08d_6 | Pantheon | tjorn | 129 | [32, 'ring start'] / [129, 'ring mine'] | 3 | 3 | 3 (3) | 6 | 21 | 1 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| 1304b08d_7 | Pantheon | heimaey | 15 | [2, 'ring start'] / [15, 'ring job'] | 6 | 6 | 4 (2) | 6 | 38 | 0 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| 539a6e1a_1 | EMPEROR Tung | senja | 26 | [4, 'ring start'] / [26, 'ring mine'] | 5 | 3 | 3 (1) | 6 | 117 | 0 | 0 | 0 | 0 | 2 | 0/0; 0/0 |
| 539a6e1a_2 | EMPEROR Tung | oresund | None | None / None | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| 539a6e1a_3 | EMPEROR Tung | fano | 14 | [3, 'ring start'] / [14, 'ring job'] | 5 | 5 | 4 (0) | 39 | 4 | 1 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| 539a6e1a_4 | EMPEROR Tung | dovre | 2 | [1, 'ring start'] / [2, 'ring mine'] | 6 | 6 | 8 (6) | 21 | 0 | 0 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| 539a6e1a_5 | EMPEROR Tung | hallands | 41 | [24, 'ring start'] / [41, 'ring mine'] | 9 | 8 | 22 (7) | 42 | 61 | 13 | 0 | 0 | 0 | 1 | 0/0; 0/0 |
| 539a6e1a_6 | EMPEROR Tung | tjorn | 63 | [62, 'ring start'] / [63, 'ring mine'] | 4 | 4 | 10 (3) | 29 | 40 | 5 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| 539a6e1a_7 | EMPEROR Tung | heimaey | 15 | [2, 'ring start'] / [15, 'ring job'] | 10 | 10 | 6 (2) | 21 | 148 | 0 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| a5638776_1 | Torsko | senja | 12 | [5, 'ring start'] / [12, 'ring mine'] | 7 | 7 | 14 (3) | 28 | 0 | 7 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| a5638776_2 | Torsko | oresund | None | None / None | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| a5638776_3 | Torsko | fano | 14 | [7, 'ring start'] / [14, 'ring job'] | 6 | 6 | 11 (3) | 22 | 13 | 6 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| a5638776_4 | Torsko | dovre | 2 | [1, 'ring start'] / [2, 'ring mine'] | 5 | 5 | 10 (5) | 60 | 0 | 0 | 0 | 0 | 2 | 0 | 0/0; 0/0 |
| a5638776_5 | Torsko | hallands | 14 | [14, 'ring mine'] / [14, 'ring mine'] | 15 | 15 | 25 (8) | 83 | 31 | 9 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| a5638776_6 | Torsko | tjorn | 53 | [24, 'ring start'] / [53, 'ring job'] | 4 | 4 | 4 (0) | 7 | 0 | 4 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| a5638776_7 | Torsko | heimaey | 15 | [2, 'ring start'] / [15, 'ring job'] | 9 | 8 | 9 (2) | 18 | 0 | 3 | 0 | 0 | 1 | 1 | 0/0; 0/0 |
| b2739e33_1 | Cookie SE | senja | 14 | [4, 'ring start'] / [14, 'ring mine'] | 8 | 8 | 11 (3) | 21 | 0 | 5 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| b2739e33_2 | Cookie SE | oresund | None | None / None | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| b2739e33_3 | Cookie SE | fano | 14 | [3, 'ring start'] / [14, 'ring job'] | 8 | 8 | 14 (3) | 45 | 97 | 6 | 0 | 1 | 0 | 0 | 0/0; 0/0 |
| b2739e33_4 | Cookie SE | dovre | 2 | [1, 'ring start'] / [2, 'ring mine'] | 6 | 6 | 8 (6) | 21 | 0 | 0 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| b2739e33_5 | Cookie SE | hallands | 36 | [24, 'ring start'] / [35, 'ring job'] | 7 | 7 | 28 (6) | 51 | 0 | 1 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| b2739e33_6 | Cookie SE | tjorn | 17 | [17, 'ring mine'] / [17, 'ring mine'] | 5 | 5 | 10 (9) | 13 | 31 | 0 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| b2739e33_7 | Cookie SE | heimaey | 15 | [2, 'ring start'] / [15, 'ring job'] | 7 | 6 | 3 (1) | 9 | 114 | 2 | 0 | 0 | 0 | 1 | 0/0; 0/0 |
| ee861731_1 | Erebus | senja | 14 | [4, 'ring start'] / [14, 'ring mine'] | 8 | 7 | 12 (3) | 45 | 0 | 4 | 0 | 0 | 0 | 1 | 0/0; 0/0 |
| ee861731_2 | Erebus | oresund | None | None / None | 0 | 0 | 0 (0) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| ee861731_3 | Erebus | fano | 10 | [3, 'ring start'] / [10, 'ring mine'] | 4 | 4 | 8 (3) | 22 | 123 | 2 | 0 | 0 | 0 | 0 | 0/0; 0/0 |
| ee861731_4 | Erebus | dovre | 2 | [1, 'ring start'] / [2, 'ring mine'] | 8 | 7 | 9 (7) | 22 | 20 | 2 | 0 | 0 | 2 | 1 | 0/0; 0/0 |
| ee861731_5 | Erebus | hallands | 36 | [24, 'ring start'] / [35, 'ring job'] | 10 | 9 | 14 (5) | 33 | 98 | 9 | 0 | 1 | 0 | 1 | 0/0; 0/0 |
| ee861731_6 | Erebus | tjorn | 89 | [24, 'ring start'] / [89, 'ring mine'] | 3 | 3 | 4 (2) | 7 | 46 | 2 | 0 | 0 | 1 | 0 | 0/0; 0/0 |
| ee861731_7 | Erebus | heimaey | 15 | [2, 'ring start'] / [15, 'ring job'] | 10 | 9 | 2 (0) | 11 | 260 | 0 | 0 | 0 | 0 | 1 | 0/0; 0/0 |

## totals

{'starts': 208, 'ends': 199, 'mines': 307, 'early': 111, 'job': 800, 'pause': 1631, 'yield': 100, 'gun': 0, 'open': 2, 'early_abandoned': 14, 'open_at_end': 9, 'v3err': 0, 'rep_err': 0, 'v3err_base': 0, 'rep_err_base': 0, 'games_with_ring': 30, 'open_game_end': 8, 'games_with_open': 2, 'open_dead': 1}
ring ends by reason: {'done': 90, 'ti': 65, 'task': 38, 'fail': 3, 'spiked': 2, 'nostand': 1}
job rounds by kind: {'early': 111, 'build': 275, 'walk': 414}
pause rounds by branch: {'defend': 298, 'ld': 1082, 'emergency': 251}
rekill skip lines by reason: {'unseen': 24, 'enemy_bld': 3, 'spike': 7, 'notclosed': 13}
ring starts on one ore more than once (a task given again after its ring ended; 7.1 흔들림): {'ores_with_2plus_starts': 33, 'extra_starts': 40}

## misfires (each must be 0; m2_unseen is the knowledge branch, counted apart)

- m1: 0 
- m2: 0 
- m2_unseen: 0 
- m3_replan_k7: 0 
- m3_buildfail_own_mine: 0 
- e12_yield_unbuilt: 0 
- m4: 0 
- n1_strict: 0 
- n1_loose: 0 
- n2_strict: 0 
- n2_loose: 0 
- n3: 0 
EXIT 0
