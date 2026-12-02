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

## 2. 고친 것 (두 스위치, 기본 꺼짐)

### 2.1 `nav.known_terrain` (True / False)

- 새 모듈 `bots/v15/kterr.py`: `mapid`가 (너비, 높이, 우리 코어 좌상단)으로 맞힌 지도 이름 → `enddump_data.BOARD`(v74가 `maps/*.map26`에서 만든 엔진 판, 구덩이 열 포함)의 벽 '1'·구덩이 '5'.
- `Builder.__init__`(`builder.py`): 켜지면 `kterr.preload`가 빌더의 `MapMem.env`에 **벽(2)·구덩이(5)만** 미리 적고 `mem.kt`에 "미리 적음, 아직 못 봄" 표시. 빈 칸·광석은 그대로 0(모름) — 광석 발견(`sense`의 `new_env`), 대칭 판별, 모르는 칸을 세는 곳(컨베이어 길의 unk 등)은 바탕 그대로.
- 위 1.1 표의 모든 자리는 `env`를 읽으므로 코드 한 곳(미리 적기)으로 모두 고쳐진다: 걷기가 모르는 벽을 지나가지 않고, `spot_ok`/`standable`이 벽을 가시 자리·설 칸으로 고르지 않고, `foetrack._dist`·컨베이어 길이 벽을 모른 채 계산하지 않는다.
- `MapMem.sense`(`mapmem.py`): 미리 적은 칸을 처음 보면 표시를 지우고 그 칸을 `new_env`에 넣는다(바탕이 그 칸을 처음 알게 되는 순간과 같게 대칭 판별에 들어감). 대칭 판별은 아직 못 본 미리 적은 칸을 "모름"으로 읽는다(바탕과 같은 대칭 판정 시점). 본 칸이 판과 다르면(`kt_bad`) 아직 못 본 미리 적은 칸을 모두 0으로 되돌린다(`MapMem.unload_kt`, 바탕으로 물러남).
- `throwraid.Raider.passable`(지도 기억이 없는 throw.raid 습격자): 시야 밖 칸이 판에서 벽·구덩이면 지나가지 못함.
- 코어의 `MapMem`은 건드리지 않았다(코어는 걷지 않는다).
- 표시: `DL nav.known_terrain load map=<이름> walls=<수>`(빌더 태어날 때, 점 색 (248,40,120)), 습격자는 `... raider`. 지도를 모르면(15개 밖) 아무것도 안 함.

### 2.2 `nav.bump_wait` (False / W 라운드)

`Builder.go_inner`의 부딪힘에서, 다음 칸에 빌더(우리·적)가 서 있을 때:
1. 그 칸 없이 짠 돌아가는 길(`walk_bfs`, 같은 `tmpb`·cpu 한도)을 먼저 잰다. 돌아가는 길이 지금 길보다 **남은 기다림 예산(W − 그 칸에서 이미 기다린 라운드)보다 더 길면** 이번 라운드는 기다린다(길 유지). 아니면 바탕의 부딪힘.
2. **한 번 기다린 뒤에도 같은 빌더(같은 id)가 그 칸에 있으면 더 기다리지 않는다** — 서 있거나(짓기) 내 칸으로 오려는 것(복도의 정면 마주침)이라 기다려도 안 비킨다. 첫 시험(1.3 아래)에서 이 막음 없이 W=2로 두 번 기다리게 했더니 dovre B 빌더 3이 정면 마주침에서 2라운드를 더 잃고 길목 지뢰를 아예 못 놓았다(`cmine` 없음).
3. 기다리지 않고 부딪힘으로 갈 때 막은 빌더가 **적이면** 그 칸을 다음 한 번의 길 짜기에서만 빼고(`tmpb` r+2), 그다음 라운드에 길을 다시 짠다(`bw_re`, 8걸음 유지 대신). 우리 빌더면 바탕 그대로(r+3).
- 표시: `DL nav.bump_wait wait <팀> n=<기다림> extra=<더 긴 걸음>` / `detour <팀> extra=<..>`(점 (248,120,120) / (248,200,120)).

### 2.3 꺼짐 = 바탕

두 스위치가 꺼지면 새 코드는 지나가는 줄이 `if` 하나씩뿐이다(`kt is None`, `bw_re < 0`, `cfg["nav"].get(...)`). 같음 확인은 4.1.

@@REST@@
