# R3 그림자 세기 (기계 일, 판정 없음)

명령: `python3 -I experiments/2026-11-25-build-r3shadow/count.py --tag r3s`. 판 69, fidelity null 69, 갈린 판 0, 트레이스백 합 0.

## 1. 켜질 장면 (fire: 빌더·H마다 한 번)

| 상대 | 판 | fire 줄 | 장면(판, H) | fire 있는 판 | 참값도 맞음 fire | 그 판 | H 죽음(기억엔 있음) | 곁에 산 가시(칸) | 곁에 산 가시(H) | 칸 점유 | 놓으면 이어짐(참값) | 맞고 이어짐: fire / 장면 / 판 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | 14 | 16 | 6 | 4 | 14 | 4 | 2 | 0 | 0 | 0 | 12 | 12 / 4 / 3 |
| EMPEROR Tung | 13 | 15 | 9 | 5 | 15 | 5 | 0 | 0 | 0 | 0 | 15 | 15 / 9 / 5 |
| Erebus | 14 | 3 | 3 | 2 | 1 | 1 | 1 | 1 | 1 | 0 | 1 | 0 / 0 / 0 |
| Pantheon | 14 | 7 | 5 | 3 | 6 | 3 | 1 | 0 | 0 | 0 | 0 | 0 / 0 / 0 |
| Torsko | 14 | 17 | 12 | 7 | 16 | 7 | 0 | 1 | 0 | 0 | 12 | 11 / 7 / 3 |
| 합 | 69 | 58 | 35 | 21 | 52 | 20 | 4 | 2 | 1 | 0 | 40 | 38 / 20 / 11 |

- 참값도 맞음 = H가 r−1에 살아 있고, 묶음 칸과 H의 체비쇼프 1에 산 적 가시가 없고, 묶음 칸에 건물(빌더 제외)이 없음. 놓으면 이어짐 = 묶음 칸에 옛 방향 컨베이어를 놓은 r−1 상태에서 H가 코어까지 흐름(H가 살아 있을 때만).
- 점유한 건물(칸 수): {}
- 참값도 맞는 fire 가운데 놓으면 이어짐: 38/52
- k(놓을 칸 수): 3 / 2–3 / 9 (n=58); 걸음: 3 / 2–4 / 18 (n=58); W = 걸음 + k + 8: 15 / 12–15 / 28 (n=58)
- 참값도 맞는데 놓아도 이어지지 않는 fire 14: 옛 길(마지막으로 이어졌던 스냅숏의 최단 경로)에서 r−1에 빠진 칸 가운데 묶음 밖 칸 수 {2: 3, 7: 1, 1: 2, 11: 2, 0: 2, 6: 2, 5: 1, 3: 1}, 그 칸의 차지 {'barrier': 24, '-': 29, 'spike': 4}; 묶음 칸이 옛 길 밖 {0: 14}
- (견줌) 이어지는 fire 38의 묶음 밖 빠진 칸 수 {0: 38}
- 걸음 길 없음(walk=-1): 0; fire 때 묶음 칸 하나 이상이 시야 안(vis=1): 52/58
- 남은 라운드(판 길이−1−r): 243 / 122–750 / 933 (n=58)
- k 분포: {1: 5, 2: 14, 3: 27, 4: 4, 5: 6, 7: 1, 9: 1}
- 동시 fire(같은 판·H, 4라운드 안에 빌더 둘 이상): 장면 9/35; 장면당 fire 빌더 수 분포 {1: 19, 2: 10, 3: 5, 4: 1}

### 1b. fire 줄 (판, 라운드, 빌더, H, k, 걸음, W, 참값)

| 상대 | 맵 | 판 | r | u | H | k | 걸음 | W | H 삶 | 가시 칸/H | 점유 | 이어짐 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | fano | 3b6c92e9_3 | 28 | 11074 | (8, 8) | 2 | 1 | 11 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 28 | 98063 | (8, 8) | 2 | 4 | 14 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 32 | 22387 | (11, 5) | 3 | 10 | 21 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 32 | 22387 | (9, 8) | 1 | 11 | 20 | 0 | 0/0 | - | 0 |
| Cookie SE | fano | 3b6c92e9_3 | 36 | 27220 | (11, 5) | 3 | 6 | 17 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 36 | 27220 | (8, 8) | 2 | 9 | 19 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 36 | 27220 | (9, 8) | 2 | 9 | 19 | 0 | 0/0 | - | 0 |
| Cookie SE | fano | 3b6c92e9_3 | 80 | 11074 | (11, 5) | 3 | 4 | 15 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 80 | 98063 | (11, 5) | 3 | 4 | 15 | 1 | 0/0 | - | 1 |
| Cookie SE | senja | 65cc79e5_1 | 37 | 58799 | (22, 17) | 2 | 3 | 13 | 1 | 0/0 | - | 0 |
| Cookie SE | senja | 65cc79e5_1 | 37 | 35982 | (22, 17) | 5 | 2 | 15 | 1 | 0/0 | - | 1 |
| Cookie SE | senja | 65cc79e5_1 | 37 | 71023 | (22, 17) | 5 | 1 | 14 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 65cc79e5_3 | 30 | 9003 | (11, 5) | 3 | 1 | 12 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 65cc79e5_3 | 30 | 27425 | (11, 5) | 3 | 4 | 15 | 1 | 0/0 | - | 1 |
| Cookie SE | fano | 65cc79e5_3 | 32 | 48472 | (11, 5) | 3 | 1 | 12 | 1 | 0/0 | - | 1 |
| Cookie SE | dovre | 65cc79e5_4 | 125 | 78497 | (19, 19) | 3 | 4 | 15 | 1 | 0/0 | - | 0 |
| EMPEROR Tung | senja | 8b59d180_1 | 42 | 56925 | (22, 24) | 2 | 0 | 10 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | senja | 8b59d180_1 | 47 | 55787 | (14, 20) | 2 | 2 | 12 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | senja | 8b59d180_1 | 47 | 55787 | (22, 24) | 2 | 5 | 15 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | 8b59d180_3 | 31 | 26704 | (11, 5) | 3 | 1 | 12 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | 8b59d180_3 | 31 | 20054 | (11, 5) | 3 | 3 | 14 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | 8b59d180_3 | 31 | 860 | (11, 5) | 3 | 0 | 11 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | 8b59d180_3 | 62 | 35251 | (7, 14) | 5 | 2 | 15 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | senja | fae4ceef_1 | 42 | 84661 | (22, 24) | 2 | 0 | 10 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | senja | fae4ceef_1 | 47 | 9001 | (14, 20) | 2 | 2 | 12 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | senja | fae4ceef_1 | 47 | 9001 | (22, 24) | 2 | 5 | 15 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | fae4ceef_3 | 31 | 26483 | (11, 5) | 3 | 1 | 12 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | fae4ceef_3 | 31 | 1754 | (11, 5) | 3 | 3 | 14 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | fae4ceef_3 | 31 | 68957 | (11, 5) | 3 | 0 | 11 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | fano | fae4ceef_3 | 62 | 1499 | (7, 14) | 5 | 2 | 15 | 1 | 0/0 | - | 1 |
| EMPEROR Tung | dovre | fae4ceef_4 | 88 | 88528 | (23, 15) | 3 | 14 | 25 | 1 | 0/0 | - | 1 |
| Erebus | fano | 264ae502_3 | 278 | 36622 | (11, 5) | 2 | 18 | 28 | 0 | 0/0 | - | 0 |
| Erebus | hallands | 997935fe_5 | 59 | 27972 | (25, 21) | 5 | 2 | 15 | 1 | 5/1 | - | 1 |
| Erebus | hallands | 997935fe_5 | 130 | 34481 | (25, 17) | 4 | 3 | 15 | 1 | 0/0 | - | 0 |
| Pantheon | hallands | 03038e51_5 | 66 | 17091 | (25, 17) | 3 | 4 | 15 | 1 | 0/0 | - | 0 |
| Pantheon | hallands | 03038e51_5 | 473 | 74019 | (25, 17) | 1 | 10 | 19 | 0 | 0/0 | - | 0 |
| Pantheon | hallands | 03038e51_5 | 473 | 74019 | (25, 21) | 1 | 10 | 19 | 1 | 0/0 | - | 0 |
| Pantheon | tjorn | 03038e51_6 | 70 | 79071 | (13, 16) | 2 | 2 | 12 | 1 | 0/0 | - | 0 |
| Pantheon | hallands | 46f7fda2_5 | 66 | 23001 | (25, 17) | 3 | 4 | 15 | 1 | 0/0 | - | 0 |
| Pantheon | hallands | 46f7fda2_5 | 249 | 76461 | (25, 17) | 1 | 16 | 25 | 1 | 0/0 | - | 0 |
| Pantheon | hallands | 46f7fda2_5 | 249 | 76461 | (25, 21) | 1 | 16 | 25 | 1 | 0/0 | - | 0 |
| Torsko | fano | 15f830e6_3 | 134 | 87784 | (9, 6) | 3 | 0 | 11 | 1 | 0/0 | - | 1 |
| Torsko | fano | 15f830e6_3 | 134 | 87784 | (7, 7) | 3 | 0 | 11 | 1 | 0/0 | - | 1 |
| Torsko | fano | 15f830e6_3 | 138 | 87784 | (4, 10) | 3 | 2 | 13 | 1 | 0/0 | - | 1 |
| Torsko | fano | 15f830e6_3 | 410 | 87573 | (9, 6) | 3 | 3 | 14 | 1 | 0/0 | - | 1 |
| Torsko | fano | 15f830e6_3 | 410 | 87573 | (7, 7) | 3 | 3 | 14 | 1 | 0/0 | - | 1 |
| Torsko | dovre | 15f830e6_4 | 165 | 86817 | (11, 11) | 4 | 3 | 15 | 1 | 0/0 | - | 0 |
| Torsko | dovre | 15f830e6_4 | 165 | 86817 | (14, 14) | 4 | 3 | 15 | 1 | 0/0 | - | 0 |
| Torsko | hallands | 15f830e6_5 | 217 | 69684 | (13, 15) | 5 | 2 | 15 | 1 | 0/0 | - | 0 |
| Torsko | heimaey | 15f830e6_7 | 76 | 65178 | (9, 2) | 2 | 1 | 11 | 1 | 0/0 | - | 1 |
| Torsko | dovre | 533e4d4c_4 | 143 | 65827 | (19, 19) | 7 | 2 | 17 | 1 | 0/0 | - | 0 |
| Torsko | hallands | 533e4d4c_5 | 176 | 42445 | (21, 25) | 9 | 1 | 18 | 1 | 1/0 | - | 1 |
| Torsko | hallands | 533e4d4c_5 | 224 | 6662 | (21, 25) | 4 | 5 | 17 | 1 | 0/0 | - | 0 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 83608 | (23, 1) | 3 | 2 | 13 | 1 | 0/0 | - | 1 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 83608 | (22, 2) | 3 | 2 | 13 | 1 | 0/0 | - | 1 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 83608 | (25, 9) | 3 | 2 | 13 | 1 | 0/0 | - | 1 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 22587 | (22, 2) | 3 | 4 | 15 | 1 | 0/0 | - | 1 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 22587 | (25, 9) | 3 | 4 | 15 | 1 | 0/0 | - | 1 |

## 2. 가까운 장면: 실패한 조건 (near 줄, 그림자가 실패 목록이 바뀔 때마다 찍음)

조건 순서: used(이 H에 이미 켬, 찍지 않음) → busy:<갈래> → other(내 컨베이어가 다른 방향) → occ(기억에 다른 건물) → nof1(잃은 턴에 곁 가시 기억 없음) → tspike(놓을 칸 곁에 아는 가시) → hspike(H 곁에 아는 가시) → end(판 끝 막음).
한 조건만 실패한 줄 = '하나만 빠진 장면'. 에피소드 = (판, 빌더, H) 묶음이 사는 동안.

| 상대 | near 줄 | 에피소드 | 하나만: busy (줄/에피소드) | 하나만: other (줄/에피소드) | 하나만: occ (줄/에피소드) | 하나만: nof1 (줄/에피소드) | 하나만: tspike (줄/에피소드) | 하나만: hspike (줄/에피소드) | 하나만: end (줄/에피소드) |
|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | 411 | 81 | 6/6 | 0/0 | 2/2 | 15/12 | 25/22 | 0/0 | 0/0 |
| EMPEROR Tung | 173 | 56 | 14/6 | 0/0 | 0/0 | 14/9 | 14/14 | 0/0 | 0/0 |
| Erebus | 461 | 65 | 5/5 | 0/0 | 6/4 | 10/9 | 22/19 | 0/0 | 0/0 |
| Pantheon | 850 | 83 | 192/4 | 1/1 | 43/21 | 44/29 | 14/10 | 0/0 | 0/0 |
| Torsko | 537 | 83 | 11/5 | 0/0 | 5/4 | 64/33 | 26/23 | 0/0 | 0/0 |
| 합 | 2432 | 368 | 228/26 | 1/1 | 56/31 | 147/92 | 101/88 | 0/0 | 0/0 |

- 첫 실패 조건(모든 near 줄): {'busy': 1757, 'occ': 275, 'nof1': 239, 'tspike': 129, 'other': 32}
- busy 갈래(모든 near 줄의 busy 항목): {'busy:ld': 910, 'busy:defend': 626, 'busy:emergency': 159, 'busy:squad': 32, 'busy:pulse': 16, 'busy:pulser': 14}
- 조건이 하나라도 든 near 줄(겹침 포함): {'busy': 1757, 'tspike': 1222, 'nof1': 1123, 'occ': 837, 'hspike': 407, 'other': 53, 'end': 33}
- 판 끝 막음(end)이 든 near 줄: 33 (판 8)

### 2b. 끝내 켜지지 않은 에피소드의 마지막 실패 목록 (판, 빌더, H; fire 한 번도 없음)

| 마지막 실패 목록 | 에피소드 |
|---|---|
| busy,tspike,hspike | 43 |
| busy,nof1 | 33 |
| nof1 | 24 |
| occ,nof1 | 15 |
| tspike,hspike | 13 |
| busy,tspike | 13 |
| busy,occ,tspike,hspike | 13 |
| busy,nof1,tspike,hspike | 13 |
| occ,nof1,tspike | 12 |
| busy,nof1,tspike | 12 |
| occ | 10 |
| tspike | 10 |
| busy,occ | 9 |
| busy,occ,nof1,tspike | 9 |
| occ,tspike,hspike | 8 |
| busy,occ,nof1 | 7 |
| busy,tspike,end | 6 |
| busy | 6 |
| busy,nof1,end | 6 |
| occ,tspike | 6 |
| busy,occ,hspike | 6 |
| busy,occ,tspike | 5 |
| busy,occ,nof1,tspike,hspike | 5 |
| nof1,tspike | 4 |
| nof1,tspike,hspike | 3 |
| occ,end | 2 |
| occ,nof1,hspike | 2 |
| busy,occ,tspike,end | 2 |
| busy,occ,nof1,tspike,end | 2 |
| occ,nof1,tspike,hspike | 2 |
| busy,nof1,tspike,end | 1 |
| other,occ,tspike | 1 |
| busy,hspike | 1 |
| busy,other,occ | 1 |
| busy,occ,nof1,end | 1 |
| busy,other,occ,nof1,end | 1 |
| other,nof1,tspike | 1 |
| other,occ,nof1,tspike | 1 |
| other,occ,hspike | 1 |

## 3. 묶음 칸의 '끝남'·'다른 방향', 기본 reopen_check와의 겹침, 묶음 끝

| 상대 | 끝남 칸(판,빌더,H,칸) | 다른 방향 칸 | reopen 겹침 줄 | 그 (판, H) | lost 줄(F1=1/전체) | 끝: hgone | deliv | alldone |
|---|---|---|---|---|---|---|---|---|
| Cookie SE | 28 | 4 | 42 | 22 | 379/498 | 148 | 23 | 0 |
| EMPEROR Tung | 4 | 0 | 31 | 17 | 202/257 | 78 | 0 | 0 |
| Erebus | 10 | 0 | 38 | 22 | 308/444 | 119 | 5 | 0 |
| Pantheon | 26 | 11 | 23 | 15 | 208/364 | 82 | 16 | 0 |
| Torsko | 38 | 8 | 35 | 25 | 446/1020 | 342 | 18 | 0 |
| 합 | 106 | 23 | 169 | 101 | 1543/2583 | 769 | 62 | 0 |

- 로그가 상한에 걸린 빌더: 0

### 3b. F1 확인: 묶음에 든 잃은 칸(lost 줄)의 참값 죽은 까닭 (scene.removal_cause, 그 칸의 내 컨베이어가 마지막으로 사라진 턴)

| F1(잃은 턴에 기억 속 가시가 곁에) | 줄 | spike | gunner | sentinel | builder | destroy | damage, other/unknown | no own conveyor removed there |
|---|---|---|---|---|---|---|---|---|
| 1 | 1543 | 1510 | 2 | 0 | 31 | 0 | 0 | 0 |
| 0 | 1040 | 877 | 95 | 24 | 44 | 0 | 0 | 0 |

- 본 지연(lost 줄 라운드 − 참값 사라진 턴): F1=1 1 / 1–5 / 431 (n=1543); F1=0 35 / 14–92 / 428 (n=1040)

## 4. r3-counts(§14.6, 로그 어림 57장면)와 견줌

- r3-counts 장면 57(참값도 맞음 38), 그 (판, H) 56. 그림자 장면(판, H) 35.
- (판, H)가 둘 다 있음 30; r3-counts에만 26(그 가운데 이 표본에서 빠진 판 0); 그림자에만 5.
- 둘 다 있는 (판, H)에서 그림자 첫 fire − r3-counts r_f: 0 / 0–0 / 407 (n=30)
- r3-counts에만 있는 장면의 그림자 쪽 사정: {'마지막 near: occ,nof1': 5, '마지막 near: busy,nof1': 3, '그림자 묶음 없음(그 H로 귀속된 잃은 칸 없음)': 2, '마지막 near: busy,nof1,tspike,hspike': 2, '마지막 near: busy,nof1,tspike': 2, '마지막 near: busy,occ,tspike,end': 1, '마지막 near: occ,end': 1, '마지막 near: nof1,tspike,hspike': 1, '마지막 near: tspike,hspike': 1, '마지막 near: occ,tspike': 1, '마지막 near: busy,occ,nof1,end': 1, '마지막 near: busy,occ,nof1,tspike,end': 1, '마지막 near: occ,nof1,tspike': 1, '마지막 near: nof1,tspike': 1, '마지막 near: other,occ,hspike': 1, '마지막 near: busy,occ,nof1,tspike': 1, '마지막 near: busy,occ,nof1,tspike,hspike': 1}

### 4b. 상대별 장면 판 (r3-counts §14.6: Cookie 6/14, EMPEROR 7/13, Erebus 3/14, Pantheon 2/14, Torsko 8/14; 참값도 맞는 판 19/69)

| 상대 | 판 | 그림자 fire 판 | 참값도 맞는 fire 판 | r3-counts 장면 판 |
|---|---|---|---|---|
| Cookie SE | 14 | 4 | 4 | 6 |
| EMPEROR Tung | 13 | 5 | 5 | 7 |
| Erebus | 14 | 2 | 1 | 3 |
| Pantheon | 14 | 3 | 3 | 2 |
| Torsko | 14 | 7 | 7 | 8 |
| 합 | 69 | 21 | 20 | 26 |
