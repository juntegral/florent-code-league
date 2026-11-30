# v68 짓기: fano·tjorn·lofoten 지도별 덮어쓰기 (2026-11-30)

목표(메인 세션 지시): 상위 7팀 상대 서버 판(v46–49) fano 0–12, tjorn 2–14, lofoten 2–11을 해독하고, 지도에만 맞는 덮어쓰기(`bots/v15/mapcfg.py`)로 고친다. 올리지 않음. andoya·sognefjord 항목은 건드리지 않음.

## 1. 해독: 누가, 어떻게 (`experiments/2026-11-30-v68-ftl/losses.py`, `timeline.py`)

`ops/scoreboard_rows.jsonl`의 v46–49 판, `tools/replay/holdout.py`로 거름(걸린 판 0), 같은 판의 되풀이(같은 상대·자리·라운드·첫 코어 피해)는 하나로 셈. `ops/cache/match_info*`는 읽지 않음.

| 지도 | 진 판 | 어떻게 |
|---|---|---|
| fano | Clankers 8 (두 자리), TF 3 (우리 B), Fable 1 | Clankers: Ti 경주. 우리 Ti(1000라운드) 0–50, Clankers 10,890–13,230. TF: 코어 r118 |
| tjorn | Clankers 6, TF 5 (우리 B), Fable A·O(1) A 코어, Merch B Ti | Clankers: 우리 Ti r500까지 0, Clankers 11,270–11,740. TF: 코어 r434–453 |
| lofoten | Clankers 6, TF 4 (우리 B 코어 r232), TF A 1 (Ti) | Clankers: 우리 Ti 170–3,390, Clankers 12,510–26,360 |

- **Clankers(20판, 모두 Ti 경주)**: 처음 60라운드에 하베스터와 줄을 짓고, r11–45에 일꾼을 우리 쪽으로 보내 **우리 첫 하베스터·줄 바로 곁에 가시**를 세운다(fano 우리 B: (8,10) r14, (10,9) r16, (11,8)·(7,8) r25 → 우리 하베스터 (9,8) r25, 줄 전부 r75까지 잃음; tjorn: (9,16) r11·(11,16) r16, 우리 하베스터 칸 (8,16)·(9,15)·(12,15) 곁; lofoten: (24,21) r45, (22,21)). 그 뒤 우리 쪽 광석까지 가져감(fano B: (1,8) r45, (4,10) r56). Clankers를 이긴 상위 판은 모두 코어 파괴뿐이다(map-plans `games_index.jsonl`: fano Pantheon 1·TF 1, tjorn TF 4·Merch 2; Ti로 이긴 판 0).
- **TF(12판, 모두 우리 자리 B, 판이 매번 똑같음)**: 센티넬을 칸을 바꿔 가며 세운다. fano (8,9) r9 → (11,6) r20 → (15,7) r47 → (13,11) r64 → (14,15) r80 → (11,15) r96 → (7,12) r115, 코어 r117. 우리는 가시로 앞의 넷을 죽였지만 **Ti를 하나도 캐지 못했다**(r59 수집 0, 하베스터 0) — TF의 (11,6)·(15,7)은 우리 Ti 광석 (11,5)·(14,7)의 곁이다. tjorn: (14,10) r9(던짐) → r68에 우리가 죽임 → (18,8) r95 → (21,9) r134(끝까지 못 죽임, 코어 피해 160번) → (17,8) r301. 우리 Ti 수집 r226까지 0. lofoten: (23,22) 센티넬과 (22,21) 가시(우리 Ti 광석 곁) r196, 코어 r232.
- 공통: 세 지도 모두 **우리 경제가 0에 가깝다**. fano·tjorn에서 우리 첫 하베스터는 볼티움 칸이었다(fano B (9,8), tjorn B (12,15); `volt.first` 켜짐).

## 2. 시험 상대 TFX 넓힘 (`tfx68_main.py`, `mkproxy68.py`, 패치 기록 `patch_tfx.py`)

v64 TFX(바탕 V65)에 SL을 더함: 센티넬이 죽거나 칸이 막히면 위 서버 순서의 다음 칸으로 간다(방향은 우리 코어에 닿는 첫 방향). 한 자리만 본 지도는 대칭으로 다른 자리를 만듦. lofoten 칸을 더함. 지역 재현: fano 우리 B 대 TFX는 서버처럼 짐(r213, 우리 Ti 30, r106 하베스터 0). tjorn·lofoten B는 TFX를 이김(걸어서 오므로 TF보다 늦다; v64와 같은 한계).

## 3. 시험 (`res_s1.jsonl`, `res_r2.jsonl`, `res_r3.jsonl`; 두 자리, seed 1–2; 셈 `tally.py`)

팔: vt = `volt.first` 끔(Ti 먼저), op = Clankers 오프닝(`race.sched` + 상한 14 + `race.adopt`), vo = op+vt, rg = `chain.ring` "mine"(첫 하베스터의 8칸 둘레에 지뢰; 지뢰 칸에 적은 가시를 못 지음, R-MIN-07) + `lam.gate` ("pulse","raid"), vr = rg+vt. 아래 이김/판(기준 V65는 같은 상대 대 V65).

| 지도 | 팔 | vs V65 | vs TFX | vs RUSHT | vs CUTT | 평균 Ti (vs V65) | 판정 |
|---|---|---|---|---|---|---|---|
| fano | 기준 | 2/4 | 1/4 | 2/4 | 1/4 | 1,030 | |
| fano | **vt** | **4/4** | 0/4 | **4/4** | **2/4** | 1,482 | **넣음** (+5 −1) |
| fano | rg / vr | 0/4 / 0/4 | 0/4 / 0/4 | | | | 버림 |
| tjorn | 기준 | 2/4 | 3/4 | 2/4 | 3/4 | 720 | |
| tjorn | **rg** | **4/4** | 2/4 | 2/4 | **4/4** | 3,895 | **넣음** (+3 −1) |
| tjorn | vt | 3/4 | 2/4 | 0/4 | 0/4 | 3,435 | 버림 |
| lofoten | 기준 | 2/4 | 2/4 | 4/4 | 2/4 | 3,800 | |
| lofoten | **vt** | 2/4 | 2/4 | 4/4 | 2/4 | 6,625 (TFX 8,512 대 1,715) | **넣음** (같은 승, Ti 위) |
| lofoten | vr | 2/4 | 4/4 | 2/4 | 4/4 | 5,397 | 버림(RUSHT 자리 A 2패) |
| 셋 | op / vo | 대부분 짐(fano op vs V65 0/2, tjorn op 0/2) | | | | | 버림 |

- 잃은 판: fano vt 대 TFX 자리 A seed 1(기준 이김), tjorn rg 대 TFX 자리 A seed 1(기준 이김). 서버에서 TF에게 지는 자리 B는 두 팔 모두 기준과 같음(fano 짐, tjorn 이김).
- TFX·로컬 상대는 Clankers의 Ti 압박을 재현하지 못한다(로컬 판은 대개 r150–400 코어 파괴). 그래서 Clankers 칸에 대한 효과는 서버에서만 본다(아래 5).

## 4. 넣은 것과 안전

- `MAPCFG`: fano + `volt.first` False(지뢰 그대로), lofoten + `volt.first` False(`lam.gate` 그대로), tjorn = `chain.ring` "mine", `lam.gate` ("pulse","raid"). 코드 고침 없음.
- 최종 폴더(`mkup.py --src bots/v15`, v65 hash 30404166dc60f155) 확인 10판(`res_fin.jsonl`): 세 지도 판은 팔의 같은 판과 승자·라운드·Ti가 같음, senja·andoya·heimaey는 V65 거울과 같음.
- 판 203개 모두 Traceback 0, 시간 초과 0, 로그 쪽 오류 0·over10 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` EXIT 0. 올리지 않음.

## 5. 서버에서 볼 것(예측, 틀릴 수 있게)

- fano·lofoten: 우리 첫 하베스터가 Ti 칸(fano A (8,1)/(1,8)/(4,10), B (11,5)/(14,7)/(7,14)). Clankers 상대 Ti(1000라운드) fano > 500, lofoten > 4,000(지금 0–50, 170–3,390). 이기는 것까지는 기대하지 않는다(Clankers 10k+).
- tjorn: `chain.ring` 지뢰가 첫 Ti 하베스터 둘레에 r30 전에 섬. Clankers의 (9,16)·(11,16)형 곁 가시가 그 칸에 안 섬; 우리 Ti r200 > 0(지금 0).
- TF 자리 B 판은 그대로 질 것(fano r118, tjorn r434–453, lofoten r232) — 이번에 고치지 못함.

## 6. 남은 것

- TF 자리 B: TF는 우리 Ti 광석 곁에 센티넬을 세우고, 우리는 가시로 답하다 하베스터를 하나도 못 짓는다. 답한 뒤 그 광석에 하베스터를 다시 짓게 하는 일(코드)이 다음 표적. tjorn (21,9)처럼 끝까지 못 죽인 센티넬도.
- Clankers: Ti로는 못 이긴다(상위 판에서 Ti로 이긴 팀 0). 코어 파괴 길(TF의 tjorn 던지기 센티넬, 4승)을 흉내 내려면 `race.sched`에 던지기·탄약이 필요하다(미구현).

## 7. 명령 (`experiments/2026-11-30-v68-ftl/`, 레포 뿌리에서)

- 해독: `python3 -I experiments/2026-11-30-v68-ftl/losses.py fano 60`, `... tjorn,lofoten 45`, `python3 -I .../timeline.py 2c27a529 3 0 118 nobelts`(해독 캐시는 스크래치).
- 폴더: `python3 -I experiments/2026-11-29-v37/mkup.py SCR/up/cur --src bots/v15`(고치기 전), `python3 -I experiments/2026-11-30-v68-ftl/mkproxy68.py SCR/up/px SCR/up/cur/v65 1 1`, 팔 `python3 -I experiments/2026-11-30-v66-gotland-dovre/mkarm.py SCR/up vt cur fano '{"volt.first": false}' ...`(rg: `{"chain.ring": "mine", "lam.gate": ["pulse", "raid"]}`).
- 판: `python3 -I .../mkjobs.py ARMS OPPS SEEDS MAPS > jobs`, `python3 -I experiments/2026-11-30-v66-gotland-dovre/run66.py SCR/up SCR/rep JOBS 4 > res.jsonl`; 셈 `python3 -I .../tally.py res_*.jsonl`, `sumres.py`.
