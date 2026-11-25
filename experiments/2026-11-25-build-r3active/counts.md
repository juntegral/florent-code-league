# 행동하는 R3 세기 (기계 일, 판정 없음)

명령: `python3 -I experiments/2026-11-25-build-r3active/count.py --tag r3a`. 판 69, 실행 실패 0, 트레이스백 합 0.

## 0. 서버 기록에서 갈린 때와 R3의 첫 변화

- R3가 아무것도 바꾸지 않은 판 37: fidelity null 37, 갈림 0 []
- R3가 바꾼 판 32: 첫 변화 라운드 49 / 31–75 / 213 (n=32); 갈림 = 첫 변화 이후 31, 첫 변화 앞 0 [], 끝까지 같음 1
- 갈림 − 첫 변화(라운드): 1 / 0–2 / 7 (n=31)

## 1. 켜짐 (상대별; 그림자 §3.1 수를 곁에)

| 상대 | 판 | act(=fire) / 장면(판, H) / 판 | 그림자 fire / 장면 / 판 | 그림자 맞고 이어짐 fire / 장면 / 판 | reopen 붙듦 / (판, H) / 판 |
|---|---|---|---|---|---|
| Cookie SE | 14 | 14 / 7 / 4 | 16 / 6 / 4 | 12 / 4 / 3 | 28 / 14 / 6 |
| EMPEROR Tung | 13 | 11 / 7 / 5 | 15 / 9 / 5 | 15 / 9 / 5 | 18 / 10 / 5 |
| Erebus | 14 | 3 / 3 / 2 | 3 / 3 / 2 | 0 / 0 / 0 | 28 / 15 / 7 |
| Pantheon | 14 | 3 / 3 / 3 | 7 / 5 / 3 | 0 / 0 / 0 | 17 / 11 / 5 |
| Torsko | 14 | 10 / 9 / 7 | 17 / 12 / 7 | 11 / 7 / 3 | 12 / 10 / 5 |
| 합 | 69 | 41 / 29 / 21 | 58 / 35 / 21 | 38 / 20 / 11 | 103 / 60 / 28 |

- fire 줄 41, act 줄 41 (act마다 fire 하나; 같은 턴에 fire가 둘이면 act는 첫째만).
- act 때 H가 r−1에 살아 있음 40/41, act 때 이미 이어져 있음(r−1) 0.
- k 3 / 2–3 / 9 (n=41); 걸음 2 / 1–4 / 18 (n=41); W 14 / 12–15 / 28 (n=41)

## 2. 끝난 까닭 (stop why)

| 상대 | done | spike | occupied | other-dir | h-dead | ti | interrupted | late | end | cannot | nopath | nostand | gameover |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | 8 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 | 0 | 1 | 0 | 0 |
| EMPEROR Tung | 4 | 0 | 0 | 0 | 0 | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| Erebus | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Pantheon | 2 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Torsko | 2 | 0 | 1 | 0 | 0 | 1 | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| 합 | 17 | 0 | 2 | 0 | 0 | 1 | 20 | 0 | 0 | 0 | 1 | 0 | 0 |
- 끝난 까닭의 덧말(note): {('interrupted', 'defend'): 12, ('done', 'deliv'): 4, ('interrupted', 'ld'): 8, ('occupied', '17,20'): 1, ('occupied', '27,27'): 1}

## 3. 짓는 순간의 참값 (짓기 46번, r−1 스냅숏)

| 상대 | 짓기 | H 죽음 | 칸 곁 산 적 가시 | H 곁 산 적 가시 | 칸 점유 |
|---|---|---|---|---|---|
| Cookie SE | 14 | 0 | 0 | 0 | 0 |
| EMPEROR Tung | 10 | 0 | 0 | 0 | 0 |
| Erebus | 4 | 0 | 0 | 0 | 0 |
| Pantheon | 4 | 0 | 0 | 0 | 0 |
| Torsko | 14 | 0 | 0 | 0 | 0 |
| 합 | 46 | 0 | 0 | 0 | 0 |

## 4. 다시 이어짐, Ti, 빌더 지연

| 상대 | act | W 안에 이어짐 | 그 뒤 4라운드 이어 있음 | done | done이고 W 안에 이어짐 | Ti 쓴 합 | 짓기 합 |
|---|---|---|---|---|---|---|---|
| Cookie SE | 14 | 10 | 10 | 8 | 8 | 100 | 14 |
| EMPEROR Tung | 11 | 4 | 4 | 4 | 4 | 76 | 10 |
| Erebus | 3 | 0 | 0 | 1 | 0 | 31 | 4 |
| Pantheon | 3 | 0 | 0 | 2 | 0 | 24 | 4 |
| Torsko | 10 | 5 | 5 | 2 | 2 | 106 | 14 |
| 합 | 41 | 19 | 19 | 17 | 14 | 337 | 46 |

- 이어진 라운드 − act 라운드: 5 / 3–7 / 12 (n=19)
- act에서 stop까지 라운드(빌더가 task를 미룬 길이): 4 / 2–6 / 15 (n=41)
- R3가 쓴 턴(걸음 + 기다림 + 짓기, stop이 있는 act): 4 / 2–5 / 13 (n=41); 그 가운데 Ti 기다림 0 / 0–0 / 5 (n=41)
- 까닭별 라운드: {'done': '5 / 4–7 / 15 (n=17)', 'interrupted': '3 / 2–5 / 13 (n=20)', 'nopath': '4 / 4–4 / 4 (n=1)', 'occupied': '2 / 1–2 / 2 (n=2)', 'ti': '8 / 8–8 / 8 (n=1)'}

## 5. 붙든 reopen (F10)

- 붙듦 103, (판, H) 60. 끝: {('reopen-sent', 'hgone'): 29, ('reopen-drop', 'deliv'): 18, ('reopen-sent', 'occ'): 18, ('reopen-drop', 'hgone'): 9, ('reopen-sent', 'nof1'): 7, ('reopen-sent', 'interrupted'): 4, ('reopen-drop', 'occ'): 4, ('reopen-drop', 'interrupted'): 2, ('reopen-sent', 'occupied'): 1, ('reopen-drop', 'alldone'): 1}
- 붙든 라운드(보냄): 4 / 3–5 / 54 (n=59); (버림): 16 / 9–22 / 125 (n=34); 판이 끝날 때까지 붙든 채 10

## 6. CPU (우리 쪽 유닛 턴 최대 µs, 올림 꼴 cpu.soft_us 5000, --tle 10)

- 판마다 최대: 1223 / 954–1633 / 3133 (n=69); 전체 최대 3133; 시간 끊김 턴 합 0
- 로그가 상한에 걸린 빌더: 0
- 잡힌 예외(같은 69판을 debug.report를 더한 r3arep로 다시 돌림, botcore의 V3ERR 줄): 판 69, 실행 실패 0, 예외 줄 0 []

## 7. act 줄 (판, 라운드, 빌더, H, k, W, 까닭, 짓기, Ti, 이어짐)

| 상대 | 맵 | 판 | r0 | u | H | k | W | 까닭 | 짓기 | Ti | 라운드 | 이어짐 r | 4 유지 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | fano | 3b6c92e9_3 | 28 | 11074 | (8, 8) | 2 | 11 | interrupted (defend) | 1 | 6 | 3 | 33 | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 28 | 98063 | (8, 8) | 2 | 14 | done | 1 | 7 | 6 | 33 | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 32 | 22387 | (11, 5) | 3 | 21 | done | 1 | 7 | 13 | 44 | 1 |
| Cookie SE | fano | 3b6c92e9_3 | 36 | 27220 | (11, 5) | 3 | 17 | done | 2 | 14 | 9 | 44 | 1 |
| Cookie SE | senja | 65cc79e5_1 | 37 | 58799 | (22, 17) | 2 | 13 | interrupted (ld) | 0 | 0 | 1 | - | 0 |
| Cookie SE | senja | 65cc79e5_1 | 37 | 35982 | (22, 17) | 5 | 15 | interrupted (defend) | 0 | 0 | 5 | - | 0 |
| Cookie SE | senja | 65cc79e5_1 | 37 | 71023 | (22, 17) | 5 | 14 | interrupted (defend) | 3 | 21 | 5 | - | 0 |
| Cookie SE | senja | 65cc79e5_1 | 51 | 58799 | (22, 24) | 2 | 13 | interrupted (ld) | 0 | 0 | 1 | 56 | 1 |
| Cookie SE | senja | 65cc79e5_1 | 51 | 86323 | (22, 24) | 2 | 12 | done | 2 | 16 | 6 | 56 | 1 |
| Cookie SE | senja | 65cc79e5_1 | 57 | 86323 | (23, 24) | 1 | 10 | done | 1 | 8 | 2 | 58 | 1 |
| Cookie SE | fano | 65cc79e5_3 | 30 | 9003 | (11, 5) | 3 | 12 | done | 2 | 14 | 4 | 33 | 1 |
| Cookie SE | fano | 65cc79e5_3 | 30 | 27425 | (11, 5) | 3 | 15 | done | 0 | 0 | 4 | 33 | 1 |
| Cookie SE | fano | 65cc79e5_3 | 32 | 48472 | (11, 5) | 2 | 11 | done | 1 | 7 | 2 | 33 | 1 |
| Cookie SE | dovre | 65cc79e5_4 | 125 | 78497 | (19, 19) | 3 | 15 | nopath | 0 | 0 | 4 | - | 0 |
| EMPEROR Tung | senja | 8b59d180_1 | 42 | 56925 | (22, 24) | 2 | 10 | done | 2 | 16 | 3 | 44 | 1 |
| EMPEROR Tung | senja | 8b59d180_1 | 47 | 55787 | (14, 20) | 2 | 12 | done (deliv) | 2 | 16 | 5 | 51 | 1 |
| EMPEROR Tung | fano | 8b59d180_3 | 31 | 26704 | (11, 5) | 3 | 12 | interrupted (defend) | 0 | 0 | 3 | - | 0 |
| EMPEROR Tung | fano | 8b59d180_3 | 31 | 20054 | (11, 5) | 3 | 14 | interrupted (defend) | 0 | 0 | 2 | - | 0 |
| EMPEROR Tung | fano | 8b59d180_3 | 31 | 860 | (11, 5) | 3 | 11 | interrupted (defend) | 1 | 6 | 2 | - | 0 |
| EMPEROR Tung | senja | fae4ceef_1 | 42 | 84661 | (22, 24) | 2 | 10 | done | 2 | 16 | 3 | 44 | 1 |
| EMPEROR Tung | senja | fae4ceef_1 | 47 | 9001 | (14, 20) | 2 | 12 | done (deliv) | 2 | 16 | 5 | 51 | 1 |
| EMPEROR Tung | fano | fae4ceef_3 | 31 | 26483 | (11, 5) | 3 | 12 | interrupted (defend) | 0 | 0 | 3 | - | 0 |
| EMPEROR Tung | fano | fae4ceef_3 | 31 | 1754 | (11, 5) | 3 | 14 | interrupted (defend) | 0 | 0 | 2 | - | 0 |
| EMPEROR Tung | fano | fae4ceef_3 | 31 | 68957 | (11, 5) | 3 | 11 | interrupted (defend) | 1 | 6 | 2 | - | 0 |
| EMPEROR Tung | dovre | fae4ceef_4 | 88 | 88528 | (23, 15) | 3 | 25 | interrupted (ld) | 0 | 0 | 1 | - | 0 |
| Erebus | fano | 264ae502_3 | 278 | 36622 | (11, 5) | 2 | 28 | interrupted (defend) | 0 | 0 | 4 | - | 0 |
| Erebus | hallands | 997935fe_5 | 59 | 27972 | (25, 21) | 5 | 15 | occupied (27,27) | 0 | 0 | 1 | - | 0 |
| Erebus | hallands | 997935fe_5 | 130 | 34481 | (25, 17) | 4 | 15 | done | 4 | 31 | 15 | - | 0 |
| Pantheon | hallands | 03038e51_5 | 66 | 17091 | (25, 17) | 3 | 15 | done | 2 | 12 | 7 | - | 0 |
| Pantheon | tjorn | 03038e51_6 | 70 | 79071 | (13, 16) | 2 | 12 | interrupted (defend) | 0 | 0 | 2 | - | 0 |
| Pantheon | hallands | 46f7fda2_5 | 66 | 23001 | (25, 17) | 3 | 15 | done | 2 | 12 | 7 | - | 0 |
| Torsko | fano | 15f830e6_3 | 89 | 87784 | (4, 10) | 3 | 13 | done (deliv) | 3 | 19 | 7 | 95 | 1 |
| Torsko | dovre | 15f830e6_4 | 165 | 86817 | (11, 11) | 4 | 15 | interrupted (ld) | 1 | 7 | 5 | - | 0 |
| Torsko | hallands | 15f830e6_5 | 217 | 69684 | (13, 15) | 5 | 15 | interrupted (ld) | 0 | 0 | 1 | - | 0 |
| Torsko | heimaey | 15f830e6_7 | 76 | 65178 | (9, 2) | 2 | 11 | done (deliv) | 2 | 16 | 4 | 79 | 1 |
| Torsko | dovre | 533e4d4c_4 | 143 | 65827 | (19, 19) | 7 | 17 | interrupted (ld) | 5 | 40 | 13 | - | 0 |
| Torsko | hallands | 533e4d4c_5 | 176 | 42445 | (21, 25) | 9 | 18 | interrupted (ld) | 0 | 0 | 1 | - | 0 |
| Torsko | hallands | 533e4d4c_5 | 277 | 6662 | (21, 25) | 4 | 16 | ti | 0 | 0 | 8 | 288 | 1 |
| Torsko | hallands | 533e4d4c_5 | 342 | 54877 | (15, 14) | 6 | 21 | occupied (17,20) | 0 | 0 | 2 | - | 0 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 83608 | (23, 1) | 3 | 13 | interrupted (ld) | 1 | 8 | 5 | 82 | 1 |
| Torsko | heimaey | 533e4d4c_7 | 75 | 22587 | (22, 2) | 3 | 15 | interrupted (defend) | 2 | 16 | 8 | 82 | 1 |
