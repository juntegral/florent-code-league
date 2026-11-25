# R3 장면 세기 (기계 일, 판정 없음)

만든 날 2026-11-25. 물음은 `docs/selection-argument-9.md` §14.5의 R3(줄 칸이 가시에 죽는 것을 본 빌더가 그 사슬의 빠진 옛 길 칸을 옛 방향으로 다시 놓음)의 덮개·켜짐 수다. 판정은 메인 세션이 한다. `bots/`, `ops/`는 건드리지 않았다. 표는 `tables.md`.

## 명령 (레포 뿌리에서, 실패한 것만 `EXIT n`을 찍음; 모두 성공)
| 일 | 명령 | 결과 |
|---|---|---|
| 사건마다 참값·기억 사실 모으기 | `python3 -I experiments/2026-11-25-r3-counts/events.py --jobs 4 > experiments/2026-11-25-r3-counts/events_log.txt` | `out/events.jsonl.gz`(169행), `events_log.txt` |
| 표 | `python3 -I experiments/2026-11-25-r3-counts/report.py > experiments/2026-11-25-r3-counts/tables.md` | `tables.md` |

재료는 r1-counts의 재현 70판(fidelity null 70/70)의 scratch `r1counts/work/<판>/diag.err`(계측 로그: `lost`, `ESP`, `BR`)와 `diag.replay26`이다. 새 시뮬레이션은 돌리지 않았다. 금지·holdout 맵의 판은 r1-counts `common.load()`가 해독 전에 걸러서 `runs/`에 없다. 헤드라인은 69판(70번째 판 `8b59d180…_game_4`는 r1-counts처럼 뺌; 그 판 사건 3개는 `events.jsonl.gz`에만 있음).

## 정의 (결과 전에 §14.5 문구에 맞춤)
- 모집단: (판, H, 끊긴 라운드 rc). r1-counts `cut_this`(피해 죽음이 r_d−1에 이어져 있던 H 줄을 r_d에 끊음; 141) ∪ relay-diag 쌍 87(k = rc; 중복 키 제외 84). 합집합 166 사건, 50판.
- 옛 길 = `meas3b.walk_path(G, rc−1, H)`(rc−1에 H에서 코어까지 최단 경로의 컨베이어/분배기 칸), 종류·방향은 스냅숏 rc−1. M_r = 스냅숏 r−1에서 내 컨베이어/분배기가 아닌 옛 길 칸.
- 참값 비움 r_t = rc 뒤 첫 r: H가 r−1에 서 있고, M_r 칸에 건물(빌더 제외)이 없고, 그 칸들의 체비쇼프 1 안에 적 가시가 없음. M_r이 비면(바탕이 다 다시 이음) healed.
- 관찰 덮개: 빌더별 `lost (2|3,1,x,y)`(자기 팀 컨베이어/분배기) 로그를 rc..기준 라운드(r_t, 없으면 마지막으로 본 라운드)에 모음. 빌더 하나가 M을 다 가지면 '단독'. 코어 시야 r²≤36(코어 2×2 발판의 가장 가까운 칸 기준, r1-counts와 같음)은 따로 센다.
- 기억 기준 켜짐(§14.5 정확한 조건): 라운드 r에 (빌더가 r−1에 살아 있고 r의 턴 기록이 있음) ∧ (그 빌더의 lost 합이 M_r을 덮음) ∧ (그 빌더의 마지막 ESP(≤ r)에 M_r 칸 체비쇼프 1 안의 가시 없음) ∧ (M_r 한 칸 이상이 r²≤20 안, 위치는 스냅숏 r−1) ∧ (H가 r−1에 삶) ∧ (자유: ld 없음, sq/eco/pul/cull 0, 가지가 defend/home_clear/emergency 아님). 사건마다 rc+1부터 H 죽음 직전까지 처음 서는 라운드가 r_f.
- 한계(근사): H가 "기억에 서 있음"은 로그에 없어 참값으로 대신했다. "M 칸이 기억에서 비어 있음"은 그 빌더가 그 칸의 사라짐을 `lost`로 본 것으로 대신하고(그 뒤 칸이 다시 차는 것은 빌더가 시야 밖이면 모름), 참값 점유는 `truth_occ`로 따로 센다. 빌더 위치는 턴 시작(전 라운드 끝) 위치. k, 걸음 거리(`bfs_len`, M 칸의 네 이웃까지)는 스냅숏 r−1 기준. 남은 라운드 = (판 길이 − 1) − 기준 라운드.
