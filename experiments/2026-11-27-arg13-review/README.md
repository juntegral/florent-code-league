# 논증 13 독립 검토의 셈 (1회차, Opus)

2026-11-27. `docs/review-arg13-2026-11-27.md`의 근거다. 판정, 봇 변경, 서버 호출, 티켓은 없다. 표본은 논증 13 셈과 같은 70판(PKG2 v27 창 35, v20 holdn 창 35)이고, 같은 거름을 쓴다. 스크립트는 `experiments/2026-11-27-arg13-count/cover13.py`의 판 목록·단정·`refuse_holdout`을 가져다 쓴다(읽기만). `match_info`는 출력하지 않는다. 리플레이는 레포 밖(`$FLORENT_SCRATCH` = 이 세션 스크래치의 `florent`)에 있다. 실패한 명령은 0건이다.

| 명령 | 출력 | 무엇 |
|---|---|---|
| `FLORENT_SCRATCH=... bash experiments/2026-11-27-arg13-review/rerun13.sh` | `rerun13_log.txt` | 셈 폴더 명령 열하나를 임시 사본에서 다시 돌리고 바이트 대조 |
| `FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg13-review/k1review.py` | `k1review_log.txt`, `k1review_rows.jsonl.gz` | 늦음 L별 막음, 규칙의 글대로 센 비용 거울(ALL/FIRST, 지뢰 r150/r300, 지평 r300·끝까지, 옮김 D), react 인형이 곁에 다시 놓을 칸 |
| `python3 -I experiments/2026-11-27-arg13-review/h150shift.py` | `h150shift_log.txt` | 지평 r150의 옮김 거울, 판 길이 |
| `python3 -I experiments/2026-11-27-arg13-review/k1perwin.py` | `k1perwin_log.txt` | 창·상대별 막음(L = 0, 8) |
| `python3 -I experiments/2026-11-27-arg13-review/k2dead.py` | `k2dead_log.txt` | 첫 끊김을 "무엇이 먼저 죽었나"로 가름(K2의 조건 밖 켜짐) |
| `python3 -I experiments/2026-11-27-arg13-review/reg13.py` | `reg13_log.txt` | 논증이 인용한 규칙의 HEAD 장부 상태 |
| (git 명령, 파일 머리) | `code_log.txt` | K2의 코드 까닭, 경보 후보·운반, 빌더 사슬 차례, 경보 말의 비트 |

## 정의 (자세한 것은 스크립트 머리말)

- 산 길, EL, pre2는 논증 13 셈과 같다(`policy13.live_paths`). 여기서는 d = 2만 쓴다.
- "규칙의 글대로" = 7.2·7.4: 가를 끊김은 첫 끊김 ≤ r150, 이득은 2.5 × 그 하베스터의 바탕 잃은 이어진 라운드(지평까지), 값은 그 판 지뢰의 Ti + 배율 항(지평까지). FIRST는 판마다 가장 이른 막힌 가시 하나의 하베스터만 센다.
- 인형의 다시 놓기(`tools/replay/branch.py:556-584`): 놓은 빌더의 rp..rp+4 자리의 가로세로 곁 칸 가운데, 벽·허공 아님, rp − 1에 건물·봇 없음, 우리 4×4 블록 밖, pre2 지뢰 아님, 그리고 기록된 가시 칸 곁 8칸의 우리 개체 하나에 체비쇼프 1. "같은 산 길"은 그 가시 칸이 닿던 산 길 칸에 체비쇼프 1.
- 한계: 인형의 다시 놓기는 빌더 자리를 기록 그대로 둔 근사다(인형은 막히면 다시 길을 찾음). 그래서 다시 놓을 칸 수는 아래 한계다.
