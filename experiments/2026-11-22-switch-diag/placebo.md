# 위약 대조: 스위치 진단의 쏠림 재기

사실만 적는다. 스위치에 대한 판정은 없다.

## 방법

- 위약 = 스위치 첫 발동 라운드 R부터 각 유닛이 타이브레이크 rng를 한 번 다시 심는 것(`debug.placebo_from`, 기본 None; `bots/v13/builder.py`, `bots/v13/core_unit.py`의 `turn` 첫머리). 시드는 `random.Random((id ^ 0x5bd1e995) + R)`. 그 밖의 행동은 바꾸지 않았다.
- 입구 파일: `bots/v13/c_log_ship3_placebo.py`(서버 12), `bots/v13/c_log_ship2_placebo.py`(서버 11). R은 fcode 프로세스의 환경변수 `PLACEBO_FROM`으로 판마다 넘긴다(없으면 None).
- 꼭두각시는 run_diag.py와 같은 react 모드, 같은 seed·스크립트. R: duel2 묶음은 line.duel2의 첫 발동, duel3 묶음은 line.duel3의 첫 발동(두 스위치가 다 발동한 판은 두 묶음에 모두 든다), 무발동 묶음은 R = 100(results/에서 어떤 스위치도 안 발동한 57판 중 정렬 순서로 3판마다 1판, 20판).
- 승패 뒤집힘은 ship(on) 실행 대비. 이김쪽 = 짐/기타에서 이김, 짐쪽 = 반대. off의 값은 results/의 값(run_diag.py)이고, 같은 off를 이번에 다시 돌려 승자·Ti(+50)가 56/56판 일치했다.
- 꼭두각시 적응 표시 개수: 꼭두각시의 print 출력은 fcode 프로세스의 stdout/stderr에 없고 리플레이의 `bot_output` stdout 줄에 있다(`tools/replay/judge.py` puppet_counts와 같은 자리). 첫 실행은 stderr를 세어 전부 0이었고(잘못된 자리), `placebo.py flags`로 디스크의 리플레이(ship, off, 위약)에서 한 판 전체의 PUPPET_REPATH/RETRY/REACT/MAP 줄을 다시 세었다. off 로그는 남아 있지 않아 같은 off를 다시 돌린 리플레이로 센다.
- 새 리플레이는 받지 않았고, 봉인·판정 맵은 holdout 도우미가 거른다(거부된 판 0). fcode submit/activate/challenge 없음. bots/v14, v13 main.py, c_report.py는 건드리지 않았다.

## 점검 (명령과 출력: placebo_check.txt)

```
$ python3 -I experiments/2026-11-22-switch-diag/placebo.py check
check v12 208ea800 fano: ship vs placebo(None): first_divergence=None result ship={'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 236} placebo={'winner': 'B', 'win_condition': 'core_destroyed', 'turns': 236} rounds=236/236
check v12 208ea800: placebo_from=14 vs ship: first_divergence=19 (must be None or >= 14)
check v11 470d29e2 hallands: ship vs placebo(None): first_divergence=None result ship={'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000} placebo={'winner': 'A', 'win_condition': 'titanium_collected', 'turns': 1000} rounds=1000/1000
check v11 470d29e2: placebo_from=94 vs ship: first_divergence=106 (must be None or >= 94)
```

- placebo_from = None: 두 판(서버 12 fano, 서버 11 hallands) 모두 ship과 첫 갈라짐 없음, 결과 같음.
- R을 준 실행: 위 두 판에서 갈라짐은 R 이후(19 ≥ 14, 106 ≥ 94). 63판 76실행 전체에서 갈라짐 라운드가 R보다 앞선 실행은 0건.

## 실행

```
$ python3 -I experiments/2026-11-22-switch-diag/placebo.py run     (63판 76실행, 2판씩 병렬, EXIT 없음; 출력 줄은 placebo_run.txt)
$ python3 -I experiments/2026-11-22-switch-diag/placebo.py flags
$ python3 -I experiments/2026-11-22-switch-diag/placebo.py report   (표는 placebo_tables.md와 아래에 같다)
```

### 요약

| 묶음 | 판수 | 위약: 이김쪽 뒤집힘 | 위약: 짐쪽 뒤집힘 | 위약: 갈라짐 없음 | off(results/): 이김쪽 | off: 짐쪽 | 꼭두각시 적응 표시 중앙값 ship / off(재실행) / 위약 |
|---|---|---|---|---|---|---|---|
| line.duel2 | 38 | 7 | 1 | 5 | 14 | 0 | 0.0 / 118.5 / 151.5 |
| line.duel3 | 18 | 3 | 0 | 6 | 3 | 2 | 0.0 / 172.5 / 13.5 |
| nofire | 20 | 1 | 0 | 15 | - | - | 0.0 / None / 0.0 |

### 게임별 표: line.duel2 (38판)

| 판 | 맵 | 상대 | v | R | 갈라짐 라운드 | ship 승자(조건) | 위약 승자(조건) | 위약 뒤집힘 | off 승자 | off 뒤집힘 | Ti/HP +25 (ship, 위약, off) | Ti/HP +50 (ship, 위약, off) | 꼭두각시 적응 표시 (ship, off, 위약) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 208ea8_3 | fano | The Flotte | v12 | 14 | 19 | B(core_destroyed) | A(core_destroyed) | win | A | win | 27/500, 27/500, 36/500 | 73/500, 143/500, 8/500 | 0, 103, 152 |
| 23c763_5 | hallands | StinkyBink | v12 | 172 | 392 | B(titanium_collected) | B(titanium_collected) | - | B | - | 30/500, 30/500, 30/500 | 9/500, 9/500, 9/500 | 0, 46, 47 |
| 42c4fa_1 | fano | Erebus | v12 | 20 | 49 | B(titanium_collected) | A(core_destroyed) | win | A | win | 87/500, 87/500, 87/500 | 86/500, 97/500, 86/500 | 109, 36, 45 |
| 42c4fa_4 | dovre | Erebus | v12 | 53 | 169 | B(core_destroyed) | B(titanium_collected) | - | A | win | 425/500, 425/500, 425/500 | 229/500, 229/500, 236/500 | 0, 66, 158 |
| 470d29_3 | hallands | Torsko | v11 | 94 | 106 | A(titanium_collected) | A(titanium_collected) | - | B | win | 191/500, 177/500, 297/500 | 195/500, 118/500, 189/500 | 0, 79, 280 |
| 503cd0_7 | dovre | 5m | v11 | 490 | - | A(core_destroyed) | A(core_destroyed) | - | A | - | 3172/500, 3172/500, 3186/500 | 3081/464, 3081/464, 3225/500 | 0, 276, 0 |
| 53807e_1 | hallands | Cookie SE | v11 | 162 | 269 | B(core_destroyed) | B(titanium_collected) | - | B | - | 441/500, 441/500, 489/500 | 422/500, 422/500, 463/500 | 0, 362, 212 |
| 53807e_4 | tjorn | Cookie SE | v11 | 18 | 21 | B(core_destroyed) | A(core_destroyed) | win | A | win | 202/500, 189/500, 255/500 | 30/500, 38/500, 115/500 | 0, 1112, 225 |
| 5f82f9_1 | heimaey | AlphaDuck | v12 | 26 | 46 | A(core_destroyed) | B(core_destroyed) | win | A | - | 107/500, 107/500, 107/500 | 3/500, 2/500, 3/500 | 0, 0, 38 |
| 5f82f9_2 | dovre | AlphaDuck | v12 | 126 | 416 | A(titanium_collected) | A(titanium_collected) | - | A | - | 546/500, 546/500, 546/500 | 563/500, 563/500, 563/500 | 0, 0, 7 |
| 5f82f9_3 | fano | AlphaDuck | v12 | 19 | 83 | A(titanium_collected) | A(titanium_collected) | - | A | - | 161/500, 161/500, 118/500 | 95/500, 95/500, 21/500 | 0, 156, 233 |
| 5f82f9_5 | tjorn | AlphaDuck | v12 | 38 | 71 | A(core_destroyed) | A(titanium_collected) | - | A | - | 269/500, 269/500, 322/500 | 255/500, 225/500, 294/500 | 0, 343, 89 |
| 68bce3_4 | hallands | Coreflood | v12 | 106 | 378 | B(titanium_collected) | B(titanium_collected) | - | B | - | 179/500, 179/500, 225/500 | 0/500, 0/500, 1/500 | 5, 288, 220 |
| 8a71b1_2 | heimaey | 404NameNot | v12 | 48 | - | A(core_destroyed) | A(core_destroyed) | - | B | win | 263/494, 263/494, 215/496 | 306/498, 306/498, 255/496 | 0, 184, 0 |
| 8a71b1_3 | dovre | 404NameNot | v12 | 210 | 261 | A(titanium_collected) | A(titanium_collected) | - | A | - | 1208/500, 1208/500, 1208/500 | 1317/500, 1317/500, 1317/500 | 0, 0, 3 |
| 94ac32_1 | senja | kladde cha | v11 | 30 | 52 | A(titanium_collected) | A(titanium_collected) | - | A | - | 13/500, 13/500, 11/500 | 9/500, 9/500, 34/500 | 0, 282, 37 |
| 94ac32_6 | hallands | kladde cha | v11 | 120 | 209 | A(titanium_collected) | A(titanium_collected) | - | A | - | 648/500, 648/500, 738/500 | 673/500, 673/500, 804/500 | 0, 763, 122 |
| 94ac32_7 | tjorn | kladde cha | v11 | 130 | - | B(core_destroyed) | B(core_destroyed) | - | B | - | 460/500, 460/500, 238/500 | 312/500, 312/500, 288/500 | 0, 24, 0 |
| 9825bd_1 | dovre | TF | v12 | 78 | 149 | A(titanium_collected) | A(titanium_collected) | - | A | - | 419/500, 419/500, 486/500 | 247/500, 247/500, 298/500 | 0, 1105, 691 |
| 9825bd_2 | hallands | TF | v12 | 133 | 320 | A(titanium_collected) | B(core_destroyed) | win | B | win | 2/500, 2/500, 2/500 | 28/500, 28/500, 28/500 | 0, 162, 175 |
| 9825bd_4 | heimaey | TF | v12 | 36 | 52 | A(core_destroyed) | A(core_destroyed) | - | B | win | 6/500, 22/500, 6/500 | 2/500, 2/500, 6/500 | 0, 34, 12 |
| 9825bd_5 | tjorn | TF | v12 | 67 | - | A(core_destroyed) | A(core_destroyed) | - | A | - | 152/354, 152/354, 152/354 | 158/0, 158/0, 158/0 | 0, 0, 0 |
| bf3087_4 | fano | kladde cha | v12 | 15 | 37 | A(titanium_collected) | A(titanium_collected) | - | B | win | 6/500, 6/500, 24/500 | 7/500, 23/500, 16/500 | 0, 83, 208 |
| bf3087_5 | hallands | kladde cha | v12 | 151 | 531 | A(titanium_collected) | A(titanium_collected) | - | A | - | 422/500, 422/500, 447/500 | 580/500, 580/500, 483/500 | 0, 255, 63 |
| dbc434_3 | fano | TF | v12 | 28 | - | B(core_destroyed) | B(core_destroyed) | - | A | win | 103/458, 103/458, 31/500 | 143/376, 143/376, 37/500 | 0, 18, 0 |
| dbc434_4 | heimaey | TF | v12 | 31 | 52 | B(core_destroyed) | A(core_destroyed) | win | A | win | 158/500, 200/500, 158/500 | 143/410, 231/500, 127/452 | 0, 26, 55 |
| e7a88a_2 | fano | Erebus | v12 | 18 | 21 | B(core_destroyed) | B(titanium_collected) | - | B | - | 52/500, 47/500, 52/500 | 56/500, 52/500, 56/500 | 7, 90, 630 |
| e7a88a_7 | senja | Erebus | v12 | 560 | 977 | B(titanium_collected) | B(titanium_collected) | - | A | win | 230/500, 230/500, 53/500 | 290/500, 290/500, 99/500 | 244, 134, 244 |
| e7cb31_1 | heimaey | Merch Trad | v12 | 40 | 45 | B(titanium_collected) | B(titanium_collected) | - | A | win | 2/500, 8/500, 1/500 | 4/500, 3/500, 18/500 | 0, 264, 409 |
| e7cb31_2 | fano | Merch Trad | v12 | 18 | 46 | A(core_destroyed) | A(core_destroyed) | - | A | - | 121/500, 121/500, 121/500 | 31/500, 24/500, 35/500 | 0, 54, 90 |
| e7cb31_7 | tjorn | Merch Trad | v12 | 21 | 296 | B(titanium_collected) | B(titanium_collected) | - | B | - | 214/500, 214/500, 214/500 | 79/500, 79/500, 79/500 | 0, 282, 259 |
| f2d59e_1 | hallands | Erebus | v12 | 76 | 96 | B(core_destroyed) | B(core_destroyed) | - | B | - | 76/500, 68/500, 34/500 | 4/500, 4/500, 17/500 | 147, 38, 177 |
| f2d59e_4 | fano | Erebus | v12 | 10 | 24 | B(core_destroyed) | A(titanium_collected) | loss | B | - | 98/500, 92/500, 98/500 | 221/500, 156/500, 221/500 | 78, 38, 430 |
| f2d59e_5 | heimaey | Erebus | v12 | 35 | 70 | A(titanium_collected) | A(titanium_collected) | - | A | - | 50/500, 50/500, 41/500 | 61/500, 61/500, 36/500 | 198, 339, 180 |
| f66eb5_1 | fano | StinkyBink | v12 | 43 | 255 | B(titanium_collected) | B(titanium_collected) | - | B | - | 337/500, 337/500, 337/500 | 522/500, 522/500, 522/500 | 0, 56, 122 |
| f66eb5_3 | tjorn | StinkyBink | v12 | 19 | 29 | B(titanium_collected) | B(titanium_collected) | - | A | win | 143/500, 155/500, 212/500 | 46/500, 47/500, 45/500 | 0, 306, 581 |
| ff168b_3 | dovre | Torsko | v12 | 164 | 169 | A(titanium_collected) | A(titanium_collected) | - | A | - | 1021/500, 1020/500, 1019/500 | 1198/500, 1199/500, 1199/500 | 0, 193, 151 |
| ff168b_4 | hallands | Torsko | v12 | 97 | 212 | A(titanium_collected) | B(core_destroyed) | win | A | - | 236/500, 236/500, 236/500 | 57/500, 57/500, 57/500 | 0, 567, 262 |

### 게임별 표: line.duel3 (18판)

| 판 | 맵 | 상대 | v | R | 갈라짐 라운드 | ship 승자(조건) | 위약 승자(조건) | 위약 뒤집힘 | off 승자 | off 뒤집힘 | Ti/HP +25 (ship, 위약, off) | Ti/HP +50 (ship, 위약, off) | 꼭두각시 적응 표시 (ship, off, 위약) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 208ea8_3 | fano | The Flotte | v12 | 32 | 116 | B(core_destroyed) | A(core_destroyed) | win | A | win | 33/500, 33/500, 27/500 | 123/500, 123/500, 13/500 | 0, 89, 49 |
| 208ea8_4 | tjorn | The Flotte | v12 | 23 | - | B(core_destroyed) | B(core_destroyed) | - | B | - | 137/490, 137/490, 137/490 | 36/400, 36/400, 36/400 | 0, 0, 0 |
| 23c763_5 | hallands | StinkyBink | v12 | 51 | 58 | B(titanium_collected) | B(titanium_collected) | - | B | - | 128/500, 121/500, 121/500 | 9/500, 9/500, 4/500 | 0, 716, 163 |
| 42c4fa_4 | dovre | Erebus | v12 | 90 | 161 | B(core_destroyed) | B(core_destroyed) | - | B | - | 182/500, 182/500, 182/500 | 165/500, 165/500, 151/500 | 0, 88, 0 |
| 5f82f9_2 | dovre | AlphaDuck | v12 | 100 | 416 | A(titanium_collected) | A(titanium_collected) | - | A | - | 568/500, 568/500, 625/500 | 526/500, 526/500, 640/500 | 0, 3105, 7 |
| 5f82f9_3 | fano | AlphaDuck | v12 | 97 | - | A(titanium_collected) | A(titanium_collected) | - | A | - | 21/500, 21/500, 23/500 | 19/500, 19/500, 30/500 | 0, 179, 0 |
| 68bce3_4 | hallands | Coreflood | v12 | 71 | 101 | B(titanium_collected) | B(titanium_collected) | - | B | - | 329/500, 329/500, 332/500 | 277/500, 292/500, 280/500 | 5, 423, 82 |
| 68bce3_5 | dovre | Coreflood | v12 | 111 | - | A(core_destroyed) | A(core_destroyed) | - | B | loss | 795/500, 795/500, 854/500 | 885/500, 885/500, 1012/500 | 0, 285, 0 |
| 8a71b1_3 | dovre | 404NameNot | v12 | 59 | 66 | A(titanium_collected) | A(titanium_collected) | - | A | - | 565/500, 565/500, 613/500 | 706/500, 706/500, 740/500 | 0, 166, 20 |
| 9825bd_2 | hallands | TF | v12 | 70 | 81 | A(titanium_collected) | B(core_destroyed) | win | A | - | 253/500, 253/500, 258/500 | 119/500, 119/500, 161/500 | 0, 556, 274 |
| bf3087_5 | hallands | kladde cha | v12 | 109 | 123 | A(titanium_collected) | A(titanium_collected) | - | A | - | 593/500, 593/500, 661/500 | 495/500, 491/500, 574/500 | 0, 277, 155 |
| d12b07_6 | hallands | 5m | v12 | 134 | - | B(core_destroyed) | B(core_destroyed) | - | B | - | 778/500, 778/500, 938/500 | 481/500, 481/500, 1224/500 | 0, 4, 0 |
| f2d59e_1 | hallands | Erebus | v12 | 48 | 50 | B(core_destroyed) | B(core_destroyed) | - | A | loss | 192/500, 118/500, 168/500 | 80/500, 21/500, 76/500 | 147, 81, 141 |
| f2d59e_5 | heimaey | Erebus | v12 | 129 | 377 | A(titanium_collected) | A(titanium_collected) | - | A | - | 52/500, 52/500, 25/500 | 88/500, 88/500, 30/500 | 198, 133, 170 |
| f66eb5_5 | heimaey | StinkyBink | v12 | 64 | 113 | A(core_destroyed) | A(core_destroyed) | - | A | - | 253/500, 253/500, 257/500 | 276/500, 276/500, 325/500 | 0, 4, 5 |
| ff168b_2 | heimaey | Torsko | v12 | 117 | - | B(core_destroyed) | B(core_destroyed) | - | B | - | 21/500, 21/500, 3/500 | 40/500, 40/500, 32/500 | 0, 5, 0 |
| ff168b_3 | dovre | Torsko | v12 | 113 | - | A(titanium_collected) | A(titanium_collected) | - | B | win | 860/500, 860/500, 660/500 | 980/500, 980/500, 920/500 | 0, 278, 0 |
| ff168b_4 | hallands | Torsko | v12 | 83 | 113 | A(titanium_collected) | B(core_destroyed) | win | B | win | 286/500, 286/500, 249/500 | 129/500, 117/500, 56/500 | 0, 264, 107 |

### 게임별 표: nofire (20판)

| 판 | 맵 | 상대 | v | R | 갈라짐 라운드 | ship 승자(조건) | 위약 승자(조건) | 위약 뒤집힘 | off 승자 | off 뒤집힘 | Ti/HP +25 (ship, 위약, off) | Ti/HP +50 (ship, 위약, off) | 꼭두각시 적응 표시 (ship, off, 위약) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 01dea4_1 | fano | Juusto | v12 | 100 | 121 | A(titanium_collected) | A(titanium_collected) | - | - | - | 73/500, 17/500, - | 81/500, 89/500, - | 0, -, 1782 |
| 01dea4_3 | tjorn | Juusto | v12 | 100 | - | A(titanium_collected) | A(titanium_collected) | - | - | - | 464/500, 464/500, - | 548/500, 548/500, - | 0, -, 0 |
| 2229ec_1 | fano | Big O | v11 | 100 | 146 | B(titanium_collected) | A(core_destroyed) | win | - | - | 342/500, 342/500, - | 190/500, 197/500, - | 0, -, 108 |
| 2229ec_4 | tjorn | Big O | v11 | 100 | 230 | B(titanium_collected) | B(titanium_collected) | - | - | - | 573/500, 573/500, - | 789/500, 789/500, - | 0, -, 847 |
| 2c3ca6_7 | hallands | Lorem Ipsu | v12 | 100 | - | A(core_destroyed) | A(core_destroyed) | - | - | - | 178/500, 178/500, - | 182/500, 182/500, - | 0, -, 0 |
| 470d29_2 | oresund | Torsko | v11 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| 4ef96b_4 | oresund | Pivot | v12 | 100 | - | A(titanium_collected) | A(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| 503cd0_1 | oresund | 5m | v11 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| 53807e_3 | oresund | Cookie SE | v11 | 100 | - | A(titanium_collected) | A(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| 84da81_1 | tjorn | Bean count | v12 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 86/500, 86/500, - | 142/446, 142/446, - | 0, -, 0 |
| 84da81_4 | heimaey | Bean count | v12 | 100 | - | B(core_destroyed) | B(core_destroyed) | - | - | - | 176/500, 176/500, - | 18/500, 18/500, - | 0, -, 0 |
| ca0c61_3 | oresund | TRRR | v12 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| dbc434_7 | oresund | TF | v12 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| e4211f_4 | hallands | ChickenDin | v12 | 100 | 107 | B(core_destroyed) | B(core_destroyed) | - | - | - | 372/500, 374/500, - | 461/500, 470/500, - | 0, -, 4 |
| e4211f_7 | dovre | ChickenDin | v12 | 100 | - | B(core_destroyed) | B(core_destroyed) | - | - | - | 618/500, 618/500, - | 771/500, 771/500, - | 0, -, 0 |
| e7cb31_4 | oresund | Merch Trad | v12 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| ee9ea5_1 | oresund | Bean count | v12 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |
| ee9ea5_5 | heimaey | Bean count | v12 | 100 | - | A(core_destroyed) | A(core_destroyed) | - | - | - | 43/500, 43/500, - | 50/500, 50/500, - | 0, -, 0 |
| ee9ea5_7 | dovre | Bean count | v12 | 100 | 165 | B(core_destroyed) | B(core_destroyed) | - | - | - | 417/500, 417/500, - | 327/500, 327/500, - | 0, -, 16 |
| f00b03_7 | oresund | 5m | v12 | 100 | - | B(titanium_collected) | B(titanium_collected) | - | - | - | 2224/500, 2224/500, - | 2794/500, 2794/500, - | 0, -, 0 |

