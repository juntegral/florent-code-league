# 지도 길목 그래프 해석 (2026-12-02, 15개 지도 모두)

도구 `tools/chokes.py`(이 문서와 같은 커밋). 출처: 사용자 기보 리뷰 2026-12-02 00:2x UTC(`docs/RULINGS.md` "2026-12-02 00:2x UTC" 절, 말 그대로) — tjorn (7,10)은 이웃 8칸 중 (8,10) (8,11) (6,9) (6,11) 말고는 고정벽이고, 이웃이 3–4칸인 칸을 잘 쓰면 부서지지 않는 벽으로 겐세이를 넣을 수 있다는 관찰. 이 문서는 그 관찰을 모든 지도에 대해 기계로 세고, tjorn 짓기(`docs/build-v129-tjorn-choke-2026-12-02.md`)의 근거와 다른 지도의 다음 후보를 적는다.

v131 이동 그래프(`tools/movegraph.py`, `bots/v15/mgraph.py`)의 길목 출처는 `chokes.chokes_for(name)`이다(자리마다 F 칸, 늦게 닿는 보초 자리, S 칸, 전선 절단 ≤ 4 칸을 두 자리 번갈아 최대 8개; 없는 지도는 movegraph 자체의 최소 절단). 이 짓기에서 표를 다시 만들었다(aland dovre heimaey senja tjorn의 k 출처가 바뀜, `test_mgraph.py` 실패 0).

다시 만드는 법: `python3 -I tools/chokes.py all --top 6 --json experiments/2026-12-02-v129-tjorn-choke/chokes_all.json > experiments/2026-12-02-v129-tjorn-choke/chokes_all.md` (지도 파일과 엔진 상수만 읽음, 3초). 한 지도: `python3 -I tools/chokes.py tjorn`. 문턱을 넓힐 때 `--deg8 5`.

## 1. 무엇을 세나 (규칙은 `docs/florent-docs.md`)

- 일꾼은 동서남북으로만 걷고(대각 이동 불가), 짓기·치기·고치기·부수기는 **동서남북으로 붙은 칸에서만** 한다. 가시는 둘레 8칸을 친다(r² 2). 보초는 8방향 직선 r² 32까지 쏘고 벽·유닛에 막히지 않는다. 발사대는 둘레 8칸의 일꾼을 집어 r² 26 안의 걸을 수 있는 칸으로 던진다(벽은 넘음, 구덩이는 폭 2까지).
- 칸마다(자리마다, 우리 코어 = 그 자리 코어):
  - `deg8` 둘레 8칸 중 걸을 수 있는 칸(사용자의 셈). `(wall)` 둘레 8칸 중 벽·구덩이 수(지도 가장자리는 세지 않음). 후보는 `deg8 ≤ 4`이고 벽·구덩이가 2칸 이상인 칸(가장자리만으로 좁은 칸은 뺌).
  - `deg4` 동서남북으로 붙은 걸을 수 있는 칸 = 그 칸의 건물을 짓고·고치고·칠 수 있는 자리의 수. `orth`가 그 칸들.
  - `walk us/en` 두 코어의 스폰 고리(코어 2x2에서 r² 2)에서 걸어 그 칸에 서는 가장 이른 라운드(r0 태생 일꾼).
  - `throw us/en` 발사대 한 번을 쓸 때: r0 태생 일꾼이 r1에 스폰 고리 옆 칸에 발사대를 짓고, r2에 r² 26 안으로 던져지고, 거기서 걷는다. TF의 서버 tjorn 판(2bda05fc g5)은 r2 태생 일꾼, 발사대 (15,13) r3, r4 (10,12) 착지, r8 (8,10) — 이 모형보다 2라운드 늦다(TF는 r2 태생 일꾼을 씀).
  - `first` 먼저 서는 쪽(u 우리, e 적). `sent->core` 그 칸의 보초가 우리 코어(C)·적 코어(E)를 쏠 수 있나. `our walk to orth` 그 칸의 건물을 우리 일꾼이 치거나 고치려면 서야 하는 칸까지 걷는 라운드. `ore8` 둘레 광석 수. `seal core/ore` 그 칸에 가시를 두면(가시 칸과 둘레 8칸을 적 일꾼이 안 밟는다고 할 때) 적이 걸어서 우리 코어에 못 오나(Y) / 우리 쪽 광석 몇 칸에 못 오나.
- 종류: `F` 요새(적 보초가 우리 코어를 쏘고, 그 건물에 붙을 자리가 1–2칸), `S` 가시 봉쇄, `D` 우리 쪽 좁은 칸(우리 고리에서 12라운드 안 또는 광석 옆), `X` 적 코어에 대한 F(우리 요새).
- 표 아래: "늦게 닿는 보초 자리"(우리 코어를 쏘는 칸 중, 적이 서는 라운드보다 우리가 그 옆에 닿는 라운드가 5 이상 늦은 칸, 차수 무관), 관절점(지우면 우리 코어가 적 코어나 광석 2칸 이상과 끊기는 칸), 우리 고리 → 전선(두 쪽 걸음 차 ≤ 1인 칸들)의 최소 점 절단, 우리 쪽 광석 무리(8방향 연결)마다 최소 점 절단(3 이하일 때 그 칸들).

## 2. 사용자 예 (tjorn (7,10)) 확인

`python3 -I tools/chokes.py tjorn` 자리 A 첫 줄: `F (7,10) deg8 4 (wall 4) deg4 1 orth (8,10) walk 31/34 throw 2/6 sent->core C`.
- 둘레 8칸: (6,9) 길, (7,9) 벽, (8,9) 벽, (6,10) 벽, (8,10) 길, (6,11) 길, (7,11) 벽, (8,11) 길 → 사용자 말 그대로 (8,10) (8,11) (6,9) (6,11)만 열림.
- 동서남북으로는 (8,10) 하나뿐이다(deg4 1). 그래서 (7,10)의 적 건물은 **(8,10)에 선 일꾼만** 짓고·고치고·칠 수 있고, 그 자리를 적 일꾼이 차지하면 우리는 일꾼으로 손댈 수 없다. 가시로는 (6,9) (6,11) (8,10) (8,11)에서만 닿는다. 사용자가 말한 "코어에 가까운 두 칸"이 (6,9)·(6,11)이다: 가시 하나(12 피해/4라운드)는 일꾼 수리(4 HP/라운드 = 16/4라운드)를 못 이기고, 둘이면 이긴다(24 > 16). 서버 2bda05fc g5에서 우리 가시 (6,9) r51 하나로는 못 부수고, (8,11) r88이 더해진 뒤 r101에 부서졌다.
- (7,10)의 보초가 남서를 보면 (6,11) (5,12) (4,13) (3,14)가 선 위에 있고 (4,13)·(3,14)는 우리 코어(3..4, 13..14)다(r² 32 안). (8,10)도 남서 선이 (4,14)에 닿는다. 걸어서는 우리가 30–31라운드(주머니는 북쪽으로만 열림), 적은 발사대로 6라운드.
- 서버 판(우리 자리 기준, v76 뒤 tjorn 대 TF 전부): A 19판(v76–v93) 모두 TF r2 태생 일꾼이 r8 (8,10), r9 보초 (7,10) 남서향(두 번째 보초 r62 (7,10)); B 19판(v77–v92) 모두 r8 (13,10), r9 보초 (14,10) 남동향. Fable A 2판도 r151 (8,10) → r152 보초 (7,10). (스크립트 `experiments/2026-12-02-v129-tjorn-choke/scan_tj.py`, 결과는 짓기 문서 2절.)
- 선대칭: tjorn은 x 거울(코어 (3,13) ↔ (17,13)), (7,10) ↔ (14,10), (8,10) ↔ (13,10). 표의 B 자리 줄이 같은 수를 준다.

## 3. 15개 지도 요약

| 지도 | 크기, 구덩이 | 요새(F) 칸 — 우리가 걸어 닿는 라운드 / 적이 서는 라운드 | 늦게 닿는 보초 자리 | 우리 고리 → 전선 최소 절단 | 그 밖 |
|---|---|---|---|---|---|
| aland | 32x32 | A (9,4) (4,9), B (27,22) (22,27): 우리 4 / 적 34 | 없음 | **2** (A (4,8) (8,4), B (23,27) (27,23)) | 코어 둘레의 두 1칸 통로. 우리 쪽 광석 무리 다섯이 모두 같은 두 칸 뒤 |
| andoya | 24x18, 구덩이 x 폭 2 | 없음 | 없음 | 걸어서 못 감 | 구덩이 앞 좁은 칸 (10,8..10)·(13,8..10) |
| dovre | 31x31 미로 | A (7,3) (6,7) (7,7) 등 6, B (23,23) (24,23) (23,27) 등 6: 우리 3–7 / 적 32+ | 없음 | 4 | **막다른 Ti 광석 한 칸짜리가 많음**(절단 1): A (7,15)←(7,13), (11,1)←(13,1), (11,11)←(11,12), (15,7)←(15,9); B (15,23)←(15,21), (19,19)←(19,18), (19,29)←(17,29), (23,15)←(23,17) |
| fano | 16x16 | 없음 | 없음 | 8 | 첫 Ti 광석 (4,10) / (11,5)가 열린 이웃 3칸 |
| gotland | 36x36 | 없음 | 없음 | 6 | 낮은 차수 칸 없음 |
| hallands | 31x31 | 구석 (0,0)/(30,30)뿐(가장자리) | 없음 | 8 | 열린 지도, 구조적 길목 없음 |
| heimaey | 26x20 | A (1,8) (0,10), B (25,9) (24,11): 우리 2–6 / 적 19–20 | 없음 | 8 | 막다른 칸 A (5,14), B (20,5) |
| inari | 44x24, 구덩이 폭 6 | 없음 | 없음 | 걸어서 못 감 | 가장자리 광석 옆 (18,0) (18,23) |
| lofoten | 28x28 | 없음 | 없음 | 5 | 코어 둘레 두 줄 복도(deg8 2) (9,2) (2,9) (10,2) (2,10) |
| oresund | 30x20, 구덩이 폭 4 | 없음 | 없음 | 걸어서 못 감 | 구덩이 쪽 Ti (12,6) (12,13)이 이웃 3칸 |
| samso | 26x26 | 없음 | 없음 | 8 | 가운데 막다른 칸 A (12,12) (14,16), B (13,13) (11,9) (deg4 1) |
| senja | 26x26 | A (19,9), B (19,16): 우리 10–11 / 적 11 | 없음 | 4 | 동쪽 가장자리 복도 x=25 |
| sognefjord | 36x24, 구덩이 폭 2 | 없음 | 없음 | 걸어서 못 감 | 구석 Ti (16,2) (16,21) / (19,2) (19,21)이 절단 1 |
| tjorn | 22x18 | **A (7,10): 우리 30 / 적 6**, (6,11): 2 / 11; B 거울 | **A (8,10) 5/29, (7,10) 6/30; B (13,10) (14,10)** | 3 | 위 2절 |
| varanger | 36x36, 벽으로 갈림 | 없음 | 없음 | 걸어서 못 감(전선 0칸) | 낮은 차수 칸 없음 |

- **적이 우리보다 먼저 서는 요새 칸은 tjorn 하나뿐이다.** 다른 지도의 F 칸은 모두 우리 코어 곁이라 우리가 2–11라운드에 닿는다(적은 11–37). 그래서 이번 짓기는 tjorn만 했다(결과: 막는 짓은 작동했으나 SENTRY 원형 3/3 W→L로 켜지 않음, `docs/build-v129-tjorn-choke-2026-12-02.md`).
- 가시 봉쇄(S): deg8 ≤ 4인 칸 하나의 가시로 적의 걷는 길을 다 끊는 칸은 15개 지도에 없다(`--deg8 5`에서 dovre (25,1)/(5,29)가 광석 1칸만). 길목은 둘 이상이다 — aland의 두 통로가 가장 좁다(2).

## 4. 진 칸의 다음 후보 (짓지 않음, 서버 v88 뒤 우리 자리 기준: hallands B 0–19, fano B 0–20 / A 4–9, samso A 0–10 / B 1–4, dovre B 3–15, aland B 0–9)

| 칸 | 후보 칸 | 까닭(도구) | 확인할 것 |
|---|---|---|---|
| aland B | 두 통로 (23,27) (27,23)과 그 옆 F 칸 (22,27) (27,22) | 우리 고리 → 전선 최소 절단 2, 우리 쪽 광석 무리 다섯이 모두 그 뒤. 두 통로 곁 가시(또는 지뢰)면 걸어 들어오는 적이 반드시 그 사정 안을 지난다(우리 일꾼은 가시에 안 맞음) | 서버 aland B 판에서 적이 이 통로로 오나, 던져서 넘어오나(throw us/en 2/34: 던지면 통로를 건너뜀) |
| dovre B | 막다른 Ti 광석의 입구: (23,15)←(23,17), (19,19)←(19,18), (15,23)←(15,21), (19,29)←(17,29) | 광석 한 칸이 들어가는 칸 하나 뒤에 있음(절단 1). 입구 지뢰 하나로 적 하베스터를 막거나 우리 하베스터를 지킴 | v120의 dovre B 광석 판정과 겹치나, 적이 어느 광석을 먼저 먹나 |
| dovre A (참고) | (7,15)←(7,13), (11,1)←(13,1), (11,11)←(11,12), (15,7)←(15,9) | 같음 | |
| fano A/B | 첫 Ti 광석 (4,10) / (11,5)의 열린 이웃 3칸 (3,10) (4,9) (4,11) / (11,4) (11,6) (12,5) | 이웃 셋 중 둘을 가시·지뢰로 막으면 광석 하나를 지킨다(v126 주석의 "(11,4)/(12,5)가 (11,5)의 열린 이웃 3칸 중 2"과 같음) | 이미 v96/v120 land.mines 목록에 있음 — 새 칸 아님 |
| samso A/B | 가운데 막다른 칸 A (12,12)←(11,12), (14,16)←(13,16); B (13,13)←(14,13), (11,9)←(12,9) | deg4 1(적 건물은 한 칸에서만 손댈 수 있음). 우리가 먼저 닿음(12/29) | 보초 선이 우리 코어에 안 닿음(F 아님) — 적 건물이 놓일 까닭이 약함. samso는 Fable·O(1)·Pantheon·Merch·Cookie가 떼어 둔 짝이라 해독하지 않음 |
| hallands B | 없음 | 열린 지도: deg8 ≤ 5 칸이 구석뿐, 절단 8 | 길목이 아니라 경제·순서 문제(v125) |

## 5. 한계

- 걸음 라운드는 빈 지도 기준(건물·유닛 없음). 발사대 도착 모형은 r0 태생 일꾼 한 번 던지기뿐(TF의 깡충 던지기 여러 번, r2 태생 일꾼은 모형보다 늦거나 빠를 수 있음).
- 보초 선은 r² 32 안 8방향 직선, 벽 무시(문서). 거너(벽에 막힘, r² 13)는 세지 않았다.
- 가시 봉쇄는 "적이 가시 사정 안을 걷지 않는다"(TF의 v121 행동) 가정. 맞으면서 지나가는 상대에게는 봉쇄가 아니다.
- 칸의 값(서버 판에서 실제로 쓰였나)은 이 도구 밖이다. tjorn은 2절의 서버 해독으로 확인했고, 4절 후보는 미확인이다.

## 부록: 도구 출력 (`--top 6`, 15개 지도)

## aland (32x32, cores A (3, 3) B (27, 27), pit -)

### seat A (core (3, 3))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (9,4) | 4 (4) | 2 | (10,4) (8,4) | 4/40 | 2/34 | u | C/- | 3 | 0 | -/0 |
| F | (4,9) | 4 (4) | 2 | (4,10) (4,8) | 4/40 | 2/34 | u | C/- | 3 | 0 | -/0 |
| X | (27,22) | 4 (4) | 2 | (27,23) (27,21) | 40/4 | 34/2 | e | -/E | 39 | 0 | -/0 |
| X | (22,27) | 4 (4) | 2 | (23,27) (21,27) | 40/4 | 34/2 | e | -/E | 39 | 0 | -/0 |
| D | (10,4) | 3 (5) | 2 | (11,4) (9,4) | 5/39 | 2/33 | u | -/- | 4 | 0 | -/0 |
| D | (4,10) | 3 (5) | 2 | (4,11) (4,9) | 5/39 | 2/33 | u | -/- | 4 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (36 tiles with |wu-we|<=1): 2 at (4,8) (8,4)
- our ore clusters with a cut <= 3 from our ring: (5,24)..(1 tiles, walk 22/24) cut 2 at (4,8) (8,4); (6,14)..(2 tiles, walk 11/32) cut 2 at (4,8) (8,4); (14,6)..(2 tiles, walk 11/32) cut 2 at (4,8) (8,4); (14,16)..(3 tiles, walk 20/23) cut 2 at (4,8) (8,4); (24,5)..(1 tiles, walk 22/24) cut 2 at (4,8) (8,4)

### seat B (core (27, 27))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (27,22) | 4 (4) | 2 | (27,23) (27,21) | 4/40 | 2/34 | u | C/- | 3 | 0 | -/0 |
| F | (22,27) | 4 (4) | 2 | (23,27) (21,27) | 4/40 | 2/34 | u | C/- | 3 | 0 | -/0 |
| X | (9,4) | 4 (4) | 2 | (10,4) (8,4) | 40/4 | 34/2 | e | -/E | 39 | 0 | -/0 |
| X | (4,9) | 4 (4) | 2 | (4,10) (4,8) | 40/4 | 34/2 | e | -/E | 39 | 0 | -/0 |
| D | (27,21) | 3 (5) | 2 | (27,22) (27,20) | 5/39 | 2/33 | u | -/- | 4 | 0 | -/0 |
| D | (21,27) | 3 (5) | 2 | (22,27) (20,27) | 5/39 | 2/33 | u | -/- | 4 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (36 tiles with |wu-we|<=1): 2 at (23,27) (27,23)
- our ore clusters with a cut <= 3 from our ring: (7,26)..(1 tiles, walk 22/24) cut 2 at (23,27) (27,23); (16,16)..(3 tiles, walk 20/23) cut 2 at (23,27) (27,23); (16,25)..(2 tiles, walk 11/32) cut 2 at (23,27) (27,23); (25,16)..(2 tiles, walk 11/32) cut 2 at (23,27) (27,23); (26,7)..(1 tiles, walk 22/24) cut 2 at (23,27) (27,23)

## andoya (24x18, cores A (2, 5) B (20, 5), pit ('x', 11, 2))

### seat A (core (2, 5))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (1,0) | 3 (2) | 2 | (0,0) (1,1) | 4/- | 2/- | u | -/- | 3 | 0 | -/0 |
| D | (4,0) | 3 (2) | 2 | (5,0) (4,1) | 4/- | 2/- | u | -/- | 3 | 0 | -/0 |
| D | (10,0) | 3 (2) | 2 | (9,0) (10,1) | 10/- | 4/- | u | -/- | 9 | 0 | -/0 |
| D | (10,9) | 4 (4) | 2 | (10,10) (10,8) | 8/- | 3/- | u | -/- | 7 | 0 | -/0 |
| D | (10,8) | 4 (4) | 3 | (9,8) (10,9) (10,7) | 7/- | 2/- | u | -/- | 6 | 1 | -/0 |
| D | (10,10) | 4 (4) | 3 | (9,10) (10,11) (10,9) | 9/- | 3/- | u | -/- | 8 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: (1,0)..(1 tiles, walk 4/-) cut 2 at (0,3) (1,2); (6,5)..(1 tiles, walk 2/-) cut 3 at (5,5) (6,4) (6,6)

### seat B (core (20, 5))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (19,0) | 3 (2) | 2 | (18,0) (19,1) | 4/- | 2/- | u | -/- | 3 | 0 | -/0 |
| D | (22,0) | 3 (2) | 2 | (23,0) (22,1) | 4/- | 2/- | u | -/- | 3 | 0 | -/0 |
| D | (13,0) | 3 (2) | 2 | (14,0) (13,1) | 10/- | 4/- | u | -/- | 9 | 0 | -/0 |
| D | (13,9) | 4 (4) | 2 | (13,10) (13,8) | 8/- | 3/- | u | -/- | 7 | 0 | -/0 |
| D | (13,8) | 4 (4) | 3 | (14,8) (13,9) (13,7) | 7/- | 2/- | u | -/- | 6 | 1 | -/0 |
| D | (13,10) | 4 (4) | 3 | (14,10) (13,11) (13,9) | 9/- | 3/- | u | -/- | 8 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: (17,5)..(1 tiles, walk 2/-) cut 3 at (17,4) (17,6) (18,5); (22,0)..(1 tiles, walk 4/-) cut 2 at (22,2) (23,3)

## dovre (31x31, cores A (2, 2) B (27, 27), pit -)

### seat A (core (2, 2))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (7,3) | 2 (6) | 2 | (7,4) (7,2) | 5/42 | 2/36 | u | C/- | 4 | 0 | -/0 |
| F | (6,7) | 2 (6) | 2 | (7,7) (5,7) | 6/39 | 2/33 | u | C/- | 5 | 0 | -/0 |
| F | (7,7) | 2 (6) | 2 | (8,7) (6,7) | 7/38 | 2/32 | u | C/- | 6 | 0 | -/0 |
| F | (7,2) | 4 (4) | 2 | (7,3) (7,1) | 4/43 | 2/37 | u | C/- | 3 | 0 | -/0 |
| F | (6,5) | 4 (4) | 2 | (7,5) (5,5) | 3/41 | 2/35 | u | C/- | 2 | 0 | -/0 |
| F | (3,8) | 4 (4) | 2 | (3,9) (3,7) | 4/41 | 2/35 | u | C/- | 3 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (23 tiles with |wu-we|<=1): 4
- our ore clusters with a cut <= 3 from our ring: (7,15)..(1 tiles, walk 15/41) cut 1 at (7,13); (11,1)..(1 tiles, walk 19/40) cut 1 at (13,1); (11,11)..(1 tiles, walk 20/30) cut 1 at (11,12); (15,7)..(1 tiles, walk 18/30) cut 1 at (15,9); (29,5)..(1 tiles, walk 45/47) cut 1 at (25,3)

### seat B (core (27, 27))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (23,23) | 2 (6) | 2 | (24,23) (22,23) | 7/38 | 2/32 | u | C/- | 6 | 0 | -/0 |
| F | (24,23) | 2 (6) | 2 | (25,23) (23,23) | 6/39 | 2/33 | u | C/- | 5 | 0 | -/0 |
| F | (23,27) | 2 (6) | 2 | (23,28) (23,26) | 5/42 | 2/36 | u | C/- | 4 | 0 | -/0 |
| F | (27,22) | 4 (4) | 2 | (27,23) (27,21) | 4/41 | 2/35 | u | C/- | 3 | 0 | -/0 |
| F | (24,25) | 4 (4) | 2 | (25,25) (23,25) | 3/41 | 2/35 | u | C/- | 2 | 0 | -/0 |
| F | (23,28) | 4 (4) | 2 | (23,29) (23,27) | 4/43 | 2/37 | u | C/- | 3 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (23 tiles with |wu-we|<=1): 4
- our ore clusters with a cut <= 3 from our ring: (1,25)..(1 tiles, walk 45/47) cut 1 at (5,27); (15,23)..(1 tiles, walk 18/30) cut 1 at (15,21); (19,19)..(1 tiles, walk 20/30) cut 1 at (19,18); (19,29)..(1 tiles, walk 19/40) cut 1 at (17,29); (23,15)..(1 tiles, walk 15/41) cut 1 at (23,17)

## fano (16x16, cores A (3, 3) B (11, 11), pit -)

### seat A (core (3, 3))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (44 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: (4,10)..(1 tiles, walk 5/7) cut 3 at (3,10) (4,9) (4,11)

### seat B (core (11, 11))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (44 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: (11,5)..(1 tiles, walk 5/7) cut 3 at (11,4) (11,6) (12,5)

## gotland (36x36, cores A (2, 2) B (32, 32), pit -)

### seat A (core (2, 2))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (46 tiles with |wu-we|<=1): 6
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (32, 32))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (46 tiles with |wu-we|<=1): 6
- our ore clusters with a cut <= 3 from our ring: none

## hallands (31x31, cores A (1, 1) B (28, 28), pit -)

### seat A (core (1, 1))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (37 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (28, 28))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (37 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: none

## heimaey (26x20, cores A (3, 5) B (21, 13), pit -)

### seat A (core (3, 5))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (1,8) | 3 (5) | 2 | (2,8) (1,7) | 2/24 | 2/20 | u | C/- | 1 | 0 | -/0 |
| F | (0,10) | 3 (2) | 2 | (1,10) (0,11) | 6/23 | 2/19 | u | C/- | 5 | 0 | -/0 |
| X | (25,9) | 3 (2) | 2 | (24,9) (25,8) | 23/6 | 19/2 | e | -/E | 22 | 0 | -/0 |
| X | (24,11) | 3 (5) | 2 | (23,11) (24,12) | 24/2 | 20/2 | e | -/E | 23 | 0 | -/0 |
| D | (5,14) | 3 (5) | 1 | (5,13) | 7/20 | 3/16 | u | -/- | 6 | 0 | -/0 |
| D | (9,11) | 4 (4) | 2 | (8,11) (9,12) | 8/13 | 2/9 | u | -/- | 7 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (38 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: (0,10)..(1 tiles, walk 6/23) cut 2 at (0,11) (1,10); (15,2)..(1 tiles, walk 12/15) cut 2 at (14,2) (15,3)

### seat B (core (21, 13))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (25,9) | 3 (2) | 2 | (24,9) (25,8) | 6/23 | 2/19 | u | C/- | 5 | 0 | -/0 |
| F | (24,11) | 3 (5) | 2 | (23,11) (24,12) | 2/24 | 2/20 | u | C/- | 1 | 0 | -/0 |
| X | (1,8) | 3 (5) | 2 | (2,8) (1,7) | 24/2 | 20/2 | e | -/E | 23 | 0 | -/0 |
| X | (0,10) | 3 (2) | 2 | (1,10) (0,11) | 23/6 | 19/2 | e | -/E | 22 | 0 | -/0 |
| D | (20,5) | 3 (5) | 1 | (20,6) | 7/20 | 3/16 | u | -/- | 6 | 0 | -/0 |
| D | (16,8) | 4 (4) | 2 | (17,8) (16,7) | 8/13 | 2/9 | u | -/- | 7 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (38 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: (10,17)..(1 tiles, walk 12/15) cut 2 at (10,16) (11,17); (25,9)..(1 tiles, walk 6/23) cut 2 at (24,9) (25,8)

## inari (44x24, cores A (2, 11) B (40, 11), pit ('x', 19, 6))

### seat A (core (2, 11))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (18,0) | 3 (2) | 2 | (17,0) (18,1) | 24/- | 18/- | u | -/- | 23 | 2 | -/0 |
| D | (18,23) | 3 (2) | 2 | (17,23) (18,22) | 24/- | 18/- | u | -/- | 23 | 2 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (40, 11))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (25,0) | 3 (2) | 2 | (26,0) (25,1) | 24/- | 18/- | u | -/- | 23 | 2 | -/0 |
| D | (25,23) | 3 (2) | 2 | (26,23) (25,22) | 24/- | 18/- | u | -/- | 23 | 2 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: none

## lofoten (28x28, cores A (1, 1) B (25, 25), pit -)

### seat A (core (1, 1))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (9,2) | 2 (6) | 2 | (10,2) (8,2) | 6/37 | 2/32 | u | -/- | 5 | 0 | -/0 |
| D | (2,9) | 2 (6) | 2 | (2,10) (2,8) | 6/37 | 2/32 | u | -/- | 5 | 0 | -/0 |
| D | (10,2) | 2 (6) | 2 | (11,2) (9,2) | 7/36 | 3/31 | u | -/- | 6 | 0 | -/0 |
| D | (9,5) | 2 (6) | 2 | (10,5) (8,5) | 8/34 | 3/29 | u | -/- | 7 | 0 | -/0 |
| D | (5,9) | 2 (6) | 2 | (5,10) (5,8) | 8/34 | 3/28 | u | -/- | 7 | 0 | -/0 |
| D | (2,10) | 2 (6) | 2 | (2,11) (2,9) | 7/36 | 3/31 | u | -/- | 6 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (40 tiles with |wu-we|<=1): 5
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (25, 25))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (25,18) | 2 (6) | 2 | (25,19) (25,17) | 6/37 | 2/32 | u | -/- | 5 | 0 | -/0 |
| D | (18,25) | 2 (6) | 2 | (19,25) (17,25) | 6/37 | 2/32 | u | -/- | 5 | 0 | -/0 |
| D | (25,17) | 2 (6) | 2 | (25,18) (25,16) | 7/36 | 3/31 | u | -/- | 6 | 0 | -/0 |
| D | (22,18) | 2 (6) | 2 | (22,19) (22,17) | 8/34 | 3/28 | u | -/- | 7 | 0 | -/0 |
| D | (18,22) | 2 (6) | 2 | (19,22) (17,22) | 8/34 | 3/29 | u | -/- | 7 | 0 | -/0 |
| D | (17,25) | 2 (6) | 2 | (18,25) (16,25) | 7/36 | 3/31 | u | -/- | 6 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (40 tiles with |wu-we|<=1): 5
- our ore clusters with a cut <= 3 from our ring: none

## oresund (30x20, cores A (3, 9) B (25, 9), pit ('x', 13, 4))

### seat A (core (3, 9))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: (12,6)..(1 tiles, walk 9/-) cut 3 at (11,6) (12,5) (12,7); (12,13)..(1 tiles, walk 9/-) cut 3 at (11,13) (12,12) (12,14)

### seat B (core (25, 9))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: (17,6)..(1 tiles, walk 9/-) cut 3 at (17,5) (17,7) (18,6); (17,13)..(1 tiles, walk 9/-) cut 3 at (17,12) (17,14) (18,13)

## samso (26x26, cores A (3, 5) B (21, 19), pit -)

### seat A (core (3, 5))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (12,12) | 3 (5) | 1 | (11,12) | 12/29 | 6/24 | u | -/- | 11 | 0 | -/0 |
| D | (14,16) | 3 (5) | 1 | (13,16) | 18/27 | 12/22 | u | -/- | 17 | 1 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (28 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (21, 19))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (13,13) | 3 (5) | 1 | (14,13) | 12/29 | 6/24 | u | -/- | 11 | 0 | -/0 |
| D | (11,9) | 3 (5) | 1 | (12,9) | 18/27 | 12/22 | u | -/- | 17 | 1 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (28 tiles with |wu-we|<=1): 8
- our ore clusters with a cut <= 3 from our ring: none

## senja (26x26, cores A (18, 3) B (18, 21), pit -)

### seat A (core (18, 3))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (19,9) | 4 (4) | 2 | (18,9) (19,10) | 11/16 | 2/11 | u | C/- | 10 | 0 | -/0 |
| X | (19,16) | 4 (4) | 2 | (18,16) (19,15) | 16/11 | 11/2 | e | -/E | 15 | 0 | -/0 |
| D | (25,4) | 3 (2) | 2 | (25,5) (25,3) | 6/21 | 2/15 | u | -/- | 5 | 0 | -/0 |
| D | (25,5) | 3 (2) | 2 | (25,6) (25,4) | 7/20 | 2/14 | u | -/- | 6 | 0 | -/0 |
| D | (25,8) | 3 (2) | 2 | (25,9) (25,7) | 8/17 | 2/11 | u | -/- | 7 | 0 | -/0 |
| D | (25,9) | 3 (2) | 2 | (25,10) (25,8) | 9/16 | 3/10 | u | -/- | 8 | 1 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (8 tiles with |wu-we|<=1): 4
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (18, 21))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (19,16) | 4 (4) | 2 | (18,16) (19,15) | 11/16 | 2/11 | u | C/- | 10 | 0 | -/0 |
| X | (19,9) | 4 (4) | 2 | (18,9) (19,10) | 16/11 | 11/2 | e | -/E | 15 | 0 | -/0 |
| D | (25,17) | 3 (2) | 2 | (25,18) (25,16) | 8/17 | 2/11 | u | -/- | 7 | 0 | -/0 |
| D | (25,20) | 3 (2) | 2 | (25,21) (25,19) | 7/20 | 2/14 | u | -/- | 6 | 0 | -/0 |
| D | (25,21) | 3 (2) | 2 | (25,22) (25,20) | 6/21 | 2/15 | u | -/- | 5 | 0 | -/0 |
| D | (15,14) | 3 (5) | 2 | (14,14) (15,15) | 8/28 | 3/23 | u | -/- | 7 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (8 tiles with |wu-we|<=1): 4
- our ore clusters with a cut <= 3 from our ring: none

## sognefjord (36x24, cores A (2, 11) B (32, 11), pit ('x', 17, 2))

### seat A (core (2, 11))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (7,1) | 2 (6) | 2 | (8,1) (6,1) | 12/- | 7/- | u | -/- | 11 | 0 | -/0 |
| D | (7,22) | 2 (6) | 2 | (8,22) (6,22) | 12/- | 7/- | u | -/- | 11 | 0 | -/0 |
| D | (16,1) | 2 (6) | 2 | (15,1) (16,2) | 21/- | 15/- | u | -/- | 20 | 1 | -/0 |
| D | (16,22) | 2 (6) | 2 | (15,22) (16,21) | 21/- | 15/- | u | -/- | 20 | 1 | -/0 |
| D | (15,1) | 3 (5) | 2 | (16,1) (14,1) | 20/- | 14/- | u | -/- | 19 | 1 | -/0 |
| D | (15,22) | 3 (5) | 2 | (16,22) (14,22) | 20/- | 14/- | u | -/- | 19 | 1 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: (16,2)..(1 tiles, walk 22/-) cut 1 at (12,1); (16,21)..(1 tiles, walk 22/-) cut 1 at (12,22)

### seat B (core (32, 11))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D | (28,1) | 2 (6) | 2 | (29,1) (27,1) | 12/- | 7/- | u | -/- | 11 | 0 | -/0 |
| D | (28,22) | 2 (6) | 2 | (29,22) (27,22) | 12/- | 7/- | u | -/- | 11 | 0 | -/0 |
| D | (19,1) | 2 (6) | 2 | (20,1) (19,2) | 21/- | 15/- | u | -/- | 20 | 1 | -/0 |
| D | (19,22) | 2 (6) | 2 | (20,22) (19,21) | 21/- | 15/- | u | -/- | 20 | 1 | -/0 |
| D | (20,1) | 3 (5) | 2 | (21,1) (19,1) | 20/- | 14/- | u | -/- | 19 | 1 | -/0 |
| D | (20,22) | 3 (5) | 2 | (21,22) (19,22) | 20/- | 14/- | u | -/- | 19 | 1 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: (19,2)..(1 tiles, walk 22/-) cut 1 at (23,1); (19,21)..(1 tiles, walk 22/-) cut 1 at (23,22)

## tjorn (22x18, cores A (3, 13) B (17, 13), pit -)

### seat A (core (3, 13))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (7,10) | 4 (4) | 1 | (8,10) | 31/34 | 2/6 | u | C/- | 30 | 0 | -/0 |
| F | (6,11) | 4 (4) | 2 | (5,11) (6,12) | 2/16 | 2/11 | u | C/- | 1 | 0 | -/0 |
| X | (14,10) | 4 (4) | 1 | (13,10) | 34/31 | 6/2 | e | -/E | 33 | 0 | -/0 |
| X | (15,11) | 4 (4) | 2 | (16,11) (15,12) | 16/2 | 11/2 | e | -/E | 15 | 0 | -/0 |
| D | (6,9) | 3 (5) | 1 | (5,9) | 5/22 | 2/17 | u | -/- | 4 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): (8,10) 5/29 deg4 3, (7,10) 6/30 deg4 1

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (30 tiles with |wu-we|<=1): 3 at (0,4) (8,17) (9,16)
- our ore clusters with a cut <= 3 from our ring: (0,0)..(2 tiles, walk 13/32) cut 2 at (0,4) (21,4); (5,0)..(4 tiles, walk 18/28) cut 2 at (0,4) (21,4)

### seat B (core (17, 13))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F | (14,10) | 4 (4) | 1 | (13,10) | 31/34 | 2/6 | u | C/- | 30 | 0 | -/0 |
| F | (15,11) | 4 (4) | 2 | (16,11) (15,12) | 2/16 | 2/11 | u | C/- | 1 | 0 | -/0 |
| X | (7,10) | 4 (4) | 1 | (8,10) | 34/31 | 6/2 | e | -/E | 33 | 0 | -/0 |
| X | (6,11) | 4 (4) | 2 | (5,11) (6,12) | 16/2 | 11/2 | e | -/E | 15 | 0 | -/0 |
| D | (15,9) | 3 (5) | 1 | (16,9) | 5/22 | 2/17 | u | -/- | 4 | 0 | -/0 |

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): (13,10) 5/29 deg4 3, (14,10) 6/30 deg4 1

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (30 tiles with |wu-we|<=1): 3 at (12,16) (13,17) (21,4)
- our ore clusters with a cut <= 3 from our ring: (15,0)..(4 tiles, walk 18/28) cut 2 at (0,4) (21,4); (21,0)..(2 tiles, walk 13/32) cut 2 at (0,4) (21,4)

## varanger (36x36, cores A (2, 2) B (32, 32), pit -)

### seat A (core (2, 2))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: none

### seat B (core (32, 32))

| kind | tile | deg8 (wall) | deg4 | orth (builder access) | walk us/en | throw us/en | first | sent->core us/en | our walk to orth | ore8 | seal core/ore |
|---|---|---|---|---|---|---|---|---|---|---|---|

- enemy sentinel spots on our core we reach late (enemy first round / our walk to a tile beside it): none

- articulation points (cut our core from the enemy core `E` or from >= 2 ore tiles): none
- min vertex cut our ring -> front (0 tiles with |wu-we|<=1): None
- our ore clusters with a cut <= 3 from our ring: none

