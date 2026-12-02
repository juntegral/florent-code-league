# v139 짓기: 길 찾기 결함 둘 — 모르는 칸 = 빈 칸, 부딪힘 = 3라운드 막고 돌아가기 (2026-12-02)

실험 폴더 `experiments/2026-12-02-v139-nav-fixes/`(스크립트·결과 jsonl, 리플레이 없음). **올리지 않음**(메인 세션이 정함). 결과는 모두 우리 자리 기준(us-W/L)이다. `ops/cache/match_info*`는 읽지 않았다. 출발점은 사용자 리뷰 ③의 해독 `docs/review-dovre-b-d85551c5-2026-12-02.md`(dovre B d85551c5 g6) 2절의 "고칠 곳 ⓐ ⓑ".

@@SUMMARY@@

## 1. 결함이 있던 곳 (origin `ec75635` 기준 줄)

### 1.1 (a) 모르는 칸을 빈 칸으로 읽음

우리 빌더의 지도 기억(`MapMem.env`)은 본 칸만 안다(0 = 모름). 모든 탐색이 0을 "지나갈 수 있음/설 수 있음"으로 읽는다. 지도 15개는 고정이고 `maps/*.map26`에 다 있는데도 그렇다.

| 자리 | 코드 | 모르는 칸을 어떻게 읽나 |
|---|---|---|
| 걷기 | `nav.py:102`(`_walk`), `nav.py:334`(`walk_cost`) | 벽(2)·구덩이(5)만 막음 → 모름은 지나감("Unknown tiles count as passable", `nav.py:15`) |
| 가시 자리 | `spikes.py:45` `spot_ok` | `env in (2, 5)`만 거름 → 벽인 모르는 칸도 가시 자리(리뷰의 (14,8)) |
| 설 칸 | `builder.py:774` `standable`(→ `spikes.stands`, `defend.walk_dist`, `stand_ok`) | 같음 |
| 다른 설 칸 집합 | `choke.py:192`, `landmine.py:156,369`, `icpt.py:210,246`, `ring.py:159`, `deny.py:153`, `antilau.py:111`, `defend.py:265`, `spikes.py:398`, `dec_strike.py:461`, `zguard.py:105` | `not in (2, 5)` |
| 적 걸음 예측 | `foetrack.py:183,208` `_dist` | "unknown tiles are open" |
| 컨베이어 길 | `nav.py:140,207,263`(`chain_bfs`·`chain_risk`·`chain_cost`), `dec_claim.py:566,688` | `env in (0, 1)` |
| throw.raid 습격자(지도 기억 없음) | `throwraid.py:422` `passable` | 시야 밖 칸은 언제나 지나감 |

### 1.2 (b) 빌더와 부딪히면 3라운드 막고 길을 새로 짬

`builder.py:741` `go_inner`: 다음 칸에 빌더가 서 있으면(우리 둘이 마주 본 경우의 양보 `nxt < i`를 빼고) 그 칸을 `tmpb`로 **3라운드** 막고 길을 버린다. 다음 턴에 그 칸 없이 짠 길은 `path_age >= 8`(`builder.py:655`)이 될 때까지 **8걸음** 그대로 간다. 적이 1라운드 뒤 비켜도 돌아가는 길을 계속 간다. 우리 빌더끼리의 "heal free"(`builder.py:1516`, 1라운드)는 다른 자리라 건드리지 않았다.

@@REST@@
