# 판 해부 보고 (가설)

도구: `tools/replay/dissect.py`. 규칙: `docs/operations-v1.md` 7절. 이 보고의 해석은 모두 **가설**이다. 판 하나로 장부에 열지 않는다(K3 규칙).
스스로 정한 값(문서에 없음): 기준 판 최소 3, 벗어남 지속 10라운드(판 끝까지 이어지면 3), 하베스터 구역 경계 0.25, 접촉 반지름² 25, 코어 근처 반지름² 25, 첫 접근 반지름² 16, 반응 창 20라운드, 작은 벗어남 경계 5%.

## 대상 판: `rush_vs_v1_dev_gen_my_16x16_s300.replay26` (우리=B, 결과=loss)

- 끝난 방식: core_destroyed, 라운드 109, 승자 A. 모은 티타늄 A=0 B=1300, 쌓인 티타늄 A=0 B=1270.
- 같은 맵·같은 상대에서 우리가 이긴 기준 판: 12개 (rush_vs_v1_dev_gen_my_16x16_s308.replay26, rush_vs_v1_dev_gen_my_16x16_s311.replay26, rush_vs_v1_dev_gen_my_16x16_s312.replay26, rush_vs_v1_dev_gen_my_16x16_s317.replay26, rush_vs_v1_dev_gen_my_16x16_s318.replay26, rush_vs_v1_dev_gen_my_16x16_s319.replay26, rush_vs_v1_dev_gen_my_16x16_s320.replay26, rush_vs_v1_dev_gen_my_16x16_s322.replay26, rush_vs_v1_dev_gen_my_16x16_s323.replay26, rush_vs_v1_dev_gen_my_16x16_s332.replay26, rush_vs_v1_dev_gen_my_16x16_s334.replay26, rush_vs_v1_dev_gen_my_16x16_s335.replay26)

### 처음 벌어진 곳 (우리에게 나쁜 방향, 이른 순)

| 라운드 | 조각 | 지표 | 크기 |
|---|---|---|---|
| 52 | 교전 | dmg_dealt_cum (opp) | - |
| 52 | 코어 위협 | core_hp (us) | - |

### 조각별

| 조각 | 상태 | 처음 벌어진 곳 | 비고 |
|---|---|---|---|
| 경제 시작 | 정상 | - | 정상 흩어짐 안 |
| 광석 차지 | 정상 | - | 정상 흩어짐 안 |
| 운반 손실 | 정상 | - | 정상 흩어짐 안 |
| 군사 시작 | 정상 | - | 정상 흩어짐 안 |
| 교전 | 벗어남 | r52 dmg_dealt_cum (opp) | r52 attacks_cum(opp) [나쁘지 않음/방향 없음]; r52 dmg_dealt_cum(opp); r52 dmg_taken_cum(us) |
| 코어 위협 | 벗어남 | r52 core_hp (us) | r52 core_hp(us); r101 heals_cum(us) |
| 동률 규칙 | 정상 | - | 벗어난 지표는 있으나 우리에게 나쁜 방향이 아니거나 방향 없음 |
| 실행 | 정상 | - | 정상 흩어짐 안 |

### 스칼라 지표: 대상 값 대 기준 판의 범위

| 조각 | 지표 | 팀 | 대상 | 기준 최소..최대 | 판정 |
|---|---|---|---|---|---|
| 경제 시작 | first_harvester_round | us | 4 | 4..4 | 안 |
| 경제 시작 | first_harvester_round | opp | 없음 | 없음..없음 | 안 |
| 경제 시작 | ore_path_len | us | 2 | 2..2 | 안 |
| 경제 시작 | ore_path_len | opp | 없음 | 없음..없음 | 안 |
| 경제 시작 | first_delivery_round | us | 5 | 5..5 | 안 |
| 경제 시작 | first_delivery_round | opp | 없음 | 없음..없음 | 안 |
| 광석 차지 | first_forward_harvester_round | us | 8 | 7..8 | 안 |
| 광석 차지 | first_forward_harvester_round | opp | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_round | us | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_round | opp | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_dist_own_core | us | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_dist_own_core | opp | 없음 | 없음..없음 | 안 |
| 교전 | exchange_ratio | us | 0.0 | 0.0..0.0 | 안 |
| 교전 | exchange_ratio | opp | 없음 | 없음..없음 | 안 |
| 코어 위협 | first_enemy_near_core_round | us | 32 | 32..32 | 안 |
| 코어 위협 | first_enemy_near_core_round | opp | 8 | 6..8 | 안 |
| 코어 위협 | turrets_placed_in_window | us | 0 | 0..0 | 안 |
| 코어 위협 | turrets_placed_in_window | opp | 0 | 0..0 | 안 |
| 코어 위협 | damage_dealt_in_window | us | 0 | 0..0 | 안 |
| 코어 위협 | damage_dealt_in_window | opp | 0 | 0..0 | 안 |
| 코어 위협 | core_hp_min | us | 0 | 20..160 | 밖(low) 나쁨 |
| 코어 위협 | core_hp_min | opp | 500 | 500..500 | 안 |
| 실행 | tle_turns | us | 0 | 0..0 | 안 |
| 실행 | tle_turns | opp | 0 | 0..0 | 안 |
| 실행 | slow_turns_5ms | us | 0 | 0..0 | 안 |
| 실행 | slow_turns_5ms | opp | 0 | 0..0 | 안 |
| 실행 | max_exec_us | us | 771 | 482..3286 | 안 |
| 실행 | max_exec_us | opp | 720 | 534..958 | 안 |
| 실행 | units_vanished_unexplained | us | 0 | 0..0 | 안 |
| 실행 | units_vanished_unexplained | opp | 0 | 0..0 | 안 |
| 실행 | stdout_error_lines | us | 0 | 0..0 | 안 |
| 실행 | stdout_error_lines | opp | 0 | 0..0 | 안 |

### 시계열에서 벗어난 첫 라운드

| 조각 | 지표 | 팀 | 첫 라운드 | 방향 | 대상 값 | 기준 범위 | 우리에게 | 크기 |
|---|---|---|---|---|---|---|---|---|
| 교전 | dmg_taken_cum | us | 52 | high | 100 | 98..98 | 나쁨 | - |
| 교전 | dmg_dealt_cum | opp | 52 | high | 100 | 98..98 | 나쁨 | - |
| 교전 | attacks_cum | opp | 52 | high | 50 | 49..49 | 방향 없음 | - |
| 코어 위협 | heals_cum | us | 101 | low | 0 | 1..35 | 나쁨 | - |
| 코어 위협 | core_hp | us | 52 | low | 400 | 402..402 | 나쁨 | - |
| 동률 규칙 | stock_diff | diff | 68 | high | 440 | 377..432 | 좋음 | 작음 |

## 대상 판: `rush_vs_v1_dev_gen_my_16x16_s301.replay26` (우리=B, 결과=loss)

- 끝난 방식: core_destroyed, 라운드 109, 승자 A. 모은 티타늄 A=0 B=1300, 쌓인 티타늄 A=0 B=1292.
- 같은 맵·같은 상대에서 우리가 이긴 기준 판: 12개 (rush_vs_v1_dev_gen_my_16x16_s308.replay26, rush_vs_v1_dev_gen_my_16x16_s311.replay26, rush_vs_v1_dev_gen_my_16x16_s312.replay26, rush_vs_v1_dev_gen_my_16x16_s317.replay26, rush_vs_v1_dev_gen_my_16x16_s318.replay26, rush_vs_v1_dev_gen_my_16x16_s319.replay26, rush_vs_v1_dev_gen_my_16x16_s320.replay26, rush_vs_v1_dev_gen_my_16x16_s322.replay26, rush_vs_v1_dev_gen_my_16x16_s323.replay26, rush_vs_v1_dev_gen_my_16x16_s332.replay26, rush_vs_v1_dev_gen_my_16x16_s334.replay26, rush_vs_v1_dev_gen_my_16x16_s335.replay26)

### 처음 벌어진 곳 (우리에게 나쁜 방향, 이른 순)

| 라운드 | 조각 | 지표 | 크기 |
|---|---|---|---|
| 101 | 코어 위협 | core_hp (us) | - |

### 조각별

| 조각 | 상태 | 처음 벌어진 곳 | 비고 |
|---|---|---|---|
| 경제 시작 | 정상 | - | 정상 흩어짐 안 |
| 광석 차지 | 정상 | - | 정상 흩어짐 안 |
| 운반 손실 | 정상 | - | 벗어난 지표는 있으나 우리에게 나쁜 방향이 아니거나 방향 없음 |
| 군사 시작 | 정상 | - | 정상 흩어짐 안 |
| 교전 | 정상 | - | 정상 흩어짐 안 |
| 코어 위협 | 벗어남 | r101 core_hp (us) | r101 core_hp(us); r101 heals_cum(us) |
| 동률 규칙 | 정상 | - | 벗어난 지표는 있으나 우리에게 나쁜 방향이 아니거나 방향 없음 |
| 실행 | 정상 | - | 정상 흩어짐 안 |

### 스칼라 지표: 대상 값 대 기준 판의 범위

| 조각 | 지표 | 팀 | 대상 | 기준 최소..최대 | 판정 |
|---|---|---|---|---|---|
| 경제 시작 | first_harvester_round | us | 4 | 4..4 | 안 |
| 경제 시작 | first_harvester_round | opp | 없음 | 없음..없음 | 안 |
| 경제 시작 | ore_path_len | us | 2 | 2..2 | 안 |
| 경제 시작 | ore_path_len | opp | 없음 | 없음..없음 | 안 |
| 경제 시작 | first_delivery_round | us | 5 | 5..5 | 안 |
| 경제 시작 | first_delivery_round | opp | 없음 | 없음..없음 | 안 |
| 광석 차지 | first_forward_harvester_round | us | 8 | 7..8 | 안 |
| 광석 차지 | first_forward_harvester_round | opp | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_round | us | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_round | opp | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_dist_own_core | us | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_dist_own_core | opp | 없음 | 없음..없음 | 안 |
| 교전 | exchange_ratio | us | 0.0 | 0.0..0.0 | 안 |
| 교전 | exchange_ratio | opp | 없음 | 없음..없음 | 안 |
| 코어 위협 | first_enemy_near_core_round | us | 32 | 32..32 | 안 |
| 코어 위협 | first_enemy_near_core_round | opp | 8 | 6..8 | 안 |
| 코어 위협 | turrets_placed_in_window | us | 0 | 0..0 | 안 |
| 코어 위협 | turrets_placed_in_window | opp | 0 | 0..0 | 안 |
| 코어 위협 | damage_dealt_in_window | us | 0 | 0..0 | 안 |
| 코어 위협 | damage_dealt_in_window | opp | 0 | 0..0 | 안 |
| 코어 위협 | core_hp_min | us | 0 | 20..160 | 밖(low) 나쁨 |
| 코어 위협 | core_hp_min | opp | 500 | 500..500 | 안 |
| 실행 | tle_turns | us | 0 | 0..0 | 안 |
| 실행 | tle_turns | opp | 0 | 0..0 | 안 |
| 실행 | slow_turns_5ms | us | 0 | 0..0 | 안 |
| 실행 | slow_turns_5ms | opp | 0 | 0..0 | 안 |
| 실행 | max_exec_us | us | 793 | 482..3286 | 안 |
| 실행 | max_exec_us | opp | 818 | 534..958 | 안 |
| 실행 | units_vanished_unexplained | us | 0 | 0..0 | 안 |
| 실행 | units_vanished_unexplained | opp | 0 | 0..0 | 안 |
| 실행 | stdout_error_lines | us | 0 | 0..0 | 안 |
| 실행 | stdout_error_lines | opp | 0 | 0..0 | 안 |

### 시계열에서 벗어난 첫 라운드

| 조각 | 지표 | 팀 | 첫 라운드 | 방향 | 대상 값 | 기준 범위 | 우리에게 | 크기 |
|---|---|---|---|---|---|---|---|---|
| 운반 손실 | conveyors | us | 35 | low | 31 | 32..36 | 방향 없음 | 작음 |
| 코어 위협 | heals_cum | us | 101 | low | 0 | 1..35 | 나쁨 | - |
| 코어 위협 | core_hp | us | 101 | low | 20 | 24..160 | 나쁨 | - |
| 동률 규칙 | stock_diff | diff | 94 | high | 1056 | 962..1051 | 좋음 | 작음 |

## 대상 판: `rush_vs_v1_dev_gen_my_16x16_s302.replay26` (우리=B, 결과=loss)

- 끝난 방식: core_destroyed, 라운드 109, 승자 A. 모은 티타늄 A=0 B=1310, 쌓인 티타늄 A=0 B=1288.
- 같은 맵·같은 상대에서 우리가 이긴 기준 판: 12개 (rush_vs_v1_dev_gen_my_16x16_s308.replay26, rush_vs_v1_dev_gen_my_16x16_s311.replay26, rush_vs_v1_dev_gen_my_16x16_s312.replay26, rush_vs_v1_dev_gen_my_16x16_s317.replay26, rush_vs_v1_dev_gen_my_16x16_s318.replay26, rush_vs_v1_dev_gen_my_16x16_s319.replay26, rush_vs_v1_dev_gen_my_16x16_s320.replay26, rush_vs_v1_dev_gen_my_16x16_s322.replay26, rush_vs_v1_dev_gen_my_16x16_s323.replay26, rush_vs_v1_dev_gen_my_16x16_s332.replay26, rush_vs_v1_dev_gen_my_16x16_s334.replay26, rush_vs_v1_dev_gen_my_16x16_s335.replay26)

### 처음 벌어진 곳 (우리에게 나쁜 방향, 이른 순)

| 라운드 | 조각 | 지표 | 크기 |
|---|---|---|---|
| 101 | 코어 위협 | core_hp (us) | - |

### 조각별

| 조각 | 상태 | 처음 벌어진 곳 | 비고 |
|---|---|---|---|
| 경제 시작 | 정상 | - | 정상 흩어짐 안 |
| 광석 차지 | 정상 | - | 정상 흩어짐 안 |
| 운반 손실 | 정상 | - | 정상 흩어짐 안 |
| 군사 시작 | 정상 | - | 정상 흩어짐 안 |
| 교전 | 정상 | - | 정상 흩어짐 안 |
| 코어 위협 | 벗어남 | r101 core_hp (us) | r101 core_hp(us); r101 heals_cum(us) |
| 동률 규칙 | 정상 | - | 정상 흩어짐 안 |
| 실행 | 정상 | - | 정상 흩어짐 안 |

### 스칼라 지표: 대상 값 대 기준 판의 범위

| 조각 | 지표 | 팀 | 대상 | 기준 최소..최대 | 판정 |
|---|---|---|---|---|---|
| 경제 시작 | first_harvester_round | us | 4 | 4..4 | 안 |
| 경제 시작 | first_harvester_round | opp | 없음 | 없음..없음 | 안 |
| 경제 시작 | ore_path_len | us | 2 | 2..2 | 안 |
| 경제 시작 | ore_path_len | opp | 없음 | 없음..없음 | 안 |
| 경제 시작 | first_delivery_round | us | 5 | 5..5 | 안 |
| 경제 시작 | first_delivery_round | opp | 없음 | 없음..없음 | 안 |
| 광석 차지 | first_forward_harvester_round | us | 8 | 7..8 | 안 |
| 광석 차지 | first_forward_harvester_round | opp | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_round | us | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_round | opp | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_dist_own_core | us | 없음 | 없음..없음 | 안 |
| 군사 시작 | first_turret_dist_own_core | opp | 없음 | 없음..없음 | 안 |
| 교전 | exchange_ratio | us | 0.0 | 0.0..0.0 | 안 |
| 교전 | exchange_ratio | opp | 없음 | 없음..없음 | 안 |
| 코어 위협 | first_enemy_near_core_round | us | 32 | 32..32 | 안 |
| 코어 위협 | first_enemy_near_core_round | opp | 8 | 6..8 | 안 |
| 코어 위협 | turrets_placed_in_window | us | 0 | 0..0 | 안 |
| 코어 위협 | turrets_placed_in_window | opp | 0 | 0..0 | 안 |
| 코어 위협 | damage_dealt_in_window | us | 0 | 0..0 | 안 |
| 코어 위협 | damage_dealt_in_window | opp | 0 | 0..0 | 안 |
| 코어 위협 | core_hp_min | us | 0 | 20..160 | 밖(low) 나쁨 |
| 코어 위협 | core_hp_min | opp | 500 | 500..500 | 안 |
| 실행 | tle_turns | us | 0 | 0..0 | 안 |
| 실행 | tle_turns | opp | 0 | 0..0 | 안 |
| 실행 | slow_turns_5ms | us | 0 | 0..0 | 안 |
| 실행 | slow_turns_5ms | opp | 0 | 0..0 | 안 |
| 실행 | max_exec_us | us | 767 | 482..3286 | 안 |
| 실행 | max_exec_us | opp | 795 | 534..958 | 안 |
| 실행 | units_vanished_unexplained | us | 0 | 0..0 | 안 |
| 실행 | units_vanished_unexplained | opp | 0 | 0..0 | 안 |
| 실행 | stdout_error_lines | us | 0 | 0..0 | 안 |
| 실행 | stdout_error_lines | opp | 0 | 0..0 | 안 |

### 시계열에서 벗어난 첫 라운드

| 조각 | 지표 | 팀 | 첫 라운드 | 방향 | 대상 값 | 기준 범위 | 우리에게 | 크기 |
|---|---|---|---|---|---|---|---|---|
| 코어 위협 | heals_cum | us | 101 | low | 0 | 1..35 | 나쁨 | - |
| 코어 위협 | core_hp | us | 101 | low | 20 | 24..160 | 나쁨 | - |

## 잴 수 없는 것 (7절의 지표 가운데)

| 조각 | 지표 | 사유와 대리량 |
|---|---|---|
| 운반 손실 | 컨베이어 사슬이 끊겼는지(사슬 연결 판정) | 잴 수 없음: 컨베이어가 무엇을 받는지(앞·옆·뒤 규칙)를 모형으로 세워야 하는데 규칙 문서에 없고 리플레이에도 없다. 대리량: 파괴된 컨베이어·하베스터 수(conveyors_lost, harvesters_lost)와 모은 티타늄 곡선. |
| 운반 손실 | 상대 하베스터가 우리 사슬로 넣는 양(코어로 들어간 것 포함) | 일부만 잼: 이동 기록(DistributeResources)에서 코어가 아닌 건물로 들어간 팀 간 이동만 센다(flow_in_cross). 코어 칸으로 들어간 이동은 코어 칸 해석이 미확인이라 세지 않는다. 이동 한 번의 티타늄 양은 미확인(쌓음 크기 10은 규칙 문서 GameConstants). |
| 실행 | 예외로 사라진 유닛 | 추정만: 리플레이에는 예외 기록이 없다. 체력이 0 이하가 되지 않고 사라진 유닛 수(자폭·자기 철거와 구분 불가)와 봇 출력 글에 Traceback/Error가 있는 줄만 센다. |
| 실행 | 시간 끊김의 서버 기준 | 일부만 잼: 리플레이의 bot_output.tled와 실행 마이크로초는 로컬 실행(--tle)의 값이다. 서버 기계의 값이 아니다. |
| 경제 시작 | 처음 잇는 광석까지의 길이 | 대리량: 코어에서 첫 하베스터 칸까지 지도 위 걷는 거리(벽·구덩이 제외, 건물 무시). 실제 컨베이어 사슬 길이가 아니다. |

