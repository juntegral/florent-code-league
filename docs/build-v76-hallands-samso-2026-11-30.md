# v76 짓기: hallands·samso 경제 정전 — 첫 하베스터 곁 공격 칸 지뢰 (2026-11-30)

맡은 일(메인 세션): 활성 V75(`bots/v15/main_v75.py` + MAPCFG)가 hallands(상위 7팀에 6–8)·samso(3–7)에서 Clankers·Coreflood에게 경제 정전으로 지는 것(우리 코어 d2–8·첫 줄 곁 가시 r11–75, 하베스터 수백 라운드 0)을 지도·자리별로 고친다. 올리지 않음. 실험 폴더 `experiments/2026-11-30-v76-hallands-samso/`.

**한 줄: 활성 봇 동작 변화 2 — (1) samso 두 자리에서 첫 하베스터 곁 공격 칸 지뢰(자리 A 일꾼 3, 11칸 + TF 센티넬 칸; 자리 B 일꾼 2, 9칸), (2) hallands 자리 A에서 같은 꼴 5칸(일꾼 2, r42부터). hallands 자리 B는 인형 셋을 모두 뒤집는 판을 찾았으나 RUSHT에 한 판 더 져서 넣지 않음.**

## 1. 해독 (서버 v46+, holdout 거름, `ops/cache/match_info*` 읽지 않음)

`dec76.py hallands,samso 8 150` → `dec_server.txt`(진 판 20). 판마다 우리 하베스터(놓인 라운드·칸·죽은 라운드·그때 곁의 적 가시), 우리 코어 d≤8의 적 가시(라운드·칸), 적 일꾼이 d≤8에 처음 선 칸.

| 지도·자리 | 우리 첫 하베스터 | 첫 공격(서버) |
|---|---|---|
| samso B (코어 (21,19)) | (18,16) r14, (16,14) r23, (17,16) r24, (15,15) r34–58 | Coreflood 4판: 가시 (17,17) r36(선 칸 (18,17)) → (17,16) r45에 죽음, 이어 (19,20) r71–73(선 칸 (18,20)). Clankers 2판: 선 칸 (18,13) → 가시 (18,14) r36–44 |
| samso A (3,5) | (7,9) r14, (10,10) r22, (8,9) r26, (9,11) r34, (10,3) r37–56 | Coreflood: 선 칸 (8,11) → 우리 볼티움 광석 (9,11)에 가시 r30(하베스터 전). Clankers: (9,2) r35, (9,4)·(10,4) r67–88(선 칸 (11,4)). TF: (8,10) r9(던짐), 코어 r199 |
| hallands B (28,28) | (21,25) r34, (25,21) r35, (17,25) r45, (25,17) r49 | Clankers 3판: 선 칸 (20,24) → 가시 (20,25) r45 → (21,25) r54에 죽음. Coreflood: (27,20) → (27,21) r48. Merch (24,21) r40. TF: 아래 |
| hallands A (1,1) | (5,9) r10, (9,5) r30, (13,5) r41, (5,13) r46 | Merch (5,8) r42, Clankers (9,3) r64, (5,3) r71 |

- **인형이 서버 판을 되풀이함:** clankers_hallands_B 인형 대 V75(`dec_local_v75.txt`)는 가시 (20,25) r45, (27,21) r82, (24,21) r90과 하베스터 죽음 r54·r83·r99까지 서버 fb8cbf17과 같다. V75 대 인형 결과(기준): clankers_hallands_A 0/2(Ti 320–900 대 3.2–3.5k), clankers_hallands_B 0/2(940 대 14,850), tf_hallands_B 0/2(코어 r236·r304), merch_hallands_A 1/2, clankers_samso_B 1/2.
- **TF hallands B 걷는 길**(tf_hallands_B 인형 해독, build_action 선 칸 → 목표): r40 (26,17) → 우리 광석 (25,17)에 방벽, r42 (26,18) → 가시 (26,19), r80 (26,24) → 가시 (27,24), r85 (24,23) → 센티넬 (24,24), r93 (28,22) → 센티넬 (28,23), r106 (30,26) → 센티넬 (29,26).
- CLXB(v72 대리)는 hallands에서 정전을 재현하지 못함: 원정대 끈 장치로도 V75가 11.6–16.3k로 4/4 이김. samso 자리 A는 재현(장치 판 V75 0.9–2.5k 대 14–19k).

## 2. 넣은 것

| 파일 | 내용 |
|---|---|
| `bots/v15/landmine.py` | 자리 옵션 `"from"`: 그 자리의 지뢰 일꾼이 그 라운드부터 시작(없으면 0 = 예전과 같음; `b.lm_from`). |
| `bots/v15/params.py` | land.mines 설명에 v76 `from`. |
| `bots/v15/mapcfg.py` | samso: 자리 A `((8,11),(9,4),(10,4),(11,4),(7,6),(5,8),(6,5),(8,1),(7,1),(9,1),(8,0))` 일꾼 3, 자리 B `((17,17),(18,13),(18,14),(18,21),(18,20),(19,20),(24,18),(20,17),(22,15))` 일꾼 2. hallands: 자리 A만 `((9,3),(6,13),(6,14),(4,12),(5,3))` 일꾼 2, from 42. |

칸 고르기: 1절의 공격 선 칸·가시 칸을 온 순서대로, 다른 자리의 칸은 지도 반 바퀴로 옮겨(hallands (30−x, 30−y), samso (25−x, 25−y)), **우리 줄이 기준 판 17판 중 5판 이상 쓴 칸은 뺌**(`lines76.py` → `ourlines.json`; 빠진 예: samso A (9,11)·(8,10), hallands A (5,2)·(9,8)). samso A의 (8,1)과 네 이웃은 TF 대리의 코어 치는 센티넬 칸(mkproxy SPOTS samso B). 지뢰는 터진 뒤 다시 놓는다(land.mines). 근거: 서버에서 Clankers는 지뢰를 밟는다(v72 `minefate.py`, 69개), 지뢰 40 = 일꾼 체력(R-MIN-06), 지뢰 칸에는 적이 짓지 못함(R-MIN-07).

## 3. 시험 (`--tle 10`, 두 자리; `run72.py` 꼴, 셈 `agg76.py`, 인형 `pup76.py`)

samso, 이김 / 판 (괄호 기준 V75; 시드 1–4, 인형 시드 1–2):

| 상대 | v76 (`res_fin`, `res_a8`) | V75 |
|---|---|---|
| CLXB | 6/8 | 4/8 |
| CLXB + 원정대 끈 장치 | **4/4, 20.7–23.1k, r200 하베스터 10–11** (시드 1–2) | 1/4, 0.9–15.7k |
| RUSHT | 6/8 (A 4/4, B 2/4) | 2/8 (A 1/4, B 1/4) |
| CUTT | 8/8 | 8/8 |
| TF 대리 tfx_samsoA·B | 8/8 (A 0/4 → 4/4) | 4/8 |
| V75 거울 | 8/8 (두 자리 모두 이김) | 4/8 (자리 A만 이김) |
| 인형 clankers_samso_A / _B / tf_samso_A | 2/2 / 2/2 / 2/2 | 2/2 / 1/2 / 2/2 |

hallands 자리 A (시드 1–6, 인형 시드 1–2):

| 상대 | v76 | V75 |
|---|---|---|
| CLXB / CUTT / RUSHT / V75 B | 24/24(같은 판 수) | 24/24 |
| CLXB + 장치 | 2/2, 15.4–17.5k | 2/2, 11.6–12.2k |
| 인형 clankers_hallands_A | **2/2, 7,260 대 410, 코어 r640** | 0/2 |
| 인형 merch_hallands_A | 1/2(시드 1 이김, 2 짐) | 1/2(시드 1 짐, 2 이김) |

- **켜졌나:** 모든 판에서 `DL land.mines mine`; samso A 첫 r13, B r8; hallands A r46–48. 지뢰가 적 일꾼을 죽인 사건(`mine`): clankers_samso_B 인형 (18,13) r43·r76, (24,18) r190; clankers_samso_A (10,4) r54; tf_samso_A (9,1) r61·r100·r162, (11,4) r132; clankers_hallands_A (9,3) r83·r268; CLXB 장치 판 samso B 9번, A 6번, hallands A 8번.
- **노린 숫자:** samso 장치 판 자리 A 모은 Ti 0.9–2.5k → 20.7k, 자리 B 9.0–15.7k → 22.2–23.1k. hallands A 인형 Ti 320–900 → 7,260.
- 최종 폴더(`mkup.py --src bots/v15`, v75 hash **3b98dd303200987e**, 46 파일; mapcfg 주석만 고친 뒤 **2db2f8baf3ffe56f**)는 고른 팔(samso sc32, hallands htA242)과 판 수·Ti·라운드까지 같음(`res_fin.jsonl`), hallands 자리 B는 V75와 같음.

## 4. 시험하고 뺀 것 (`cfg76.py` 팔 이름)

| 팔 | 결과 | 판정 |
|---|---|---|
| hr1·hr3: 첫 하베스터 네 개의 고리 전체 32칸 | 인형 5칸 모두 이김(V75 3/10)이나 V75·RUSHT·CUTT 대 0–2/4, r200 하베스터 1–4. 우리 줄 칸에 지뢰 → 줄 계획이 돌아감(hallands A (4,6)–(4,10) 줄과 (5,13) 하베스터를 못 지음) | 뺌 → 우리 줄 칸 빼기 |
| hcr·scr: chain.ring "mine" | hallands V75·RUSHT 0/4, samso CLXB 0/4 | 뺌 |
| sr1·sr3·sr1t: samso 고리 전체 | CLXB 0–3/4, 거울·RUSHT 손실 | 뺌 |
| hs1t·hs2t·hs3t: 작은 목록(r12–20부터) | 인형 전부 이김; hallands RUSHT·V75 새 손실(자리 B 일꾼 2가 (25,21) 하베스터 대신 지뢰 → RUSHT가 r46에 그 광석에 가시) | 뺌 → `from` |
| hs4t·hs5t | hallands 일꾼은 r453까지 넷뿐 — 지뢰 0 | 뺌 |
| ss2tA(samso A 일꾼 2) | V75 거울 A 0/2(기준 2/2) | 일꾼 3 |
| ss3t의 B(일꾼 3) | RUSHT B 0/2, V75 B 0/2 | 일꾼 2 |
| htA031·htA112(hallands A 일꾼 0 r31 / 일꾼 1 r12) | V75 A 0/2, RUSHT·CUTT·CLXB 손실 | 일꾼 2 r42 |
| **hallands B**: htB146(일꾼 1 r46, (20,24)(26,18)(26,17)(24,16)(20,25)) | CLXB B 2/2(0/2), CUTT 6/6, 인형 clankers·merch·tf_hallands_B 6/6(V75 2/6); **RUSHT B 3/6(V75 4/6)** | 뺌(RUSHT 한 판 더) |
| htB335·htB236·htB036·htB164·htB064·htB146k(keep 60)·htB146s/w/x·htB250·htB2k | 모두 RUSHT B 0–3/6 또는 CUTT·인형 손실(htB064: V75 거울 B 2/2 11.5k이나 RUSHT 1/6) | 뺌 |

- RUSHT는 우리 코드라 숨은 지뢰를 찾아 치운다(v72 2절) — RUSHT 판은 지뢰의 값(일꾼 시간·Ti)만 잰다. 서버의 Clankers는 밟는다. hallands B는 메인 세션이 판정할 후보로 남김: `MAPCFG["hallands"]["land.mines"]`에 `((28, 28), ((20, 24), (26, 18), (26, 17), (24, 16), (20, 25)), {"n": 1, "from": 46})`를 더하면 된다.

## 5. 안전

- 이 짓기의 판: 로컬 922판 + 인형 284판, Traceback 0, V3 errors 0, over10 0, 시간 초과 0, 인형 오류 0.
- 같은 수: 다른 13지도(aland … varanger) 대 RUSHT·CUTT 시드 1, 26쌍이 V75와 승자·라운드·Ti까지 같음(`res_fin.jsonl`). `landmine` 고친 뒤 V75 기준 40판도 고치기 전과 같음(`res_a4` 대 `res_base`; samso 장치 판 1판 Ti 15,670 → 15,310, 승자 같음 — 원정대 끈 장치 판의 시간 차로 봄, 추론).
- `tools/upload_lint.py` v75 0 문제, `tools/params_lint.py` 위반 0.

## 6. 서버에서 볼 서명(예측)

- 켜졌나: samso 자리 A `DL land.mines mine` r10–20 (8,11)(9,4)(10,4)…, 자리 B r5–15 (17,17)(18,13)(18,14)…; hallands 자리 A r42–50 (9,3)(6,13)…
- 노린 숫자: samso 대 Clankers·Coreflood 우리 r400 하베스터 ≥ 6(지금 0–2), 모은 Ti ≥ 5k(지금 360–580), 적 일꾼 `mine` 사건 ≥ 1. hallands 자리 A 대 Clankers r400 하베스터 ≥ 4(지금 0).
- 조건 밖: hallands 자리 B(서버 손실 6/7)는 그대로다. TF samso A는 던져 넣는 (8,10) r9 가시를 막지 못한다.

## 7. 명령 (레포 뿌리, S = 스크래치)

- 해독: `python3 -I experiments/2026-11-30-v76-hallands-samso/dec76.py hallands,samso 8 150`, 지역 판 `dec76.py rep:REPLAY:SEAT[,…] 8 150 0`; 우리 줄 칸 `lines76.py S/rep 200 > ourlines.json`.
- 폴더: `mkup.py S/up2 --src bots/v15`, CLXB `experiments/2026-11-30-v72-blackout/mk72.py S/up2`, TF 대리 `experiments/2026-11-29-v64-close/mkproxy.py S/up2 S/up2/v65`, 팔 `mk76.py S/up2 NAME …`(값 `cfg76.py NAME`).
- 판: `mkjobs76.py ARM [MAPS] [OPPS] > jobs.txt`, `experiments/2026-11-30-v72-blackout/run72.py S/up2 S/rep2 jobs.txt 4 > res.jsonl`; 인형 `experiments/2026-11-30-gauntlet/run.py S/up2 ARM S/g --maps hallands samso --seeds 1 2`; 셈 `agg76.py ARMS res_*.jsonl`, `pup76.py res_pup.jsonl BOTS`.
