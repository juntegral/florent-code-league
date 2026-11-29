$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-build-pkg3/count3.py

games 35 (refused 0, errors 0)

## S1 (bundle off = base26 = the server game)

- off (PKG3_BASE + MARK) record run = server game (no first divergence, same result and rounds): 35 / 35
- baselog (PKG3_BASE + MARK + LOG) record run, r_div None: 35 / 35
- plain upload copy (PKG3 + MARK) = log copy (PKG3 + MARK + LOG) on the counted run (no first divergence): 35 / 35

## S2 (one part alone = base until its first line) and S3 (C3 alone, no `lau known` = base all game)

| part | first line | games with the line | r_div None | r_div = first | r_div = first + k (k>0) | r_div before the first line (violation) | r_div with no line (violation) |
|---|---|---|---|---|---|---|---|
| C1 | `raid name` | 30 | 5 | 0 | 0 | 30 | 0 |
| C2 | `pass spike` | 25 | 10 | 25 | 0 | 0 | 0 |
| C3 | `lau known` | 12 | 23 | 5 | 7 | 0 | 0 |

violations: [('c1log', '1304b08d-a3df-4fdf-8f62-41285e54acec_game_1', 4, 5), ('c1log', '1304b08d-a3df-4fdf-8f62-41285e54acec_game_3', 175, 178), ('c1log', '1304b08d-a3df-4fdf-8f62-41285e54acec_game_4', 4, 5), ('c1log', '1304b08d-a3df-4fdf-8f62-41285e54acec_game_5', 3, 4), ('c1log', '1304b08d-a3df-4fdf-8f62-41285e54acec_game_6', 3, 4), ('c1log', '1304b08d-a3df-4fdf-8f62-41285e54acec_game_7', 4, 5), ('c1log', '539a6e1a-6e63-46ca-ac66-b7b7ade68051_game_1', 4, 5), ('c1log', '539a6e1a-6e63-46ca-ac66-b7b7ade68051_game_3', 31, 32), ('c1log', '539a6e1a-6e63-46ca-ac66-b7b7ade68051_game_4', 4, 5), ('c1log', '539a6e1a-6e63-46ca-ac66-b7b7ade68051_game_5', 3, 4), ('c1log', '539a6e1a-6e63-46ca-ac66-b7b7ade68051_game_6', 3, 4), ('c1log', '539a6e1a-6e63-46ca-ac66-b7b7ade68051_game_7', 4, 5), ('c1log', 'a5638776-a0d6-4c95-ae3c-d187431be2f1_game_1', 4, 5), ('c1log', 'a5638776-a0d6-4c95-ae3c-d187431be2f1_game_3', 33, 34), ('c1log', 'a5638776-a0d6-4c95-ae3c-d187431be2f1_game_4', 4, 5), ('c1log', 'a5638776-a0d6-4c95-ae3c-d187431be2f1_game_5', 3, 4), ('c1log', 'a5638776-a0d6-4c95-ae3c-d187431be2f1_game_6', 3, 4), ('c1log', 'a5638776-a0d6-4c95-ae3c-d187431be2f1_game_7', 4, 5), ('c1log', 'b2739e33-ea93-4391-b3bb-9e99a673a76c_game_1', 4, 5), ('c1log', 'b2739e33-ea93-4391-b3bb-9e99a673a76c_game_3', 36, 74), ('c1log', 'b2739e33-ea93-4391-b3bb-9e99a673a76c_game_4', 4, 5), ('c1log', 'b2739e33-ea93-4391-b3bb-9e99a673a76c_game_5', 3, 4), ('c1log', 'b2739e33-ea93-4391-b3bb-9e99a673a76c_game_6', 3, 4), ('c1log', 'b2739e33-ea93-4391-b3bb-9e99a673a76c_game_7', 4, 5), ('c1log', 'ee861731-a01d-44f7-a78b-f724e9a5d10d_game_1', 4, 5), ('c1log', 'ee861731-a01d-44f7-a78b-f724e9a5d10d_game_3', 97, 98), ('c1log', 'ee861731-a01d-44f7-a78b-f724e9a5d10d_game_4', 4, 5), ('c1log', 'ee861731-a01d-44f7-a78b-f724e9a5d10d_game_5', 3, 4), ('c1log', 'ee861731-a01d-44f7-a78b-f724e9a5d10d_game_6', 3, 4), ('c1log', 'ee861731-a01d-44f7-a78b-f724e9a5d10d_game_7', 4, 5)]
C1 (14.1): record runs with a store divergence 30; store divergence before the first `raid roam` / `raid name` 0; entity divergence before the first `raid name`: none

S3: games with no `lau known` in the C3-alone record run: 23; of them r_div None: 23; by opponent: {'Pantheon': 4, 'EMPEROR Tung': 6, 'Torsko': 3, 'Cookie SE': 7, 'Erebus': 3}
S3 Cookie SE window: 7 games, C3-alone `lau known` in 0, r_div None in 7

## caught exceptions (V3ERR lines / V3 `errors`, debug.report copies)

- baselog record: V3ERR 0, errors 0
- c1log record: V3ERR 0, errors 0
- c2log record: V3ERR 0, errors 0
- c3log record: V3ERR 0, errors 0
- pkg3log record: V3ERR 0, errors 0
- pkg3log counted (react) runs 30: V3ERR 0, errors 0; plain pkg3 V3ERR 0; off V3ERR 0

## CPU (our unit turns, --tle 10, local machine, two games at a time)

- off (server-game record run): per-game p99 median 546, max 920; per-game max median 988, max 4744; timed-out turns 0
- pkg3 upload copy (counted run): per-game p99 median 395, max 833; per-game max median 982, max 2421; timed-out turns 0

## smoke facts, PKG3, counted run (react puppet from r_div - 1)

| opponent | games | non-oresund | C1 name | C1 name <= r150 | C1 name round median | C1 first raid spike | C1 spike <= r150 | C2 pass spike | C2 pass spike <= r300 | C3 lau known | avoid | forced | stepoff | stand_drop | C3 avoid/stepoff/stand_drop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 7 | 6 | 6 | 6 | 5.0 | 4 | 4 | 6 | 5 | 2 | 1 | 0 | 0 | 2 | 2 |
| Pantheon | 7 | 6 | 6 | 6 | 5.0 | 5 | 4 | 5 | 4 | 1 | 0 | 0 | 1 | 0 | 1 |
| Torsko | 7 | 6 | 6 | 6 | 5.0 | 6 | 6 | 5 | 5 | 4 | 2 | 0 | 0 | 1 | 3 |
| Cookie SE | 7 | 6 | 6 | 6 | 5.0 | 6 | 6 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 7 | 6 | 6 | 6 | 5.0 | 6 | 6 | 6 | 4 | 1 | 0 | 0 | 1 | 0 | 1 |
| all | 35 | 30 | 30 | 30 | 5.0 | 27 | 26 | 27 | 23 | 8 | 3 | 0 | 2 | 3 | 7 |

14.1 prediction: C1 name before r150 in >= 21 of 30. bands (12.8, 30 non-oresund games of the five pinned): C1 `raid name` >= 21, C2 `pass spike` (<= r300) >= 19, C3 avoid/stepoff/stand_drop >= 5

C1 reach (12.8): named 30, first raid spike 27 (0.90), name -> first spike median 44 rounds; ends {'end:hit': 3, 'stop:unnamed': 3, 'end:nocand': 20, 'closed:nocand': 20}; pause reasons (rounds where it changed) {'ti': 128, 'none': 137, 'stepoff': 1, 'defend': 12}
C1 name round per game: [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 32, 34, 74, 97, 101]; named through HB_ROAM (14.1, not R_IDLE): 30
C1 games with no name (opponent, map, last waitsum): []
C2 games with no pass spike: [('Pantheon', 'senja', '-', 'reach=179'), ('Torsko', 'heimaey', '-', 'reach=100'), ('Cookie S', 'hallands', '-', 'reach=22')]
lines with Ti after the spike below the harvester price: C1 (w4) 0, C2 (v5, + salvo) 0
C3 per game (non-oresund, lau known > 0): [('Pantheon', 'fano', {'known': 2, 'stepoff': 1}), ('EMPEROR ', 'senja', {'known': 4, 'refuse': 2, 'stand_drop': 1}), ('EMPEROR ', 'dovre', {'known': 4, 'avoid': 1, 'stand_drop': 3}), ('Torsko', 'senja', {'known': 5, 'avoid': 1, 'refuse': 2}), ('Torsko', 'fano', {'known': 14}), ('Torsko', 'tjorn', {'known': 6, 'avoid': 1}), ('Torsko', 'heimaey', {'known': 7, 'stand_drop': 3}), ('Erebus', 'fano', {'known': 3, 'stepoff': 1})]

## smoke facts, PKG3, record run (record puppet all game)

| opponent | games | non-oresund | C1 name | C1 name <= r150 | C1 name round median | C1 first raid spike | C1 spike <= r150 | C2 pass spike | C2 pass spike <= r300 | C3 lau known | avoid | forced | stepoff | stand_drop | C3 avoid/stepoff/stand_drop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 7 | 6 | 6 | 6 | 5.0 | 4 | 4 | 3 | 3 | 1 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 7 | 6 | 6 | 6 | 5.0 | 6 | 6 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Torsko | 7 | 6 | 6 | 6 | 5.0 | 6 | 6 | 4 | 4 | 4 | 2 | 0 | 0 | 0 | 2 |
| Cookie SE | 7 | 6 | 6 | 6 | 5.0 | 6 | 6 | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 7 | 6 | 6 | 6 | 5.0 | 4 | 4 | 3 | 3 | 1 | 0 | 0 | 1 | 0 | 1 |
| all | 35 | 30 | 30 | 30 | 5.0 | 26 | 26 | 18 | 18 | 6 | 2 | 0 | 1 | 0 | 3 |

14.1 prediction: C1 name before r150 in >= 21 of 30. bands (12.8, 30 non-oresund games of the five pinned): C1 `raid name` >= 21, C2 `pass spike` (<= r300) >= 19, C3 avoid/stepoff/stand_drop >= 5

C1 reach (12.8): named 30, first raid spike 26 (0.87), name -> first spike median 43.5 rounds; ends {'end:nocand': 14, 'closed:nocand': 14, 'end:nopath': 1, 'closed:nopath': 1}; pause reasons (rounds where it changed) {'ti': 58, 'defend': 7, 'none': 57}
C1 name round per game: [4, 4, 4, 4, 4, 4, 4, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 32, 34, 74, 76, 110]; named through HB_ROAM (14.1, not R_IDLE): 30
C1 games with no name (opponent, map, last waitsum): []
C2 games with no pass spike: [('Pantheon', 'senja', '-', 'reach=0'), ('Pantheon', 'heimaey', '-', 'reach=35'), ('EMPEROR ', 'dovre', '-', 'reach=55'), ('EMPEROR ', 'hallands', '-', 'reach=25'), ('EMPEROR ', 'tjorn', 'skip', 'reach=104'), ('Torsko', 'dovre', '-', 'reach=33'), ('Torsko', 'heimaey', '-', 'reach=104'), ('Cookie S', 'dovre', 'skip', 'reach=78'), ('Cookie S', 'heimaey', 'skip', 'reach=24'), ('Erebus', 'senja', '-', 'reach=0'), ('Erebus', 'hallands', '-', 'reach=44'), ('Erebus', 'tjorn', '-', 'reach=0')]
lines with Ti after the spike below the harvester price: C1 (w4) 0, C2 (v5, + salvo) 0
C3 per game (non-oresund, lau known > 0): [('EMPEROR ', 'senja', {'known': 2}), ('Torsko', 'senja', {'known': 4, 'avoid': 1}), ('Torsko', 'fano', {'known': 13}), ('Torsko', 'tjorn', {'known': 6, 'avoid': 1}), ('Torsko', 'heimaey', {'known': 8}), ('Erebus', 'fano', {'known': 3, 'stepoff': 1})]
