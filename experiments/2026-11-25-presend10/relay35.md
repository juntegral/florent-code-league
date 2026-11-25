# RELAY20 서버 35판 (v20 holdn 창, 기록 인형) 세기 (기계 일, 판정 없음)

명령: `python3 -I experiments/2026-11-25-presend10/relay35.py`. 판 35.

## 0. 서버 기록과 갈린 때와 R3의 첫 변화(첫 act 또는 첫 붙듦)

- R3가 아무것도 안 바꾼 판 17: fidelity null 14 (갈림 [('1304b08d_4', 999), ('a5638776_6', 410), ('ee861731_4', 280)])
- R3가 바꾼 판 18: 첫 변화 라운드 53 / 19-224 (n=18); 갈림이 첫 변화보다 앞선 판 0 []; 끝까지 같음 1
- 갈림 − 첫 변화: 1 / 0-7 (n=17)
- 플레인 폴더와 REPORT 폴더의 서버 판 대비 첫 갈림이 같은 판: 35/35

## 1. 켜짐

- act 15 (판 9, (판,H) 12), 붙듦 52 (판 17, (판,H) 30), 판 끝까지 안 풀린 붙듦 0

| 상대 | 판 | act | 붙듦 | 움직인 판 |
|---|---|---|---|---|
| Cookie SE | 7 | 4 | 18 | 4 |
| EMPEROR Tung | 7 | 6 | 8 | 3 |
| Erebus | 7 | 0 | 12 | 4 |
| Pantheon | 7 | 2 | 6 | 3 |
| Torsko | 7 | 3 | 8 | 4 |
| 합 | 35 | 15 | 52 | 18 |

- act 판 상대 수: 4 (['Cookie SE', 'EMPEROR Tung', 'Pantheon', 'Torsko']); 움직인 판의 상대 수: 5
- 붙듦 W: 15 / 10-44 (n=52); k: 2 / 1-5 (n=52)

## 2. 붙듦이 끝난 까닭 (builder R3S 줄)

- {('reopen-sent', 'hgone'): 16, ('reopen-drop', 'deliv'): 10, ('reopen-sent', 'occ'): 9, ('reopen-sent', 'cap'): 7, ('reopen-drop', 'cap'): 4, ('reopen-sent', 'nof1'): 3, ('reopen-drop', 'hgone'): 2, ('reopen-drop', 'alldone'): 1}
- 붙든 라운드(끝난 것): 5 / 1-26 (n=52)
- 코어 쪽(V3 stats, 판 합): {'r3_core_hold': 52, 'r3_fire': 9, 'r3_end_done': 5, 'r3_end_ti': 1, 'r3_core_cancel': 5, 'r3_end_interrupted': 4}

## 3. act의 끝난 까닭, 짓는 순간의 참값

- 까닭: {'done': 8, 'interrupted': 6, 'ti': 1}
- 짓기 21: H 죽음 0, 칸 곁 산 적 가시 0, H 곁 산 적 가시 0, 칸 점유 0
- act 이어짐(W 안): 7/15, 4라운드 유지 6

## 4. 붙듦만 있는 판 (붙듦 ≥ 1, act 0)

- 판 9: [('Pantheon', 'fano', '1304b08d_3'), ('Pantheon', 'tjorn', '1304b08d_6'), ('Torsko', 'fano', 'a5638776_3'), ('Cookie SE', 'dovre', 'b2739e33_4'), ('Cookie SE', 'hallands', 'b2739e33_5'), ('Erebus', 'senja', 'ee861731_1'), ('Erebus', 'fano', 'ee861731_3'), ('Erebus', 'hallands', 'ee861731_5'), ('Erebus', 'tjorn', 'ee861731_6')]

| 상대 | 맵 | 판 | 붙듦 r | H | W | 끝 | 끝 r | H 삶(r−1) | 이어져 있었음(r−1) | 바탕이 40 안에 이음 r | 팔이 40 안에 이음 r | 해로움 후보 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cookie SE | dovre | b2739e33_4 | 224 | (19, 19) | 13 | reopen-sent hgone | 226 | False | False | None | None |  |
| Cookie SE | hallands | b2739e33_5 | 147 | (25, 17) | 20 | reopen-sent hgone | 150 | False | False | None | None |  |
| Erebus | senja | ee861731_1 | 37 | (22, 17) | 18 | reopen-sent hgone | 41 | True | False | None | None |  |
| Erebus | senja | ee861731_1 | 37 | (23, 18) | 18 | reopen-sent hgone | 41 | True | False | None | None |  |
| Erebus | senja | ee861731_1 | 37 | (22, 17) | 17 | reopen-sent hgone | 41 | True | False | None | None |  |
| Erebus | senja | ee861731_1 | 37 | (23, 18) | 14 | reopen-sent hgone | 41 | True | False | None | None |  |
| Erebus | fano | ee861731_3 | 31 | (14, 7) | 11 | reopen-sent hgone | 35 | True | False | 66 | 66 |  |
| Erebus | fano | ee861731_3 | 31 | (14, 7) | 25 | reopen-sent occ | 34 | True | False | 66 | 66 |  |
| Erebus | hallands | ee861731_5 | 51 | (21, 25) | 11 | reopen-sent hgone | 55 | True | False | None | None |  |
| Erebus | hallands | ee861731_5 | 58 | (25, 17) | 13 | reopen-sent occ | 61 | True | False | None | None |  |
| Erebus | hallands | ee861731_5 | 58 | (25, 21) | 13 | reopen-sent occ | 61 | True | False | None | None |  |
| Erebus | hallands | ee861731_5 | 58 | (25, 21) | 15 | reopen-sent occ | 61 | True | False | None | None |  |
| Erebus | hallands | ee861731_5 | 166 | (21, 21) | 15 | reopen-sent cap | 181 | True | False | None | None |  |
| Erebus | tjorn | ee861731_6 | 82 | (12, 16) | 14 | reopen-sent occ | 83 | True | True | None | None |  |
| Pantheon | fano | 1304b08d_3 | 38 | (14, 7) | 11 | reopen-sent hgone | 42 | True | False | None | None |  |
| Pantheon | fano | 1304b08d_3 | 39 | (14, 7) | 26 | reopen-drop cap | 65 | True | False | None | None |  |
| Pantheon | tjorn | 1304b08d_6 | 60 | (12, 15) | 10 | reopen-drop cap | 70 | True | False | None | None |  |
| Torsko | fano | a5638776_3 | 53 | (8, 1) | 16 | reopen-sent hgone | 57 | True | False | None | None |  |
| Torsko | fano | a5638776_3 | 53 | (8, 1) | 16 | reopen-sent hgone | 57 | True | False | None | None |  |

- 붙듦만 있는 판의 붙듦 19 가운데 해로움 후보(H 삶, 끊김, 바탕은 40 안에 이음, 팔은 끊긴 채) 0
- 모든 붙듦(act 있는 판 포함) 52 가운데 같은 기준 후보 0

## 5. 잡힌 예외 (REPORT)

- V3ERR 줄 0
