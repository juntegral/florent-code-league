# 지뢰 탐침 여섯 질문 (2026-11-26)

로컬 fcode 2.6.0의 동작이다. 서버 엔진과 같은지는 보지 않았다(`docs/rules-audit.md` M5). 봇은 `rules/probes/bots/mine_q/main.py`(`MQ_PART`), 맵은 `rules/probes/maps/los16x12.map26`, 기록은 `rules/probes/out/p41_p44.txt`다. `python3 -I -B rules/run_probes.py`는 45판 모두 PASS, `python3 -I -B rules/lint_citations.py`는 오류 0이다.

## 1. 적 빌더가 우리 지뢰 칸에 가시(와 다른 건물)를 지을 수 있나: 못 짓는다 (P41, R-MIN-07, confirmed)

- 우리 빌더가 (6,3)..(6,8)에 지뢰 여섯 개를 깐다. 45라운드 뒤 적 빌더가 x=7 줄을 따라 (7,y)에 서서 (6,y)를 본다. 한 칸에서 한 번씩 시도했다(스스로 막지 않게 칸마다 한 종류).
- 적 시점은 지뢰 칸을 `is_tile_empty=True bid=None passable=True`로 본다. 그런데 `can_build_conveyor/splitter/barrier/mine/spike/launcher/gunner/sentinel`이 모두 False이고 `can_destroy`도 False, `can_fire`만 True다. 바로 옆의 진짜 빈 칸(8,y)은 `can_build_*`가 모두 True다.
  - `MQ r=50 B builder(12,3) T(6,3) B-view: is_tile_empty=True bid=None passable=True | can_conveyor=False ... can_spike=False ... can_fire=True`
  - `MQ r=50 B builder(12,3) control (8,3) ... can_spike=True ... can_fire=False`
- 억지로 지으려 해도 안 된다. 예외는 `GameError('Cannot build X')`, Ti와 비율은 그대로, 지뢰는 남는다(우리 쪽 시점은 `own view`가 r17과 r61 두 번만 바뀐다).
  - `r=50 build_spike((6,3)) -> GameError(Cannot build spike); Ti 590->590 scale 120.0->120.0`, 같은 꼴로 barrier(r52), mine(r54), conveyor(r56), gunner(r58).
- 그래서 "적은 우리 지뢰 칸에 가시를 놓을 수 없다"는 **예(yes)**다. 다만 실패하는 `can_build_*`는 R-MIN-01과 같은 새는 곳이다(적이 지뢰 칸을 알아챈다). 그리고 방금 움직인 빌더는 어느 칸에도 지을 수 없다(제어 칸도 False). 시험은 한 라운드 가만히 서서 한다.

## 2. 곁에 서기와 칸에 들어서기 (P41, R-MIN-08, confirmed)

- 적 빌더가 x=7 줄을 위에서 아래로 걸으며 (6,3)..(6,8) 곁(가로세로로 하나, 대각으로 둘까지)에 10라운드 있었다. 체력은 늘 40이고 지뢰는 하나도 건드려지지 않았다.
- (7,8)에서 `can_move(WEST)=True`(들어서기 전에 알아챌 신호가 없다). 서쪽으로 `move()`하자 라운드 60에 지뢰 제거, 빌더 -40(40 -> 0), 빌더 제거가 한꺼번에 일어났다. `move()` 뒤의 코드는 돌지 않았다(`move(WEST) ->` 줄이 없다).
  - `[60, 'remove', ..., 'A', 'mine', 6, 8]`, `[60, 'damage', ..., 'B', 'builder_bot', 6, 8, -40, 0]`, `[60, 'remove', ..., 'B', 'builder_bot', 6, 8]`
- 즉 지뢰는 칸 위에서만 터진다. 곁(가로세로·대각)은 무해하다.

## 3. 우리 지뢰를 부수고 같은 라운드에 그 칸에 짓기 (P42, R-MIN-09 + R-DES-01, confirmed)

- r2: `destroy(3,4)` -> 칸이 비고, `can_act=True cooldown=0`, Ti 463->463, 비율 121.0->120.0. 같은 라운드에 `can_build_barrier=True`, `build_barrier(3,4)`가 된다(`can_act=False cooldown=1`, 비율 120.0->121.0).
- r4: 같은 순서로 `destroy(4,3)` 뒤 `build_mine(4,3)`도 된다. 다음 라운드에 배리어(체력 30)와 지뢰가 서 있다.

## 4. 우리 총포의 사격선이 우리 지뢰 칸에서 멈추나: 멈춘다 (P43, R-MIN-10, confirmed)

- 총포 (1,4) 동향, 적 배리어 (4,4). 지뢰 전(r17): `target=(4,4) can_fire (4,4):True`. 우리 지뢰를 (3,4)에 깐 뒤(r18): `target=(3,4)`, `can_fire (3,4):True (4,4):False`, `fire((4,4))`는 `GameError(Cannot fire)`, 탄약 그대로, 배리어 30 그대로.
- 우리 지뢰는 우리 총포의 줄도 막는다(우리 쪽에는 보이는 건물이라서).

## 5. 우리 코어가 우리 지뢰가 있는 둘레 칸에 빌더를 뽑을 수 있나: 뽑는다 (P44, R-MIN-11, confirmed)

- (2,3)(코어 발자국 바로 아래)에 우리 지뢰, r2에 코어가 `can_spawn=True`(`is_tile_empty=False passable=True`), `spawn_builder((2,3)) -> ok`, 새 빌더는 지뢰 위에 체력 40으로 서고 지뢰도 그대로다. r8까지 둘 다 그대로, 피해 이벤트 없음. (적 코어가 우리 지뢰에 뽑는 경우는 탐침하지 않았다.)

## 6. 가시 한 번의 타격이 둘레 여덟 칸의 지뢰를 지운다 (P20 다시 돌림, R-MIN-03, confirmed)

- `run_probes.py`의 P20은 PASS이고 라운드 120의 타격에서 여덟 칸의 지뢰마다 `damage -12` 뒤 `remove`가 한 번씩 찍힌다(`p41_p44.txt` 끝).

## 정리

| 질문 | 탐침 | 장부 | 결과 |
|---|---|---|---|
| 1 | P41 | R-MIN-07 | 적은 우리 지뢰 칸에 가시도 배리어·지뢰·컨베이어·총포도 못 짓는다(`can_build_*` 전부 False, `build_*`는 GameError, Ti 그대로) |
| 2 | P41 | R-MIN-08 | 곁(가로세로·대각)은 무해, 칸에 들어서면 지뢰가 터져 -40으로 죽고 지뢰도 사라진다 |
| 3 | P42 | R-MIN-09, R-DES-01 | 지뢰를 부수고 같은 라운드에 배리어·지뢰를 그 칸에 지을 수 있다 |
| 4 | P43 | R-MIN-10 | 우리 지뢰가 우리 총포의 줄을 막는다 |
| 5 | P44 | R-MIN-11 | 우리 코어가 우리 지뢰 칸에 빌더를 뽑는다 |
| 6 | P20 | R-MIN-03 | 한 타격이 여덟 칸의 지뢰를 지운다 |
