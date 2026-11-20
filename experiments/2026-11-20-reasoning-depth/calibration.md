# 예측 보정 기록: 결과를 보기 전에 한 예측과 실제

작성 2026-11-20(UTC 01:40 기준의 레포 상태). 대상 레포 `/home/user/florent-code-league`. 표의 행과 집계는 `build.py`(이 파일과 같은 폴더)가 만든다. 파일에 그대로 찍히지 않은 수(판마다의 가시 사망, T6 명세대로의 셈, oresund 서버 결과)는 `recount.py` → `recount.txt`로 셌다.

**지킨 것.** 봉인 맵(sognefjord, aland, andoya, gotland, varanger)은 열지도 돌리지도 않았다. `top5_holdout` 묶음과 상위 다섯 상대의 lofoten·samso·inari 서버 판은 열지 않았다. 그 결과는 `docs/decisions.md:165`의 셈(0승 20패, inari 2승 8패)만 인용한다. `recount.py`는 `eco_top5`·`eco_mid4`의 oresund 판의 승패만 읽는다.

**판정 기준.** 적중 = 미리 적은 수·조건을 결과가 만족. 부분 = 여러 조건 중 일부만, 또는 명세와 다른 조건에서만 만족. 빗나감 = 핵심 조건이 깨짐. 결과가 아직 없는 예측은 집계에서 빼고 따로 센다(4절). 기준이 둘인 행은 엄격한 쪽으로 읽었다(예: T6은 명세대로 32판).

## 1. 예측과 결과

| id | 출처 | 예측(수) | 결과 | 결과 출처 | 판정 | 빗나간 추론의 종류 | 잡았을 단계 |
|---|---|---|---|---|---|---|---|
| S1 | `docs/strategy-v2.md:28, :206` | 묶음 사격(센티넬 6문)을 라운드 60–110에, 상위 팀의 첫 코어 타격보다 먼저 한다 | 로컬 무저항 상대에게도 코어 파괴 95–264(중앙 147). 서버 상위 다섯과의 전투 27패에서 사격이 상대 코어를 한 번도 치지 못함 | `experiments/2026-11-19-v3-local/gates.txt:4; docs/strategy-v4.md:74-78` | 빗나감 | 상호작용 무시(상대 가시가 볼티움·Ti 사슬을 끊음) + 검증 안 한 가정(돈 모형) | 말로 하는 반박(반대 근거가 이미 strategy-v2.md:471에 있음) → 보류 시험 |
| S2 | `docs/strategy-v2.md:417 (T4)` | 무저항 상대 코어 파괴: 볼티움 가까운 맵 ≤ 90, 먼 맵 ≤ 150 [모형] | 가까운 5맵 10판 95–159, 먼 3맵 6판 169–264. 16판 가운데 기준을 넘긴 판 0 | `experiments/2026-11-19-v3-local/gates.txt:6-21` | 빗나감 | 틀린 인과 모형(산수가 Ti 관문·이동을 빠뜨림, strategy-v4.md:82) | 반사실 실험(값싼 로컬 한 판) |
| S3 | `docs/strategy-v2.md:416 (T3), :385` | 경제 맵: oresund ≥ 25,080, inari ≥ 75,190, 두 자리 모두 | v2: oresund 24,920–24,940, inari 71,180–71,470 | `experiments/2026-11-19-v2a-local/gates.txt:7-8` | 빗나감 | 검증 안 한 가정(오프라인 계획 = 상위 팀 기보) | 반사실 실험(결정적 로컬 판; 실제로 서버 전에 잡혔다) |
| S4 | `docs/strategy-v2.md:414 (T1)` | v2: 예외 0, 끊긴 턴 0, 턴 최대 CPU < 5 ms | 40판 실패 0, 최대 3,392 µs, 5 ms 이상 0 | `experiments/2026-11-19-v2a-local/gates.txt:1-2, :51-52` | 적중 | – | – |
| S5 | `docs/strategy-v2.md:414 (T1을 v3에)` | v3 턴 최대 CPU < 5 ms | 병렬 부하에서 최대 6,857 µs(5 ms 이상 2턴). 혼자 3,038 µs, 서버 최대 1,851 µs | `experiments/2026-11-19-v3-local/gates.txt:99-100; cpu_solo.txt; experiments/2026-11-19-v3-server/cpu.txt` | 부분 | 기타(측정 환경: 병렬 부하) | 반사실 실험(혼자 돌리기) |
| S6 | `docs/strategy-v2.md:415 (T2)` | 지뢰 상대에게 지뢰에 죽은 빌더 0 | v2 8판 0(v1 39) | `experiments/2026-11-19-v2a-local/gates.txt:3-5` | 적중 | – | – |
| S7 | `docs/strategy-v2.md:419 (T6), :217` | 시험 봇 32판씩: 이른 센티넬에게 코어를 잃는 판 0, 가시+지뢰에게 지뢰로 잃는 빌더 0 | v3 관문은 seed 1의 16판만 돌려 0. 명세대로 seed 1–2 32판이면 코어 상실 1(tjorn B s2, r112), spike_mine에 지뢰 사망 2 | `experiments/2026-11-19-v3-local/gates.txt:39; scratchpad depth/recount.txt` | 빗나감 | 표본 안(명세의 절반만 돌림) | 보류 시험(seed 2) |
| S8 | `docs/strategy-v2.md:432 (G2-a)` | 상위 10팀 중 5팀 이상에게 묶음 승(14판 중 8승) + oresund 5판 모두 ≥ 25,070 | v3: 상위 다섯 팀별 0–7 ~ 2–5(묶음 승 0팀). oresund 24,920/24,940로 WER·Merch·Cookie에 짐 | `docs/strategy-v4.md:19, :114` | 빗나감 | 상호작용 무시(S1과 같은 원인) | 말로 하는 반박 → 보류 시험 |
| S9 | `docs/strategy-v2.md:433 (G2-b)` | 상위 다섯 중 3팀 이상에게 묶음 승 | 0팀(v3 두 번 합쳐 11승 59패) | `docs/decisions.md:110` | 빗나감 | 상호작용 무시(S1) | 말로 하는 반박 → 보류 시험 |
| S10 | `docs/strategy-v2.md:212` | WER: 라운드 60–90 묶음 사격, 볼티움 140으로 끝 | v3 대 WER 1–6(이긴 판은 tjorn). 진 전투 판에서 사격 0회 | `docs/strategy-v4.md:19, :33-38` | 빗나감 | 상호작용 무시(가시 r12–46이 사슬을 끊음) | 말로 하는 반박 |
| S11 | `docs/strategy-v2.md:213` | Merch: 6문이 고쳐도 15라운드에 끝, 가시가 잡기 전 | v3 대 Merch 1–6(senja만 승) | `docs/strategy-v4.md:19, :39-44` | 빗나감 | 상호작용 무시(고리 가시가 입구를 끊음, 수명 중앙 872) | 말로 하는 반박 |
| S12 | `docs/strategy-v2.md:214` | Cookie: 6문을 4라운드 안에 지어 거너보다 먼저 끝 | v3 대 Cookie 0–7 | `docs/strategy-v4.md:19, :45-51` | 빗나감 | 상호작용 무시(Ti 부족으로 GO에서 멈춤) | 말로 하는 반박 |
| S13 | `docs/strategy-v2.md:215` | ADuck: 묶음 사격이 먼저 닿는다, 경제 맵은 그냥 이긴다 | 전투 0–6, oresund는 v2·v3 모두 이김 | `docs/strategy-v4.md:19, :52-57; experiments/2026-11-19-v2a-server/compare_top5.txt:7` | 부분 | 상호작용 무시(전투 쪽) | 말로 하는 반박 |
| S14 | `docs/strategy-v2.md:216` | O(1): 같다, 경제 맵은 그냥 이긴다 | 전투 1–5(senja 승), oresund 이김 | `docs/strategy-v4.md:19, :58-62; experiments/2026-11-19-v2a-server/compare_top5.txt:28` | 부분 | 상호작용 무시(전투 쪽) | 말로 하는 반박 |
| S15 | `docs/strategy-v2.md:26, :185` | 경제 맵 수단: 하베스터를 매 라운드 헐고 다시 짓기 | 그대로 하면 r39쯤 Ti 고갈, 모은 양 2,100 < 그냥 둔 하베스터 2,500 | `experiments/2026-11-19-rules-replication/verdicts.json F7 (partly)` | 빗나감 | 상호작용 무시(비용 배율·자기 출력 라운드) | 반사실 실험(탐침) |
| S16 | `docs/strategy-v2.md:48, :186` | 넓은 구덩이 맵은 전투가 없다 | 센티넬은 폭 4 구덩이 너머를 쏘아 방벽을 깼다. game_mode 1은 사격을 막지 않음 | `verdicts.json F1 (partly); docs/strategy-v2.md:16` | 빗나감 | 틀린 인과 모형(관측 "아무도 안 쏜다"를 규칙으로) | 반사실 실험(탐침) |
| S17 | `docs/strategy-v2.md:25, :140, :470` | 숨은 지뢰는 can_fire로 보이고 서버도 같다 | 로컬 탐침 confirmed. 서버 v3 대 상위 다섯: 걸어서 밟은 지뢰 사망 WER 1, Cookie·AD 0(Merch 8은 발사대가 던짐) | `verdicts.json F6; docs/strategy-v4.md:122` | 적중 | – | – |
| D1 | `docs/decisions.md:16` | 상대 컨베이어가 우리 하베스터 출력의 절반을 가져간다(추정) | 절반은 받는 이웃이 정확히 둘일 때만. 일반은 1/(받는 이웃 수) | `verdicts.json F5 (partly)` | 부분 | 검증 안 한 가정(한 판 산술의 일반화) | 반사실 실험(탐침) |
| D2 | `docs/decisions.md:15` | G1: v1이 확인용 개발 맵 10개 60판에서 패 2 이하 | 55–5, 52–8, 57–3 | `docs/decisions.md:15; experiments/2026-11-19-v1/g1.txt` | 빗나감 | 기타(원인 미확인, 패가 gen_mx_10x10 한 맵에 몰림) | 보류 시험(관문 자체가 잡음) |
| D3 | `docs/decisions.md:45` | 단계 A만으로도 oresund 같은 경제 맵 판을 딸 수 있다 | v2 서버 oresund: AD·O(1)에게 이김(v1은 0), WER·Merch·Cookie에 짐 | `experiments/2026-11-19-v2a-server/compare_top5.txt:7, :28; docs/decisions.md:68` | 적중 | – | – |
| D4 | `docs/decisions.md:51, :58-63` | v2 단계 A를 K10으로 활성화(통과를 기대): 전체 dm > 2 SE | dm +0.003(SE 0.021) → 실패, v1로 되돌림 | `docs/decisions.md:70-74` | 빗나감 | 검증 안 한 가정(약한 로컬 풀의 통과가 서버로 옮겨짐; decisions.md:34가 이미 경고) | 보류 시험(실제 상대) — 앞서 말로 하는 반박 |
| D5 | `docs/decisions.md:92` | v3 K10 top5: dm > 2 SE, dd ≥ 0, 확실히 나빠진 상대 없음 | dm +0.1028(SE 0.0481), dd +0.129 → 통과 | `experiments/2026-11-19-v3-server/compare_top5.txt` | 적중 | – | – |
| D6 | `docs/decisions.md:93` | v3 K10 mid4: dd ≥ 0, 확실히 나빠진 상대 없음 | dd +0.107 → 통과 | `experiments/2026-11-19-v3-server/compare_mid4.txt` | 적중 | – | – |
| D7 | `docs/decisions.md:95` | v3 서버 시간 끊김 0 | 63판 최대 1,851 µs, 끊김 0 | `experiments/2026-11-19-v3-server/cpu.txt` | 적중 | – | – |
| D8 | `docs/decisions.md:96, :108` | v3 되풀이 확인: 두 번 평균 dd ≥ 0 | dd +0.127(SE 0.042), 부호 검정 p 0.0065 | `experiments/2026-11-19-v3-server/compare_all_repeat.txt` | 적중 | – | – |
| D9 | `docs/strategy-v4.md:114` | oresund는 결정적이다: WER·Merch·Cookie는 늘 25,070(그래서 v3는 그들에게 늘 진다) | eco_top5 v3 두 번: WER·Merch·Cookie 6판 모두 짐, AD·O(1) 4판 모두 이김 | `scratchpad depth/recount.txt` | 적중 | – | – |
| L1 | `loop/proposals/001.md:5` | retake: 큰 맵에서 모은 Ti가 늘고 판정이 뒤집히는 맵이 는다 | 고르기 맵 평균 0.000, 양 1·음 1 → 기각 | `loop/ledger.jsonl:6` | 빗나감 | 기타(측정 해상도: 승패 쌍 차이가 닮은 봇의 차이를 못 봄, decisions.md:31) | 말로 하는 반박(측정이 비교가 되는가) |
| L2 | `loop/proposals/002.md:5` | v2 단계 A가 챔피언 v1보다 낫다 | 반복 002 통과(새 맵 m +0.0815, SE 0.0191) | `loop/ledger.jsonl:8` | 적중 | – | – |
| L3 | `loop/proposals/003.md:5` | v3가 전투 맵에서 코어 파괴로 이기고, 경제 맵에서는 자리가 승패를 정한다 | 반복 003 통과(m +0.317). inari는 자리 B가 이김(4판) | `loop/ledger.jsonl:10; experiments/2026-11-19-v3-local/gates.txt:94-97` | 적중 | – | – |
| L4 | `loop/proposals/004.md:6` | C3: 가시에 죽는 빌더가 줄어 경제가 덜 끊긴다 | 가시 사망 157 → 32(적중). r200 Ti는 높음 23·낮음 31, 고르기 m −0.0141로 기각(빗나감) | `experiments/2026-11-20-v4c-local/gates.txt:21-23; loop/ledger.jsonl:12` | 부분 | 상호작용 무시(금지 집합이 광석을 닫음). 반대 증거는 제안을 쓸 때 이미 gates.txt에 있었다 | 말로 하는 반박(손에 든 결과 읽기) |
| V1 | `docs/strategy-v4.md:143` | C1: oresund Ti ≥ 25,090, 두 자리 | v4a 25,010, v4b 25,080(관찰된 최고 수순을 그대로 재생) | `experiments/2026-11-20-v4a-local/gates.txt:2; experiments/2026-11-20-v4b-local/gates.txt:2` | 빗나감 | 검증 안 한 가정(기제 없이 관찰 최고치 위로 문턱) | 말로 하는 반박(최고 수순의 천장) |
| V2 | `docs/strategy-v4.md:144` | C1: 8번째 하베스터 ≤ r27 | v4a r30(두 자리) | `experiments/2026-11-20-v4a-local/eco_stats.txt:2-4` | 빗나감 | 틀린 인과 모형(자리 B 지연 원인 미해명, strategy-v4.md:138) | 눈으로 확인(라운드별 기보 대조, v4b가 한 일) |
| V3 | `docs/strategy-v4.md:144` | C1: 빌더 1명 ≤ r30 | v4a r55 | `experiments/2026-11-20-v4a-local/eco_stats.txt:2-4` | 빗나감 | 틀린 인과 모형(V2와 같음) | 눈으로 확인 |
| V4 | `docs/strategy-v4.md:145` | C1: r260–999 펄스 쉰 라운드 ≤ 1 | v4a 4·5 | `experiments/2026-11-20-v4a-local/eco_stats.txt:2-4` | 빗나감 | 틀린 인과 모형(끝판 중단 조건) | 눈으로 확인 |
| V5 | `docs/strategy-v4.md:146` | C1: r999 하베스터 ≥ 10 | v4a 9·8, v4b 10 | `eco_stats.txt:2-4; experiments/2026-11-20-v4b-local/curve_check.txt:4-6` | 부분 | 틀린 인과 모형(v4a) | 눈으로 확인 |
| V6 | `docs/strategy-v4.md:146` | C1: r999 남은 Ti ≤ 30 | v4a 142·180, v4b 61 | `같은 곳` | 빗나감 | 검증 안 한 가정(문턱을 관찰값 64·103보다 낮게 잡음) | 말로 하는 반박 |
| V7 | `docs/strategy-v4.md:147` | C1 퇴보 금지: 전투 맵 결과가 v3와 같다 | v4a·v4b 모두 32판 같음 | `v4a gates.txt:9; v4b gates.txt:9` | 적중 | – | – |
| V8 | `docs/strategy-v4.md:148` | C1 퇴보 금지: inari Ti가 떨어지지 않는다 | v4a·v4b 71,560–71,770(v3 71,130–71,470) | `v4a gates.txt:5-7; v4b gates.txt:5-7` | 적중 | – | – |
| V9 | `docs/strategy-v4.md:208` | C3: 적 가시 사거리 안 리스폰 0 | v4c 0(v3 92) | `experiments/2026-11-20-v4c-local/gates.txt:24` | 적중 | – | – |
| V10 | `docs/strategy-v4.md:209` | C3: 한 판에 가시에 죽은 빌더 ≤ 3 | 160판 중 158판 충족, 최대 19(lofoten 꼬리) | `scratchpad depth/recount.txt` | 부분 | 기타(원인 미확인) | 반사실 실험 |
| V11 | `docs/strategy-v4.md:211 (승패)` | C3: 루프 상대 모두에게 퇴보 없음 | 143/160 = 143/160, 뒤집힌 판 0 | `experiments/2026-11-20-v4c-local/gates.txt:21-22` | 적중 | – | – |
| V12 | `docs/strategy-v4.md:211 (Ti)` | C3: 경제를 잃는 맵에서 Ti 수집이 v3보다 낮지 않다 | r200 Ti fano 525 대 810, tjorn 640 대 760 | `experiments/2026-11-20-v4c-local/gates.txt:55-61` | 빗나감 | 상호작용 무시(금지 집합이 광석을 닫음 10%·9%) | 반사실 실험(c3only, 실제로 잡음) |
| V13 | `docs/strategy-v4.md:212` | C3: CPU 로컬 < 5 ms | 혼자 최대 4,335 µs | `experiments/2026-11-20-v4c-local/record.json d_cpu_solo` | 적중 | – | – |
| V14 | `docs/strategy-v4.md:290` | C6: HP가 안 주는 표적 하나에 공격 ≤ 6 | 고치는 위협 봇 상대 최대 3/칸(단, 고친 표적이 생긴 적 0: 조건이 거의 안 일어남) | `experiments/2026-11-20-v4c-local/gates.txt:81, :83` | 적중 | – | – |
| V15 | `docs/strategy-v4.md:291` | C6: 지뢰 칸 하나에 공격 ≤ 6 | 피한 지뢰 칸 0, 최대 3/칸 | `gates.txt:79-83` | 적중 | – | – |
| V16 | `docs/strategy-v4.md:293` | C6: 루프 상대에게 퇴보 없음 | c6only 143/160 = v3, r200 Ti 같음 158/160 | `gates.txt:44-45` | 적중 | – | – |

## 2. 적중률

- 판정한 예측 46개: 적중 19, 부분 7, 빗나감 20.
- 적중률 19/46 = 41.3% (부분을 0.5로: 48.9%).

주장의 종류별:

| 종류 | 개수 | 적중 | 부분 | 빗나감 | 적중률 |
|---|---|---|---|---|---|
| 안전·비회귀 관문(예외, CPU, 같은 결과, 퇴보 없음) | 13 | 11 | 1 | 1 | 85% |
| 재현성·결정성 | 1 | 1 | 0 | 0 | 100% |
| 챔피언 대비 상대 개선(루프) | 4 | 2 | 1 | 1 | 50% |
| 규칙·기제를 관측에서 일반화 | 4 | 1 | 1 | 2 | 25% |
| 강한 상대에 대한 승패·관문 | 12 | 4 | 2 | 6 | 33% |
| 수치 목표(라운드, Ti, 지표 문턱) | 12 | 0 | 2 | 10 | 0% |

## 3. 빗나감·부분의 원인과 잡았을 단계

| 추론 오류의 종류 | 빗나감 | 부분 |
|---|---|---|
| 상호작용 무시 | 8 | 3 |
| 틀린 인과 모형 | 5 | 1 |
| 검증 안 한 가정 | 4 | 1 |
| 기타 | 2 | 2 |
| 표본 안 | 1 | 0 |

| 잡았을 단계(가장 먼저·싸게) | 빗나감 | 부분 |
|---|---|---|
| 말로 하는 반박 | 9 | 3 |
| 반사실 실험 | 5 | 3 |
| 눈으로 확인 | 3 | 1 |
| 보류 시험 | 3 | 0 |

## 4. 결과가 아직 없는 예측(집계에서 뺌)

| 출처 | 내용 | 개수 | 왜 미판정 |
|---|---|---|---|
| `docs/strategy-v2.md:418` (T5) | v3 대 v1, 전투 맵 8개 32판에서 30승 이상 | 1 | 명세의 판을 돌린 기록이 없다. 대리 결과는 반복 003 건틀릿(맵 은행 15맵에서 v3 전승, `loop/ledger.jsonl:10`)뿐이다 |
| `docs/strategy-v2.md:344` | 발사대 개막은 이득이 없다(가설) | 1 | 시험하지 않음 |
| `docs/decisions.md:132-140` | v4b의 `eco_top5`·`eco_mid4` 통과 조건 셋 | 1 | v4(판 4)의 `eco_top5`가 01:35에 나갔고 결과는 아직 캐시에 없다(`ops/challenges.jsonl` 마지막 두 줄, `recount.txt`의 "no cache") |
| `docs/strategy-v4.md:149, :178-182, :214-217, :238-240, :273-277, :295-297` | C1–C6의 서버 예측(C1 1, C2 5, C3 4, C4 3, C5 5, C6 3) | 21 | v4 변형의 서버 판이 아직 없다. `:21`의 "①은 거의 확실한 +3"과 `:322`의 "상위 다섯 8–27"은 C1의 같은 예측이라 따로 세지 않았다 |
| `docs/strategy-v4.md:173-176, :233-236, :267-271` | C2·C4·C5의 로컬 시험(4 + 4 + 5) | 13 | 구현 전 |
| `docs/strategy-v4.md:210, :292` | C3 "나중에 죽은 건물에 낸 Ti 절반 아래", C6 "빌더 공격 Ti ≤ 지출 10%" | 2 | v4c 관문이 이 지표를 재지 않았다 |
| 합계 | | 39 | |

## 5. 적어 두지 않은 전제가 깨진 경우(집계에서 뺌)

미리 수로 적은 예측은 아니지만 결정이 기댄 전제이고, 결과가 그것을 깼다.

| 전제 | 결정 | 깬 결과 | 종류 | 잡았을 단계 |
|---|---|---|---|---|
| 맵은 30×30 이하(규칙 문서) | v1의 좌표 5비트 | inari 44×24에서 일꾼이 모두 막힘(`docs/decisions.md:23-26`) | 검증 안 한 가정 | 보류 시험(풀 맵, 실제로 잡음) |
| 로컬 엔진이 받는 봇은 업로드 검사도 받는다 | v1 제출 | 업로드 거절 "main.py must define a Player class"(`docs/decisions.md:35`) | 검증 안 한 가정 | 반사실 실험(업로드 검사 흉내) |
| v3가 일곱 맵에서 거둔 진전(11–59, 이전 1–69)은 다른 전투 맵에도 선다 | v3 활성 유지, v4를 그 일곱 맵의 해부로 고름 | 해부하지 않은 lofoten·samso에서 상위 다섯에게 0승 20패(`docs/decisions.md:165`) | 표본 안 | 보류 시험(이미 설계됨: `top5_holdout`) |
| 반복 004 기각의 설명 "C3의 광석 비용 때문" | `docs/decisions.md:145`의 첫 판정문 | 기각은 은행 맵 b108의 한 판이 갈랐고 나머지 14맵은 0이나 작은 양(`docs/decisions.md:146`) | 잡음을 신호로 | 말로 하는 반박(맵별 쌍 읽기) |

## 6. 읽은 것

**어떤 주장이 틀리나.**
- 안전·비회귀 관문(예외 없음, CPU, "다른 맵에서 결과가 같다", "퇴보 없음")은 거의 맞는다(2절 표). 이 주장은 바꾼 코드의 범위로 정해지고, 상대의 반응에 기대지 않는다.
- 수치 목표(라운드 r60–110, 코어 파괴 ≤ 90, oresund ≥ 25,080·25,090, 8번째 하베스터 ≤ r27, 남은 Ti ≤ 30 등)는 적중이 0이다. 대부분 [모형] 산수나 관찰된 최고치에서 끌어낸 문턱이었다. 맞힌 방향(나아짐)은 있어도 미리 적은 수에 닿지 않았다.
- 강한 상대에 대한 승패 예측은 상대 반응이 들어가는 곳에서 틀렸다. strategy-v2의 팀별 표(S10–S14)는 전투 부분이 모두 빗나갔고 경제 맵 부분만 맞았다. 서버 K10 관문(D5, D6, D8)과 D3은 맞았는데, 모두 "v1보다 낫다"·"경제 맵 판을 딸 수 있다"는 약한 주장이었다.
- 관찰을 규칙으로 일반화한 주장(구덩이 맵에는 전투가 없다, 매 라운드 헐고 짓기, 컨베이어 절반)은 4개 가운데 직접 탐침한 숨은 지뢰만 맞았다.

**어느 단계가 잡았을까.**
- 말로 하는 반박이 가장 많은 빗나감을 먼저 잡을 수 있었다(3절 표). 대표가 S1·S8–S12다. strategy-v2는 반대 근거를 스스로 적었다(`docs/strategy-v2.md:471`: Cookie 거너, Merch 가시, 모이는 동안 들킴; `:24`: 상위 팀은 앞가시로 상대 경제를 부순다). 그런데 계획은 "우리 볼티움 사슬이 r60까지 산다"를 상대의 수에 넣어 보지 않았다. 서버 결과는 바로 그 꼴(가시가 사슬을 끊음, `docs/strategy-v4.md:68`)이었다.
- 반사실 실험(값싼 로컬 판, 규칙 탐침)은 모형 산수와 규칙 일반화의 빗나감을 서버 전에 잡았다(S2, S3, S15, S16, D1, V12). S3은 로컬 관문이 서버 전에 25,080 미달을 보였는데도 서버 관문 G2-a의 문턱으로 그대로 남았다.
- 보류 시험은 "표본 안" 오류를 잡는다: T6을 seed 1만 돌린 것(S7), 일곱 맵의 v3 진전(5절). `top5_holdout`은 이 교훈이 이미 들어간 설계다.
- 눈으로 확인(라운드별 기보 대조)은 v4a의 oresund 개막·끝판 지표(V2–V5)를 잡았다. v4b가 그 방법으로 Coreflood의 곡선을 라운드마다 맞췄다(`experiments/2026-11-20-v4b-local/curve_check.txt`).

**한계.** "잡았을 단계"는 기록을 보고 붙인 판단이다(추론). 행 하나에 오류 종류를 하나만 붙였고 S1처럼 둘이 섞인 행은 앞의 것으로 셌다. 예측의 단위(한 행에 조건 몇 개)를 내가 나눴으므로 적중률은 나누는 법에 따라 바뀐다.
