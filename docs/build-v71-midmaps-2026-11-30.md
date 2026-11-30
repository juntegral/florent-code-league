# v71 짓기: 중간 지도(gotland, samso, senja, hallands) — gotland A자리 봉쇄 (2026-11-30)

맡은 일(메인 세션): 서버에서 상위 7팀에게 gotland 0–15, samso 3–7, senja 4–8, hallands 6–8(v46–v49). 진 판을 해독하고, 지는 꼴을 옮긴 대리 봇을 짓고, 지도별 MAPCFG로 대리 봇을 이기되 V65·RUSHT·CUTT에 더 지지 않게 한다. 올리지 않음. 실험 폴더 `experiments/2026-11-30-v71-midmaps/`(스크립트·작업·결과).

**한 줄: 활성 봇 동작 변화 1 — gotland A자리(코어 (2,2))에서 TF의 봉쇄(가시 + 방벽 + 지뢰 줄로 3칸 목 둘을 막음)를 옮김. samso·senja·hallands는 바꾸지 않음(시험한 팔이 모두 새 손실을 냄).**

## 1. 우리가 지는 법 (서버 v46+, `server_ours.txt`, `srv.py`; holdout 걸린 판 0)

| 지도 | 진 판(상위 7 + Coreflood) | 꼴 |
|---|---|---|
| gotland | TF 9, Clankers 4, Coreflood 2, Fable 1, O(1) 1 — 모두 Ti | (가) TF 9판: 접촉 없음. 우리 39.4–41.1k, TF 44.4–44.9k. 우리 재고가 r400–900에 12–35k 놀고, 펄스는 r658(A)·r879–926(B)에야 시작. TF는 하베스터 17개로 r100부터 라운드당 ~0.76번 펄스. (나) 나머지 8판: 적 가시가 r45–75부터 우리 코어 d2–8에 19–27개(r200까지 9–12), 우리 하베스터 17 → r400 0–6, 모은 Ti가 r200부터 2.6–6.7k에서 멈춤. 일꾼은 15–20 살아 있으나 재고 ~0: 수입을 가시 맞받이와 치료(100라운드당 185–221번)에 씀(`detail.py 4827e8dd gotland`). |
| samso | Clankers 5, Coreflood 5(Ti), TF 2(코어 r199, A, 첫 피해 r45) | Clankers·Coreflood: 하베스터 r200 0–3, r200–700 0, 모은 Ti 200–580에서 멈춤. 적 가시 r35부터 우리 코어 d≤10에 17–27개, 200–700라운드 산다. 우리 재고 13–161, 치료 51–76/100라운드(대부분 우리 가시에). |
| senja | Clankers 5(Ti), TF 3(Ti, 첫 피해 r29·43), Coreflood 2 | Clankers: r200–400에 하베스터 0–4. TF는 r12–17에 벽 띠의 틈 넷을 가시·방벽으로 막고(`tfmines.py senja TF`) 발사대로 넘겨 던진다. |
| hallands | Clankers 5(Ti), Coreflood 2, Merch 2, TF 1 | Clankers: 가시 r45부터 17–24개, 우리 하베스터 r400 0. |

이기는 쪽이 하는 것(해독): **TF는 gotland에서 r9–75에 제 삼각형의 3칸 목 둘을 막는다**(`tf_gotland_seal.txt`). 자리 A: 목 (0–2, 12–14)에 가시 (1,13)·방벽 (0,13)(2,13)·바깥 지뢰 줄 y14·안 지뢰 줄 y12, 목 (10–12, 0–2)에 가시 (11,1)·방벽 (11,0)(11,2)·지뢰 x12·x10. 안에 Ti 17개가 다 있다. 그래서 TF는 서버 9판에서 한 번도 닿지 않았고(적 가시 0), 우리 습격꾼도 못 들어갔다(우리 가시 0). 자리 B는 지도 회전 (x,y)→(35−x,35−y)와 같다(07e44ff8에서 확인).

## 2. 대리 봇

- **CLXT**(v69, Clankers 대리): gotland에서 V65를 두 자리 모두 이긴다(시드 1–2: 1/4, V65 Ti 16.7–22.5k 대 25.4–30.5k). 서버 (나) 꼴(포위 가시, 하베스터 r400 7–12)을 옮긴다. samso는 부분적으로(V65 Ti 2.4–7.4k 대 13.8–19.2k, 1/4), senja·hallands는 우리 끝내기 센티넬이 CLXT 코어를 r74–552에 부숴 재현하지 못함(진짜 Clankers는 탄약을 끊고 센티넬을 가시로 죽임, v69 문서).
- **tfp**(TF 대리, 이번 짓기): V65 + gotland에서 TF의 봉쇄(아래 land.mines, 두 자리) + 습격·끝내기 끔 + r100부터 push 펄스. 이것을 상대로 V65는 접촉 없이 39.2–43.0k(서버 대 TF 39.4–41.1k와 같은 구간). tfp 자신은 21.9–25.1k(TF 44.5k의 경제는 재현하지 못함 — 한계).
- 처음 대리 tfg(봉쇄 없음)는 우리 습격꾼이 들어가 접촉판이 되어(우리 29–32k) 버림.

## 3. 넣은 것

| 파일 | 내용 |
|---|---|
| `bots/v15/landmine.py` | land.mines 칸이 `(x, y, "b")`·`(x, y, "s")`이면 지뢰 대신 방벽·가시(값 문은 그 종류 값). 표시 `DL land.mines mine at=x,y k=m/b/s`. 종류 없는 칸은 예전과 같다. |
| `bots/v15/race_sched.py` | `land.first`: 내 자리에 목록이 있으면 경주 일꾼 land.n이 태어날 때 정석을 떠나 보통 일꾼으로 목록을 짓는다(`land_seat`). |
| `bots/v15/core_unit.py` | `land.first`일 때 그 일꾼은 습격꾼으로 뽑히지 않음(전: 정석을 떠난 0번 일꾼이 곧 습격꾼이 되어 봉쇄를 안 지음, 팔 gs). |
| `bots/v15/params.py` | `land.first`(SWITCH, False), land.mines 설명. |
| `bots/v15/mapcfg.py` | gotland: 자리 A만 `land.mines` 18칸(TF 순서, 안쪽 지뢰 넷 뺌) + `land.first` + `land.n` 0 + `land.keep` 0. |

근거: 봉쇄 칸과 순서는 TF 판 해독 그대로(모방). 자리 A만인 것은 시험(아래)에서 자리 B 봉쇄가 값이 커서(B의 0번 일꾼은 Clankers 정석에서 하베스터 34개를 짓는다; A의 0번은 r124까지 걷기만 하는 습격꾼).

## 4. 시험 (로컬 `--tle 10`, 시드 1–2; `res_g*.jsonl`, 셈 `agg.py`)

gotland, 우리 Ti / 상대 Ti:

| 팔 | 자리 | 대 CLXT | 대 V65 | 대 RUSHT | 대 CUTT | 대 tfp |
|---|---|---|---|---|---|---|
| 기준 V65 | A | 0/2 (21.4–22.5k L) | 32.5k W | 24.1–24.2k W | 23.4–23.5k W | 39.2–40.2k W |
| 기준 V65 | B | 1/2 (16.7k L, 19.4k W) | 24.6k L | 32.0k W | 31.9k W, 11.7k W(코어) | 43.0k W |
| gs3 두 자리 봉쇄(안 지뢰 포함) | A / B | 4/4: 40.1–41.1k / 31.0k | W 38–41k / L 22.9k | 4/4 | A 40k / B 15–16k | A 36.2k W / **B 23.8k L** |
| gs3n 두 자리(안 지뢰 뺌) | A / B | 4/4: 42.4k / 34.9–35.9k | W / L 19.4k | 4/4 | A W / **B 7.3k L ×2** | A 40.7k W / **B 35.1k L** |
| **gA = A만 gs3n (넣음)** | A | **2/2 42.4k** | W 40.7–42.6k | W 30.0–30.1k | W 32.4–38.6k | W 40.7k |
| gA | B | 기준과 같은 수 | 기준과 같은 수 | 같음(s2 한 번 30.7k, 다시 돌리니 32.0k) | 같음 | 같음 |

- **켜졌나:** gA 자리 A 모든 판에서 `land.mines mine` 첫 r12, 15–24번; r100에 방벽 2·가시 1, r300에 방벽 3–4·가시 2–18. CLXT의 가시가 우리 코어 10칸 안에 0개(봉쇄 없는 자리 B 판 14–15).
- **노린 숫자:** 자리 A 대 CLXT 모은 Ti 42.4k(기준 21.4–22.5k), r400 하베스터 17–18(기준 8–11), r400 모은 Ti 15.2k(기준 10.2k).
- **최종 폴더 확인(`res_fin.jsonl`, 커밋한 MAPCFG):** V65 자리 A 대 CLXT 42,400 / 42,420, 대 CUTT 32,440, 대 RUSHT 30,040, 대 tfp 40,650 — gA와 같은 수. V69도 자리 A 대 CLXT 42,440 W(봉쇄가 V69에도 걸림).
- **다른 지도:** land.first·종류 칸은 목록이 없는 지도·자리에서 지나가지 않음. 같은 수 확인(`jobs_id.txt`): andoya·sognefjord·fano·samso·hallands에서 새 V65 = 고치기 전 V65(커밋 952acb7)가 RUSHT·CUTT 상대로 승자·라운드·Ti까지 같음(10판).
- **안전:** 이 짓기 판 약 230개: Traceback 0, V3 errors 0, over10 0. 시간 초과 1턴 1판(gs3 B 대 RUSHT 시드 1, 넣지 않은 팔); 넣은 판(gA·res_fin) 시간 초과 0. `tools/upload_lint.py` v65·v69 0 문제, `tools/params_lint.py` 위반 0.

## 5. 시험하고 뺀 것

| 팔 | 지도 | 결과 | 판정 |
|---|---|---|---|
| gp: push 펄스 r150부터 | gotland | 대 CLXT 0/4(14.7k 대 38.9k), 대 tfg 1/4 | 뺌: push는 습격을 멈추고(raid_stop) 상대 경제를 풀어 줌 |
| late.pulse_from 150 + λ문에서 펄스 뺌(gsp, gsl), push 400(gsq) | gotland | 봉쇄 팔과 같은 수 또는 낮음 | 뺌: 펄스 문이 열리지 않음(끝까지 이어 갈 재고 조건) |
| unspike 끔(gu), medic 켬(gm) | gotland | 대 CLXT 2/4(기준 1/4), 자리 B는 여전히 짐 | 봉쇄보다 약함 |
| raid.off False(gsr) | gotland | 하베스터 r200 3–4, 0/2 대 CLXT | 뺌(습격을 끄면 경제가 무너짐, 원인 미확인) |
| 두 자리 봉쇄 | gotland | 자리 B가 tfp·CUTT·V65에 짐 | 자리 A만 |
| senja 봉쇄(TF의 틈 넷) | senja | RUSHT·CUTT 0/8(기준은 이김) | 뺌 |
| samso 봉쇄(대각선 벽 끝 3칸 틈 둘, 해독 근거 없는 옮김 — 가설) | samso | 자리 A Ti는 오름(대 CLXT 8.8–10.9k, 기준 2.4–7.4k)이나 CLXT 0/4, CUTT s2·V65 새 손실 | 뺌 |
| medic 켬 | samso·senja·hallands | samso CLXT 2/4(기준 1/4)이나 평균 Ti 4.3k(기준 5.5k), senja 같은 수, hallands 같은 승 | 뺌(노린 숫자 아래) |

## 6. 서버에서 볼 서명

- 켜졌나: gotland 자리 A에서 `DL land.mines mine` r12 안팎에 시작, r100까지 방벽·가시가 (0,13)(1,13)(2,13)(11,0)(11,1)(11,2)에 섬.
- 노린 숫자: gotland 자리 A 대 Clankers·Fable·O(1) 적 가시가 우리 코어 10칸 안에 r200까지 ≤ 3(지금 4–12), r400 하베스터 ≥ 14(지금 0–6), 끝 Ti ≥ 35k.
- 조건 밖·남는 것: 대 TF(자리 A 3판)는 접촉이 없어 봉쇄가 숫자를 바꾸지 않는다 — tfp 상대 40.7k로 TF 서버 44.5k 아래(예측: 여전히 짐). TF와의 격차는 펄스(r100부터)와 놀고 있는 재고 12–35k다: 펄스를 일찍 켜는 팔은 이번에 문을 열지 못했다(5절). 자리 B는 바뀌지 않음(서버 B 손실 TF 6, Clankers 1, Coreflood 2). 던지기(Fable는 gotland r≤100에 발사대 6)로 봉쇄 안에 내리는 상대는 막지 못한다(미확인).

## 7. 명령 (레포 뿌리, SCR = 스크래치)

- 해독: `python3 -I experiments/2026-11-30-v71-midmaps/srv.py gotland,samso,senja,hallands 46`, `detail.py GID MAP [RMAX] [ans]`, `tfmines.py MAP OPP`, `showmap.py MAP`.
- 폴더: `python3 -I experiments/2026-11-29-v37/mkup.py SCR/up --src bots/v15`; 팔 `python3 -I experiments/2026-11-30-v71-midmaps/mkarm.py SCR/up NAME v65 gotland '{"land.mines": ...}'`(봉쇄 값 `seal.py [noinside]`, `samso_seal.py [A|AB]`).
- 판: `python3 -I experiments/2026-11-30-v71-midmaps/run71.py SCR/up SCR/rep jobs_g5.txt 4 > res_g5.jsonl`; 셈 `agg.py ARMS res_*.jsonl`, `summ.py OPPS res_*.jsonl`.
