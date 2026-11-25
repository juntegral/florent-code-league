## 2. 새 바탕(v19) 대 논증 8 v15 바탕, 같은 칸(상대, 맵), 같은 자리만

- 대 base1: 35칸, 같은 자리 35, 자리 다름 0. 우리 r_div 없음(끝까지 같음) 7, 있음 28. 씨 같은 짝 0.
  - 먼저 갈린 쪽 us: 5
  - 먼저 갈린 쪽 opp: 24
  - 먼저 갈린 쪽 tie: 0
  - 먼저 갈린 쪽 none: 6
  - 우리 r_div 분포: {'r_div>=30': 23, 'r_div<30': 5}
- 대 base5: 35칸, 같은 자리 28, 자리 다름 7. 우리 r_div 없음(끝까지 같음) 5, 있음 23. 씨 같은 짝 0.
  - 먼저 갈린 쪽 us: 5
  - 먼저 갈린 쪽 opp: 18
  - 먼저 갈린 쪽 tie: 0
  - 먼저 갈린 쪽 none: 5
  - 우리 r_div 분포: {'r_div<30': 6, 'r_div>=30': 17}
- 참고, 논증 8 위약(v15 base5 대 base1, 같은 칸): 같은 자리 28, 우리 r_div 없음 6, 우리 먼저 7, 상대 먼저 15.

### 칸별 (우리 r_div / 상대 r_opp / 먼저 / 씨 같음)

| 상대 | 맵 | 자리 v19 | 자리 b1 | 자리 b5 | v19 대 b1 (r_div, r_opp, 먼저) | v19 대 b5 | b5 대 b1 (위약) |
|---|---|---|---|---|---|---|---|
| Cookie SE | senja | B | B | B | 31, 5, opp | 24, 3, opp | 24, 3, opp |
| Cookie SE | oresund | B | B | B | None, None, none | None, None, none | None, None, none |
| Cookie SE | fano | B | B | B | 13, 3, opp | 24, 4, opp | 13, 3, opp |
| Cookie SE | dovre | B | B | B | 40, 3, opp | 57, 3, opp | 40, 3, opp |
| Cookie SE | hallands | B | B | B | 61, 3, opp | 61, 3, opp | 73, 3, opp |
| Cookie SE | tjorn | B | B | B | 11, 3, opp | 29, 6, opp | 11, 3, opp |
| Cookie SE | heimaey | B | B | B | 28, 3, opp | 28, 3, opp | 38, 5, opp |
| EMPEROR Tung | senja | B | B | B | None, None, none | None, None, none | None, None, none |
| EMPEROR Tung | oresund | B | B | B | None, None, none | None, None, none | None, None, none |
| EMPEROR Tung | fano | B | B | B | 49, 152, us | 199, 152, opp | 49, 171, us |
| EMPEROR Tung | dovre | B | B | B | 167, 171, us | 107, 167, us | 107, 167, us |
| EMPEROR Tung | hallands | B | B | B | 256, 137, opp | 161, 122, opp | 161, 122, opp |
| EMPEROR Tung | tjorn | B | B | B | None, None, none | 161, 147, opp | 161, 147, opp |
| EMPEROR Tung | heimaey | B | B | B | 133, 161, us | 133, 161, us | None, None, none |
| Erebus | senja | B | B | B | 85, 76, opp | 85, 76, opp | 95, 76, opp |
| Erebus | oresund | B | B | B | None, None, none | None, None, none | None, None, none |
| Erebus | fano | B | B | B | 150, 125, opp | 89, 127, us | 89, 125, us |
| Erebus | dovre | B | B | B | 186, 366, us | 402, 366, opp | 186, 368, us |
| Erebus | hallands | B | B | B | 53, 51, opp | 156, 140, opp | 53, 51, opp |
| Erebus | tjorn | B | B | B | 434, 305, opp | 23, 29, us | 23, 29, us |
| Erebus | heimaey | B | B | B | 36, 70, us | 109, None, us | 36, 70, us |
| Pantheon | senja | B | B | B | 37, 36, opp | 37, 36, opp | 39, 41, us |
| Pantheon | oresund | B | B | B | None, None, none | None, None, none | None, None, none |
| Pantheon | fano | B | B | B | 9, 7, opp | 44, 14, opp | 9, 7, opp |
| Pantheon | dovre | B | B | B | 59, 8, opp | 59, 8, opp | 136, 13, opp |
| Pantheon | hallands | B | B | B | 66, 8, opp | 95, 14, opp | 66, 8, opp |
| Pantheon | tjorn | B | B | B | 27, 11, opp | 25, 6, opp | 25, 6, opp |
| Pantheon | heimaey | B | B | B | 30, 13, opp | 30, 13, opp | 31, 15, opp |
| Torsko | senja | B | B | A | 132, 64, opp | 자리 다름 | 자리 다름 |
| Torsko | oresund | B | B | A | None, 28, opp | 자리 다름 | 자리 다름 |
| Torsko | fano | B | B | A | 42, 37, opp | 자리 다름 | 자리 다름 |
| Torsko | dovre | B | B | A | 244, 101, opp | 자리 다름 | 자리 다름 |
| Torsko | hallands | B | B | A | 351, 216, opp | 자리 다름 | 자리 다름 |
| Torsko | tjorn | B | B | A | 136, 49, opp | 자리 다름 | 자리 다름 |
| Torsko | heimaey | B | B | A | 169, 164, opp | 자리 다름 | 자리 다름 |

## 6. 상대의 답: 같은 자리 경기 사이 짝 (팔 대 새 바탕 v19), r_opp >= r_div

| 팔 | 같은 자리 칸 | 자리 다름 | 우리 r_div 있음 | 답 짝(r_opp >= r_div, r_opp 있음) | 상대 먼저(r_opp < r_div) | 상대 안 갈림(r_opp 없음, r_div 있음) | 답 짝의 상대 수 | r_div 없음 |
|---|---|---|---|---|---|---|---|---|
| holdn | 28 | 7 | 22 | 1 | 20 | 1 | 1 (EMPEROR Tung) | 6 |
| ring | 21 | 14 | 17 | 6 | 10 | 1 | 3 (EMPEROR Tung, Erebus, Torsko) | 4 |
| fold | 21 | 14 | 17 | 3 | 13 | 1 | 2 (Erebus, Torsko) | 4 |

칸별 (팔 대 v19): 우리 r_div, 상대 r_opp, 먼저, 씨 같음

| 상대 | 맵 | 자리 v19 | holdn | ring | fold |
|---|---|---|---|---|---|
| Cookie SE | senja | B | 48, 3, opp | 자리 다름(A) | 24, 3, opp |
| Cookie SE | oresund | B | None, None, none | 자리 다름(A) | None, None, none |
| Cookie SE | fano | B | 13, 6, opp | 자리 다름(A) | 13, 3, opp |
| Cookie SE | dovre | B | 57, 3, opp | 자리 다름(A) | 56, 3, opp |
| Cookie SE | hallands | B | 56, 3, opp | 자리 다름(A) | 44, 3, opp |
| Cookie SE | tjorn | B | 11, 3, opp | 자리 다름(A) | 11, 3, opp |
| Cookie SE | heimaey | B | 27, 3, opp | 자리 다름(A) | 28, 3, opp |
| EMPEROR Tung | senja | B | None, None, none | None, None, none | 자리 다름(A) |
| EMPEROR Tung | oresund | B | None, None, none | None, None, none | 자리 다름(A) |
| EMPEROR Tung | fano | B | 101, 100, opp | 197, 146, opp | 자리 다름(A) |
| EMPEROR Tung | dovre | B | 210, 173, opp | 2, 42, us * | 자리 다름(A) |
| EMPEROR Tung | hallands | B | 161, 126, opp | 225, 137, opp | 자리 다름(A) |
| EMPEROR Tung | tjorn | B | None, None, none | 197, 180, opp | 자리 다름(A) |
| EMPEROR Tung | heimaey | B | 38, 86, us * | 38, 82, us * | 자리 다름(A) |
| Erebus | senja | B | 78, 53, opp | 95, 88, opp | 78, 53, opp |
| Erebus | oresund | B | None, None, none | None, None, none | None, None, none |
| Erebus | fano | B | 29, 28, opp | 89, 127, us * | 152, 127, opp |
| Erebus | dovre | B | 402, 343, opp | 2, 37, us * | 403, 366, opp |
| Erebus | hallands | B | 58, 51, opp | 53, 51, opp | 58, 53, opp |
| Erebus | tjorn | B | 80, 63, opp | 64, 62, opp | 23, 29, us * |
| Erebus | heimaey | B | 110, None, us | 149, None, us | 109, None, us |
| Pantheon | senja | B | 37, 15, opp | 자리 다름(A) | 자리 다름(A) |
| Pantheon | oresund | B | None, None, none | 자리 다름(A) | 자리 다름(A) |
| Pantheon | fano | B | 43, 26, opp | 자리 다름(A) | 자리 다름(A) |
| Pantheon | dovre | B | 163, 8, opp | 자리 다름(A) | 자리 다름(A) |
| Pantheon | hallands | B | 87, 12, opp | 자리 다름(A) | 자리 다름(A) |
| Pantheon | tjorn | B | 20, 6, opp | 자리 다름(A) | 자리 다름(A) |
| Pantheon | heimaey | B | 19, 13, opp | 자리 다름(A) | 자리 다름(A) |
| Torsko | senja | B | 자리 다름(A) | 37, 67, us * | 37, 67, us * |
| Torsko | oresund | B | 자리 다름(A) | None, 25, opp | None, 25, opp |
| Torsko | fano | B | 자리 다름(A) | 47, 37, opp | None, None, none |
| Torsko | dovre | B | 자리 다름(A) | 2, 57, us * | 244, 101, opp |
| Torsko | hallands | B | 자리 다름(A) | 412, 315, opp | 340, 321, opp |
| Torsko | tjorn | B | 자리 다름(A) | 136, 49, opp | 56, 104, us * |
| Torsko | heimaey | B | 자리 다름(A) | 178, 103, opp | 169, 164, opp |

(* = 답 짝.) 씨(mapSeed)는 경기마다 다르다: 같은 칸 짝 중 씨 같은 짝 0 / 210.
