# v6 예측 (게이트를 하나도 돌리기 전에 씀, `docs/reasoning-depth.md` 5-2 B1–B2)

## 후보

`bots/v6`는 `bots/v4d`의 사본이다. 가시 축 세 스위치는 config 기본값에서 끈다. 두 스위치가 더해진다.

- `budget.on` (strike.budget, `experiments/2026-11-20-v5b-transfer/plan.md` 변경 1)
  - 코어가 맞지 않는 동안 티타늄 잠금을 건다(머리 칸 비트 27). 거는 때는 셋이다: PREP에서 재고 ≥ depart_volt인데 Ti 예상만 막을 때, GO에서 Ti가 모자랄 때, PLACE 동안.
  - 잠금 동안 하지 않는 것: 새 거너·가시(`defend`), 새 사슬(남은 일 ≤ 2인 사슬은 끝낸다), 코어 밖 치유(`heal_adjacent`), sweep. 리스폰은 분대 + home_keep까지만 한다. 코어 치유(`emergency`)는 그대로 한다.
  - 한 번에 최대 150라운드 걸고, 그 뒤 50라운드 쉰다.
  - 준비되고 재고 ≥ fire_volt인데 4문 값(`get_sentinel_cost()`로 읽은 값의 1.1배)이 30라운드 안에 안 모이면, 3문이나 2문 가운데 지금 Ti가 덮는 가장 큰 크기로 PLACE에 간다.
  - GO에서 재고 < fire_volt인 채 arrive_wait + travel + 60라운드를 넘기면 분대를 부른다.
- `repair.on` (c4.chain_repair, 변경 2)
  - 쉬는 일꾼이 10라운드마다 코어에 닿지 않는 내 하베스터 하나를 R_REOPEN으로 알린다(볼티움 먼저).
  - 코어는 광석마다 60라운드에 한 번, 세 번까지만 다시 연다.
  - 다시 짓는 사슬은 알려진 적 가시의 사거리 칸을 쓰지 않는다.
- 진입 파일: `main.py`(둘 다), `main_budget.py`, `main_repair.py`, `main_off.py`(둘 다 끔 = v4d).
- 문턱값(30, 150, 50, 60, 10, 60)은 처음 값이다. B2의 "기준 판으로 맞춘 뒤 적기"는 아래 장면 (가)의 v4d 판으로 한다. (가) 결과를 보고 고치면 그 사실과 새 값을 결과 문서에 적는다.

## 위협 봇

`bots/_probe/siege_drain.py`(계획의 꼴 셋)와 `siege_drain_clean.py`(가시·포탑 없음, 장면 (나)).

## 예측 (종류는 `docs/reasoning-depth.md` 2절)

| # | 종류 | 예측 | 반증 조건 |
|---|---|---|---|
| P1 | 안전·비회귀(결정성) | `main_off`는 (c)의 모든 판에서 v4d와 결과 JSON이 같다. `main.py`(v6)는 oresund·inari(v3·v2 상대, 두 자리, seed 1–3)에서 v4d와 결과 JSON이 같다. 경제 맵에서는 strike가 꺼지고 repair는 `not self.eco`다 | 한 판이라도 다르면 |
| P2 | 일반화한 기제(장면 가) | senja, v4d 대 siege_drain(자리 A·B × seed 1·2): "분대 도착 + 재고 ≥ 140 + Ti < 420"이 100라운드 넘게 이어지는 판이 4판 중 2판 이상이다 | 2판 미만이면 "재현 못 함". 그때는 이 증상에 기댄 P5–P6의 해석을 약하게 쓴다 |
| P3 | 일반화한 기제(장면 나) | senja, v4d 대 siege_drain_clean: 출격한 판에서 출격 뒤 70라운드 안에 쏜다(출격한 판의 3/4 이상) | 못 쏘면 지연의 원인은 지출이 아니다 |
| P4 | 일반화한 기제(장면 다) | senja, v6 대 siege_drain: 4판 중 3판 이상에서 쏜다. 진 판 수는 (가)보다 많지 않다 | 쏜 판 < 3, 또는 진 판이 더 많음 |
| P5 | 일반화한 기제(게이트 c) | 전투 맵 8, 두 자리, seed 1–2. siege_drain 상대로 사격한 판의 몫이 v6 > v4d다. 다른 상대(spike_raider, spike_mine_repair, early_sentinel, v4d)에서는 v6가 v4d보다 2판 이상 적지 않다 | siege_drain에서 v6 ≤ v4d, 또는 다른 상대에서 2판 이상 적음 |
| P6 | 수치 목표(관찰 범위 안: 서버 v3 70, v6 41) | (c)에서 v6가 출격하고 쏜 판의 출격–사격 지연 중앙값 ≤ 70라운드 | > 70 |
| P7 | 강한 상대 승패(약하게) | (c)에서 siege_drain 상대 승이 v6 ≥ v4d다. v6 대 v4d 32판에서 v6 승 ≥ 16이다 | 둘 중 하나가 깨짐 |
| P8 | 안전·비회귀 | (c)의 spike_raider, spike_mine_repair, early_sentinel 상대 승이 상대마다 v6 ≥ v4d − 1이다(판마다 다를 수 있는 v3 계열의 부하 비결정성 1판을 허용) | 한 상대라도 2판 이상 적음 |
| P9 | 일반화한 기제(repair) | `main_repair` 혼자: 가시 위협 봇(spike_raider, spike_mine_repair, siege_drain) 판의 절반 이상에서 코어가 광석을 다시 연다(reopened > 0). 같은 판에서 평균 Ti 몫이 v4d보다 0.01 넘게 낮지 않다 | 절반 미만, 또는 몫이 0.01 넘게 낮음 |
| P10 | 안전 | (a) 풀 10맵 × 두 자리에서 예외·시간 초과 0. (e) 혼자 돌린 가장 무거운 판들에서 v6 한 턴 < 5 ms | 하나라도 깨짐 |

## 이 전제를 깨는 상대의 지금 행동 (B1)

- P5·P7: 상위 다섯은 코어를 고친다(판당 15.3번, `measure.md` 4절). 2–3문 살보는 쏘고도 못 죽일 수 있다. 그래서 승수는 "쏜다"와 따로 본다.
- 잠금이 방어 지출(거너)을 늦추는 동안 상대 포탑이 우리 코어를 치면 손해다. 잠금은 코어가 맞는 동안 풀린다. 그래도 맞기 시작하기 전에 거너를 못 산다.
- siege_drain은 로컬 시험 봇이다. 여기서 맞아도 서버 결과는 `top5_holdout`에서 본다.

## 문턱 점검 (B2)

- P6의 70은 서버 관찰(v3 70, v6 41, `plan_counts.txt:38-39`) 안의 값이다.
- P2의 100라운드와 P3의 70라운드는 계획의 장면 기준을 그대로 쓴다.
- 나머지는 동일성이나 v4d와의 비교다.
