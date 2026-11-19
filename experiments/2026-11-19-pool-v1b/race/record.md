# 경주 기록

- 뒷단: command, 게임: command
- 기본: `bots/starter`, 예산: `tle10`, 낮춘 예산: `None`
- 설정: `{"k_screen": 8, "n_screen": 0, "k_target": 3, "n_target": 20, "n_confirm": 30, "leave_rule": "mean>2se", "budget_S": null, "cluster_stats": true, "batch_pairs": 8}`
- 결정: **떠남** (leave) 고른 구성 `bots/v1`, 코드 `confirmed`, 규칙 줄 3 mean>2se

## target (예산 `tle10`, 상태 ok, 단위 20, 등록 20쌍)

| 후보 | 유효 쌍 | 평균 d | SE | 충분 | 묶음 수 | 양인 묶음 | 음인 묶음 |
|---|---|---|---|---|---|---|---|
| `bots/v1` | 20 | +1.0000 | +0.0000 | 예 | 5 | 5 | 0 |

(평균·SE는 묶음 평균들의 평균과 그 SE)

## confirm (예산 `tle10`, 상태 ok, 단위 30, 등록 30쌍)

| 후보 | 유효 쌍 | 평균 d | SE | 충분 | 묶음 수 | 양인 묶음 | 음인 묶음 |
|---|---|---|---|---|---|---|---|
| `bots/v1` | 30 | +1.0000 | +0.0000 | 예 | 5 | 5 | 0 |

(평균·SE는 묶음 평균들의 평균과 그 SE)

## 장부

`{"limits": {}, "spent": {"runs": 100}, "by_phase": {"target": {"runs": 40}, "confirm": {"runs": 60}}, "refused": []}`

## 깃발

- 없음

## 예측 맞음

`{"n": 1, "match": 1}`
