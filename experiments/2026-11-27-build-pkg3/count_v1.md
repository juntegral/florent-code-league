$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-build-pkg3/count3.py

games 35 (refused 0, errors 0)

## S1 (bundle off = base26 = the server game)

- off (PKG3_BASE + MARK) record run = server game (no first divergence, same result and rounds): 35 / 35
- baselog (PKG3_BASE + MARK + LOG) record run, r_div None: 35 / 35
- plain upload copy (PKG3 + MARK) = log copy (PKG3 + MARK + LOG) on the counted run (no first divergence): 35 / 35

## S2 (one part alone = base until its first line) and S3 (C3 alone, no `lau known` = base all game)

| part | first line | games with the line | r_div None | r_div = first | r_div = first + k (k>0) | r_div before the first line (violation) | r_div with no line (violation) |
|---|---|---|---|---|---|---|---|
| C1 | `raid name` | 15 | 20 | 15 | 0 | 0 | 0 |
| C2 | `pass spike` | 25 | 10 | 25 | 0 | 0 | 0 |
| C3 | `lau known` | 12 | 23 | 5 | 7 | 0 | 0 |

violations: none

S3: games with no `lau known` in the C3-alone record run: 23; of them r_div None: 23; by opponent: {'Pantheon': 4, 'EMPEROR Tung': 6, 'Torsko': 3, 'Cookie SE': 7, 'Erebus': 3}
S3 Cookie SE window: 7 games, C3-alone `lau known` in 0, r_div None in 7

## caught exceptions (V3ERR lines / V3 `errors`, debug.report copies)

- baselog record: V3ERR 0, errors 0
- c1log record: V3ERR 0, errors 0
- c2log record: V3ERR 0, errors 0
- c3log record: V3ERR 0, errors 0
- pkg3log record: V3ERR 0, errors 0
- pkg3log counted (react) runs 26: V3ERR 0, errors 0; plain pkg3 V3ERR 0; off V3ERR 0

## CPU (our unit turns, --tle 10, local machine, two games at a time)

- off (server-game record run): per-game p99 median 567, max 913; per-game max median 1040, max 2448; timed-out turns 0
- pkg3 upload copy (counted run): per-game p99 median 507, max 845; per-game max median 1057, max 2710; timed-out turns 0

## smoke facts, PKG3, counted run (react puppet from r_div - 1)

| opponent | games | non-oresund | C1 name | C1 first raid spike | C1 spike <= r150 | C2 pass spike | C2 pass spike <= r300 | C3 lau known | avoid | forced | stepoff | stand_drop | C3 avoid/stepoff/stand_drop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 7 | 6 | 4 | 2 | 0 | 3 | 3 | 1 | 1 | 0 | 0 | 1 | 1 |
| Pantheon | 7 | 6 | 5 | 4 | 1 | 5 | 4 | 1 | 0 | 0 | 1 | 1 | 1 |
| Torsko | 7 | 6 | 2 | 2 | 1 | 6 | 6 | 4 | 2 | 1 | 0 | 3 | 4 |
| Cookie SE | 7 | 6 | 3 | 1 | 0 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 7 | 6 | 4 | 4 | 0 | 5 | 5 | 3 | 0 | 1 | 2 | 0 | 2 |
| all | 35 | 30 | 18 | 13 | 2 | 25 | 24 | 9 | 3 | 2 | 3 | 5 | 8 |

bands (12.8, 30 non-oresund games of the five pinned): C1 `raid name` >= 21, C2 `pass spike` (<= r300) >= 19, C3 avoid/stepoff/stand_drop >= 5

C1 reach (12.8): named 18, first raid spike 13 (0.72), name -> first spike median 44 rounds; ends {'end:nocand': 9, 'closed:nocand': 9, 'end:nopath': 2, 'closed:nopath': 2, 'end:dead': 1}; pause reasons (rounds where it changed) {'ti': 104, 'none': 101, 'stepoff': 1, 'defend': 2}
C1 name round per game: [74, 122, 124, 133, 143, 146, 152, 182, 221, 236, 248, 292, 358, 407, 431, 527, 563, 790]
C1 games with no name (opponent, map, last waitsum): [('Pantheon', 'senja', 'u2 18,21 noidle=100 hit=17 noenemy=0'), ('EMPEROR ', 'senja', 'u2 18,21 noidle=100 hit=45 noenemy=0'), ('EMPEROR ', 'heimaey', 'u2 21,13 noidle=100 hit=0 noenemy=0'), ('Torsko', 'senja', 'u1 18,3 noidle=100 hit=0 noenemy=0'), ('Torsko', 'dovre', 'u1 2,2 noidle=400 hit=0 noenemy=0'), ('Torsko', 'tjorn', 'u1 3,13 noidle=100 hit=0 noenemy=0'), ('Torsko', 'heimaey', 'u1 3,5 noidle=100 hit=0 noenemy=0'), ('Cookie S', 'senja', 'u2 18,21 noidle=200 hit=23 noenemy=0'), ('Cookie S', 'hallands', 'u2 28,28 noidle=200 hit=0 noenemy=0'), ('Cookie S', 'heimaey', 'u2 21,13 noidle=1000 hit=48 noenemy=0'), ('Erebus', 'senja', 'u2 18,21 noidle=300 hit=7 noenemy=0'), ('Erebus', 'heimaey', 'u2 21,13 noidle=100 hit=0 noenemy=0')]
C2 games with no pass spike: [('Pantheon', 'senja', 'skip', 'reach=239'), ('EMPEROR ', 'senja', '-', 'reach=0'), ('EMPEROR ', 'hallands', '-', 'reach=16'), ('EMPEROR ', 'heimaey', '-', 'reach=11'), ('Erebus', 'heimaey', '-', 'reach=16')]
lines with Ti after the spike below the harvester price: C1 (w4) 0, C2 (v5, + salvo) 0
C3 per game (non-oresund, lau known > 0): [('Pantheon', 'fano', {'known': 5, 'stepoff': 1, 'stand_drop': 3}), ('EMPEROR ', 'dovre', {'known': 7, 'avoid': 2, 'stand_drop': 1}), ('Torsko', 'senja', {'known': 4, 'stand_drop': 2}), ('Torsko', 'fano', {'known': 13, 'avoid': 2, 'stand_drop': 2}), ('Torsko', 'tjorn', {'known': 7, 'avoid': 2, 'forced': 1}), ('Torsko', 'heimaey', {'known': 13, 'stand_drop': 1}), ('Erebus', 'fano', {'known': 3, 'stepoff': 1}), ('Erebus', 'dovre', {'known': 1}), ('Erebus', 'hallands', {'known': 6, 'forced': 2, 'stepoff': 2, 'noexit': 2})]

## smoke facts, PKG3, record run (record puppet all game)

| opponent | games | non-oresund | C1 name | C1 first raid spike | C1 spike <= r150 | C2 pass spike | C2 pass spike <= r300 | C3 lau known | avoid | forced | stepoff | stand_drop | C3 avoid/stepoff/stand_drop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 7 | 6 | 3 | 1 | 1 | 3 | 3 | 1 | 1 | 0 | 0 | 1 | 1 |
| Pantheon | 7 | 6 | 5 | 4 | 1 | 5 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| Torsko | 7 | 6 | 1 | 0 | 0 | 6 | 6 | 4 | 2 | 1 | 1 | 1 | 2 |
| Cookie SE | 7 | 6 | 3 | 3 | 1 | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 7 | 6 | 5 | 3 | 0 | 5 | 5 | 4 | 1 | 1 | 2 | 0 | 3 |
| all | 35 | 30 | 17 | 11 | 3 | 25 | 24 | 9 | 4 | 2 | 3 | 2 | 6 |

bands (12.8, 30 non-oresund games of the five pinned): C1 `raid name` >= 21, C2 `pass spike` (<= r300) >= 19, C3 avoid/stepoff/stand_drop >= 5

C1 reach (12.8): named 17, first raid spike 11 (0.65), name -> first spike median 27 rounds; ends {'end:nocand': 8, 'closed:nocand': 8, 'end:nopath': 1, 'closed:nopath': 1}; pause reasons (rounds where it changed) {'ti': 83, 'none': 79}
C1 name round per game: [83, 85, 95, 107, 124, 133, 176, 188, 231, 236, 277, 292, 343, 359, 370, 447, 790]
C1 games with no name (opponent, map, last waitsum): [('Pantheon', 'senja', 'u2 18,21 noidle=100 hit=17 noenemy=0'), ('EMPEROR ', 'senja', 'u2 18,21 noidle=100 hit=45 noenemy=0'), ('EMPEROR ', 'dovre', 'u2 27,27 noidle=500 hit=0 noenemy=0'), ('EMPEROR ', 'heimaey', 'u2 21,13 noidle=100 hit=0 noenemy=0'), ('Torsko', 'senja', 'u1 18,3 noidle=100 hit=0 noenemy=0'), ('Torsko', 'dovre', 'u1 2,2 noidle=400 hit=0 noenemy=0'), ('Torsko', 'hallands', 'u1 1,1 noidle=200 hit=0 noenemy=0'), ('Torsko', 'tjorn', 'u1 3,13 noidle=100 hit=0 noenemy=0'), ('Torsko', 'heimaey', 'u1 3,5 noidle=100 hit=0 noenemy=0'), ('Cookie S', 'dovre', 'u2 27,27 noidle=300 hit=0 noenemy=0'), ('Cookie S', 'hallands', 'u2 28,28 noidle=200 hit=0 noenemy=0'), ('Cookie S', 'heimaey', 'u2 21,13 noidle=300 hit=24 noenemy=0'), ('Erebus', 'heimaey', 'u2 21,13 noidle=100 hit=0 noenemy=0')]
C2 games with no pass spike: [('Pantheon', 'senja', 'skip', 'reach=239'), ('EMPEROR ', 'senja', '-', 'reach=0'), ('EMPEROR ', 'hallands', '-', 'reach=16'), ('EMPEROR ', 'heimaey', '-', 'reach=11'), ('Erebus', 'heimaey', '-', 'reach=16')]
lines with Ti after the spike below the harvester price: C1 (w4) 0, C2 (v5, + salvo) 0
C3 per game (non-oresund, lau known > 0): [('EMPEROR ', 'dovre', {'known': 5, 'avoid': 2, 'stand_drop': 5}), ('Torsko', 'senja', {'known': 1}), ('Torsko', 'fano', {'known': 10, 'avoid': 1}), ('Torsko', 'tjorn', {'known': 12, 'avoid': 2, 'forced': 9, 'stepoff': 8, 'stand_drop': 2}), ('Torsko', 'heimaey', {'known': 6}), ('Erebus', 'fano', {'known': 3, 'stepoff': 1}), ('Erebus', 'dovre', {'known': 4, 'avoid': 4, 'refuse': 3}), ('Erebus', 'hallands', {'known': 2, 'forced': 2, 'stepoff': 1, 'noexit': 2}), ('Erebus', 'tjorn', {'known': 2})]
