# v139 짓기: 길 찾기 결함 둘 — 모르는 칸 = 빈 칸, 부딪힘 = 3라운드 막고 돌아가기 (2026-12-02)

실험 폴더 `experiments/2026-12-02-v139-nav-fixes/`(스크립트·결과 jsonl, 리플레이 없음). **올리지 않음**(메인 세션이 정함). 결과는 모두 우리 자리 기준(us-W/L)이다. `ops/cache/match_info*`는 읽지 않았다. 출발점은 사용자 리뷰 ③의 해독 `docs/review-dovre-b-d85551c5-2026-12-02.md`(dovre B d85551c5 g6) 2절의 "고칠 곳 ⓐ ⓑ".

## 0. 요약

- **활성 봇 동작 변화 0개.** 두 스위치 `nav.known_terrain`, `nav.bump_wait`를 `bots/v15`에 넣었고 기본은 꺼짐이다(꺼지면 판이 같음, 4.1). **켤 칸을 권하지 않는다**: 결정 규칙(이기는 칸 새 패 0, 지는 칸은 충실 인형 이득 + 진짜 팀 인형 새 패 0)을 통과한 칸이 없다(5절). 후보 둘(lofoten A, senja A)은 거울 이득만 있고 인형이 없다.
- **(a) 모르는 칸 = 빈 칸** — 걷기(`nav._walk`·`walk_cost`), 가시 자리(`spikes.spot_ok`), 설 칸(`Builder.standable` 등 12곳), 적 걸음 예측(`foetrack._dist`), 컨베이어 길(`chain_*`), throw.raid 습격자(`throwraid.passable`). 고침 `nav.known_terrain`: 빌더 지도 기억에 그 지도의 정적 벽·구덩이를 미리 적음(`kterr.py`, `enddump_data.BOARD`), 습격자는 판을 직접 봄.
  - 리뷰 판의 충실 인형(clk85 = d85551c5 g6, 바탕이 서버의 r48 지뢰 (19,21)·r72 첫 습격 가시 (11,6)을 칸·라운드까지 다시 냄)에서 **습격자 첫 가시 r72 → r35, 적 코어 곁 첫 도착 r180 → r58, 되밟기(rev) 40 → 10, 길목 지뢰 r48 → r44.** 다른 dovre B Clankers 인형 둘도 첫 가시 r49→36, r59→33.
  - 그러나 모든 빌더에 켜면(KT) 짝 판 새 패가 생긴다: heimaey A 3·B 2(RUSHT 판은 r185에 코어를 잃음), samso B RUSHT 2, dovre A 3, dovre B SPIKER 2, andoya A 1, aland B 2, fano B 1. dovre B는 습격자가 일찍 닿아 Ti를 습격 가시에 쓰고 집 `ring.cover` 지뢰 3개(r34–42)를 못 놓는다(4.4). 습격자만 켜는 갈래(`"raid"`, KR)는 더 나빴다(dovre B CUTT 6/6 W→L).
- **(b) 부딪힘 = 3라운드 막고 8걸음 돌아감** — `Builder.go_inner`. 고침 `nav.bump_wait` W: 돌아가는 길이 남은 기다림보다 길면 기다림(같은 빌더면 한 번만), 적에게 부딪혀 돌아갈 때는 한 번의 길 짜기만 그 칸을 빼고 곧 다시 짬. **결과: 이득 없음, 새 패만 늘어남**(KT 위에 얹은 KB가 KT보다 새 패 많음, 4.3). 리뷰 판의 부딪힘은 지나가는 적이 아니라 **정면 마주침**(적의 다음 칸이 우리 빌더의 칸)이어서 기다림이 답이 아니었다.
- **"복도 지뢰가 r38 전에 놓이나?" — 아니다, 어느 팔도.** 충실 인형에서 바탕 r48, KT r44, KB r47, BW r50, KR r58. 빌더 3이 `choke.mines` `from` 36에 입구에서 7걸음 떨어져 출발하므로 길 찾기를 고쳐도 r43 안팎이 한계다. r38 전에 놓으려면 시작 라운드(`from`)를 당기는 설정 문제다(5절).
- 예외 0, 시간 초과 0(모든 팔, 약 1,300판). 가장 긴 턴 8.8 ms(KT andoya B 거울 s1) — 같은 판을 다시 돌리니 1.7 ms(기계 부하).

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

## 3. 시험 꼴

- 팔(모두 `bots/v15` 같은 코드, `mk139.py`가 입구 `main.py`에 설정만 얹음): **v75** = 지금 바탕(스위치 꺼짐), **ORIG** = origin `ec75635`(= 서버 v101, hash `d6e40b5a411a5ee8`), **KT** = `nav.known_terrain` True, **KB** = KT + `nav.bump_wait` 2, **BW** = `bump_wait` 2만(맛보기 판만), **KR** = `nav.known_terrain` "raid".
- 상대: RUSHT·CUTT·거울(v75), dovre B·lofoten A·senja A는 SPIKER·SENTRY도. 인형 21개(dovre B clk85·clk79·clk80·tf78, dovre A clk78·fab92am·t88, sognefjord clk87a·clk88a·tf88a A·tf85b·tf88b B, hallands B clk85·tf88·fab87, fano clk90a·tf90a·fab92a·o188a A·clk92b·tf92b·fab92b·o192b B). 리뷰 판 인형은 새로 만들었다(`mkpup139.py`, `puppets/clk85_dovre_B.json.gz`).
- 실행 `run139.py`(run128의 판·인형 + 셈: `spk1` 적 반쪽 첫 가시, `arr1` 적 코어 체비셰프 3 안 첫 도착(run109), `rev`/`osc` 되밟기(r<400; osc는 적 반쪽만), `cmine` (19,21) 지뢰 라운드, `mines`, nav 표시 수). 요약 `sum139.py`. 결과 파일: `res_main.jsonl`(씨앗 1–2 전 지도 + 인형), `res_s36.jsonl`(16칸 씨앗 3–6 + dovre A 인형 + dovre B SPIKER·SENTRY), `res_kr.jsonl`(KR), `res_fresh.jsonl`(lofoten A·senja A 씨앗 7–12 + SPIKER·SENTRY), `res_flip.jsonl`(뒤집힘 다시 돌림), `res_rep.jsonl`·`res_tle.jsonl`.
- 기계 부하(다른 짓기 4개가 함께 돎, 부하 7–9)에서 돌렸다. 바탕의 `cpu.soft_us`가 CPU 시간으로 갈리므로 판이 가끔 달라진다(4.1의 한 판). 그래서 KT 씨앗 1 뒤집힘 9개를 모두 다시 돌렸다: **9/9 같은 결과**(`res_flip.jsonl`).

## 4. 결과 (우리 자리 기준)

### 4.1 꺼짐 = 바탕

ORIG 대 v75, dovre·heimaey A × RUSHT·CUTT·거울 씨앗 1: 6판 중 5판이 승자·라운드·두 Ti까지 같음. 다른 1판(dovre A 거울)은 다시 돌리니 둘 다 W 5,920/5,630으로 같음(`res_rep.jsonl`) — 부하에 따른 바탕 자체의 흔들림. heimaey A는 꺼짐에서 같은 판(RUSHT W r537 4,560).

### 4.2 dovre B 인형 (씨앗 1; 인형 판은 씨앗이 바뀌어도 같음)

| 인형 | 팔 | 결과 | spk1 | arr1 | rev | 길목 지뢰 (19,21) |
|---|---|---|---|---|---|---|
| clk85 (리뷰 판, 충실: 바탕이 서버의 r48 지뢰·r72 가시를 다시 냄) | v75 | W r464 | 72 | 180 | 40 | r48 |
| | KT | W r279 | **35** | **58** | **10** | r44 |
| | KB | W r540 | 35 | 63 | 22 | r47 |
| | KR | W r205 | 39 | 150 | 8 | r58 |
| | BW(맛보기, `res_smoke.jsonl`) | W r651 | 70 | 127 | 21 | r50 |
| clk79 | v75 / KT / KB / KR | W / W / W / W | 49 / 36 / 37 / 33 | 90 / 75 / 76 / 54 | 28 / 10 / 14 / 5 | 42 / 44 / 42 / 52 |
| clk80 | v75 / KT / KB / KR | W / W / W / W | 59 / 33 / 33 / 34 | 82 / 72 / 72 / 73 | 24 / 17 / 11 / 18 | 42 / 44 / 42 / 52 |
| tf78 | v75 / KT / KB / KR | W / W / W / W | 66 / 68 / 63 / 45 | 127 / 78 / 73 / 253 | 43 / 15 / 8 / 13 | 42 / 62 / 없음 / 62 |

- KT 습격자의 길(clk85, 로컬 리플레이): (26,26) r2 → 행 21 복도 → (17,21) r20 → 열 17 북쪽 → (15,9) r34, **가시 (14,9) r35**. 바탕은 (23,11) → (21,5) → (17,3) → 막다른 (11,1) r50에서 되돌아옴 → 목표 (14,8)(벽) → (13,5) 부딪힘 → 동쪽 우회 → 가시 (11,6) r72(리뷰 2절과 같음).
- 인형 판의 승패는 증거가 아니다: 바탕도 clk85에 이긴다(서버는 r1000 Ti 패). 증거는 열린 판의 숫자(spk1·arr1·rev·지뢰)다.

### 4.3 짝 판 뒤집힘 (us W→L / L→W, 칸별, 인형 제외)

KT(씨앗 1–2 전 지도, 16칸 씨앗 3–6, lofoten A·senja A 씨앗 7–12와 SPIKER·SENTRY): 짝/같은 판/W→L/L→W

| 칸 | KT | 칸 | KT |
|---|---|---|---|
| aland A | 6/0/0/0 | lofoten A | 40/0/**1**/11 (SPIKER s2) |
| aland B | 18/0/**2**/6 (CUTT s3·s5) | lofoten B | 18/0/0/0 |
| andoya A | 6/1/**1**/0 (거울 s1) | oresund A·B | 6/6/0/0 씩(같은 판) |
| andoya B | 18/16/0/0 | samso A | 6/0/0/0 |
| dovre A | 18/0/**3**/0 (CUTT s6, 거울 s5·s6) | samso B | 6/0/**2**/0 (RUSHT s1·s2) |
| dovre B | 22/0/**2**/2 (SPIKER s1·s2) | senja A | 40/0/**2**/11 (SENTRY s1·s2) |
| fano A | 6/3/0/0 | senja B | 18/0/0/0 |
| fano B | 6/2/**1**/1 (CUTT s2) | sognefjord A·B | 18/0/0/0 씩 |
| gotland A·B | 18/6/0/0 씩 | tjorn A·B | 18/0/0/0 씩 |
| hallands A | 18/6/0/0 | inari A·B, varanger A·B | 6/6/0/0 씩(같은 판) |
| hallands B | 18/1/0/0 | heimaey A / B | 6/0/**3**/0 · 6/0/**2**/0 |

- L→W는 거의 모두 거울 판이다(lofoten A 11, senja A 11, aland B 4, dovre B 2) — 거울 = 우리 바탕이라 진짜 팀의 증거가 아니다.
- 인형(21개): KT에서 새 패 0, 새 승 0. o188a fano A는 L r1000 → L r553(더 빨리 짐), fab92am dovre A는 W r1000 → W r176.
- KB(씨앗 1, 110짝): W→L 11 / L→W 5 — 같은 판에서 KT가 지지 않은 판에 새로 짐: dovre B CUTT, samso A CUTT, tjorn A CUTT, lofoten B 거울, 인형 tf90a fano A(W r1000 → L r421). 이득은 인형 o188a fano A L→W 하나. `bump_wait`는 버린다.
- KR(씨앗 1–2 전 지도 + dovre B 씨앗 3–6, 219짝): W→L 22 / L→W 9 — dovre B CUTT 6/6 W→L, SPIKER 2/2, dovre A 3, heimaey 4, lofoten B 2, aland B 2, senja A 2, gotland A 1. 길목 지뢰도 r52–62로 늦어짐. 버린다.

### 4.4 왜 KT가 dovre B 집 지뢰를 못 놓나 (RUSHT s1 리플레이)

바탕은 코어의 `ring.cover` 알림 (25,28) r11 → (25,30) r29 → (25,27) r35 → (26,30) r39에 빌더 1이 r28·r34·r38·r42에 지뢰를 놓는다. KT는 (25,28) r28 하나 뒤 다음 알림이 r145에야 나온다. 알림 관문(`dec_line._k_cover_alerts`)은 재고 ≥ 하베스터 + 지뢰와 `econ.lambda` 관문이다. KT 습격자가 r35부터 적 반쪽에 가시를 짓기 시작해(바탕 r61–72) 그 라운드의 Ti가 습격으로 간다. 그래서 RUSHT 판 Ti 2,490 → 1,090, SPIKER s1·s2 W → L. 길이 짧아진 만큼 Ti 쓰임이 바뀐 것이다. 이 판에서 막힌 것은 길 찾기가 아니라 자원 배분이다.

### 4.5 안전

모든 팔 예외 0(`tb`), 시간 초과 0(`tle`). 가장 긴 턴: v75 5.8 ms, KT 8.8 ms(andoya B 거울 s1, 다시 돌리니 1.7 ms), KB 6.8 ms, KR 8.1 ms. `upload_lint` 0(KR·KB 폴더).

### 4.6 origin 합친 뒤 (`res_post.jsonl`)

origin `bb03247`(v135 등 76커밋)을 합친 코드로 다시 빌드(`mkup.py` v75 hash `2b754f4f8d6c3afc`, `upload_lint` 0, `params_lint` 위반 0): 꺼짐 = origin 머리(ORIG2) **5/5 같은 판**(heimaey A RUSHT W r537 4,560 · CUTT W r262 · 거울 W r259, dovre B RUSHT, lofoten B RUSHT). KT 효과는 그대로: clk85 dovre B spk1 72 → 35, arr1 180 → 58, 지뢰 r48 → r44; lofoten A·senja A 거울 L → W. 예외 0, 시간 초과 0.

## 5. 판정과 권고

- 결정 규칙(메인 2026-12-02): 서버에서 상위 팀에 10% 이하로 이기는 칸은 원형 봇(RUSHT/CUTT/SPIKER/SENTRY/거울) 새 패가 막지 않되 충실 인형이 이득을 보고 진짜 팀 인형이 새로 지지 않아야 하고, 이기는 칸은 새 패 0, heimaey A는 같은 판. 서버 칸 기록(v75+, `server_cells_v75.txt`; v75+ 판이 없는 지도는 v40+).
  - heimaey A·B: 새 패(heimaey A는 같은 판이어야 함, B는 TF 30–4 이기는 칸) → 끔.
  - samso B(TF 16–0), dovre A(TF 24–0), dovre B(TF 10–3), andoya A(Clankers·TF 26–28%): 이기는 칸에 새 패 → 끔. dovre B는 리뷰가 노린 칸이지만 SPIKER 2판 새 패(4.4).
  - aland B(지는 칸), fano B(지는 칸): 원형 새 패가 있고 그 지도 인형의 이득이 없음(aland 인형 없음, fano B 인형은 같은 판) → 끔.
  - lofoten A(서버 0–2), senja A(TF 1–28, Clankers 10–17): 원형 새 패 1·2, 이득은 거울뿐, 인형 없음 → 규칙상 "이득 미증명". **켜지 않는다.** 메인이 거울을 진짜 팀 대신으로 본다면 이 둘이 유일한 후보다(새 패: lofoten A SPIKER s2, senja A SENTRY s1·s2).
  - 나머지 칸(hallands·gotland·sognefjord·tjorn·samso A·senja B·lofoten B·andoya B·fano A·aland A): 새 패 0이지만 이득도 0(인형 같은 결과) → 켤 까닭이 없음.
- **켜려면(메인이 위 두 칸을 받아들일 때) 정확한 줄** — `bots/v15/mapcfg.py` 끝:
  ```
  MAPCFG["lofoten@1,1"] = dict(MAPCFG.get("lofoten@1,1", {}), **{"nav.known_terrain": True})
  MAPCFG["senja@18,3"] = dict(MAPCFG.get("senja@18,3", {}), **{"nav.known_terrain": True})
  ```
  (자리 A = 지도 파일의 코어 0. 이 줄 꼴은 `as_cfg`를 지난다: 스크래치 `cfgtest.py`로 dovre·sognefjord·heimaey@3,5에 얹어 `bad []` 확인.) 지도 전체(두 자리)에 켜는 꼴은 `MAPCFG["<지도>"] = dict(MAPCFG.get("<지도>", {}), **{"nav.known_terrain": True})`, 한 자리만 끄려면 `MAPCFG["<지도>@x,y"]`에 False.
- `nav.bump_wait`: 버림(이득 없음, 새 패만). 코드는 꺼진 채 남겨 둔다(지우는 것은 메인 정리 때).
- 리뷰의 다른 물음에 대한 답: 복도 지뢰는 길 찾기로 r38을 맞출 수 없다(r44가 최선). 시간을 맞추려면 `choke.mines` dovre B `from` 36을 당기는 별도 짓기가 필요하다 — 다만 빌더 3의 r36 전 일(집 짓기)과 맞바꾸는 일이라 이번 범위 밖.

## 6. 위험과 한계

- KT는 빌더의 모든 결정(탐험 목표, 설 칸, 컨베이어 길, 습격 목표)을 바꾼다. 한 칸에서도 판이 거의 다 갈린다(같은 판 0/40). 이득·손해가 길 자체보다 **Ti 쓰임의 이동**(일찍 닿은 습격자가 Ti를 먼저 씀)에서 온다(4.4).
- 서버 지도와 `maps/*.map26`이 다르면 본 칸이 판과 어긋나는 순간 바탕으로 물러난다(`kt_bad`). `kt_bad`에는 표시가 없어 로컬 판에서 0이었는지는 **미확인**이다(같은 `maps/*.map26`로 돌므로 어긋날 까닭은 없음). 서버 판과의 일치는 `mapid` 표시(v57)가 이미 확인해 온 지형 코드에 기댄다.
- 인형은 반응하지 않는다. 리뷰 판 인형은 r130까지 서버와 같고 끝은 다르다(바탕도 이김).
- 시드 1–2만 돈 칸(aland A, andoya A, fano, heimaey, samso, inari, oresund, varanger)은 표본이 작다(6짝).
