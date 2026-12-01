# v72 짓기: 경제 정전(blackout) — senja 벽 띠 틈 지뢰 (2026-11-30)

맡은 일(메인 세션): Clankers·Coreflood의 일꾼이 r11–75에 우리 코어 d2–8과 첫 하베스터·줄 곁에 가시를 놓아 우리 하베스터가 0–6으로 떨어지고 수백 라운드 그대로인 꼴(samso·senja·hallands, gotland B, fano·tjorn·lofoten)을 막는다. 올리지 않음. fano·tjorn·lofoten MAPCFG는 건드리지 않음(다른 짓기). 실험 폴더 `experiments/2026-11-30-v72-blackout/`.

**한 줄: 활성 봇 동작 변화 1 — senja 두 자리에서 벽 띠(y12–13)의 틈 4곳(x 0, 22, 23, 25) 두 줄에 지뢰를 두고 다시 놓음(자리 A 일꾼 1, 자리 B 일꾼 3). samso·gotland B는 시험했으나 TF 대리·CUTT·RUSHT에 새로 져서 넣지 않음. hallands는 끊는 칸이 없어 시험하지 않음.**

## 1. 해독 (서버 v46+, holdout 거름, `ops/cache/match_info*` 읽지 않음)

`blk.py MAPS ours|Merch [D] [RMAX]`: 공격자(Clankers·Coreflood)의 가시 칸, 가시를 지을 때 선 칸(build_action), 우리 코어 체비셰프 ≤ 8에 처음 들어온 칸(entry), 머문 칸(visit). 결과 `blk_ours.txt`, `blk_merch.txt`.

| 지도·자리(우리) | 판 | 들어온 칸(상위) | 첫 가시 |
|---|---|---|---|
| senja B (코어 (18,21)) | 8 (L6) | (22,13) 13, (25,13) 11, (23,13) 4 / 29 | (23,17) 13번, r49–58 |
| senja A (18,3) | 3 | (14,9) 5, (22,11) 5, (25,11) 4 | — |
| samso B (21,19) | 7 (L6) | (18,11) 18, (13,21) 4, (13,23) 4 / 34 | (19,20) 11번, r36 |
| samso A (3,5) | 6 (L4) | (8,13) 9, (11,5) 6 | r30–35 |
| hallands B (28,28) | 7 (L6) | (26,20)·(28,20)·(25,20) 4씩 | (20,25) 6번, r45 |
| gotland B (32,32) | 3 (L3) | (34,24) 5, (33,24) 2 | — |

- **끊는 칸**(`cuts.py`, 4방향·8방향(벽 사이 끼어들기 없음) BFS): senja는 벽 띠 y12–13이 x 0·22·23·25에서만 열림 → (0,13)(22,13)(23,13)(25,13)을 빼면 두 코어가 갈라짐. samso는 대각선 벽 양 끝의 3칸 틈(위 (15,0–2), 아래 (9,23–25))이 끊는 칸(벽 사이 대각선 끼어들기를 허용하면 안 갈라짐 — 엔진 규칙 미확인; 서버 들어온 칸은 끝 틈 경로와 맞음). gotland B는 삼각형의 두 통로. hallands는 끊는 칸 없음.
- **지뢰를 밟나**(`minefate.py`, `minefate_ours.txt`): 서버에서 우리 지뢰 553개 중 69개가 그들의 일꾼 밑에서 터짐, 지뢰 피해 사건 72(종류 불문). 즉 Clankers는 지뢰를 미리 찾아 치우기보다 밟는다. Merch 대 Clankers: 33번 밟힘, 피해 사건 180.

## 2. 대리 봇 고침: CLXB (`mk72.py`, 올리지 않음)

CLXT를 그대로 쓰면 senja·hallands에서 우리 원정대(센티넬)가 r94–250에 대리 코어를 부숴(`corehit.py`) 정전이 재현되지 않았다. 두 결함을 찾음:
1. CLXT의 포탑 답이 총(gunner)·맞센티넬인데 대리 컨트롤러가 그것을 막아 아무것도 짓지 않음 → `defense.anti_turret "spike"`, `defense.rush_ammo` 1e6, `sentinel_first` 끔(가시로 답함).
2. CLXT는 우리 코드라 숨은 지뢰를 `can_fire`로 찾아 세 번 쳐서 치운다(`minetrace.py`: senja B에서 우리 지뢰 10개를 모두 공격으로 치움, 밟힘 0). 서버의 Clankers는 밟는다(위) → `mines.detect` 끔.

그래도 원정대가 대리 코어를 부수므로 senja는 **원정대 끈 장치**(`strike.depart_volt` 1e6, `strike.finish`·`tl.plan` 끔, 양쪽 팔에 똑같이)로 정전을 잰다: 기준 V65 senja B 대 CLXB 2,960 Ti, r400 하베스터 1(서버 senja B와 같은 꼴). 근거: 서버 대 Clankers 15지도 중 9지도에서 우리 탄약이 r300까지 0(v69 문서) — 원정대가 서지 못한다.

## 3. 넣은 것

| 파일 | 내용 |
|---|---|
| `bots/v15/landmine.py` | `seat_opts`: land.mines 자리 항목의 셋째 원소 `{"n": k, "first": bool}`(그 자리의 지뢰 일꾼과 land.first). 일꾼 번호 검사는 자리 목록을 읽은 뒤(`b.lm_n`). |
| `bots/v15/race_sched.py` | `land_opt(ct, cfg)`: 내 자리의 (n, first). land.first 판정이 그것을 씀. |
| `bots/v15/core_unit.py`, `builder.py` | `land_first`·`lm_n`이 자리 옵션을 따름. |
| `bots/v15/params.py` | land.mines 설명에 자리 옵션. |
| `bots/v15/mapcfg.py` | senja: 자리 A (22,12)(23,12)(25,12)(22,13)(23,13)(25,13)(0,12)(0,13), 자리 B 같은 칸(y13 먼저) + `{"n": 3}`; `land.n` 1. 기존 choke.mines(B, TF 센티넬 칸)는 그대로. |

옵션 없는 목록(andoya·sognefjord·gotland)은 예전과 같은 수(아래 6절).

## 4. 시험 (`--tle 10`, 시드 1–2, 두 자리; `run72.py`, 셈 `../2026-11-30-v71-midmaps/agg.py`)

senja, 우리 승 / 판 (괄호 안 기준 V65; V65 상대 기준은 거울판이라 2/4로 셈):

| 상대 | 넣은 판 v72f (`res_fin.jsonl`) | 기준 (`res_s1.jsonl`) |
|---|---|---|
| CLXB | 4/4 | 4/4 |
| CLXT | 4/4 | 4/4 |
| CUTT | 4/4 | 3/4 (A s2 L) |
| RUSHT | 4/4 | 2/4 (A s1·s2 L) |
| TF 대리 tfx_senjaA·B | 4/4 | 4/4 |
| V65 | 4/4 | (2/4) |
| CLXB + 원정대 끈 장치 | **4/4: A 23.1–23.2k, B 17.5–20.7k, r400 하베스터 A 12, B 11–15** | 1/4: A 6.6k L·18.1k W, B 2.96k L ×2(r400 하베스터 1) |

- **켜졌나:** 모든 senja 판에서 `DL land.mines mine`(자리 A 9–11번, B 7–9번), 장치 판 첫 지뢰 r22 안팎(`res_a1`의 sjnv: 첫 r22). 
- **노린 숫자:** 장치 판 자리 B 모은 Ti 2,960 → 17,470–20,730, r400 하베스터 1 → 11–15. 지뢰가 그들의 일꾼을 죽였는지(`mine` 사건)는 이번에 세지 않음(미확인) — 숫자는 하베스터·Ti뿐.
- **자리 B 일꾼 고르기**(`res_s2.jsonl`): 일꾼 1(`res_s1` v72): RUSHT B 0/2(기준 2/2). 일꾼 2: CUTT·RUSHT·TF·V65 B 0/2씩. 일꾼 3: 다섯 상대 모두 2/2, 장치 판 17.5–20.7k. → 3.

## 5. 시험하고 뺀 것

| 팔 | 결과 | 판정 |
|---|---|---|
| samso 두 끝 틈 12칸, 일꾼 1, 두 자리(ss) | CLXB 3/4(기준 1/4), 장치 3/4 16–22k(기준 1/4); 그러나 RUSHT 0/4(2/4), CUTT 2/4(4/4), V65 0/4 | 뺌 |
| samso 일꾼 0 / 2 | CLXB 2/4 | 뺌 |
| samso 자리 B만, 일꾼 3(v72f) | CLXB B 2/2(0/2), CLXT +1, RUSHT +1; **TF 대리 B 0/2(기준 2/2)** | 뺌(TF에 새로 짐) |
| 같은 것 + land.keep 60 / 150 | TF 대리 B 0/2 그대로 | 뺌 |
| gotland B 통로 10칸(우리 정석 컨베이어 칸 뺌), 일꾼 1(자리 옵션) | CLXB B 40.2k(33.3k), CLXT B 32.5k L(25.4k L); **TF 대리 B 0/2(2/2), CUTT B 1/2(2/2)**, RUSHT B Ti 9.8–17.6k(32.0k) | 뺌 |
| gotland B 일꾼 1·3 + land.first | CLXB에 24.3–28.4k / 15.5–16.8k(일꾼 정석을 버린 값) | 뺌 |

## 6. 안전

- 이 짓기의 판 436개: Traceback 0, V3 errors 0, over10 0, 시간 초과 0.
- 같은 수 확인: 바꾼 코드(옵션 없는 목록)가 고치기 전(커밋 7ecda75)과 andoya·sognefjord 대 RUSHT·CUTT(8판, `res_s1`), gotland 대 CLXT·TFP(8판, `res_fin`), samso·hallands·fano·heimaey 대 RUSHT·CUTT(10판, `res_z.jsonl`)에서 승자·라운드·Ti까지 같음. 최종 폴더 senja 대 CLXB 2판도 v72f와 같음.
- `tools/upload_lint.py` v65·v69 0 문제, `tools/params_lint.py` 위반 0. 올림 폴더(`mkup.py OUT --src bots/v15`) v65 hash **ae0fd1f0d5e4c081**, v69 **b2faaec550f1ffa8**(42 파일). 합친 뒤(v70 fano·tjorn·lofoten 포함, 43 파일) v65 **09083eb206d669ea**, v69 **e02ab4fa8304deac**: senja 대 CLXB 2판은 v72f와 같고, fano·tjorn·lofoten 대 RUSHT·CUTT 6판은 합치기 전 그쪽 판(264675f)과 같음(`res_m.jsonl`); lint 0.

## 7. 서버에서 볼 서명(예측)

- 켜졌나: senja 두 자리에서 `DL land.mines mine` r20–40에 (22,13)(23,13)(25,13)…; 자리 B는 일꾼 3.
- 노린 숫자: senja B 대 Clankers·Coreflood에서 r400 우리 하베스터 ≥ 8(지금 0–4), 적 가시가 r300까지 우리 코어 d≤8에 ≤ 5(지금 2–17, 중앙 15), 지뢰 `mine` 사건 ≥ 1.
- 조건 밖: TF는 senja 틈을 가시·방벽으로 막고 발사대로 던진다(v71) — 던져 넘어오는 일꾼은 이 지뢰로 막지 못한다.

## 8. 남은 것

- samso·gotland B는 CLXB를 이기지만 TF 대리에 진다. 지뢰 일꾼이 먼 틈(11–19걸음)에 가 있는 동안 집이 비는 것이 원인으로 보임(가설, 확인하지 않음). 다음 후보: Clankers 서명(포탑 0 + r11–45 가시)을 본 뒤에만 지뢰를 시작하는 문.
- hallands는 끊는 칸이 없다. 머문 칸 지뢰(블록 밖 열린 들판)는 시험하지 않음.
- CLXB는 여전히 경제가 약하고 우리 원정대에 코어를 잃는다(장치로 우회). 시드 1–2뿐.

## 9. 명령 (레포 뿌리, SCR = 스크래치)

- 해독: `python3 -I experiments/2026-11-30-v72-blackout/blk.py senja,samso,hallands,gotland ours 8 300 [-g]`, `... Merch`, 지역 리플레이 `blk.py MAP rep:REPLAY:SEAT`; `minefate.py MAPS ours`; `cuts.py MAP 'x,y ...'`; `minetrace.py REPLAY TEAM RMAX 'x,y ...'`; `corehit.py REPLAY TEAM`.
- 폴더: `python3 -I experiments/2026-11-29-v37/mkup.py SCR/up0 7ecda75`(기준·상대), `mkup.py SCR/upN --src bots/v15`(넣은 판), TF 대리 `python3 -I experiments/2026-11-29-v64-close/mkproxy.py SCR/up0 SCR/up0/v65`, CLXB·팔 `python3 -I experiments/2026-11-30-v72-blackout/mk72.py SCR/up0 [ARM ...]`(팔 값 `cfg72.py`).
- 판: `python3 -I experiments/2026-11-30-v72-blackout/run72.py SCR/up0 SCR/rep jobs_fin.txt 4 > res_fin.jsonl`; 일감 `mkjobs.py ARM MAPS`.
