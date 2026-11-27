# 논증 13 서버 판 자료 (묶음 4 "코어 입구 지킴", PKG4 = v29)

2026-11-27. 기계 일(Sonnet), **사실과 수만** 적는다. 적중·빗나감·넣음의 판정은 하지 않았다(메인 세션 몫). `bots/`, 서버, 티켓, 활성 판(v30)은 건드리지 않았다. 규칙은 `docs/selection-argument-13.md` §7을 §12, §13, §14가 고친 대로(뒤 절이 이김)다. 문서는 한국어, 식별자·명령은 영어. 실패한 명령(`EXIT n`) 0건. 명령 줄은 각 `*_log.txt`·`tables13.md`와 스크립트 머리말에 있다. 표의 영어 머리말·항목은 도구가 찍은 그대로다.

## 0. 표본과 방법

- **PKG4 서버 판(v29)**: `ops/challenges.jsonl`의 `our_version_at_send` 29인 티켓 열 장(고정 다섯 상대 × 둘, 판 70). 올림 폴더 `pkg4`는 `experiments/2026-11-27-build-pkg4/mkup.py`로 코드 4412e24에서 다시 만들어 해시가 **643c39ad7441aeeb**로 맞음을 확인했다(`mkup13_log.txt`; off `efaa2db955d6a492`). 상대 하나마다 비-oresund 12판, oresund 2판. **비-oresund 60판**이 띠의 분모다.
- **신선한 채점 표본(§14.4)**: 그 절이 닫은 v20 dissect 티켓 8장(Pantheon 둘, EMPEROR 둘, Cookie SE 둘, Erebus 하나, Torsko 하나, 판 56)이다. 포함 조건(끝난 판, 읽을 수 있는 맵, `tools/replay/holdout.py` 두 팀 id, 로컬 다시 두기가 서버 판과 같음)을 56판 모두 지났다. K1 셈은 oresund를 뺀 48판이다. v20 holdn 창은 보내기 전 멈춤 틀이라 채점에 쓰지 않았고, R1의 바탕 서술에만 썼다.
- **안전**: 채점 맵 다섯과 판정 맵 셋(lofoten, samso, inari)은 열지도 돌리지도 해독하지도 않았다. `common13.py`가 맵을 단정하고(`SEEN_FORBID`) 두 팀 id로 거름을 지난다(따로 둔 판 0, 금지 맵 0, `dl13_log.txt`). `match_info` 내용은 출력하지 않았다(mapSeed는 프로그램 안에서만 읽음). 리플레이와 실행 산출물은 레포 밖 스크래치(`$FLORENT_SCRATCH`, 그 옆 `arg13mat/`)에 있고, 레포에는 JSON·로그·표만 있다. 게임 프로세스는 동시에 4개 이하.
- **같은 인형 앞**: 서버 판의 상대 기록 인형(record), 서버 자리와 mapSeed, `--tle 10`. 반사실 쌍은 두 팔의 기록 판이 서버 판과 처음 갈린 라운드 가운데 이른 쪽 − 1부터 둘 다 react 인형이다(`PUPPET_REACT_FROM`).
- **DL 줄**은 서버 리플레이에 없다(R-REP-01). 그래서 서버 판을 로컬로 다시 둔 로그 사본(`pkg4log`)에서 읽는다. 70판 모두 그 다시 두기가 서버 판과 같아서(1절) 그 DL이 서버 판의 DL이다.
- **새 폴더**(낡은 폴더는 안 고침): `common13.py`, `dl13.py`, `mkup13_log.txt`(= build-pkg4 `mkup.py` 사용), `run13.py`(다시 두기), `rerun_log13.py`, `ident13.py`, `lib13.py`(참값), `game13.py`(판마다 사실), `cf13.py`(K2 반사실, 해로움), `pre13.py`(= build-pkg4 `pre4.py`를 신선한 표본에 맞춘 사본), `lever13.py`, `sum13.py`(표), `readme13.py`. 반복해 읽는 기존 라이브러리: `experiments/2026-11-27-arg13-count/`(cover13, policy13), `experiments/2026-11-27-arg13-fix/`(fix13), `experiments/2026-11-27-cut-count/`(cutlib).

## 한눈에 (상대별, 사실만)

| 항목 | EMPEROR | Pantheon | Torsko | Cookie | Erebus | 합 |
|---|---|---|---|---|---|---|
| K1 켜짐: `cover mine` ≤ r150가 있는 판 (비-oresund 60판, 띠 ≥ 49) | 12 | 9 | 12 | 12 | 6 | 51 |
| K2 켜짐: 산 위쪽 `relink alert` ≤ r150가 있는 판 (띠 ≥ 11) | 4 | 5 | 2 | 4 | 6 | 21 |
| K1 m1 (덮을 칸 아닌 칸의 지뢰 / 지뢰 전체) | 3 / 49 | 4 / 50 | 5 / 90 | 7 / 69 | 9 / 68 | 28 / 326 |
| K1 m2 / m4 / m5 (코어 시야 안 가시), oresund 줄(m3·w4) | 0 / 0 / 0, 0 | 0 / 0 / 0, 0 | 0 / 0 / 0, 0 | 0 / 0 / 0, 0 | 0 / 0 / 0, 0 | 0 / 0 / 0, 0 |
| K2 w1 / w2 / w3 (잘못 켜짐) | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| K2 조건 밖 켜짐: 죽은 위쪽 경보 칸 (≤ r150, 칸마다 첫 경보) | 28 | 9 | 6 | 27 | 41 | 111 |
| K2: 판의 첫 경보(≤ r150)가 죽은 위쪽인 판 (그 판의 첫 경보가 산 위쪽인 판은 표 2a 아래 줄) | 4 | 2 | 2 | 4 | 7 | 19 |
| (ㄱ) 신선한 v20 판(48판): 가를 가시가 있는 판 / 적중 사실 | 10 / 3 | 2 / 0 | 3 / 2 | 5 / 2 | 4 / 4 | 24 / 11 |
| (ㄱ) 설명되지 않은 빗나감 (U_*) | 0 | 0 | 1 | 0 | 0 | 1 |
| (ㄴ) 서버 판: n1(지우고 놓음) + n5(옮겨 끊음) 장면 | 12 | 0 | 1 | 1 | 0 | 14 |
| (ㄴ) 서버 판: K1 지뢰가 적 빌더를 죽인 판 (R-MIN-08) | 1 | 0 | 8 | 9 | 6 | 24 |
| K2 같은 판 반사실: 산 위쪽 첫 장면 / 적중 사실 / 구분 안 됨 / 빗나감 | 4 / 2 / 2 / 0 | 5 / 1 / 1 / 3 | 2 / 0 / 0 / 2 | 4 / 0 / 2 / 2 | 6 / 0 / 0 / 6 | 21 / 3 / 5 / 13 |
| K1 해로움 칸(7.5): 해로움 판 / 갈림이 있는 판 | 1 / 12 | 1 / 12 | 0 / 12 | 4 / 12 | 4 / 8 | 10 / 56 |
| K2 해로움 칸: 해로움 판 / 갈림이 있는 판 | 0 / 6 | 0 / 7 | 0 / 5 | 3 / 8 | 2 / 12 | 5 / 38 |

(칸 안의 `a / b`는 표 머리말의 순서. 띠와 문턱은 논증의 글 그대로이고, 이 표는 그것과 견주어 판정하지 않는다.)

## 1. 동일성 (항목 1)

올림 폴더(pkg4)와 v20 = base26(off)을 서버 자리·mapSeed·상대 기록 인형으로 다시 돌려 서버 리플레이와 견줬다(`run13.py`, `ident13_log.txt`, `runs_v29/`, `runs_fresh/`).


### v29: 70 games listed, runs recorded 70, errors 0, held-out 0, forbidden-map 0

| group | games | first run: first divergence none | reruns needed | final: none | result and rounds same | log copy = server | log copy = pkg4 run | log copy first run diverged (then identical on rerun) | timed-out turns | V3ERR lines | per-game p99 us median | p99 max | single turn max us |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 70 | 70 | 0 | 70 | 70 | 70 | 70 | 1 | 0 | 0 | 604.5 | 1018 | 2198 |
| EMPEROR Tung | 14 | 14 | 0 | 14 | 14 | 14 | 14 | 0 | 0 | 0 | 603.0 | 1018 | 1731 |
| Pantheon | 14 | 14 | 0 | 14 | 14 | 14 | 14 | 0 | 0 | 0 | 616.5 | 840 | 2183 |
| Torsko | 14 | 14 | 0 | 14 | 14 | 14 | 14 | 0 | 0 | 0 | 668.5 | 887 | 1868 |
| Cookie SE | 14 | 14 | 0 | 14 | 14 | 14 | 14 | 1 | 0 | 0 | 648.5 | 803 | 1404 |
| Erebus | 14 | 14 | 0 | 14 | 14 | 14 | 14 | 0 | 0 | 0 | 584.5 | 703 | 2198 |

games with a divergence in the final run: 0 []

per ticket (match id prefix): games, identity none
| ticket | opponent | games | identity none |
|---|---|---|---|
| 791826a9 | Cookie SE | 7 | 7 |
| a789d8f1 | Cookie SE | 7 | 7 |
| 269dc43e | EMPEROR Tung | 7 | 7 |
| b8fb2a94 | EMPEROR Tung | 7 | 7 |
| 90b52915 | Erebus | 7 | 7 |
| 950ad9ac | Erebus | 7 | 7 |
| 0a36f020 | Pantheon | 7 | 7 |
| 280202d3 | Pantheon | 7 | 7 |
| 90f66f93 | Torsko | 7 | 7 |
| 9d60371b | Torsko | 7 | 7 |

### fresh: 56 games listed, runs recorded 56, errors 0, held-out 0, forbidden-map 0

| group | games | first run: first divergence none | reruns needed | final: none | result and rounds same | baselog (+LOG) = server | - | - | timed-out turns | V3ERR lines | per-game p99 us median | p99 max | single turn max us |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 56 | 56 | 0 | 56 | 56 | 56 | - | - | 0 | 0 | 545.0 | 835 | 2092 |
| EMPEROR Tung | 14 | 14 | 0 | 14 | 14 | 14 | - | - | 0 | 0 | 514.0 | 835 | 2092 |
| Pantheon | 14 | 14 | 0 | 14 | 14 | 14 | - | - | 0 | 0 | 588.5 | 767 | 1827 |
| Torsko | 7 | 7 | 0 | 7 | 7 | 7 | - | - | 0 | 0 | 596 | 623 | 1900 |
| Cookie SE | 14 | 14 | 0 | 14 | 14 | 14 | - | - | 0 | 0 | 545.0 | 786 | 2027 |
| Erebus | 7 | 7 | 0 | 7 | 7 | 7 | - | - | 0 | 0 | 519 | 627 | 1221 |

games with a divergence in the final run: 0 []

per ticket (match id prefix): games, identity none
| ticket | opponent | games | identity none |
|---|---|---|---|
| 262544b2 | Cookie SE | 7 | 7 |
| 72d8c19f | Cookie SE | 7 | 7 |
| c3c5a9ab | EMPEROR Tung | 7 | 7 |
| ea974095 | EMPEROR Tung | 7 | 7 |
| bb152508 | Erebus | 7 | 7 |
| 2e768752 | Pantheon | 7 | 7 |
| 4c5a9596 | Pantheon | 7 | 7 |
| 79374a83 | Torsko | 7 | 7 |



- v29: 70판 모두 첫 실행에서 첫 갈림 없음, 결과·라운드 같음, 시간 끊김 0, V3ERR 0. 로그 사본(pkg4log)은 70판 가운데 69판이 첫 실행에서 서버 판과 같았고 1판(Cookie SE 티켓 791826a9 게임 1, senja)은 라운드 26에서 갈렸다. 같은 사본을 두 번 더 돌리면 둘 다 서버 판과 같아서(`rerun_log13_log.txt`) 부하에 따른 비결정(로그 사본의 시간 점검)으로 읽고, 같은 쪽 하나를 그 판의 로그 사본 기록으로 썼다. 그 판의 K2 반사실 쌍은 고친 갈림(없음)으로 다시 두었다(`run13_v29_fix_log.txt`). 첫 실행의 갈림은 `runs_v29/<gid>.json`의 `first_run_divergence_vs_server`에 남아 있다.
- 신선한 표본(56판): off(= v20이 둔 base26 + MARK)가 56판 모두 서버 판과 같음. 포함 조건 통과 56/56.

## 2. 맞게 켜졌나 (항목 2)

한 판 수는 비-oresund 60판 하나다(§12.9). 띠: K1 ≥ 49, K2 ≥ 11(K1 `"mine_any"` 세상).

### 2a. 띠와 켜짐 사실

games whose local re-run is not identical to the server game (DL lines not used for them): 0 []

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| games (non-oresund) | 12 | 12 | 12 | 12 | 12 | 60 |
| K1: games with a `cover mine` <= r150 (band >= 49 of 60) | 12 | 9 | 12 | 12 | 6 | 51 |
| K1: mines laid (all rounds) | 49 | 50 | 90 | 69 | 68 | 326 |
| K1: mines <= r150 | 46 | 47 | 86 | 57 | 43 | 279 |
| K1: first mine round (median) | 25.5 | 26 | 24.5 | 28.0 | 18.0 | 25 |
| K1: mine Ti engine price sum / game (median, <= r300) | 45.0 | 45.0 | 91.0 | 64.0 | 13.0 | 68.5 |
| K1: builder job-window rounds <= r150 per game (median) | 50.0 | 22.0 | 49.5 | 28.5 | 8.0 | 36.0 |
| K1: `heard m=` (walk from the builder to the tile, median over all heard lines) | 4.0 | 4 | 4.0 | 4 | 5 | 4 |
| K2: games with a live-upstream `relink alert` <= r150 (band >= 11 of 60) | 4 | 5 | 2 | 4 | 6 | 21 |
| K2: games with any `relink alert` <= r150 | 6 | 6 | 3 | 8 | 11 | 34 |
| K2: alert tiles <= r150 (first alert per tile): live upstream | 22 | 24 | 5 | 17 | 22 | 90 |
| K2: alert tiles <= r150: dead upstream (조건 밖 켜짐) | 28 | 9 | 6 | 27 | 41 | 111 |
| K2: dead-upstream alerts whose dead line ends in a voltium harvester | 4 | 1 | 0 | 5 | 10 | 20 |

the game's FIRST relink alert <= r150 (7.3 "판마다 첫"): EMPEROR 2 live / 4 dead; Pantheon 4 live / 2 dead; Torsko 1 live / 2 dead; Cookie 4 live / 4 dead; Erebus 4 live / 7 dead; all 15 live / 19 dead

### 2b. 잘못 켜짐 (지시: 0)

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| m1: mines not on a cover tile (d != 2 / in block / no delivering line beside in [r-8, r-1]) | 3 | 4 | 5 | 7 | 9 | 28 |
| m2: our task_drop on a standing K1 mine tile | 0 | 0 | 0 | 0 | 0 | 0 |
| m3: K lines on oresund (all 10 oresund games) | 0 | 0 | 0 | 0 | 0 | 0 |
| m4: `cover after` ti < hv | 0 | 0 | 0 | 0 | 0 | 0 |
| m5: a mine laid with an enemy spike beside it at r-1 (spike tile in core vision) | 0 | 0 | 0 | 0 | 0 | 0 |
| m5': the same with the spike tile outside the core vision | 0 | 0 | 0 | 0 | 0 | 0 |
| repeat: tiles mined twice or more (death cause of the earlier mine in the list below) | 2 | 1 | 12 | 8 | 15 | 38 |
| w1: relink alert with an enemy spike beside the tile at r-1 and the spike tile in core vision | 0 | 0 | 0 | 0 | 0 | 0 |
| w1': the same, spike tile outside the vision (앎 갈래) | 0 | 0 | 0 | 0 | 0 | 0 |
| w2: a building on the tile at r-1 | 0 | 0 | 0 | 0 | 0 | 0 |
| w3: a rebuilt conveyor's direction != the lost conveyor's (all `relink build` lines, each against the latest alert on its tile) | 0 | 0 | 0 | 0 | 0 | 0 |
| w3 compared (builds with a known lost direction) | 57 | 32 | 28 | 46 | 108 | 271 |
| w3 builds with no alert on the tile before them | 0 | 0 | 0 | 0 | 0 | 0 |
| w4: K2 lines on oresund | 0 | 0 | 0 | 0 | 0 | 0 |

### 2c. `skip why=` 값과 그 밖의 DL 까닭

| step | kind why | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all | listed? |
|---|---|---|---|---|---|---|---|---|
| end | cover dead  | 0 | 0 | 0 | 1 | 3 | 4 |  |
| end | cover done  | 2 | 0 | 1 | 3 | 2 | 8 |  |
| end | cover done enemy | 6 | 7 | 2 | 7 | 2 | 24 |  |
| end | cover done line | 0 | 1 | 2 | 0 | 4 | 7 |  |
| end | cover done mine | 48 | 49 | 85 | 65 | 67 | 314 |  |
| end | cover spiked  | 2 | 0 | 0 | 2 | 2 | 6 |  |
| end | cover untarget  | 19 | 14 | 15 | 42 | 8 | 98 |  |
| end | relink done  | 120 | 65 | 65 | 100 | 222 | 572 |  |
| end | relink gone  | 156 | 137 | 115 | 169 | 278 | 855 |  |
| end | relink occupied  | 8 | 40 | 10 | 19 | 27 | 104 |  |
| refuse | cover nopath | 0 | 1 | 4 | 0 | 0 | 5 |  |
| refuse | cover occupied | 6 | 5 | 4 | 7 | 5 | 27 |  |
| refuse | cover spiked | 2 | 0 | 0 | 1 | 2 | 5 |  |
| refuse | cover untarget | 2 | 0 | 0 | 0 | 0 | 2 |  |
| refuse | relink noharv | 8 | 0 | 10 | 1 | 0 | 19 |  |
| refuse | relink nopath | 0 | 1 | 4 | 0 | 1 | 6 |  |
| refuse | relink occupied | 0 | 8 | 2 | 0 | 10 | 20 |  |
| refuse | relink spike | 1 | 0 | 4 | 2 | 7 | 14 |  |
| skip | cover outranked | 0 | 10 | 5 | 7 | 9 | 31 | in the eight |
| skip | cover queue | 155 | 75 | 89 | 93 | 69 | 481 | in the eight |
| skip | cover refuse | 0 | 0 | 2 | 0 | 0 | 2 | in the eight |
| skip | cover spiked | 19 | 20 | 16 | 37 | 19 | 111 | in the eight |
| skip | cover ti | 12 | 17 | 2 | 8 | 18 | 57 | in the eight |
| skip | cover untarget | 108 | 34 | 19 | 42 | 18 | 221 | in the eight |
| skip | cover wait | 3 | 6 | 4 | 15 | 24 | 52 | in the eight |
| skip | relink nofeed | 0 | 7 | 3 | 0 | 6 | 16 | relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed) |
| skip | relink noidle | 0 | 0 | 0 | 0 | 1 | 1 | in the eight |
| skip | relink occupied | 11 | 5 | 5 | 4 | 11 | 36 | relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed) |
| skip | relink outranked | 34 | 8 | 21 | 20 | 30 | 113 | in the eight |
| skip | relink refuse | 4 | 0 | 3 | 0 | 0 | 7 | in the eight |
| skip | relink spike | 153 | 123 | 110 | 175 | 249 | 810 | relink list of 12.5 / 12.10 5 (vision, spike, occupied, nofeed) |
| skip | relink ti | 53 | 39 | 5 | 0 | 15 | 112 | in the eight |
| wait | cover st=defend | 22 | 8 | 3 | 17 | 5 | 55 |  |
| wait | cover st=emergency | 12 | 0 | 1 | 18 | 0 | 31 |  |
| wait | cover st=explore kw=bot | 2 | 1 | 2 | 1 | 2 | 8 |  |
| wait | cover st=explore kw=ti | 2 | 2 | 1 | 2 | 2 | 9 |  |
| wait | cover st=guard kw=bot | 0 | 0 | 0 | 1 | 0 | 1 |  |
| wait | cover st=squad | 0 | 1 | 4 | 1 | 0 | 6 |  |
| wait | cover st=task kw=bot | 2 | 0 | 2 | 1 | 2 | 7 |  |
| wait | cover st=task kw=ti | 3 | 1 | 1 | 3 | 8 | 16 |  |
| wait | relink st=defend | 2 | 9 | 2 | 13 | 25 | 51 |  |
| wait | relink st=emergency | 0 | 0 | 2 | 10 | 17 | 29 |  |
| wait | relink st=ld kw=ti | 0 | 2 | 0 | 0 | 0 | 2 |  |
| yield | cover task | 3 | 7 | 4 | 12 | 10 | 36 |  |

### 2d. K2 죽은 위쪽 경보(조건 밖 켜짐)와 다시 지은 Ti

| opponent | dead-upstream alert tiles | built | Ti spent (sum) | live-upstream alert tiles | built | Ti spent (sum) |
|---|---|---|---|---|---|---|
| EMPEROR | 28 | 26 | 224 | 22 | 22 | 158 |
| Pantheon | 9 | 4 | 27 | 24 | 17 | 153 |
| Torsko | 6 | 2 | 21 | 5 | 2 | 34 |
| Cookie | 27 | 24 | 204 | 17 | 14 | 98 |
| Erebus | 41 | 31 | 275 | 22 | 14 | 100 |
| all | 111 | 87 | 751 | 90 | 69 | 543 |

(판마다 줄은 `tables13.md` T2e, 잘못 켜짐 후보의 칸과 라운드는 T2b 아래 목록.)

## 3. K1, 막는 부품 (항목 3)

### 3a. (ㄱ) 신선한 v20 판의 기록 위에서 K1 켠 팔(PKG4_K1B26) 대 바탕(base26)

inclusion (finished, readable map, held-out filter pass, identity of the local re-run = server): ok: 56; scored frame = the identical, non-oresund games: 48

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 6 | 12 | 6 | 48 |
| dividing spike | 10 | 2 | 3 | 5 | 4 | 24 |
| no dividing spike | 2 | 10 | 3 | 7 | 2 | 24 |
| U_other_cut | 0 | 0 | 1 | 0 | 0 | 1 |
| a1 | 2 | 0 | 0 | 2 | 0 | 4 |
| a2 | 4 | 0 | 0 | 0 | 0 | 4 |
| a4 | 0 | 1 | 0 | 0 | 0 | 1 |
| hit | 3 | 0 | 2 | 2 | 4 | 11 |
| nt | 0 | 1 | 0 | 0 | 0 | 1 |
| q_queue | 1 | 0 | 0 | 1 | 0 | 2 |

classes: hit = no enemy spike on the tile in [r_p, r_p+9] in the arm and every H connected at r_p+9, the base not; undist = the base connects H too; gone_in_arm = the arm's play built other harvesters after the react round (not a scene); a1..a5, q_*, nt = explained misses (pre4.py docstring); U_* = unexplained; an `a1` = the arm's opponent puppet placed elsewhere.

### 3b. (ㄴ) PKG4 서버 판의 진짜 상대 사실, n6 점검 (§14.1)

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| spikes touching a live tile (all) | 28 | 11 | 12 | 15 | 14 | 80 |
|   d = 2 | 12 | 5 | 4 | 7 | 7 | 35 |
|   d = 3-4 | 2 | 4 | 0 | 3 | 0 | 9 |
|   d > 4 | 14 | 2 | 8 | 5 | 7 | 36 |
|   d = 2: class n1 | 10 | 0 | 0 | 0 | 0 | 10 |
|   d = 2: class n2 | 0 | 2 | 2 | 2 | 1 | 7 |
|   d = 2: class n3 | 2 | 0 | 0 | 3 | 4 | 9 |
|   d = 2: class n4_notbeside_delivering | 0 | 3 | 2 | 2 | 2 | 9 |
| spikes with a cut of a Ti harvester <= 9 rounds after birth | 26 | 10 | 7 | 11 | 10 | 64 |
|   d = 2 and cutting | 12 | 4 | 3 | 5 | 7 | 31 |

n1 = a K1 mine on the tile earlier, erased by an enemy builder attack or spike hit (ctx.cause), then the spike; n2 = tile a cover tile >= 8 rounds before rp (no n1); n3 = a cover tile < 8 rounds; n4 = d != 2, or the tile no cover tile of the delivering line at rp - 1.

### n2 / n3 branches (the explained list of 12.6 (나); anything starting with U_ is unexplained)

| class branch | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| n2 U_heard_no_mine[wait kw=bot] | 0 | 0 | 1 | 0 | 0 | 1 |
| n2 U_no_reason | 0 | 0 | 0 | 1 | 0 | 1 |
| n2 a3_ti | 0 | 1 | 0 | 0 | 0 | 1 |
| n2 q_queue | 0 | 1 | 1 | 1 | 1 | 4 |
| n3 a2_late | 2 | 0 | 0 | 2 | 2 | 6 |
| n3 q_queue | 0 | 0 | 0 | 1 | 2 | 3 |

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| scenes (an enemy builder ends a turn orthogonally beside a standing K1 mine <= r150) | 18 | 24 | 24 | 10 | 21 | 97 |
| approach form (>= 5 rounds within Chebyshev 3 ending at s) and beside live tiles (n) | 6 | 6 | 9 | 4 | 11 | 36 |
|   n5 (same builder, a spike on another tile cutting the same entry <= 9 rounds, in (s, s+10]) | 2 | 0 | 1 | 1 | 0 | 4 |
|   n6 (any builder, spike in (s, s+40], same entry, cut <= 9 rounds) (k) | 4 | 0 | 2 | 1 | 0 | 7 |
|   (ii) fact: no spike cutting that entry in (s, s+10] | 2 | 6 | 8 | 3 | 11 | 30 |
| n1 spike scenes (class n1 of T3a) | 10 | 0 | 0 | 0 | 0 | 10 |
| n1 + n5 | 12 | 0 | 1 | 1 | 0 | 14 |
| K1 mine killed an enemy builder (R-MIN-08): events | 1 | 0 | 19 | 19 | 28 | 67 |
|   games with such a kill (R3: 15 of 60) | 1 | 0 | 8 | 9 | 6 | 24 |
| (i) games with a round <= r150 where a K1 mine stands at Chebyshev 2 and no cover tile is uncovered | 10 | 9 | 10 | 11 | 5 | 45 |

### the n6 check (14.1): the void rule needs n6 >= 2 and P(X >= k | n, p0) < 0.05; p0 = EMPEROR 0.30, Pantheon 0.07, Torsko 0.70, Cookie SE 0.33 (pooled), Erebus 0.42

| opponent | n (approach scenes) | k = n6 | p0 | P(X >= k) | n6 void condition holds | n1 + n5 | n1 + n5 >= 2 void condition holds | (ii) facts / n | share | threshold b + 0.25 (b = 0.47) | mine kills | (i) games |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 6 | 4 | 0.3 | 0.0705 | no | 12 | yes | 2 / 6 | 0.33 | 0.72 | 1 | 10 |
| Pantheon | 6 | 0 | 0.07 | 1.0000 | no | 0 | no | 6 / 6 | 1.00 | 0.72 | 0 | 9 |
| Torsko | 9 | 2 | 0.7 | 0.9996 | no | 1 | no | 8 / 9 | 0.89 | 0.72 | 19 | 10 |
| Cookie | 4 | 1 | 0.33 | 0.7985 | no | 1 | no | 3 / 4 | 0.75 | 0.72 | 19 | 11 |
| Erebus | 11 | 0 | 0.42 | 1.0000 | no | 0 | no | 11 / 11 | 1.00 | 0.72 | 28 | 5 |

## 4. K1 비용 규칙 (FIRST, r300)과 해로움 칸 (항목 4)

| opponent | hit games | gain < cost | gain sum (Ti) | cost sum (Ti) |
|---|---|---|---|---|
| EMPEROR | 3 | 0 | 1420.0 | 475.5 |
| Pantheon | 0 | 0 | 0 | 0 |
| Torsko | 2 | 0 | 780.0 | 347.8 |
| Cookie | 2 | 0 | 847.5 | 335.6 |
| Erebus | 4 | 1 | 1412.5 | 521.4 |
| all | 11 | 1 | 4460.0 | 1680.2 |

K1 value per game over the 48 scored games (all, <= r300): median 97.68 Ti (prediction 14.3: 72.6), mines median 5.5

(ㄱ)-frame precision/recall of the arm's alerts (12.6 (마)): precision 304 / 339, recall16 122 / 132; m4 0

the frame's r150 connected Ti harvesters, arm (PKG4_K1B26) vs base (BASE26), games with a K1 divergence: 
| opponent | games | arm < base | arm > base | equal | arm sum | base sum |
|---|---|---|---|---|---|---|
| EMPEROR | 12 | 0 | 5 | 7 | 20 | 1 |
| Pantheon | 9 | 0 | 7 | 2 | 22 | 9 |
| Torsko | 6 | 0 | 3 | 3 | 15 | 10 |
| Cookie | 11 | 2 | 6 | 3 | 38 | 21 |
| Erebus | 5 | 0 | 5 | 0 | 12 | 2 |
| all | 43 | 2 | 26 | 15 | 107 | 43 |

해로움 칸(PKG4 서버 판의 인형 앞에서 팔 = PKG4, 반사실 = K1을 끈 PKG4_NOK1, 두 팔 모두 같은 react 인형)은 5절 끝(T5h)에 K2의 것과 함께 있다.

## 5. K2, 하는 부품: 같은 판 반사실 (항목 5)

| item | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| games | 12 | 12 | 12 | 12 | 12 | 60 |
| games where K2 off leaves the server game (a K2 action) | 6 | 7 | 5 | 8 | 12 | 38 |
| games with a live-upstream first scene (alert <= r150) | 4 | 5 | 2 | 4 | 6 | 21 |
|   fidelity ok (arm's H-connected series = server's over [r_a, r_a+40]) | 4 | 5 | 2 | 4 | 6 | 21 |
|   hit facts, all H (arm sustained > 4 rounds, cf never connected) | 2 | 1 | 0 | 0 | 0 | 3 |
|   hit facts, any H | 2 | 1 | 0 | 0 | 0 | 3 |
|   undistinguishable (the counterfactual connects H too) | 2 | 1 | 0 | 2 | 0 | 5 |
|   miss (arm does not hold H connected > 4 rounds in the window) | 0 | 3 | 2 | 2 | 6 | 13 |

miss branches:

| branch | EMPEROR | Pantheon | Torsko | Cookie | Erebus | all |
|---|---|---|---|---|---|---|
| U_built_not_connected | 0 | 2 | 0 | 1 | 4 | 7 |
| design_allowed_no_build | 0 | 0 | 1 | 0 | 0 | 1 |
| x2_H_died_unconnected | 0 | 1 | 1 | 1 | 2 | 5 |

notes of games without a scene: 0a36f020_1 K2 off never leaves the server game (no K2 action); 0a36f020_4 K2 off never leaves the server game (no K2 action); 0a36f020_7 no live-upstream alert <= r150 in the arm; 269dc43e_1 K2 off never leaves the server game (no K2 action); 269dc43e_4 K2 off never leaves the server game (no K2 action); 269dc43e_5 K2 off never leaves the server game (no K2 action); 269dc43e_6 no live-upstream alert <= r150 in the arm; 280202d3_3 K2 off never leaves the server game (no K2 action); 280202d3_4 no relink alert <= r150 in the arm; 280202d3_6 K2 off never leaves the server game (no K2 action); 280202d3_7 K2 off never leaves the server game (no K2 action); 791826a9_4 K2 off never leaves the server game (no K2 action); 791826a9_5 K2 off never leaves the server game (no K2 action); 791826a9_6 no live-upstream alert <= r150 in the arm; 791826a9_7 no live-upstream alert <= r150 in the arm; 90b52915_4 no live-upstream alert <= r150 in the arm; 90b52915_5 no live-upstream alert <= r150 in the arm; 90b52915_7 no relink alert <= r150 in the arm; 90f66f93_1 K2 off never leaves the server game (no K2 action); 90f66f93_4 no relink alert <= r150 in the arm; 90f66f93_5 K2 off never leaves the server game (no K2 action); 90f66f93_6 K2 off never leaves the server game (no K2 action); 950ad9ac_4 no live-upstream alert <= r150 in the arm; 950ad9ac_5 no live-upstream alert <= r150 in the arm; 950ad9ac_7 no live-upstream alert <= r150 in the arm; 9d60371b_1 K2 off never leaves the server game (no K2 action); 9d60371b_3 K2 off never leaves the server game (no K2 action); 9d60371b_4 K2 off never leaves the server game (no K2 action); 9d60371b_5 no relink alert <= r150 in the arm; 9d60371b_6 K2 off never leaves the server game (no K2 action); 9d60371b_7 no live-upstream alert <= r150 in the arm; a789d8f1_4 K2 off never leaves the server game (no K2 action); a789d8f1_5 K2 off never leaves the server game (no K2 action); a789d8f1_6 no live-upstream alert <= r150 in the arm; a789d8f1_7 no live-upstream alert <= r150 in the arm; b8fb2a94_1 K2 off never leaves the server game (no K2 action); b8fb2a94_4 K2 off never leaves the server game (no K2 action); b8fb2a94_5 K2 off never leaves the server game (no K2 action); b8fb2a94_6 no live-upstream alert <= r150 in the arm

### K1 (cf = PKG4_NOK1 = K2 only): games with a divergence 56

| opponent | games | arm < cf at r150 | arm > cf | equal | fewer and first divergence = part | fewer and (나1) | fewer and (나2) | harm cell (fewer, first div, (나1) or (나2)) | arm sum r150 conn Ti | cf sum |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 12 | 3 | 0 | 9 | 3 | 1 | 0 | 1 | 12 | 20 |
| Pantheon | 12 | 5 | 1 | 6 | 5 | 0 | 1 | 1 | 15 | 27 |
| Torsko | 12 | 2 | 6 | 4 | 2 | 0 | 0 | 0 | 42 | 31 |
| Cookie | 12 | 7 | 1 | 4 | 7 | 3 | 1 | 4 | 35 | 58 |
| Erebus | 8 | 6 | 0 | 2 | 6 | 2 | 4 | 4 | 5 | 32 |
| all | 56 | 23 | 8 | 25 | 23 | 6 | 6 | 10 | 109 | 168 |


### K2 (cf = PKG4_NOK2 = K1 only): games with a divergence 38

| opponent | games | arm < cf at r150 | arm > cf | equal | fewer and first divergence = part | fewer and (나1) | fewer and (나2) | harm cell (fewer, first div, (나1) or (나2)) | arm sum r150 conn Ti | cf sum |
|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | 6 | 3 | 3 | 0 | 3 | 0 | 0 | 0 | 8 | 13 |
| Pantheon | 7 | 2 | 1 | 4 | 2 | 0 | 0 | 0 | 7 | 8 |
| Torsko | 5 | 0 | 0 | 5 | 0 | 0 | 0 | 0 | 12 | 12 |
| Cookie | 8 | 4 | 2 | 2 | 4 | 2 | 1 | 3 | 24 | 29 |
| Erebus | 12 | 5 | 0 | 7 | 5 | 1 | 1 | 2 | 5 | 12 |
| all | 38 | 14 | 6 | 18 | 14 | 3 | 2 | 5 | 56 | 74 |

## 6. 상대의 반응 (항목 6)

### R1 target move: spikes <= r150 touching a live tile of ours, by Chebyshev band of the spike tile to our core (non-oresund games); windows: v29 (PKG4), fresh v20 (14.4), v20 holdn (argument 9, the selection window)

| opponent | window | games | spikes | d = 2 | d = 3-4 | d > 4 | share d 3-4 | share d = 2 |
|---|---|---|---|---|---|---|---|---|
| EMPEROR | v29 | 12 | 28 | 12 | 2 | 14 | 0.07 | 0.43 |
| EMPEROR | fresh v20 | 12 | 23 | 16 | 2 | 5 | 0.09 | 0.70 |
| EMPEROR | v20 holdn | 6 | 8 | 6 | 1 | 1 | 0.12 | 0.75 |
| Pantheon | v29 | 12 | 11 | 5 | 4 | 2 | 0.36 | 0.45 |
| Pantheon | fresh v20 | 12 | 10 | 3 | 4 | 3 | 0.40 | 0.30 |
| Pantheon | v20 holdn | 6 | 4 | 2 | 1 | 1 | 0.25 | 0.50 |
| Torsko | v29 | 12 | 12 | 4 | 0 | 8 | 0.00 | 0.33 |
| Torsko | fresh v20 | 6 | 15 | 3 | 5 | 7 | 0.33 | 0.20 |
| Torsko | v20 holdn | 6 | 7 | 4 | 3 | 0 | 0.43 | 0.57 |
| Cookie | v29 | 12 | 15 | 7 | 3 | 5 | 0.20 | 0.47 |
| Cookie | fresh v20 | 12 | 20 | 10 | 3 | 7 | 0.15 | 0.50 |
| Cookie | v20 holdn | 6 | 10 | 3 | 2 | 5 | 0.20 | 0.30 |
| Erebus | v29 | 12 | 14 | 7 | 0 | 7 | 0.00 | 0.50 |
| Erebus | fresh v20 | 6 | 11 | 5 | 4 | 2 | 0.36 | 0.45 |
| Erebus | v20 holdn | 6 | 10 | 4 | 5 | 1 | 0.50 | 0.40 |
| all | v29 | 60 | 80 | 35 | 9 | 36 | 0.11 | 0.44 |
| all | fresh v20 | 48 | 79 | 37 | 18 | 24 | 0.23 | 0.47 |
| all | v20 holdn | 30 | 39 | 19 | 12 | 8 | 0.31 | 0.49 |

### R2 clear and place (n1 spikes per opponent), R3 mine deaths, R4 re-cut of the relinked line, R5 delay (n6)

| opponent | R2: n1 spikes | R3: games with a mine kill | of games | R4: relinked tiles with a new spike beside <= 40 rounds / tiles rebuilt (all builds, live and dead upstream) | R5: n6 / approach scenes |
|---|---|---|---|---|---|
| EMPEROR | 10 | 1 | 12 | 21 / 57 | 4 / 6 |
| Pantheon | 0 | 0 | 12 | 17 / 32 | 0 / 6 |
| Torsko | 0 | 8 | 12 | 12 / 28 | 2 / 9 |
| Cookie | 0 | 9 | 12 | 11 / 46 | 1 / 4 |
| Erebus | 0 | 6 | 12 | 34 / 108 | 0 / 11 |
| all | 10 | 24 | 60 | 95 / 271 | 7 / 36 |

## 7. 지렛대 서술 (항목 7, 결정에 쓰지 않음)

| opponent | maps | window | games | games that reach r150 | sum r150 connected Ti | mean (over the games that reach r150) | first cuts <= r150 (connected Ti harvesters, all games) | per game | cause spike | spike band d = 2 | d = 3-4 | d > 4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| EMPEROR | without oresund | v29 | 12 | 9 | 11 | 1.22 | 28 | 2.33 | 25 | 12 | 3 | 10 |
| EMPEROR | without oresund | fresh v20 | 12 | 11 | 1 | 0.09 | 29 | 2.42 | 29 | 23 | 2 | 4 |
| EMPEROR | all maps | v29 | 14 | 11 | 27 | 2.45 | 28 | 2.00 | 25 | 12 | 3 | 10 |
| EMPEROR | all maps | fresh v20 | 14 | 13 | 17 | 1.31 | 29 | 2.07 | 29 | 23 | 2 | 4 |
| Pantheon | without oresund | v29 | 12 | 12 | 9 | 0.75 | 23 | 1.92 | 15 | 7 | 5 | 3 |
| Pantheon | without oresund | fresh v20 | 12 | 10 | 7 | 0.70 | 25 | 2.08 | 20 | 8 | 7 | 5 |
| Pantheon | all maps | v29 | 14 | 14 | 25 | 1.79 | 23 | 1.64 | 15 | 7 | 5 | 3 |
| Pantheon | all maps | fresh v20 | 14 | 12 | 23 | 1.92 | 25 | 1.79 | 20 | 8 | 7 | 5 |
| Torsko | without oresund | v29 | 12 | 10 | 32 | 3.20 | 8 | 0.67 | 8 | 2 | 0 | 6 |
| Torsko | without oresund | fresh v20 | 6 | 5 | 7 | 1.40 | 13 | 2.17 | 13 | 6 | 4 | 3 |
| Torsko | all maps | v29 | 14 | 12 | 48 | 4.00 | 8 | 0.57 | 8 | 2 | 0 | 6 |
| Torsko | all maps | fresh v20 | 7 | 6 | 15 | 2.50 | 13 | 1.86 | 13 | 6 | 4 | 3 |
| Cookie | without oresund | v29 | 12 | 12 | 24 | 2.00 | 15 | 1.25 | 14 | 5 | 2 | 7 |
| Cookie | without oresund | fresh v20 | 12 | 11 | 15 | 1.36 | 23 | 1.92 | 21 | 15 | 3 | 3 |
| Cookie | all maps | v29 | 14 | 14 | 40 | 2.86 | 15 | 1.07 | 14 | 5 | 2 | 7 |
| Cookie | all maps | fresh v20 | 14 | 13 | 31 | 2.38 | 23 | 1.64 | 21 | 15 | 3 | 3 |
| Erebus | without oresund | v29 | 12 | 12 | 5 | 0.42 | 14 | 1.17 | 14 | 11 | 0 | 3 |
| Erebus | without oresund | fresh v20 | 6 | 5 | 2 | 0.40 | 13 | 2.17 | 11 | 7 | 3 | 1 |
| Erebus | all maps | v29 | 14 | 14 | 21 | 1.50 | 14 | 1.00 | 14 | 11 | 0 | 3 |
| Erebus | all maps | fresh v20 | 7 | 6 | 10 | 1.67 | 13 | 1.86 | 11 | 7 | 3 | 1 |
| all | without oresund | v29 | 60 | 55 | 81 | 1.47 | 88 | 1.47 | 76 | 37 | 10 | 29 |
| all | without oresund | fresh v20 | 48 | 42 | 32 | 0.76 | 103 | 2.15 | 94 | 59 | 19 | 16 |
| all | all maps | v29 | 70 | 65 | 161 | 2.48 | 88 | 1.26 | 76 | 37 | 10 | 29 |
| all | all maps | fresh v20 | 56 | 50 | 96 | 1.92 | 103 | 1.84 | 94 | 59 | 19 | 16 |

### same opponent and map (non-oresund) pairs, v29 vs fresh v20 (seats may differ): sums over the pairs

| opponent | pairs (each v29 game x each fresh game of the same map) | v29 r150 conn Ti sum | fresh sum | v29 first cuts | fresh first cuts |
|---|---|---|---|---|---|
| EMPEROR | 24 | 22 | 2 | 56 | 58 |
| Pantheon | 24 | 18 | 14 | 46 | 50 |
| Torsko | 12 | 32 | 14 | 8 | 26 |
| Cookie | 24 | 48 | 30 | 30 | 46 |
| Erebus | 12 | 5 | 4 | 14 | 26 |

## 방법과 해석

1. **판정하지 않았다.** 표는 논증의 글이 정한 정의로 센 수이고 문턱·띠와 견주는 열만 곁에 둔다. "적중", "빗나감"이라는 이름은 논증의 분류 이름을 그대로 쓴 것이며 채택 여부와 무관하다.
2. **판 수.** 비-oresund 60판(상대마다 12). K1은 경제 맵(oresund)에서 꺼지므로(`world_home.py:90`) oresund 10판은 DL 줄이 0이어야 한다(m3, w4: 0).
3. **참값**은 서버 리플레이(= 로컬 다시 두기와 같은 판)에서 읽는다: 덮을 칸(§12.6 (다)) = 코어 체비쇼프 2의 빈 칸, 벽·허공 아님, 곁 8칸이 "배달하는 줄"에 닿음(지난 4라운드에 Ti 광석에서 시작한 자원 묶음이 우리 코어 칸으로 옮겨 간 입구와 그리로 흐르는 산 길). 산 길은 Ti 하베스터(코어 도달) 앞에서 흘러가는 칸이다(`policy13.live_paths`).
4. **m1**은 정의 그대로: 지뢰 칸이 d ≠ 2이거나 블록 안이거나 [놓은 라운드 − 8, − 1]의 어느 라운드에도 배달하는 줄에 곁 8칸으로 닿지 않음. 표의 m1 목록 끝의 불리언(`near_live`)은 그 칸이 산 길(배달하는 줄 아닌 곁가지 포함)에 곁 8칸으로 닿았는지다. 참값 "배달하는 줄"은 입구에 묶음이 선 라운드로 정의되므로 코어의 앎(입구에서 거슬러 간 모든 줄)과 어긋나는 곁가지 칸이 m1로 센다(build 문서 3절의 정밀도 90.5%와 같은 꼴).
5. **m2**는 우리 `DL task_drop`의 칸이 그 라운드에 서 있는 K1 지뢰 칸인 것을 센다(m2의 "부수기 없이 replan·nostand·버림"을 DL로 가리는 근사; 사유 목록은 `game13_rows.json`). **m5**는 지뢰를 놓은 직전 라운드에 곁 8칸에 적 가시가 있고 그 가시 칸이 코어 시야(r² ≤ 36) 안인 것이다. 시야 밖은 m5′로 따로 센다. **흔들림**은 같은 칸에 지뢰가 둘 이상 놓인 것과 앞 지뢰의 죽음 원인(`ctx.cause`; `self_removed` = 우리 짓기의 비켜서기/R-MIN-09, `spike`·`builder` = 적)이다.
6. **K2 위쪽**: 경보 칸에서 위로(그 칸을 향한 컨베이어·분배기·하베스터, 잃은 칸은 마지막 컨베이어의 방향) 걸어 Ti 광석 위 우리 하베스터를 만나면 산 위쪽(`count4.live_upstream`). 만나지 못하면 죽은 위쪽(조건 밖 켜짐), 그 끝이 볼티움 하베스터이면 따로 센다. "다시 지은 Ti"는 그 칸의 `relink build`(`ti0 − ti`)다.
7. **w1**은 이름 지은 라운드 r−1 상태에서 곁 8칸의 적 가시이고 가시 칸이 코어 시야 안인 것, w1′는 시야 밖, w2는 그 칸의 건물, w3은 모든 `relink build`의 방향을 그 칸의 가장 가까운 앞 경보 때 죽은 컨베이어의 방향과 견준 것이다(방향 번호 0 N, 1 E, 2 S, 3 W).
8. **n1–n6**: 산 길 곁(r−1에서 live 칸과 Chebyshev 1)에 놓인 적 가시 ≤ r150마다. n1 = 그 칸에 앞서 K1 지뢰가 있었고 적 빌더 공격·가시 타격으로 지워졌음. n2 = 그 칸이 덮을 칸이 된 지 8라운드 이상(n1 아님), n3 = 8 미만, n4 = d ≠ 2이거나 덮을 칸이 아님(배달하는 줄 곁이 아니었음). n2·n3의 까닭은 pre4와 같은 갈래(`a2` 들은 때 + 걸음 + 2, `a3` ti, `a4` 멈춤, `q_*` 차례·빈 일꾼 없음·곁 가시·거절, `U_*` 설명되지 않음)로 가르고 그 칸의 DL 줄을 목록에 둔다. 장면(§12.4) = 적 빌더가 서 있는 K1 지뢰 칸의 가로세로 곁에서 턴을 끝냄(≤ r150, (빌더, 칸)마다 첫 것), 다가옴 꼴 = 그 전 5라운드 넘게 칸의 Chebyshev 3 안. n5·n6·(ii)는 글대로(같은 입구 = 칸 곁 live 칸이 흘러 드는 입구 벨트의 집합이 겹침, 가시는 놓은 뒤 9라운드 안에 Ti 하베스터를 끊은 것). (i)은 "서 있는 K1 지뢰가 d = 2에 있고 덮이지 않은 덮을 칸이 하나도 없는 라운드 ≤ r150"를 참값으로만 셌다(DL의 `clear`와 맞대지 않음).
9. **n6 점검(§14.1)**: 상대마다 접근 꼴 장면 n, n6 장면 k, 바탕 몫 p0(§14.1의 값: EMPEROR 0.30, Pantheon 0.07, Torsko 0.70, Cookie SE 0.33, Erebus 0.42)로 P(X ≥ k | n, p0)를 계산했다. "n6 장면 ≥ 2이고 P < 0.05"와 "n1 + n5 ≥ 2"의 두 지우기 조건이 상대마다 서는지를 표에 두었다. 접근 꼴 장면은 "입구 위" = 칸 곁에 입구를 가진 live 칸이 있는 것으로 읽었다.
10. **(ㄱ) 틀**: `pre13.py`는 build-pkg4 `pre4.py`의 정의(가를 가시, 적중 = 팔에서 [r_p, r_p+9]에 그 칸에 적 가시 없음 + 모든 H가 r_p+9에 이어짐 + 바탕은 아님, 갈래 a1–a5·q·nt·U_*, H는 팔이 r_p−1에 가진 것만)를 그대로 쓰고 표본·실행 이름만 바꾼 사본이다. 비용(FIRST, r300): 이득 = 2.5 × Σ(팔 − 바탕의 이어진 라운드, [r_p, 300]), 값 = 팔의 K1 지뢰 ≤ r300의 엔진 값 + 0.01 × 그 지뢰 뒤 r300까지 우리 짓기의 기본 값(`cover13.BASE`).
11. **K2 반사실**: 장면 = 팔(PKG4 react)의 판마다 첫 산 위쪽 `relink alert` ≤ r150(r_a, 칸 T, H = 위로 만난 Ti 하베스터들). 충실도 = 팔의 H 이어짐 계열이 [r_a, r_a+40]에서 서버 판의 것과 같음. 적중 사실 = 팔에서 H가 4라운드 넘게 이어서 이어졌고 반사실(PKG4_NOK2, 같은 react 인형)에서는 창 안에 이어진 적이 없음(`hit_all`은 H 전부, `hit_any`는 하나라도). 구분 안 됨 = 반사실도 이었음. 빗나간 장면의 갈래는 x1 재끊김(창 안에 r_a 뒤 놓인 가시가 H를 끊음), x2 H가 이어지기 전에 죽음, x3 칸에 적 건물, x5 `ti`, x6 멈춤(`wait st=`), x7 판 끝, x8 `refuse noharv`(H 살아 있음) 순으로 가르고, 지은 줄이 코어에 닿지 않은 것은 `U_built_not_connected`로 남긴다(창의 마지막 라운드에 H에서 앞으로 간 줄의 끝과 그 끝이 가리키는 칸의 시야·건물·가시를 `line_end`로 적음). 설계가 허락한 것(`design_allowed_*`)은 DL 줄과 함께 목록에 있다. 비용 = 창 안의 `relink build`의 Ti + 0.01 × 건물 뒤 r_a+40까지의 기본 값.
12. **해로움 칸(§7.5, §12.8)**: 팔(PKG4)과 그 부품을 끈 반사실(K1: PKG4_NOK1, K2: PKG4_NOK2)을 같은 react 인형으로 서버 기록의 갈림 − 1부터 둔 쌍에서 r150 이어진 Ti 하베스터 수를 견줬다. 해로움 판 = 팔 < 반사실 + 첫 갈림이 그 부품의 첫 `alert` 줄 이후 + 거름((나1) 반사실이 먼저 이은 하베스터를 지은 빌더가 팔에서 그 라운드에 그 부품의 일 창(`heard` ~ 마지막 줄) 안에 있었음, (나2) 팔의 엔진 잔고(`V3CORE T=`)가 그때 하베스터 값(`C=`)보다 작았고 그 전에 그 부품의 행동이 있었음). 빌더 대응은 빌더 id로 하므로 갈림 뒤에 새로 난 빌더는 맞대지 못한다(`builder_in_arm`이 false인 줄은 맞대지 못함). (나3) `gun_blocked`는 판마다 줄 수만 셌다(K1 해로움 목록의 `gun_blocked`).
13. **반응(§7.6)**: R1은 산 길 곁 가시 ≤ r150의 코어 체비쇼프 띠(2 / 3–4 / 4 초과) 몫을 PKG4, 신선한 v20, v20 holdn 창에서 견줬다. R2는 n1, R3은 K1 지뢰가 적 빌더를 죽인 판 수, R4는 `relink build` 칸마다 그 뒤 40라운드 안에 곁 8칸에 새 적 가시가 선 몫(바탕의 다시 끊김 10/13은 하베스터 줄 단위라 단위가 다름), R5는 n6 / 접근 꼴 장면이다. 논증의 상대별 예측 수(§12.3 (다), §14.3)와의 맞댐은 표의 숫자를 그 절의 숫자와 나란히 읽으면 된다.
14. **지렛대**: 우리 r150 이어진 Ti 하베스터는 graphfeat `flow_features`의 `connected_ti`(lever-count 정의)이고, 첫 끊김은 `cutlib`의 Ti 하베스터 첫 끊김(≤ r150)이다. 같은 상대 같은 맵의 짝 합은 자리(seat)가 다를 수 있다. 판이 r150 전에 끝나면 r150 값이 없어 평균에서 빠진다(열 "games that reach r150").
15. **K1 `"mine_any"`의 한 번에 한 칸**: 판마다 K1 일 창(`cover heard`~마지막 줄)의 라운드 합(≤ r150)을 `builder job-window rounds`로 적었다. 이것은 §14.3의 "일 라운드를 뺀 것(판마다 중앙 12.5)"과 정의가 같지 않다(일을 쥔 빌더가 기다린 라운드도 든다). 일을 뺀 라운드의 직접 셈은 하지 않았다(미확인).
16. **미확인·한계**: (가) 로컬 다시 두기는 서버 판과 같으나 반사실 쌍은 react 인형이라 갈림 뒤 상대 흉내이다(각 쌍의 `arm_react_vs_server_first_div`가 `runs_v29/`에 있다). (나) K1의 "막은 첫 끊김"(§14.3의 20/47)은 서버 판에서 직접 셀 수 없다(막힌 가시는 놓이지 않음). (다) (i)의 DL 대조는 하지 않았다. (라) 같은 판 쌍·표본이 작아 상대별 칸 수가 한 자릿수이다.
