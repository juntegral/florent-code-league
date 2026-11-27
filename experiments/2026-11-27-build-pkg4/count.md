$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-build-pkg4/count4.py   (35 games)

## Identity

| check | count |
|---|---|
| S1 off = server (first divergence None, result and rounds same) | 35 / 35 |
| S1 baselog (+ LOG) = server | 35 / 35 |
| S2 K1 alone / S3 (k1b26log): r_div vs first `cover alert` | none 6, = first 24, after 5, violations 0 |
| S2 K2 alone (nok1log): r_div vs first `relink alert` | none 12, = first 19, after 4, violations 0 |
| S2 PKG4 (pkg4log): r_div vs the first K alert | none 5, = first 26, after 4, violations 0 |
| ON3: this tree's pkg3log = the PKG3 build's record run | 35 / 35 (old run missing 0) |
| ON3: pkg4on3log vs pkg3log, first divergence vs its first K alert | none 5, >= first 30, violations 0 |
| log copy = upload copy (pkg4log vs pkg4 on the counted puppet) | 35 / 35 |
| caught exceptions: V3ERR / report `errors` / K errors (all runs) | 0 / 0 / 0 |

## CPU (35 server games, --tle 10, local machine, our units)

| run | per-game p99 median | max p99 | max turn | core p99 max | core max | TLE |
|---|---|---|---|---|---|---|
| off (record) | 543 | 856 | 2491 | 865 | 2491 | 0 |
| pkg4 (counted) | 514 | 713 | 1845 | 713 | 1423 | 0 |
| pkg4on3log (counted) | 521 | 851 | 2929 | 1025 | 1828 | 0 |

## Smoke facts (counted PKG4 runs; 30 non-oresund games; no verdict)

| opponent | games | k1_mine150 | mines | k2_live150 | k2_alerts_live | k2_alerts_dead | k2_dead_volt | k2_first_dead | relink_build150 | relink_build | yield | after_ti_lt_hv | gun_blocked |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 6 | 5 | 34 | 3 | 12 | 9 | 2 | 2 | 15 | 16 | 2 | 0 | 0 |
| Pantheon | 6 | 6 | 36 | 2 | 2 | 11 | 5 | 3 | 4 | 7 | 4 | 0 | 0 |
| Torsko | 6 | 6 | 47 | 0 | 0 | 4 | 0 | 2 | 4 | 4 | 3 | 0 | 0 |
| Cookie | 6 | 5 | 35 | 2 | 10 | 6 | 1 | 2 | 12 | 12 | 5 | 0 | 0 |
| Erebus | 6 | 5 | 40 | 2 | 5 | 8 | 1 | 3 | 12 | 17 | 1 | 0 | 0 |
| **sum** | 30 | 27 | 192 | 9 | 29 | 38 | 9 | 12 | 47 | 56 | 15 | 0 | 0 |

- K1: games with a `cover mine` <= r150: 27 / 30 = 0.90 (band 49 / 60 = 0.82, 14.3)
- K2: games with a live-upstream `relink alert` <= r150: 9 / 30 = 0.30 (band 11 / 60 = 0.18, 12.9 K1 mine_any world)
- K2 alerts <= r150 with a dead upstream (조건 밖 켜짐), all tiles: 38; games whose first relink alert <= r150 has a dead upstream: 12 (prediction 12.5: about 2 in 60; > 4 = a build-fault candidate of G1)
- mines per game (all rounds): [1, 1, 2, 2, 3, 3, 4, 4, 4, 4, 4, 5, 5, 5, 6, 6, 6, 6, 7, 8, 8, 9, 10, 10, 10, 10, 11, 12, 12, 14]
- oresund K lines: 0 (must be 0)

DL reasons (all rounds, 30 games):

- cover end done: 191
- cover end spiked: 1
- cover end untarget: 35
- cover refuse nopath: 3
- cover refuse occupied: 8
- cover refuse spiked: 1
- cover refuse untarget: 1
- cover skip outranked: 9
- cover skip queue: 187
- cover skip refuse: 1
- cover skip spiked: 32
- cover skip ti: 24
- cover skip untarget: 56
- cover skip wait: 15
- cover wait st=defend: 9
- cover wait st=emergency: 2
- cover wait st=explore kw=bot: 1
- cover wait st=explore kw=ti: 1
- cover wait st=guard kw=bot: 4
- cover wait st=guard kw=ti: 1
- cover wait st=squad: 4
- cover wait st=task kw=bot: 2
- cover wait st=task kw=ti: 4
- relink end done: 130
- relink end gone: 163
- relink end occupied: 16
- relink refuse noharv: 3
- relink refuse nostand: 1
- relink refuse occupied: 3
- relink refuse spike: 5
- relink skip nofeed: 6
- relink skip occupied: 8
- relink skip outranked: 17
- relink skip refuse: 1
- relink skip spike: 170
- relink skip ti: 47
- relink wait st=defend: 6
- relink wait st=emergency: 4
- relink wait st=ld kw=ti: 3
- relink wait st=squad: 1
