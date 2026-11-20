# v7 예측 (장면 시험과 게이트를 하나도 돌리기 전에 씀, `docs/reasoning-depth.md` 5-2 B1–B2)

## 후보와 기준

- 후보 `bots/v7`은 `bots/v4d`의 사본이다. 가시 축은 config 기본값에서 끈다.
- 스위치 셋(`bots/v7/v7.py`, `config.py`), 진단은 `experiments/2026-11-20-v7-diag/diagnosis.md`.
  - `audit.on` (econ.audit): 코어 블록 2칸 안 적 건물(포탑 말고)을 친다. 입구 컨베이어가 다쳤으면 고친다. 끊긴 티타늄 하베스터는 R_REOPEN(stamp 7)으로 알린다. Ti ≥ 300이고 남은 일 ≥ 2이면 일꾼 목표를 n_max로 올린다.
  - `repair.on` (c4.chain_repair): 끊긴 볼티움 하베스터를 알린다. 다시 잇는 사슬은 알려진 적 가시 사거리를 피한다.
  - `rush.on` (core.rush_defense): 코어 블록 6칸 안의 적 센티넬·거너를 20칸 안의 집 일꾼이 친다. 처음 닿은 일꾼은 옆에 가시를 세운다. 다친 코어 옆이면 먼저 고친다.
- 진입 파일: `main.py`(셋 다), `main_audit.py`, `main_repair.py`, `main_rush.py`, `main_off.py`(다 끔).
- **v4d 기준은 `bots/v4d/c_report_off.py`다.** `bots/v4d/c_report.py`는 가시 축을 켠 설정이다(`experiments/2026-11-20-v6-local/NOTE.md`).

새 시험 봇:

- `bots/_probe/entrance_blocker.py`(진단 1의 꼴): 일꾼 하나가 입구 컨베이어를 치고 그 칸에 방벽을 세운다. 나머지는 siege_drain의 경제와 코어 치유다.
- `bots/_probe/core_rusher.py`(진단 2의 꼴): 볼티움을 먼저 캐고, r60 뒤에 센티넬 둘과 거너 하나를 우리 코어 3–5칸에 세운다.
- 둘 다 `siege_drain.py`의 변형이다. siege_drain 자신의 기본값은 바꾸지 않았다. 바꾼 뒤 senja s1 판이 그 전과 같은 결과를 냈다(이 폴더의 `record.json`에 적는다).

## 예측

| # | 종류 | 예측 | 반증 조건 |
|---|---|---|---|
| P1 | 안전·비회귀(결정성) | `main_off`는 게이트 (b)의 모든 판에서 v4d와 결과 JSON이 같다. `main.py`는 oresund·inari(v3·v2 상대, 두 자리, seed 1–3)에서 v4d와 같다 | 한 판이라도 다르면 |
| P2 | 일반화한 기제, 재현(진단 1) | entrance_blocker 상대 v4d의 r200 모은 Ti가 같은 맵·자리·seed의 siege_drain_clean 상대 값의 절반 이하다. 장면 맵은 lofoten과 tjorn, 자리 A·B × seed 1·2 = 8판, 그 가운데 6판 이상 | 6판 미만이면 "재현 못 함". 그때 P3은 기제의 증거가 아니다 |
| P3 | 일반화한 기제(진단 1) | 같은 8판에서 `main_audit`의 r200 모은 Ti가 v4d보다 많은 판이 6판 이상이다 | 6판 미만 |
| P4 | 일반화한 기제, 재현(진단 2) | core_rusher 상대 v4d가 코어를 잃는 판(core_destroyed 패)이 dovre·senja, 자리 A·B × seed 1·2 = 8판 가운데 2판 이상 | 2판 미만이면 "재현 못 함" |
| P5 | 일반화한 기제(진단 2) | 같은 8판에서 `main_rush`가 코어를 잃는 판이 v4d보다 적다. 적 센티넬이 선 뒤 죽기까지의 라운드 중앙값이 v4d보다 짧다 | 코어 손실이 같거나 많음, 또는 중앙값이 같거나 김 |
| P6 | 안전·비회귀 | 게이트 (b)(전투 맵 8, 두 자리, seed 1–2)에서 상대마다 v7 승 ≥ v4d 승 − 1. 상대는 spike_raider, spike_mine_repair, siege_drain, early_sentinel, core_rusher, entrance_blocker. v7 대 v4d 32판에서 v7 승 ≥ 14 | 한 상대라도 2판 이상 적음, 또는 v7 대 v4d < 14 |
| P7 | 수치 목표(관찰 범위 안: v4d 자신의 값과 비교) | 게이트 (b) 전체에서 r200 모은 Ti 중앙값이 v7 ≥ v4d | v7 < v4d |
| P8 | 일반화한 기제(repair) | 가시 위협 봇 셋(spike_raider, spike_mine_repair, siege_drain) 판에서 `main_repair`의 r200 볼티움 수집 평균 ≥ v4d | < v4d |
| P9 | 안전 | (a) 풀 10맵 × 두 자리에서 예외·시간 초과 0. (d) 혼자 돌린 가장 무거운 판들에서 v7 한 턴 < 5 ms | 하나라도 깨짐 |

강한 상대 승패는 로컬에서 예측하지 않는다. 서버에서 볼 방향만 적는다. Lorem Ipsum·Flotte 같은 띠 상대에게 CORE_RUSHED와 "r200 Ti < 200" 판이 v4d보다 적어야 한다(수 없음).

## 이 전제를 깨는 상대의 지금 행동 (B1)

- P3: 상대 일꾼이 우리 일꾼보다 많으면, 치는 속도(2/hit)로 방벽 세우기를 따라가지 못한다. 그리고 방벽 칸은 다시 세워질 수 있다.
- P5: Flotte의 센티넬은 4칸 밖에서 쏜다. 우리 일꾼이 그 옆에 가면 센티넬은 일꾼을 먼저 칠 수 있다(18, 일꾼 HP 40). 적 일꾼이 센티넬을 고치면(+4/Ti) 2/hit 공격으로는 못 죽인다. 가시(12/4라운드)와 여럿의 공격이 함께 필요하다.

## 문턱 점검 (B2)

- P2–P5의 "8판 가운데 k판"은 계획의 장면 크기다. 결정적인 판이라 기준 판에서 맞출 수가 없다. 그래서 수를 미리 정했다.
- P6의 "−1"은 v3 계열이 부하에서 한 판씩 갈리는 비결정성을 허용한 값이다(v5 기록의 notes).
