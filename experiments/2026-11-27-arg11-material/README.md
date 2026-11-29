# 논증 11 서버 판 자료 (묶음 2 "가시 막기", PKG2 = v27)

2026-11-27. 기계 일(Sonnet), **사실과 수만** 적는다. 적중·빗나감·넣음의 판정은 하지 않는다(메인 세션 몫). `bots/`, 서버, 티켓, 활성 판은 건드리지 않았다. 규칙은 `docs/selection-argument-11.md` §7, §12, §13, §14(뒤 절이 앞 절을 이김)이다. 한국어 문서, 식별자·명령은 영어.

## 0. 표본과 방법

- **표본**: 티켓 다섯(`ops/challenges.jsonl`의 `our_version_at_send` 27, `expect_path` = `docs/selection-argument-11.md`, 보낸 때 2026-11-26 08:16–08:17 UTC) × 읽을 수 있는 맵 일곱(senja, oresund, fano, dovre, hallands, tjorn, heimaey) = 35판. 상대 다섯: EMPEROR Tung(자리 B), Pantheon(B), Torsko(A), Cookie SE(A), Erebus(A). 35판 모두 서버에서 끝났고(`fcode match info`) 리플레이를 받았다(`dl27_log.txt`: 70판 = 이 35판 + (ㄱ)·지렛대에 쓴 v20 holdn 35판, 실패 0, 따로 둔 판 0, 금지 맵 0).
- **금지·따로 둔 판**: 채점 맵 다섯과 판정 맵 셋(lofoten, samso, inari)은 열지도 돌리지도 해독하지도 않았다. `common27.py`가 맵을 단정하고(`SEEN_FORBID`), 두 팀 id로 `tools/replay/holdout.py`를 거친다(따로 둔 판 0). `ops/cache/match_info`의 내용은 출력하지 않았다(mapSeed는 프로그램 안에서만 읽음). 리플레이는 레포 밖 스크래치(`$FLORENT_SCRATCH` = `/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent`, 그 옆 `arg11mat/`)에 있다.
- **올림 폴더**: `mkup27.py`(= `experiments/2026-11-26-build-pkg2/mkup.py` 사본)로 다시 만들었다. 645d4ed와 HEAD(71db453)에서 모두 **pkg2 `fb6bb7d646d37fc1`**(main_pkg2.py, 27파일)이다(`mkup27_log.txt`). 같은 판의 로그 사본 pkg2log `966cfec3a0e26f4a`(main.py만 다름), nom1log `96f3aeb1d0606143`(PKG2_NOM1 = M1 끔), nom2log `c2b5fb29b6a98d28`(PKG2_NOM2 = M2 끔), baselog `f8cdc1447817d6fa`(PKG2_BASE = P5만).
- **같은 인형 앞**: 서버 판의 상대 기록 인형(`branch.py` record)에 서버 자리와 mapSeed, `--tle 10`. 반사실 쌍은 두 팔의 서버 판과의 첫 갈림(r_div) 가운데 이른 쪽 − 1부터 둘 다 react 인형(`PUPPET_REACT_FROM`)이다(§14).
- **도구**(새 폴더에 사본, 낡은 폴더는 안 고침): `common27.py`, `dl27.py`, `mkup27.py`, `run27.py`(= run26 꼴, 35 서버 판), `run2g.py`(= run2 짝 "g", v20 holdn 35판), `lib27.py`(DL 해석, 고리, 가시 죽음, 비용 규모), `truth.py`(복사), `ident27.py`, `count27.py`, `ni27.py`, `ga27.py`, `react27.py`, `lever27.py`, `spikeshare27.py`, `readme27.py`. 명령 줄은 각 `*_log.txt`/`*.md` 맨 위에 있다. 실패한 명령(`EXIT n`) 0건.

## 1. 동일성 (항목 1)

올림 폴더 pkg2를 서버 자리·mapSeed·상대 기록 인형으로 다시 돌려 서버 리플레이와 견줬다(`run27.py`, `run27_log.txt`, `runs/*.json`).

```
games 35
pkg2 first divergence null: 35 ; reruns needed: 0
pkg2 result same & rounds same: 35
pkg2log vs server null: 35 ; pkg2log vs pkg2 null: 35 ; result_same: 35
tle sum (our units, pkg2 run): 0 ; v3err sum: 0
unit-turn exec us: per-game p99 median 573, max over games of p99 858, max single turn 3728 (local machine, two to four games at once)
```

판별 표는 `ident27.md`. 서버 판 봇이 한 일은 `rec_pkg2log.err`의 `DL pkg2 ...` 줄이다(스크래치 `arg11mat/<match>_game_<n>/`).

## 2. M1 켜짐 (항목 2; §7.1, §12.4, §13.4 B7, §13.6)

| 칸 | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | 합 |
|---|---|---|---|---|---|---|
| 판 수 | 7 | 7 | 7 | 7 | 7 | 35 |
| 고리 시작이 있는 판(k = 0도 셈) | 6 | 6 | 6 | 6 | 6 | 30 |
| 고리 시작 k ≥ 1이 있는 판 | 6 | 6 | 6 | 6 | 6 | 30 |
| 지뢰를 놓은 판 | 6 | 6 | 6 | 6 | 5 | 29 |
| 흔들림: 같은 하베스터에 고리 시작 둘 이상인 판 | 2 | 1 | 4 | 2 | 4 | 13 |
| 버려진 `ring_early` 고리가 있는 판 | 2 | 2 | 3 | 2 | 2 | 11 |
| 고리 시작 수 | 34 | 36 | 50 | 62 | 43 | 225 |
|   그 가운데 k = 0 | 1 | 4 | 7 | 3 | 1 | 16 |
| 고리 끝 done | 10 | 15 | 26 | 17 | 12 | 80 |
| 끝 ti | 7 | 8 | 11 | 15 | 10 | 51 |
| 끝 task | 4 | 9 | 6 | 7 | 11 | 37 |
| 끝 spiked | 4 | 2 | 2 | 19 | 7 | 34 |
| 끝 fail | 0 | 1 | 0 | 0 | 0 | 1 |
| 끝 nostand | 1 | 0 | 0 | 0 | 0 | 1 |
| 끝 h_lost | 0 | 0 | 0 | 1 | 1 | 2 |
| 끝 줄 없음(판 끝 / 빌더 죽음) | 8 (4 / 4) | 1 (1 / 0) | 5 (2 / 3) | 3 (2 / 1) | 2 (0 / 2) | — |
| 놓은 지뢰 | 34 | 47 | 75 | 73 | 51 | 280 |
|   그 가운데 일찍(ring_early) | 14 | 16 | 21 | 16 | 18 | 85 |
| 고리 일 라운드(§13.5) | 104 | 108 | 219 | 227 | 405 | 1063 |
|   걸음 / 짓기 자리 / 일찍 / 기다림 | 63 / 27 / 14 / 0 | 50 / 42 / 16 / 0 | 130 / 68 / 21 / 0 | 125 / 86 / 16 / 0 | 343 / 43 / 18 / 1 | — |
| 멈춤 라운드(ld / defend / emergency) | 350 (193 / 25 / 132) | 109 (103 / 6 / 0) | 184 (184 / 0 / 0) | 321 (231 / 39 / 51) | 476 (435 / 30 / 11) | — |
| mine_yield(우리 일이 제 지뢰를 부수고 지음) | 3 | 14 | 33 | 23 | 13 | 86 |
| gun_blocked | 0 | 0 | 0 | 0 | 0 | 0 |
| V3ERR / 보고된 `errors` | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | — |
| **잘못 켜짐 m1** | 0 | 0 | 0 | 0 | 0 | 0 |
| **m2 (빌더 시야 안)** | 4 | 1 | 1 | 0 | 4 | 10 |
|   그 가운데 `ring_early`(h=0)이고 40라운드 안에 하베스터가 섬 / 안 섬(버려짐) | 2 / 2 | 1 / 0 | 1 / 0 | 0 / 0 | 4 / 0 | — |
|   그 가운데 `ring_early`가 아님 | 0 | 0 | 0 | 0 | 0 | 0 |
| m2 앎 갈래(시야 밖) | 0 | 0 | 0 | 0 | 0 | 0 |
| m3 (replan k=7 / buildfail 제 지뢰) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | — |
| e12 (mine_yield 뒤 건물 없음) | 0 | 0 | 0 | 0 | 0 | 0 |
| m4 (Ti 아닌 광석에 고리) | 0 | 0 | 0 | 0 | 0 | 0 |

`count27.md`(판별 표, 세부 칸). 규칙의 띠("35판 가운데 31판 이상", §12.4/§13.6)에 견줄 수는 판 수 행이다: 고리 시작이 있는 판은 35판 가운데 30판이고, 없는 5판은 모두 oresund(경제 맵: 고리 일이 없음)다.

## 3. M2 켜짐 (항목 3; §7.1, §12.4)

| 칸 | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | 합 |
|---|---|---|---|---|---|---|
| 다시 엶(`rekill open`)이 있는 판 | 1 | 3 | 1 | 1 | 2 | 8 |
| 다시 엶 줄 수 | 1 | 8 | 4 | 1 | 4 | 18 |
| skip 줄: unseen | 45 | 28 | 52 | 42 | 50 | 217 |
| skip: notclosed | 24 | 6 | 19 | 11 | 25 | 85 |
| skip: spike | 16 | 7 | 7 | 28 | 27 | 85 |
| skip: enemy_bld | 3 | 13 | 22 | 0 | 7 | 45 |
| skip: own_bld | 0 | 0 | 0 | 2 | 1 | 3 |
| **n1** (다시 엶 때 8 이웃에 적 가시: 엄격 / 느슨) | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | — |
| **n2** (그 칸에 우리 하베스터·적 건물: 엄격 / 느슨) | 0 / 0 | 0 / 2 | 0 / 1 | 0 / 0 | 0 / 0 | — |
| **n3** (하베스터가 다시 서기 전 같은 칸을 두 번 엶) | 0 | 2 | 2 | 0 | 0 | 4 |

띠(§12.4 "4–20판")에 견줄 수: 다시 엶이 있는 판 8판. 다시 엶 목록(라운드, 칸)은 `count27.json`의 `rekill_opens`.

## 4. (ㄴ) 진짜 상대의 서버 사실, M1 (항목 4; §12.1, §12.2, §13.1, §13.4, §14)

정의(적용한 읽기, 판단을 요하는 곳은 "방법과 해석"): 고리 하베스터 = 고리 시작이 있었던 우리 Ti 하베스터(고리는 시작 때 살아 있거나 그 뒤 처음 태어난 하베스터에 붙임). **고리 다 선** = 붙은 고리 가운데 끝이 `done`인 것이 있음(r_c = max(done 라운드, 태어난 라운드) ≤ 죽음). 가시 죽음 = losstag 규칙(죽는 라운드나 앞 라운드에 피해와 곁 적 가시의 사격), 가른 가시 = 그 하베스터 칸을 처음 쏜 적 가시. 갈래 순서는 `ni27.py` 머리말.

| 칸 | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | 합 |
|---|---|---|---|---|---|---|
| 고리가 붙은 Ti 하베스터 | 17 | 27 | 29 | 31 | 27 | 131 |
| (고리만 있고 하베스터가 끝내 안 선 고리, 버려짐) | 12 | 8 | 6 | 10 | 9 | 45 |
| **고리 다 선 Ti 하베스터 (i)** | 8 | 14 | 19 | 15 | 10 | 66 |
|   그 가운데 가시에 죽음 | 5 | 1 | 3 | 9 | 6 | 24 |
|   그 가운데 다른 까닭으로 죽음(적 빌더 공격·센티넬·거너 등) | 0 | 7 | 0 | 0 | 3 | 10 |
|   그 가운데 판 끝에 살아 있음 | 3 | 6 | 16 | 6 | 1 | 32 |
| 가시 죽음 갈래: e1 (고리 시작 때 우리 건물이 덮었다가 사라짐) | 0 | 1 | 1 | 0 | 0 | 2 |
|   e7 (늦음, 창 안) | 0 | 0 | 0 | 1 | 0 | 1 |
|   e7x (창 밖; 설명 안 됨) | 0 | 0 | 0 | 0 | 0 | 0 |
|   e8a (지뢰가 적 빌더를 죽여 쓰임, 그 뒤 구멍) | 0 | 0 | 1 | 1 | 5 | 7 |
|   e8b (적이 지움: 빌더 공격 3번 / 가시 타격) | 4 | 0 | 0 | 0 | 0 | 4 |
|   e9 (제 지뢰를 부수고 지은 건물이 죽음) | 0 | 0 | 0 | 4 | 0 | 4 |
|   e10 (고리 시작 뒤 우리 임시 덮개가 사라짐) | 1 | 0 | 1 | 3 | 0 | 5 |
|   e11 (적 덮개를 부숨) | 0 | 0 | 0 | 0 | 0 | 0 |
|   e12 (부순 뒤 못 지음; 설명 안 됨) | 0 | 0 | 0 | 0 | 0 | 0 |
|   e13 (done인데 참값 구멍; 설명 안 됨) | 0 | 0 | 0 | 0 | 1 | 1 |
|   규칙 깨짐(지뢰가 선 칸에 가시) / 목록 밖 | 0 | 0 | 0 | 0 | 0 | 0 |
| **e8b + e11 장면** | 4 | 0 | 0 | 0 | 0 | 4 |
| 고리 다 선이 아닌 하베스터 (참고) | 9 | 13 | 10 | 16 | 17 | 65 |
|   그 가운데 가시에 죽음 | 6 | 4 | 3 | 11 | 12 | 36 |

고리 다 선이 **아닌** 하베스터의 가시 죽음 갈래(마지막 고리의 끝으로 가름; §14 `fail` = 설명 안 됨): EMPEROR Tung {'e3': 3, 'e7x_open': 2, 'nostand_unexplained': 1}; Pantheon {'e3': 2, 'e7x_open': 1, 'task_end': 1}; Torsko {'e3': 2, 'e7_open': 1}; Cookie SE {'e3': 8, 'no_ring_before': 2, 'task_end': 1}; Erebus {'e4_open': 3, 'e3': 5, 'no_ring_before': 1, 'e7x_open': 2, 'task_end': 1}


**(ㄴ)이 서는 조건의 사실 칸 (§13.1 (ii), 상대마다)**: 값만 적는다.

| 칸 | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | 합 |
|---|---|---|---|---|---|---|
| (i) 고리 다 선 하베스터 수 | 8 | 14 | 19 | 15 | 10 | 66 |
| (ii-a) 고리 지뢰가 적 빌더를 죽인 고리 다 선 하베스터 수 | 0 | 0 | 7 | 6 | 10 | 23 |
|     그 지뢰 죽임 수(합) | 0 | 0 | 13 | 7 | 16 | 36 |
| (ii-b) 고리 다 선 하베스터 곁에 적 빌더가 섰고(고리 칸의 체비쇼프 1 = 하베스터 체비쇼프 ≤ 2, **글자대로**) 9라운드 뒤 그 하베스터가 삶: 하베스터 수 | 8 | 12 | 11 | 12 | 10 | 53 |
| (ii-b') 같은 읽기에서 고리 칸 위(하베스터 체비쇼프 1)에 선 경우만 | 4 | 7 | 6 | 8 | 5 | 30 |
| (ii) 서는가 (a 또는 b가 1 이상) | 예 | 예 | 예 | 예 | 예 | — |

**서술(§12.1, 결정에 안 씀)**: 우리 Ti 하베스터의 가시 죽음 몫을 v20 holdn 창(같은 상대, 같은 맵 일곱, oresund 뺌)과 나란히(`spikeshare27.md`):

| opponent | PKG2: Ti harvesters / spike-killed | PKG2 born <= r150 / spike-killed (any time) | PKG2 ring-complete / spike-killed | v20: Ti harvesters / spike-killed | v20 born <= r150 / spike-killed |
|---|---|---|---|---|---|
| EMPEROR Tung | 20 / 11 | 16 / 11 | 8 / 5 | 21 / 9 | 16 / 9 |
| Pantheon | 31 / 5 | 28 / 5 | 14 / 1 | 25 / 7 | 21 / 6 |
| Torsko | 35 / 6 | 33 / 5 | 19 / 3 | 44 / 13 | 38 / 12 |
| Cookie SE | 34 / 21 | 27 / 17 | 15 / 9 | 32 / 23 | 28 / 23 |
| Erebus | 41 / 20 | 22 / 14 | 10 / 6 | 26 / 18 | 21 / 17 |
| all | 161 / 63 | 126 / 52 | 66 / 24 | 148 / 70 | 124 / 67 |

판별 표(고리 하베스터 130여 줄)와 갈래 정보는 `ni27.md`, `ni27.json`.

## 5. (ㄱ) 바탕 기록 위의 켬 (항목 5; §13.3, §14, §7.2 비용, §13.5)

`run2g.py`(v20 holdn 35판, 팔 PKG2_NOM2 = base26+P5+M1, 바탕 PKG2_BASE = base26+P5, 같은 인형, FROM = 두 팔 r_div 가운데 이른 쪽 − 1) 다음 `ga27.py`. 스모크 시험 `experiments/2026-11-26-build-pkg2/ga.md`와 **수가 같다**(바탕에 가시 죽음 22판, 막힘 18판, 상대별 3/4, 4/4, 2/3, 4/5, 5/6).

```
counts: {'games': 35, 'with_kill': 22, 'arm_mine_on_S_before': 12, 'death_blocked': 18, 'death_h_alive': 18, 'death_spike_on_S': 4, 'death_mine_kill_games': 9, 'death_retry_games': 7, 'death_base_alive': 0, 'death_cost_miss': 12, 'shot_blocked': 18, 'shot_h_alive': 18, 'shot_spike_on_S': 4, 'shot_mine_kill_games': 8, 'shot_retry_games': 7, 'shot_base_alive': 0, 'shot_cost_miss': 13}
by opponent (blocked / with_kill; blocked cases with cost miss):
- EMPEROR Tung {'with_kill': 4, 'death_blocked': 4, 'death_base_alive': 0, 'death_cost_miss': 3, 'shot_blocked': 4, 'shot_base_alive': 0, 'shot_cost_miss': 3}
- Pantheon {'with_kill': 4, 'death_blocked': 3, 'death_base_alive': 0, 'death_cost_miss': 2, 'shot_blocked': 3, 'shot_base_alive': 0, 'shot_cost_miss': 3}
- Torsko {'with_kill': 3, 'death_blocked': 2, 'death_base_alive': 0, 'shot_blocked': 2, 'shot_base_alive': 0, 'death_cost_miss': 2, 'shot_cost_miss': 2}
- Cookie SE {'with_kill': 5, 'death_blocked': 4, 'death_base_alive': 0, 'death_cost_miss': 3, 'shot_blocked': 4, 'shot_base_alive': 0, 'shot_cost_miss': 3}
- Erebus {'with_kill': 6, 'death_blocked': 5, 'death_base_alive': 0, 'death_cost_miss': 2, 'shot_blocked': 5, 'shot_base_alive': 0, 'shot_cost_miss': 2}
```

**막힘 판의 비용 수량**(R = r_death 읽기; R = r_shot은 `ga27.json`; 정의는 `ga27.py` 머리말):

| game | opponent | map | horizon | arm / base connected rounds | revived delivery Ti | mines (Ti) | k% x spend = multiplier Ti | job-m rounds (Ti) | spent Ti | cost miss |
|---|---|---|---|---|---|---|---|---|---|---|
| 1304b08d_3 | Pantheon | fano | [41, 81] | 5 / 0 | 12.5 | 7 (88) | 7% x 140 = 9.8 | 12 (30.0) | 127.8 | True |
| 1304b08d_5 | Pantheon | hallands | [225, 265] | 19 / 0 | 47.5 | 1 (13) | 1% x 80 = 0.8 | 12 (30.0) | 43.8 | False |
| 1304b08d_7 | Pantheon | heimaey | [200, 240] | 0 / 0 | 0.0 | 2 (24) | 2% x 56 = 1.1 | 3 (7.5) | 32.6 | True |
| 539a6e1a_3 | EMPEROR Tung | fano | [61, 101] | 0 / 0 | 0.0 | 2 (25) | 2% x 240 = 4.8 | 27 (67.5) | 97.3 | True |
| 539a6e1a_4 | EMPEROR Tung | dovre | [70, 110] | 41 / 0 | 102.5 | 4 (42) | 4% x 376 = 15.0 | 4 (10.0) | 67.0 | False |
| 539a6e1a_5 | EMPEROR Tung | hallands | [66, 106] | 0 / 0 | 0.0 | 5 (64) | 5% x 133 = 6.7 | 15 (37.5) | 108.2 | True |
| 539a6e1a_7 | EMPEROR Tung | heimaey | [73, 113] | 0 / 0 | 0.0 | 2 (22) | 2% x 74 = 1.5 | 3 (7.5) | 31.0 | True |
| a5638776_4 | Torsko | dovre | [85, 125] | 41 / 0 | 102.5 | 4 (44) | 4% x 328 = 13.1 | 30 (75.0) | 132.1 | True |
| a5638776_5 | Torsko | hallands | [172, 196] | 0 / 0 | 0.0 | 0 (0) | 0% x 129 = 0.0 | 1 (2.5) | 2.5 | True |
| b2739e33_1 | Cookie SE | senja | [60, 100] | 41 / 0 | 102.5 | 5 (61) | 5% x 271 = 13.6 | 5 (12.5) | 87.0 | False |
| b2739e33_3 | Cookie SE | fano | [31, 71] | 0 / 0 | 0.0 | 5 (66) | 5% x 238 = 11.9 | 8 (20.0) | 97.9 | True |
| b2739e33_5 | Cookie SE | hallands | [64, 104] | 41 / 0 | 102.5 | 7 (89) | 7% x 469 = 32.8 | 11 (27.5) | 149.3 | True |
| b2739e33_7 | Cookie SE | heimaey | [119, 159] | 0 / 0 | 0.0 | 0 (0) | 0% x 218 = 0.0 | 1 (2.5) | 2.5 | True |
| ee861731_1 | Erebus | senja | [40, 80] | 41 / 0 | 102.5 | 5 (61) | 5% x 294 = 14.7 | 5 (12.5) | 88.2 | False |
| ee861731_3 | Erebus | fano | [27, 67] | 33 / 0 | 82.5 | 2 (26) | 2% x 176 = 3.5 | 4 (10.0) | 39.5 | False |
| ee861731_4 | Erebus | dovre | [54, 94] | 41 / 0 | 102.5 | 4 (42) | 4% x 343 = 13.7 | 4 (10.0) | 65.7 | False |
| ee861731_6 | Erebus | tjorn | [251, 291] | 0 / 0 | 0.0 | 2 (27) | 2% x 0 = 0.0 | 5 (12.5) | 39.5 | True |
| ee861731_7 | Erebus | heimaey | [50, 90] | 0 / 0 | 0.0 | 2 (24) | 2% x 120 = 2.4 | 3 (7.5) | 33.9 | True |

**막히지 않은 판(4)의 §7.2 갈래용 사실**(두 읽기 모두 같은 4판):

- 1304b08d_6 Pantheon tjorn: 바탕 H (13, 16) r_death 82, 가시 S (14, 16)(놓임 73); 팔: 가시가 S에 섬 82, H 삶 False, 팔 고리 [[32, 32, 'done', 0]], 팔 하베스터 [[34, 82]] → `arm_harvester_died_by_spike_near_R`, 갈래 ['complete:e1', {'bld': [19, 59, 'conveyor', 1, 858433741]}]
- a5638776_3 Torsko fano: 바탕 H (8, 1) r_death 56, 가시 S (7, 2)(놓임 47); 팔: 가시가 S에 섬 56, H 삶 False, 팔 고리 [[9, 26, 'ti', 6], [57, 95, 'ti', 6]], 팔 하베스터 [[25, 56], [94, None]] → `arm_harvester_died_by_spike_near_R`, 갈래 ['open:e3', {'why': 'ti', 'end_r': 26}]
- b2739e33_4 Cookie SE dovre: 바탕 H (15, 7) r_death 134, 가시 S (15, 8)(놓임 125); 팔: 가시가 S에 섬 134, H 삶 False, 팔 고리 [], 팔 하베스터 [] → `no_arm_harvester_on_ore`, 갈래 None
- ee861731_5 Erebus hallands: 바탕 H (21, 25) r_death 54, 가시 S (21, 26)(놓임 45); 팔: 가시가 S에 섬 54, H 삶 False, 팔 고리 [[32, 45, 'spiked', 6]], 팔 하베스터 [[42, 54]] → `arm_harvester_died_by_spike_near_R`, 갈래 ['open:e7x_open', {'window_end': 44}]

## 6. 해로움 (항목 6; §13.2, 같은 인형 시점)

팔 = pkg2log react 판, 반사실 = PKG2_NOM1(M1 끔) react 판, 둘 다 서버 판 기록에서 FROM부터. `None`은 그 판이 그 라운드 전에 끝남. "고리 행동" = 팔의 첫 `ring mine`/`ring job`/`mine_yield` 줄이 r_part나 r_part − 1에 있음.

per opponent (counts over the 7 games; r150 sums over games where both runs reach r150):

| quantity | EMPEROR Tung | Pantheon | Torsko | Cookie SE | Erebus | all |
|---|---|---|---|---|---|---|
| games | 7 | 7 | 7 | 7 | 7 | 35 |
| same_game_no_divergence | 1 | 1 | 1 | 1 | 1 | 5 |
| first_div_ring_action | 6 | 6 | 6 | 6 | 5 | 29 |
| first_div_not_ring_action | 0 | 0 | 0 | 0 | 1 | 1 |
| r150_present | 6 | 6 | 4 | 6 | 7 | 29 |
| arm_higher_r150 | 1 | 0 | 1 | 1 | 0 | 3 |
| equal_r150 | 4 | 5 | 2 | 3 | 3 | 17 |
| arm_lower_r150 | 1 | 1 | 1 | 2 | 4 | 9 |
| harm_candidate | 1 | 0 | 1 | 1 | 2 | 5 |
| sum_r150_arm_present | 10 | 14 | 16 | 19 | 10 | 69 |
| sum_r150_cf | 12 | 15 | 17 | 23 | 19 | 86 |
| spike_deaths_arm_part_150 | 8 | 2 | 0 | 4 | 7 | 21 |
| spike_deaths_cf_part_150 | 6 | 1 | 0 | 0 | 3 | 10 |
| spike_deaths_arm_total | 11 | 5 | 6 | 21 | 15 | 58 |
| spike_deaths_cf_total | 7 | 2 | 5 | 3 | 7 | 24 |

판별 표(35줄, 결과 승자 포함)는 `react27.md` 6절.

## 7. M2 몫 (항목 7; §7.2 M2)

판마다 첫 다시 엶. 서버 보기 = 서버 판(팔) 대 nom2log react(반사실), 같은 인형 보기 = pkg2log react 대 nom2log react. 적중 형 = 엶 뒤 40라운드 안에 그 칸에 우리 Ti 하베스터가 서고 r_c..r_c+4가 이어짐 + 반사실에는 그 창에 그 칸 하베스터 없음.

| game | opponent | map | opens (r, tile) | first | FROM / r_part | server view: harvester born in window / connected first / stays 5 / hit / indistinguishable | miss facts (server view) | same-puppet view: hit / indist. | task_drop at tile | ghost skip at tile |
|---|---|---|---|---|---|---|---|---|---|---|
| d330ff23_4 | EMPEROR Tung | dovre | [(192, (25, 29))] | [192, (25, 29)] | 194 / 195 | [] / None / None / False / None | enemy_bld []; new_spike_8n []; game_end False | False / None | [] | [196] |
| 9b01ccd6_1 | Pantheon | senja | [(50, (22, 17)), (57, (23, 18)), (83, (22, 17))] | [50, (22, 17)] | 51 / 52 | [(72, 74), (79, 81)] / 72 / False / False / False | built [(72, 74), (79, 81)]; stays_5=False; h_death 74 spike_death=False; rings [(54, 61, 'done', 4), (89, 89, 'done', 0)]; cf_has_harvester=[] | False / False | [(80, 'finish_done:delivered'), (95, 'finish_blocked:enemy_bld')] | [53, 88] |
| 9b01ccd6_4 | Pantheon | dovre | [(123, (19, 19)), (124, (19, 19))] | [123, (19, 19)] | 125 / 126 | [] / None / None / False / None | enemy_bld [(124, 'barrier')]; new_spike_8n []; game_end False | False / None | [] | [131] |
| 9b01ccd6_5 | Pantheon | hallands | [(348, (25, 21)), (480, (25, 21)), (622, (25, 17))] | [348, (25, 21)] | 354 / 355 | [] / None / None / False / None | enemy_bld []; new_spike_8n []; game_end False | False / None | [(357, 'finish_done:claim_only')] | [] |
| e54891ce_5 | Torsko | hallands | [(433, (9, 5)), (435, (9, 5)), (917, (5, 9)), (918, (5, 9))] | [433, (9, 5)] | 434 / 435 | [] / None / None / False / None | enemy_bld []; new_spike_8n [436]; game_end False | False / None | [] | [] |
| 6fb6ec3e_4 | Cookie SE | dovre | [(125, (1, 5))] | [125, (1, 5)] | 126 / 127 | [] / None / None / False / None | enemy_bld []; new_spike_8n []; game_end False | False / None | [(137, 'finish_done:delivered')] | [] |
| 2e944f24_1 | Erebus | senja | [(174, (4, 7)), (414, (23, 7))] | [174, (4, 7)] | 173 / 174 | [] / None / None / False / None | enemy_bld []; new_spike_8n []; game_end False | False / None | [] | [] |
| 2e944f24_4 | Erebus | dovre | [(144, (11, 11)), (473, (5, 1))] | [144, (11, 11)] | 144 / 145 | [] / None / None / False / None | enemy_bld [(146, 'barrier')]; new_spike_8n []; game_end False | False / None | [(147, 'finish_blocked:enemy_bld')] | [] |

per opponent: {'EMPEROR Tung': {'games_with_reopen': 1, 'opens': 1, 'sv_harvester_in_window': 0, 'sv_hit': 0, 'sv_indistinguishable': 0, 'sp_hit': 0, 'sp_indistinguishable': 0}, 'Pantheon': {'games_with_reopen': 3, 'opens': 8, 'sv_harvester_in_window': 1, 'sv_hit': 0, 'sv_indistinguishable': 0, 'sp_hit': 0, 'sp_indistinguishable': 0}, 'Torsko': {'games_with_reopen': 1, 'opens': 4, 'sv_harvester_in_window': 0, 'sv_hit': 0, 'sv_indistinguishable': 0, 'sp_hit': 0, 'sp_indistinguishable': 0}, 'Cookie SE': {'games_with_reopen': 1, 'opens': 1, 'sv_harvester_in_window': 0, 'sv_hit': 0, 'sv_indistinguishable': 0, 'sp_hit': 0, 'sp_indistinguishable': 0}, 'Erebus': {'games_with_reopen': 2, 'opens': 4, 'sv_harvester_in_window': 0, 'sv_hit': 0, 'sv_indistinguishable': 0, 'sp_hit': 0, 'sp_indistinguishable': 0}}

## 8. 상대의 반응 R1–R4 (항목 8; §7.3, §12.4)

### R1 new enemy spikes near our belts within Chebyshev 6 of our core in [ring end, +40], arm vs cf (pairs = games with a done ring in the arm)

| opponent | pairs | arm > cf | equal | arm < cf | spikes arm | spikes cf | pairs where the two runs are the same game |
|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 4 | 1 | 3 | 0 | 5 | 3 | 0 |
| Pantheon | 5 | 1 | 4 | 0 | 8 | 7 | 0 |
| Torsko | 6 | 1 | 4 | 1 | 6 | 6 | 0 |
| Cookie SE | 6 | 3 | 3 | 0 | 13 | 7 | 0 |
| Erebus | 4 | 2 | 2 | 0 | 14 | 10 | 0 |

### R2 complete-ring scenes (server game): an enemy spike at Chebyshev 2 of the harvester next to a ring tile in [r_c, r_c + 40]; erasure of ring mines and rounds to the next enemy spike on the tile

| opponent | scenes | scenes with such a spike | ring mines erased by enemy spike/attack (in or just after window) | of those, an enemy spike later stood on the tile | rounds erasure -> spike |
|---|---|---|---|---|---|
| EMPEROR Tung | 8 | 0 | 8 | 5 | [1, 4, 12, 21, 95] |
| Pantheon | 14 | 1 | 0 | 0 | [] |
| Torsko | 19 | 1 | 1 | 1 | [424] |
| Cookie SE | 15 | 2 | 1 | 0 | [] |
| Erebus | 10 | 2 | 2 | 0 | [] |

### R3 our ring mines that killed enemy builders (server game)

| opponent | games with >= 1 kill | kills | games |
|---|---|---|---|
| EMPEROR Tung | 0 | 0 | 7 |
| Pantheon | 0 | 0 | 7 |
| Torsko | 5 | 16 | 7 |
| Cookie SE | 4 | 17 | 7 |
| Erebus | 5 | 26 | 7 |
| all | 14 | 59 | 35 |

### R4 approaches (enemy builder within Chebyshev 1..2 of a ring-complete harvester in [r_c, r_c + 40]) that left without standing on a ring tile / placing near / dying, arm vs cf

| opponent | scenes | approaches arm / cf | left arm / cf | stood ring tile arm / cf | placed near arm / cf | died arm / cf | scenes same game |
|---|---|---|---|---|---|---|---|
| EMPEROR Tung | 8 | 9 / 6 | 6 / 5 | 2 / 1 | 2 / 0 | 0 / 0 | 0 |
| Pantheon | 14 | 11 / 8 | 7 / 6 | 3 / 2 | 2 / 1 | 0 / 0 | 0 |
| Torsko | 19 | 23 / 10 | 8 / 7 | 10 / 3 | 0 / 0 | 5 / 1 | 0 |
| Cookie SE | 15 | 8 / 5 | 2 / 3 | 3 / 2 | 1 / 0 | 4 / 0 | 0 |
| Erebus | 9 | 7 / 8 | 0 / 4 | 2 / 4 | 1 / 0 | 5 / 1 | 0 |

## 9. 지렛대 서술 (항목 9; `experiments/2026-11-26-lever-count/` 정의: graphfeat connected_ti, 그 라운드 턴 뒤 상태)

r100, r150의 코어까지 이어진 Ti 하베스터 수, PKG2 서버 판 대 v20 holdn 창(같은 상대, 같은 맵). 자리가 다른 쌍(Cookie SE, Erebus: v27 A / v20 B)이 있어 같은 자리 쌍만의 표와 자리 무시 표를 둘 다 적는다. 고정(pin)은 v20 티켓과 v27 티켓이 같다(`ops/challenges.jsonl`의 `pin_match`, 다섯 모두 같은 id).

## per opponent, same-seat pairs only: sum of connected_ti (v27 vs v20), games

| opponent | pairs | r100 v27 | r100 v20 | r150 v27 | r150 v20 |
|---|---|---|---|---|---|
| EMPEROR Tung | 7 | 9 | 9 | 10 | 9 |
| Pantheon | 7 | 15 | 10 | 14 | 10 |
| Torsko | 7 | 28 | 26 | 16 | 15 |
| all same-seat pairs | 21 | 52 | 45 | 40 | 34 |

## per opponent, ALL pairs regardless of seat (seat differs for Cookie SE and Erebus), both games present at the round; with / without oresund (economy map)

| opponent | pairs r150 | r150 v27 | r150 v20 | pairs r150 without oresund | r150 v27 | r150 v20 | pairs r100 | r100 v27 | r100 v20 |
|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | 6 | 24 | 20 | 5 | 16 | 12 | 7 | 24 | 19 |
| EMPEROR Tung | 6 | 10 | 9 | 5 | 2 | 1 | 7 | 9 | 9 |
| Erebus | 7 | 10 | 8 | 6 | 2 | 0 | 7 | 11 | 9 |
| Pantheon | 7 | 14 | 10 | 6 | 6 | 2 | 7 | 15 | 10 |
| Torsko | 4 | 16 | 15 | 3 | 8 | 7 | 7 | 28 | 26 |
| all | 30 | 74 | 62 | 25 | 34 | 22 | 35 | 87 | 73 |

all 35 v27 games: mean connected_ti r100 2.49, r150 2.48 (n=35)
판별 표(35줄)는 `lever27.md`.

## 10. 방법과 해석 (규칙 문장이 정하지 않아 내가 고른 것; 메인 세션이 뒤집어도 됨)

- **참값 판**: 서버 판 리플레이가 참값이다. DL 줄은 pkg2log 기록 판(서버 판과 첫 갈림 없음, §1)의 stderr이므로 서버 봇이 한 일과 같다.
- **"고리 시작이 있는 판"** (§13.6 띠): k = 0 시작(둘레에 깔 칸이 없음)도 시작으로 셌다. k ≥ 1 몫도 같이 적었다(둘 다 30). oresund 5판은 고리 일이 없어 상한이 30이다(§12.4 "35판 가운데 31판 이상"은 이 상한을 안 봤다).
- **m2**: 규칙 글자대로 "하베스터가 참값으로 이미 없는데 지뢰를 놓고 광석이 놓는 빌더의 시야(r² ≤ 20) 안"을 셌다. 켜짐 10줄은 **전부 `ring_early`(h=0) 지뢰**다: 앞 하베스터가 죽은 뒤 같은 일의 새 하베스터를 짓기 전에 깐 것이다. 8줄은 40라운드 안에 하베스터가 섰고(따라온 새 하베스터), 2줄(d330ff23_5 hallands)은 끝내 안 섰다(버려진 일찍 고리, §13.4 B7이 m2에서 빼고 따로 세라는 쪽). 앎 갈래(시야 밖)는 0이다. 둘을 어떻게 읽을지는 메인 세션이 정한다(내 읽기는 어느 쪽도 0으로 바꾸지 않았다).
- **버려진 `ring_early`(B7)**: 끝 줄이 있고 `h=0`, 일찍 지뢰 > 0인 고리를 셌다. 끝 까닭별로 적었다(done이 대부분): 하베스터가 끝내 서지 않았는지는 (ㄴ) 표의 "하베스터가 끝내 안 선 고리"(한 광석의 고리 가운데 하베스터가 그 뒤 안 선 것)와 다른 칸이다.
- **흔들림**: "같은 하베스터에 고리 시작 둘"을 `ni27.assign`(고리가 시작 때 살아 있거나 곧 태어날 하베스터에 붙음)으로 셌다. "같은 광석"(앞 빌드의 count.md 정의, 광석 33)도 `ores_with_2plus_starts`에 있다.
- **고리 다 선**: 붙은 고리 가운데 끝이 `done`인 것이 하나라도 있으면(가장 이른 done) 그 하베스터를 "고리 다 선"으로 센다. r_c = max(done 라운드, 하베스터 태어남). `ring_early`가 하베스터 서기 전에 done으로 끝난 것도 센다(h=0). 고리가 나중에 구멍이 나도 "다 선"에 남는다(구멍은 e8/e9/e10/e11).
- **갈래 순서**(복수가 맞을 때): 고리가 done이기 전에 가시가 놓였으면 e7(창 = 고리 시작 + 2k + 멈춘 라운드, 끝 줄의 `paused`) 또는 e7x(창 밖); 아니면 done 라운드의 그 칸 상태 X: 우리 지뢰 → 사라진 까닭(지뢰 터짐 = e8a, 적 빌더 공격이 그 라운드 앞 4라운드 안 = e8b, 적 가시 사격 = e8b, 우리 `mine_yield` 줄 = ours → 그 뒤 우리 건물이 서고 죽음 = e9, 짓지 못함 = e12); 우리 다른 건물 → 고리 시작 전에 선 것 e1, 시작 뒤에 선 것 e10; 적 건물이 값없이 사라짐 = e11(피해로 죽은 것은 "목록 밖"); done 라운드에 그 칸이 비었는데 고리 시작·진행 중 우리 건물이 덮었다가 done 전에 사라진 것은 e1/e10, 그것도 아니면 e13. e2(§7.2)는 e8b에 합쳤다(§13.1 e8b가 같은 일).
- **e8b의 "3번 공격"**: 적 빌더 공격 이벤트(그 칸을 겨눔)가 지뢰 사라진 라운드 앞 4라운드 안에 있으면 e8b(attack)로 셌다. R-MIN-02 값은 그대로다. e8b 판별은 `ni27.json`의 `branch_info`.
- **e4(defend/emergency 멈춤)**: 고리 다 선 하베스터에는 해당 없음(done으로 끝났으니). 고리 다 선이 아닌 하베스터에서 가시가 놓이기 전에 그런 멈춤이 있고 고리가 안 끝났으면 `e4_open`.
- **고리 다 선이 아닌 하베스터의 갈래**(참고 표): 마지막 고리의 끝 까닭으로 가름. `spiked` 끝, 끝 줄 없음(가시가 놓일 때까지 열림)은 고리 시작 + 2k + 멈춘 라운드 창에 견줘 e7 / e7x로 나눴다(창 밖 e7x는 "설명 안 됨" 후보). 창은 라운드 수이고 빌더가 다른 일로 걸은 시간도 든다(긴 걸음이 e7x가 되는 판이 있음).
- **(ㄴ) 조건 (ii-b)**: "하베스터 곁(고리 칸의 체비쇼프 1)에 적 빌더가 섰고"를 글자대로 "적 빌더가 고리 칸에서 체비쇼프 ≤ 1 = 하베스터에서 체비쇼프 1–2"로 읽어 셌다(느슨). 고리 칸 위(하베스터 체비쇼프 1)만 읽는 좁은 읽기(ii-b')도 적었다. 둘 다 "그 라운드 r에 적 빌더가 있고 r + 9에 그 하베스터가 우리 것으로 서 있음"이며 r ≥ r_c, 하베스터 죽음 전이다. r + 9가 판 끝 뒤면 세지 않았다. 적 빌더가 우리 시야에 있었는지는 보지 않는다(참값).
- **(ㄴ) 조건 (ii-a)**: 고리 칸(하베스터 체비쇼프 1)에 선 우리 지뢰가 적 빌더에게 터진 일(`mine_triggered`, 피해자가 적 빌더)을 센다. 지뢰가 어느 고리 일로 놓였는지는 가리지 않고 그 하베스터의 고리 칸이면 센다.
- **(ㄱ) 비용**: 지평 = min(바탕의 같은 칸 하베스터가 다시 섬, 팔 하베스터 죽음, R + 40)에 판 끝을 더함. 지뢰 값은 DL의 `hc`(하베스터 값)에서 floor(6 × (hc + 0.5) / 20)로 구했다(정확한 배율 = hc/20 사이; ±1 Ti 오차 가능). 배율 값 k% × 지출에서 지출은 리플레이에서 되살린 배율(건물 +1/+5/+10/+20 %)로 floor(기본값 × 배율)을 라운드 시작 값으로 합했다(같은 라운드 여러 짓기 순서는 모름, 어림). 되살린 배달 = (팔 이어진 라운드 − 바탕 이어진 라운드) × 2.5, 이어짐은 graphfeat 흐름 그래프의 코어 도달(그 하베스터 칸). 일 지연 = 그 광석의 고리(시작 ≤ 지평)의 `ring job` 줄 수(지평 안, 멈춤 뺌) × 2.5. 막힘(둘 다 읽기 두 가지)은 §13.3의 두 번째 형이 아니라 첫 형(가시가 S에 안 섬 + R+9에 H 삶)만 "막힘"으로 셌다(스모크와 같음, 두 읽기에서 같은 18).
- **(ㄱ) "막히지 않은" 판의 갈래**: `explain_nonblocked`(같은 `ni27` 갈래 함수)로 팔의 그 광석의 고리와 하베스터를 적었다. 팔에 그 광석의 고리도 하베스터도 없는 판(b2739e33_4)은 §7.2 갈래 목록에 칸이 없다("목록에 없는 모든 까닭"인지 "구분 안 됨: 두 팔이 고리 시작 전에 갈림"인지는 규칙이 정하지 않음).
- **해로움 후보**(§7.2): "팔의 r150 이어진 Ti 수 < 반사실"이고 "첫 갈림이 고리 행동"이고 "그 사이 가시 죽음의 차이가 없음"을 동시에 만족하는 판. "그 사이" = [r_part, 150]의 Ti 하베스터 가시 죽음 수(팔 = 반사실). "고리 행동" = 팔의 첫 고리/yield 줄이 r_part 또는 r_part − 1에 있음. 2e944f24_6(tjorn)은 첫 줄 133, r_part 135라서 고리 행동이 아닌 것으로 셌다(앞 걸음 줄이 상태를 바로 가르지 않음). 어느 쪽 판도 r150 전에 끝나면(표의 None) 해로움 후보가 될 수 없다.
- **M2 몫**: 판마다 첫 다시 엶(r_o)만 봤다(F4). 이어짐은 r_c(엶 뒤 처음 이어진 라운드) .. r_c+4 모두 이어짐으로 읽었다("4라운드 넘게" = 5라운드 연속). 갈래는 적 건물이 먼저 섬 / 새 적 가시(8 이웃, 엶 뒤 40라운드 안) / 판 끝 / 하베스터가 섰으나 이어지지 않음·죽음으로 사실만 적었고, "유령 일"과 "받은 일꾼 없음"은 로그에서 가를 직접 줄이 없어 `DL task_drop`(그 광석, 엶 뒤 60라운드)과 `DL commit claim ghost skip`(P5)을 그대로 적었다. 둘을 가르지 못한 판은 "목록 밖"으로 남는다.
- **R1**: 고리 장면 = 팔의 `done`으로 끝난 모든 고리의 [끝, +40] 창의 합집합. 새 적 가시 = 그 창 안에 놓인 적 가시 가운데 우리 코어 왼쪽 위 타일 기준 체비쇼프 ≤ 6이고 놓일 때 곁(체비쇼프 1)에 우리 컨베이어·스플리터가 있는 것. 같은 창을 반사실에도 대었다. 짝 = 그런 고리가 팔에 있는 판.
- **R2**: 서버 판의 고리 다 선 장면마다 [r_c, 죽음 또는 r_c+40]에 하베스터에서 체비쇼프 정확히 2이고 그 고리 칸 하나에서 체비쇼프 ≤ 1인 적 가시가 살아 있었나. "보이면"은 참값으로 읽었다(우리 시야는 안 봄). 지운 뒤 다시 놓기까지: 그 하베스터 고리 칸의 우리 지뢰가 적 가시·적 빌더 공격으로 사라진 라운드 → 그 칸에 놓인 다음 적 가시의 라운드. 창을 20라운드 넘겨 지워진 것까지 넣었다.
- **R3**: 우리 지뢰 가운데 그 칸이 어느 `ring start`의 하베스터 체비쇼프 1 칸인 것이 적 빌더에게 터진 일(서버 판). 판 수와 죽임 수.
- **R4**: 다가옴 = 고리 다 선 하베스터에서 체비쇼프 1–2 안에 든 적 빌더의 한 번 머묾(틈 ≤ 1라운드), [r_c, r_c+40]. "떠남" = 고리 칸(체비쇼프 1)에 서지 않고, 하베스터 체비쇼프 1 안에 건물을 짓지 않고(`builder_build`), 죽지 않은 것. 팔 = 같은 인형 react 팔(그 팔의 고리 다 선 하베스터), 반사실 = M1 끈 react 판에서 같은 칸의 같은 창(그 칸에 우리 하베스터가 서 있는 라운드만). 반사실에는 고리가 없다.
- **지렛대**: 정의는 lever26 그대로(`connected_ti`, 상태는 그 라운드 턴 뒤). 두 창의 판이 r150 전에 끝난 쌍은 그 칸에서 뺐다. oresund는 경제 맵이라 모든 하베스터가 이어져 8로 같다(표에 있음, 따로 뺀 합도 적음).
- **비교 한계**: 이 자료는 판정이 아니다. 서버 35판과 반사실 판은 같은 인형 아래 닫힌 계산이고 상대의 반응(R)은 인형이 정한다는 점은 §12.1이 이미 적었다.

## 11. 막힌 것

- 막힌 것 없음. 접근 못 한 도구·자료 없음. 로그인(fcode)은 되어 있었다.
- 스크래치 경로: 낡은 스크립트의 하드코딩 경로(`eda0b06a-…`)는 이 컨테이너에 없어서 `$FLORENT_SCRATCH`로 바꿔 새 폴더에 사본으로 썼다(`common27.py`가 `FLORENT_SCRATCH`를 요구함).