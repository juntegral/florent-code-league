# 논증 9 서버 시험 재료 (1단계 기계 일, 판정 없음)

## 1. 로컬 재현의 같음 (판마다, 올린 폴더 그대로, 기록 인형, 같은 자리·mapSeed, --tle 10)

| 창 | 판 | 서버 판과 같음(first_divergence null) | 같지 않음 | 진단 복사본(log)도 같지 않음 |
|---|---|---|---|---|
| base | 35 | 34 | 1 | 0 |
| holdn | 35 | 35 | 0 | 0 |
| ring | 35 | 34 | 1 | 0 |
| fold | 35 | 35 | 0 | 0 |

같지 않은 판 (플레인 폴더 실행 기준):

| 창 | 상대 | 맵 | 자리 | 처음 갈린 라운드 | 진단 복사본의 갈림 | 판 길이(서버/로컬) | 갈린 개체(첫 줄) | DL 출처 |
|---|---|---|---|---|---|---|---|---|
| base | Pantheon | tjorn | B | 141 | - | 1000/1000 | entities: server only [], local only [], changed [(16358984, ('builder_bot', '(20, 4)', '40', 'None', 'B'), ('builder_bot', '(20, 5)', '40', 'None', ' | plain, UNRELIABLE after round 141 (plain diverged; log copy n/a) |
| ring | Cookie SE | tjorn | A | 830 | None | 1000/1000 | entities: server only [], local only [], changed [(633528899, ('builder_bot', '(21, 2)', '40', 'None', 'A'), ('builder_bot', '(21, 3)', '40', 'None',  | armlog copy (plain run diverged at 830) |

결과(승자) 같음: 서버 대 로컬 판 결과가 다른 판: []

## 2. DL 줄 수 (창마다, 로컬 재현의 우리 쪽 줄)

- base: line.duel/guard/keep=19 (판 12); line.duel/in_vision.clocked/alert=212 (판 27); line.duel/in_vision.clocked/duel_spike=78 (판 20); line.duel/in_vision.clocked/duel_stop=12 (판 8); line.duel/out_vision.clocked/duel_spike=25 (판 9); line.duel/out_vision.clocked/duel_stop=4 (판 3)
- holdn: line.duel/guard/keep=21 (판 13); line.duel/in_vision.clocked/alert=189 (판 26); line.duel/in_vision.clocked/duel_spike=67 (판 19); line.duel/in_vision.clocked/duel_stop=8 (판 4); line.duel/out_vision.clocked/duel_spike=28 (판 10); line.duel/out_vision.clocked/duel_stop=5 (판 3); line.heal/harvester_hold/heal=3 (판 2); line.heal/harvester_hold/keep=3 (판 2)
- ring: chain.plan/ring/barrier=7 (판 7); line.duel/guard/keep=9 (판 7); line.duel/in_vision.clocked/alert=169 (판 27); line.duel/in_vision.clocked/duel_spike=57 (판 21); line.duel/in_vision.clocked/duel_stop=9 (판 7); line.duel/out_vision.clocked/duel_spike=31 (판 11); line.duel/out_vision.clocked/duel_stop=1 (판 1)
- fold: line.duel/guard/keep=12 (판 10); line.duel/in_vision.clocked/alert=164 (판 28); line.duel/in_vision.clocked/duel_spike=58 (판 20); line.duel/in_vision.clocked/duel_stop=10 (판 6); line.duel/out_vision.clocked/duel_spike=35 (판 8); line.duel/out_vision.clocked/duel_stop=7 (판 6); strike/fold/fold_end=12 (판 8); strike/fold/fold_start=22 (판 16)

## 3. C1n (v20, holdn): 켜짐, 장면, 앎, 켜짐 빠짐, 잘못 켜짐

판 35. 켜짐 = DL `line.heal harvester_hold heal`(잡기 줄). 장면 = 가시 곁 산 H, 줄 코어까지 이어짐, 줄 칸 모두 모든 산 적 가시 사거리 밖, 서는 칸까지 m<=6 (참값, 서버 판). 앎 = 위에 더해 곁 가시가 한 빌더 시야(r2 20), 곁 가시 하나, hold_in_time, 다른 빌더가 서는 칸에 없음(공격조·비상은 리플레이로 볼 수 없음).

| 상대 | 맵 | 자리 | 잡기 수 | keep 수 | 장면(가시 곁 H) 에피소드 | 그중 참값 장면 | 참값+앎 | 켜짐 빠짐 | 참값 장면 라운드 | DL 출처 |
|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | senja | B | 2 | 1 | 5 | 1 | 1 | 0 | 24 | plain |
| Cookie SE | oresund | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Cookie SE | fano | B | 0 | 0 | 9 | 0 | 0 | 0 | 0 | plain |
| Cookie SE | dovre | B | 0 | 0 | 6 | 0 | 0 | 0 | 0 | plain |
| Cookie SE | hallands | B | 0 | 0 | 8 | 2 | 1 | 1 | 3 | plain |
| Cookie SE | tjorn | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Cookie SE | heimaey | B | 0 | 0 | 7 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | senja | B | 0 | 0 | 1 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | oresund | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | fano | B | 0 | 0 | 5 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | dovre | B | 0 | 0 | 4 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | hallands | B | 0 | 0 | 2 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | tjorn | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| EMPEROR Tung | heimaey | B | 0 | 0 | 2 | 0 | 0 | 0 | 0 | plain |
| Erebus | senja | B | 0 | 0 | 8 | 0 | 0 | 0 | 0 | plain |
| Erebus | oresund | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Erebus | fano | B | 0 | 0 | 5 | 0 | 0 | 0 | 0 | plain |
| Erebus | dovre | B | 0 | 0 | 7 | 0 | 0 | 0 | 0 | plain |
| Erebus | hallands | B | 0 | 0 | 3 | 0 | 0 | 0 | 0 | plain |
| Erebus | tjorn | B | 0 | 0 | 5 | 0 | 0 | 0 | 0 | plain |
| Erebus | heimaey | B | 0 | 0 | 2 | 0 | 0 | 0 | 0 | plain |
| Pantheon | senja | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Pantheon | oresund | B | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Pantheon | fano | B | 0 | 0 | 5 | 0 | 0 | 0 | 0 | plain |
| Pantheon | dovre | B | 0 | 0 | 1 | 0 | 0 | 0 | 0 | plain |
| Pantheon | hallands | B | 0 | 0 | 1 | 0 | 0 | 0 | 0 | plain |
| Pantheon | tjorn | B | 1 | 2 | 4 | 1 | 1 | 0 | 10 | plain |
| Pantheon | heimaey | B | 0 | 0 | 3 | 0 | 0 | 0 | 0 | plain |
| Torsko | senja | A | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Torsko | oresund | A | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Torsko | fano | A | 0 | 0 | 3 | 0 | 0 | 0 | 0 | plain |
| Torsko | dovre | A | 0 | 0 | 9 | 0 | 0 | 0 | 0 | plain |
| Torsko | hallands | A | 0 | 0 | 7 | 0 | 0 | 0 | 0 | plain |
| Torsko | tjorn | A | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |
| Torsko | heimaey | A | 0 | 0 | 0 | 0 | 0 | 0 | 0 | plain |

합계: 판 35, 켜진 판 2 (잡기 3), 에피소드 112, 참값 장면 에피소드 4 (판 3), 참값+앎 3 (판 3), 켜짐 빠짐 1

에피소드 가운데 참값 장면이 아닌 것의 첫 줄에서 서지 않은 조건 (conn / clear / m<=6):

- ('no-conn', 'reach-hit', 'm>6/none'): 45
- ('no-conn', 'reach-hit', 'm<=6'): 31
- ('conn', 'reach-hit', 'm>6/none'): 17
- ('conn', 'reach-hit', 'm<=6'): 13
- ('conn', 'clear', 'm>6/none'): 2

켜짐 빠짐 에피소드(참값+앎이 선 뒤 2라운드 안에 잡기 없음):

| 판 | H | 에피소드 | 첫 참값+앎 라운드 | 이후 첫 잡기 | 앎 빌더의 수(r..r+2) |
|---|---|---|---|---|---|
| b2739e33_5 Cookie SE hallands | [15, 17] | 187-195 | 187 | None | {'82060': [[['move', 13, 13]], [['move', 13, 12]], [['move', 13, 11]]]} |

### 잡기마다 참값 점검 (잘못 켜짐: 시작, 앎 갈래, 기간)

| 판 | 라운드 | H | 곁 가시(참값, r-1/r) | 줄 이어짐(참값, r-1/r) | 줄 칸 사거리 밖(참값, r-1/r) | 로그 line/clear | 시작 잘못 켜짐(두 스냅숏 모두 실패) | 한 스냅숏이라도 실패 | 앎 갈래 | 줄 끊긴 뒤 붙어 있던 라운드 | 기간 잘못 켜짐(>4) | 끝 | 이유 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| b2739e33_1 Cookie S senja | 120 | [23, 24] | 1/1 | True/True | True/True | 1/1 | False | False | False | None | False | ['spikes_gone', 143] |  |
| b2739e33_1 Cookie S senja | 120 | [23, 24] | 1/1 | True/True | True/True | 1/1 | False | False | False | None | False | ['released:hold covered', 121] |  |
| 1304b08d_6 Pantheon tjorn | 44 | [12, 15] | 0/1 | True/True | True/True | 1/1 | False | False | False | None | False | ['released:hold line spiked', 54] |  |

합계: 잡기 3, 시작 잘못 켜짐(두 스냅숏 모두 실패) 0, 한 스냅숏이라도 실패 0 (줄 안 이어짐 0, 줄 칸 사거리 안 0), 그중 앎 갈래 0, 기간 잘못 켜짐 0, 곁 가시 없음(참값) 0

### 처음 잡기 반사실과 적중 시험 (13' 5, 6)

| 판 | r_fire | r_div (바탕 갈림) | s | r_eval | 가시 s+9까지 삶(died) | 팔 H 삶 | 바탕 H 삶 | 줄 r_eval까지 이어짐 | 분류 |
|---|---|---|---|---|---|---|---|---|---|
| b2739e33_1 Cookie S senja | 120 | 120 | 119 | 132 | True (143) | True | False | True | 적중 (local) |
| 1304b08d_6 Pantheon tjorn | 44 | 44 | 44 | 57 | True (73) | True | False | True | 적중 (local) |

분류 수: {'적중': 2}
상대별 적중(local): ['Cookie SE', 'Pantheon']

## 4. B1 (v21, ring)

| 상대 | 맵 | 자리 | 고리 켜짐 수 | 첫 켜짐 r | 모드 / 마지막 plan 줄 | 켜짐 광석 = 첫 Ti 계획 | 고리 완성 r (<=20?) | 계획/지음(60) | 고리 다 선 채 H 곁 적 가시(잘못 켜짐) | 고리 미완성 중 H 곁 가시 | 적이 옴(r, 종류, 거리) | 팔 H 잃은 r | 이유 | 고리 칸 첫 잃음 r | 고리 잃음→H 잃음 | 바탕 같은 자리 H 잃은 r | 팔 H 삶 at 잃음+9 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | senja | A | 0 | | | | | | | | | | | | | | |
| Cookie SE | oresund | A | 0 | | | | | | | | | | | | | | |
| Cookie SE | fano | A | 0 | | | | | | | | | | | | | | |
| Cookie SE | dovre | A | 1 | 1 | ['out'] / [1, 'out'] | True | 7 (True) | 4/4 | [] | [] | [104, 'spike', 3] | None | None | None | None | seat differs or no base game | - |
| Cookie SE | hallands | A | 0 | | | | | | | | | | | | | | |
| Cookie SE | tjorn | A | 0 | | | | | | | | | | | | | | |
| Cookie SE | heimaey | A | 1 | 500 | [] / [426, 'out'] (계획 칸 로그 없음: 고리 칸 = 켜진 뒤 60라운드 안 내 장벽) | True | None (False) | 0/0 | [] | [] | [500, 'builder_bot', 2] | 438 | damage; spike shot by B | None | None | seat differs or no base game | - |
| EMPEROR Tung | senja | B | 0 | | | | | | | | | | | | | | |
| EMPEROR Tung | oresund | B | 0 | | | | | | | | | | | | | | |
| EMPEROR Tung | fano | B | 0 | | | | | | | | | | | | | | |
| EMPEROR Tung | dovre | B | 1 | 1 | ['out'] / [1, 'out'] | True | 7 (True) | 4/4 | [] | [] | [41, 'builder_bot', 2] | None | None | [133, [30, 26]] | None | 70 | True (ended before: False) |
| EMPEROR Tung | hallands | B | 0 | | | | | | | | | | | | | | |
| EMPEROR Tung | tjorn | B | 0 | | | | | | | | | | | | | | |
| EMPEROR Tung | heimaey | B | 0 | | | | | | | | | | | | | | |
| Erebus | senja | B | 0 | | | | | | | | | | | | | | |
| Erebus | oresund | B | 0 | | | | | | | | | | | | | | |
| Erebus | fano | B | 0 | | | | | | | | | | | | | | |
| Erebus | dovre | B | 1 | 1 | ['out'] / [1, 'out'] | True | 7 (True) | 4/4 | [] | [] | [48, 'spike', 3] | 154 | damage; builder_attack by A | [158, [30, 26]] | None | 54 | True (ended before: False) |
| Erebus | hallands | B | 0 | | | | | | | | | | | | | | |
| Erebus | tjorn | B | 0 | | | | | | | | | | | | | | |
| Erebus | heimaey | B | 0 | | | | | | | | | | | | | | |
| Pantheon | senja | A | 0 | | | | | | | | | | | | | | |
| Pantheon | oresund | A | 0 | | | | | | | | | | | | | | |
| Pantheon | fano | A | 0 | | | | | | | | | | | | | | |
| Pantheon | dovre | A | 1 | 1 | ['out'] / [1, 'out'] | True | 7 (True) | 4/4 | [] | [] | [44, 'builder_bot', 2] | None | None | [115, [5, 2]] | None | seat differs or no base game | - |
| Pantheon | hallands | A | 0 | | | | | | | | | | | | | | |
| Pantheon | tjorn | A | 1 | 361 | [] / [353, 'out'] (계획 칸 로그 없음: 고리 칸 = 켜진 뒤 60라운드 안 내 장벽) | True | None (False) | 0/0 | [] | [] | [637, 'spike', 2] | None | None | None | None | seat differs or no base game | - |
| Pantheon | heimaey | A | 0 | | | | | | | | | | | | | | |
| Torsko | senja | B | 0 | | | | | | | | | | | | | | |
| Torsko | oresund | B | 0 | | | | | | | | | | | | | | |
| Torsko | fano | B | 0 | | | | | | | | | | | | | | |
| Torsko | dovre | B | 1 | 1 | ['out'] / [1, 'out'] | True | 7 (True) | 4/4 | [] | [] | [67, 'builder_bot', 2] | None | None | [212, [30, 26]] | None | 100 | True (ended before: False) |
| Torsko | hallands | B | 0 | | | | | | | | | | | | | | |
| Torsko | tjorn | B | 0 | | | | | | | | | | | | | | |
| Torsko | heimaey | B | 0 | | | | | | | | | | | | | | |

켜진 판: 맵별 {'dovre': 5, 'heimaey': 1, 'tjorn': 1}

### 이동(shift): H1 곁이 아니라 첫 컨베이어 곁에 선 적 가시 (<=150, counts-2 정의 `first_beside_conv1_fixed`), 창마다

| 창 | H1 있는 판 | 첫 컨베이어 있는 판 | H1 곁 가시 <=150 | 줄1곁(첫 컨베이어 곁) <=150 | dovre만: H1 곁 <=150 / 줄1곁 <=150 / 판 |
|---|---|---|---|---|---|
| base | 35/35 | 34 | 16 | 2 | 4 / 0 / 5 |
| holdn | 35/35 | 34 | 16 | 2 | 3 / 0 / 5 |
| ring | 35/35 | 33 | 13 | 2 | 2 / 0 / 5 |
| fold | 35/35 | 34 | 12 | 3 | 3 / 0 / 5 |

줄1곁 <=150인 판 (창, 상대, 맵, 자리, 라운드, 순서): 
- base Cookie SE senja B r25 conv_first
- base Pantheon tjorn B r64 conv_first
- holdn Cookie SE senja B r25 conv_first
- holdn Erebus hallands B r61 conv_first
- ring Cookie SE hallands A r46 conv_first
- ring Erebus hallands B r56 conv_first
- fold Pantheon senja A r49 conv_first
- fold EMPEROR Tung fano A r70 conv_first
- fold Cookie SE senja B r23 conv_first

## 5. E3 (v22, fold)

참값 설치 티타늄 하베스터 = 광석 칸(env 2)에 서 있는 하베스터, 스냅숏 r(사전 등록 e3_misfire.py와 같은 정의). 봇 값은 진단 복사본의 FOLDDBG 줄(코어 라운드마다).

| 상대 | 맵 | 자리 | 접기 시작 r | 끝 r | 참값 내/적 (r) | 참값 내/적 (r-1) | 봇 내/적 | 시작 잘못 켜짐(r) | 시작 잘못 켜짐(r-1) | 접은 동안 내가 앞선 라운드(최장 연속/합/접힌 길이) | 기간 잘못 켜짐(>4) | 시작 원인 갈래 | 기간 원인 갈래 (최장 앞선 구간 시작 r, 그때 참값 내/적) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | fano | B | 403 | None | 2/3 | 2/3 | 2/3 | False | False | 0/0/596 | False |  |  |
| Cookie SE | hallands | B | 235 | None | 3/7 | 3/7 | 4/5 | False | False | 0/0/53 | False |  |  |
| EMPEROR Tung | fano | A | 63 | None | 2/3 | 2/3 | 2/3 | False | False | 0/0/213 | False |  |  |
| EMPEROR Tung | dovre | A | 139 | None | 2/6 | 2/6 | 2/3 | False | False | 0/0/202 | False |  |  |
| EMPEROR Tung | hallands | A | 175 | 771 | 2/7 | 3/7 | 6/7 | False | False | 0/0/596 | False |  |  |
| EMPEROR Tung | tjorn | A | 32 | 61 | 0/1 | 0/1 | 0/1 | False | False | 6/6/29 | True |  | r55 truth [1, 1] bot [0, 1]; bot not-behind at r58 (lag 3), fold end 3 rounds later: R_DONE_lag (truth mine 1 > bot 0 at r55; born within 8: [(55, 98406)]) tie |
| EMPEROR Tung | heimaey | A | 175 | None | 3/7 | 3/7 | 2/3 | False | False | 0/0/0 | False | other (truth mine 3 > bot 2, no young/rebuilt harvester) |  |
| Erebus | fano | B | 169 | None | 1/3 | 1/3 | 1/3 | False | False | 0/0/203 | False |  |  |
| Erebus | hallands | B | 182 | 231 | 3/6 | 3/6 | 5/6 | False | False | 0/0/49 | False |  |  |
| Erebus | hallands | B | 283 | 371 | 0/7 | 0/7 | 5/6 | False | False | 0/0/88 | False |  |  |
| Erebus | hallands | B | 377 | 396 | 0/7 | 0/7 | 5/6 | False | False | 0/0/19 | False |  |  |
| Erebus | tjorn | B | 25 | 50 | 0/1 | 0/1 | 0/1 | False | False | 5/5/25 | True |  | r45 truth [1, 1] bot [0, 1]; bot not-behind at r47 (lag 2), fold end 3 rounds later: R_DONE_lag (truth mine 1 > bot 0 at r45; born within 8: [(45, 79456)]) tie |
| Erebus | tjorn | B | 130 | None | 3/6 | 3/6 | 3/6 | False | False | 0/0/638 | False |  |  |
| Pantheon | fano | A | 16 | 20 | 1/2 | 1/2 | 0/1 | False | False | 0/0/4 | False | R_DONE_lag (truth mine 1 > bot 0; my Ti harvesters born within 8 rounds: [(13, 63573)]) |  |
| Pantheon | fano | A | 40 | 58 | 1/2 | 1/2 | 1/2 | False | False | 7/7/18 | True |  | r51 truth [2, 2] bot [1, 2]; bot not-behind at r55 (lag 4), fold end 3 rounds later: R_DONE_lag (truth mine 2 > bot 1 at r51; born within 8: [(51, 93648)]) tie |
| Pantheon | hallands | A | 238 | None | 6/8 | 6/8 | 6/7 | False | False | 0/0/455 | False |  |  |
| Pantheon | tjorn | A | 26 | 58 | 0/1 | 0/1 | 0/1 | False | False | 6/6/32 | True |  | r52 truth [1, 1] bot [0, 1]; bot not-behind at r55 (lag 3), fold end 3 rounds later: R_DONE_lag (truth mine 1 > bot 0 at r52; born within 8: [(52, 81529)]) tie |
| Pantheon | heimaey | A | 268 | None | 0/3 | 0/3 | 1/2 | False | False | 0/0/11 | False |  |  |
| Torsko | hallands | B | 301 | 936 | 0/8 | 0/8 | 5/7 | False | False | 0/0/635 | False |  |  |
| Torsko | tjorn | B | 19 | 80 | 0/1 | 0/1 | 0/1 | False | False | 2/2/61 | False |  |  |
| Torsko | tjorn | B | 329 | 441 | 4/7 | 4/7 | 5/6 | False | False | 0/0/112 | False |  |  |
| Torsko | tjorn | B | 471 | None | 4/7 | 4/7 | 6/7 | False | False | 0/0/410 | False |  |  |

합계: 판 35, 접은 판 16, 접기 시작 22, 시작 잘못 켜짐(r) 0, (r-1) 0, 기간 잘못 켜짐 4
접은 판 상대: ['Cookie SE', 'EMPEROR Tung', 'Erebus', 'Pantheon', 'Torsko']

### 처음 접기의 반사실 바탕 (약함: 인형 상대 구간)

| 판 | 접힘 창 [시작, 끝] | r_div | 바탕 출발(창 안) | 팔 출발(창 안) | 바탕 단계 최대(복귀 전) | PLACE r | FIRE r | 복귀 r | 적 코어 HP 최소(출발 뒤) | 바탕 승자 | 바탕 출발 뒤 80라운드 안 빌더 잃음/출발 때 수 | 공격 실패 후보 | 팔 티타늄 하베스터(창) | 바탕 티타늄 하베스터(창) | 팔이 더 지음 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 65a09b19_3 Cookie S fano | [403, 999] | 34 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| 65a09b19_5 Cookie S hallands | [235, 288] | 64 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| 518578da_3 EMPEROR  fano | [63, 276] | 28 | None | None | None | None | None | None | None | None | None/None | None | [77, 136] | [77, 132] | False |
| 518578da_4 EMPEROR  dovre | [139, 341] | 64 | None | None | None | None | None | None | None | None | None/None | None | [258] | [] | True |
| 518578da_5 EMPEROR  hallands | [175, 771] | 64 | None | None | None | None | None | None | None | None | None/None | None | [193] | [193] | False |
| 518578da_6 EMPEROR  tjorn | [32, 61] | 28 | None | None | None | None | None | None | None | None | None/None | None | [55, 60] | [55] | True |
| 518578da_7 EMPEROR  heimaey | [175, 175] | 64 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| bf74da79_3 Erebus fano | [169, 372] | 64 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| bf74da79_5 Erebus hallands | [182, 231] | 70 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| bf74da79_6 Erebus tjorn | [25, 50] | 21 | None | None | None | None | None | None | None | None | None/None | None | [45] | [45] | False |
| 321aa19d_3 Pantheon fano | [16, 20] | 12 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| 321aa19d_5 Pantheon hallands | [238, 693] | 64 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| 321aa19d_6 Pantheon tjorn | [26, 58] | 22 | None | None | None | None | None | None | None | None | None/None | None | [52] | [52] | False |
| 321aa19d_7 Pantheon heimaey | [268, 279] | 64 | None | None | None | None | None | None | None | None | None/None | None | [] | [] | False |
| 94841153_5 Torsko hallands | [301, 936] | 64 | None | None | None | None | None | None | None | None | None/None | None | [416, 768, 904] | [416, 768, 904] | False |
| 94841153_6 Torsko tjorn | [19, 80] | 15 | 56 | 80 | 3 | 120 | 129 | None | 0 | B | 0/5 | False | [65, 75, 78] | [63, 73] | True |

(반사실이 없는 접힌 판: [])

## 6. 반사실 재현 (cf/): 판마다 r_div

| 판 | 창 | r_fire | r_div | react 대 record 처음 다른 라운드 | 메모 |
|---|---|---|---|---|---|
| 1304b08d_6 Pantheon tjorn | holdn | 44 | 44 | 49 |  |
| 321aa19d_3 Pantheon fano | fold | 16 | 12 | 18 |  |
| 321aa19d_5 Pantheon hallands | fold | 238 | 64 | 544 |  |
| 321aa19d_6 Pantheon tjorn | fold | 26 | 22 | 105 |  |
| 321aa19d_7 Pantheon heimaey | fold | 268 | 64 | None |  |
| 518578da_3 EMPEROR  fano | fold | 63 | 28 | 82 |  |
| 518578da_4 EMPEROR  dovre | fold | 139 | 64 | 93 |  |
| 518578da_5 EMPEROR  hallands | fold | 175 | 64 | 249 |  |
| 518578da_6 EMPEROR  tjorn | fold | 32 | 28 | 90 |  |
| 518578da_7 EMPEROR  heimaey | fold | 175 | 64 | None |  |
| 65a09b19_3 Cookie S fano | fold | 403 | 34 | None |  |
| 65a09b19_5 Cookie S hallands | fold | 235 | 64 | 248 |  |
| 94841153_5 Torsko hallands | fold | 301 | 64 | 644 |  |
| 94841153_6 Torsko tjorn | fold | 19 | 15 | 122 |  |
| b2739e33_1 Cookie S senja | holdn | 120 | 120 | 145 |  |
| bf74da79_3 Erebus fano | fold | 169 | 64 | None |  |
| bf74da79_5 Erebus hallands | fold | 182 | 70 | 264 |  |
| bf74da79_6 Erebus tjorn | fold | 25 | 21 | 67 |  |

### 반사실과 바탕이 처음 갈린 때가 store(코어 통신 칸)뿐인 판 (행동은 같음)

| 판 | 창 | r_fire | r_div | 다른 슬롯 | 상대 store 같음 |
|---|---|---|---|---|---|
| 321aa19d_3 Pantheon fano | fold | 16 | 12 | [13] | True |
| 321aa19d_5 Pantheon hallands | fold | 238 | 64 | [12, 13] | True |
| 321aa19d_6 Pantheon tjorn | fold | 26 | 22 | [13] | True |
| 321aa19d_7 Pantheon heimaey | fold | 268 | 64 | [12] | True |
| 518578da_3 EMPEROR  fano | fold | 63 | 28 | [13] | True |
| 518578da_4 EMPEROR  dovre | fold | 139 | 64 | [12] | True |
| 518578da_5 EMPEROR  hallands | fold | 175 | 64 | [13] | True |
| 518578da_6 EMPEROR  tjorn | fold | 32 | 28 | [13] | True |
| 518578da_7 EMPEROR  heimaey | fold | 175 | 64 | [13] | True |
| 65a09b19_3 Cookie S fano | fold | 403 | 34 | [13] | True |
| 65a09b19_5 Cookie S hallands | fold | 235 | 64 | [12, 13] | True |
| 94841153_5 Torsko hallands | fold | 301 | 64 | [12, 13] | True |
| 94841153_6 Torsko tjorn | fold | 19 | 15 | [13] | True |
| bf74da79_3 Erebus fano | fold | 169 | 64 | [12, 13] | True |
| bf74da79_5 Erebus hallands | fold | 182 | 70 | [12] | True |
| bf74da79_6 Erebus tjorn | fold | 25 | 21 | [12] | True |

r_div < r_fire인 판: [('321aa19d_3', 'fold'), ('321aa19d_5', 'fold'), ('321aa19d_6', 'fold'), ('321aa19d_7', 'fold'), ('518578da_3', 'fold'), ('518578da_4', 'fold'), ('518578da_5', 'fold'), ('518578da_6', 'fold'), ('518578da_7', 'fold'), ('65a09b19_3', 'fold'), ('65a09b19_5', 'fold'), ('94841153_5', 'fold'), ('94841153_6', 'fold'), ('bf74da79_3', 'fold'), ('bf74da79_5', 'fold'), ('bf74da79_6', 'fold')]
