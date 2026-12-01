# v79 짓기: senja 대 TF — 발사대를 보면 바꾸기 (2026-11-30)

올리지 않음. 활성 입구 그대로(`main_v75.py`, V75 + MAPCFG). 실험 폴더 `experiments/2026-11-30-v79-senja-tf/`. 최종 폴더 `mkup.py --src bots/v15`의 v75 hash `ce639900b14478cd`(48 파일; 시험한 폴더 `0246416090151813`과 주석 두 곳만 다름).

## 결과 한 줄

**동작 변화 2개(senja만, TF의 발사대를 본 판에서만 켜짐): (1) `antilau.tiles` — 적 발사대가 (21,14)/(21,11) 줄에 보이면 (21,9) 남향 / (21,16) 북향 센티넬로 그것을 깸, (2) `antilau.mode` — 같은 목격으로 팀 전체가 econ.tier 비축 끔·착지 지뢰 끔·러시 대답을 가시로만·분대 출발 안 함으로 바뀜.** 발사대가 그 줄에 없는 판은 V75와 같다(아래 3절: 12판 승자·라운드·Ti까지 같음).

| 칸(인형) | V75 씨앗 1 / 2 | v79 씨앗 1 / 2 |
|---|---|---|
| tf_senja_A 옛(관문, v48 b74c29ed_g7) | L 13,760 / 17,710 · 같음 | **L 17,150 / 17,780 · 같음** (차 3,950 → 630) |
| tf_senja_B 옛(관문, v48 ce248a17_g1) | L 8,860 / 20,120 · L 11,330 / 20,100 | **W 20,410 / 20,110 · 같음** |
| tf_senja_A 새(v78, v54 737f5fa6_g2) | L 15,290 / 17,840 · L 16,070 / 17,840 | **W 17,640 / 17,580 · W 17,610 / 17,580** |
| tf_senja_B 새(v78, v50 44005578_g3) | L 7,950 / 23,710 · L 7,960 / 20,820 | **W 20,060 / 7,630 · W 18,050 / 14,950** |
| clankers_senja_B | W r105 ×2 | W r105 ×2(같은 판) |

- 옛 tf_senja_A는 아직 진다(630 모자람). 이긴 판의 차도 얇다(새 A +30·+60, 옛 B +300) — 서버에서 뒤집힌다는 보장은 없다.
- 예외·시간 초과: 이 짓기의 판(인형 약 106판, rungames 약 70판) 우리 Traceback 0, 시간 초과 0, 인형 오류 0, v79log V3 errors 0·over10 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0.

## 1. 해독 (V75가 TF에게 어디서 지나)

- TF(옛 인형 둘 다)는 r12–17에 자기 쪽 틈(y12/13의 x22·23·25, 뒤에 x0)을 가시·방벽으로 막고, 발사대 하나를 벽 곁에 둔다: TF가 B면 (21,14) r16, A면 (21,11) r16. 거기서 빌더를 우리 쪽 (18,10) / (18,15)로 던진다(대본의 던지기 34 / 15번).
- **우리 빌더가 그 발사대를 r21에 본다**(자리 A: 착지 지뢰 빌더 b1이 (21,10)에서, 자리 B: b2). 표시 `nav.launcher known r21 … 21,14`. 이것이 TF를 가리는 서명이다(V75 거울·RUSHT·CUTT·clankers 인형 판에서 그 줄의 적 발사대 0).
- 자리 A V75: 던져진 TF 빌더가 (18,9) r26, (24,3) r46, (19,0) r58, (23,8) r112 센티넬을 짓고 우리 빌더 넷이 러시 대답(센티넬 10)에 묶임; Ti 하베스터는 r25까지 2개((23,7), (22,8); 나머지 둘은 Voltium)뿐이고 다음 하베스터는 r274. 수입 r40–250 ≈ 5 Ti/라운드(TF ≈ 20). 코어는 r1에 (22,1)을 b1에게 주지만 b1은 착지 지뢰 빌더라 짓지 않는다(`V3CLOG give ore=(22,1) w=1`).
- 자리 B V75: TF 하베스터가 우리 쪽 (24,15) r160, (23,15) r162, (23,18), (22,17)에 서고 TF 센티넬 (19,16) r42 … (18,16) r269–308이 우리 빌더를 묶음. 우리 하베스터 r29–r175 0개 더.

## 2. 넣은 것

| 파일 | 내용 |
|---|---|
| `bots/v15/antilau.py` (새) | `step`: 자리 자료(`antilau.tiles`)의 센티넬 칸의 줄(`get_attackable_tiles_from`)에 적 발사대가 기억에 있고 그 칸이 비면 곁으로 걸어가 센티넬을 지음(값 + `antilau.keep`가 있을 때; TRY 40 / REST 30). "more"(모드가 켜진 뒤 짓는 더 많은 센티넬, `more_from`·`more_keep`)는 짓기는 했으나 MAPCFG에 쓰지 않음(4절). `line_of`, `apply_mode`(그 단위의 cfg를 `antilau.mode` 값으로 바꾸고, 빌더의 착지·초크 캐시를 다시 읽음), `AL_BIT`(S_NEWNUM bit 12), `AL_STAMP`(509). |
| `bots/v15/builder.py` | 분기 "antilau"(core 치유 뒤, choke 앞). `report_turrets(ct)`: 그 줄의 적 발사대를 본 빌더가 스스로 모드를 켜고 R_ETURRET(도장 AL_STAMP)로 알림. `read_comms`: S_NEWNUM bit 12를 읽으면 모드를 켬. |
| `bots/v15/core_unit.py` | R_ETURRET에 도장 AL_STAMP이고 좌표가 내 자리의 줄 위면 모드를 켬; 그 뒤 쓰는 모든 S_NEWNUM에 bit 12. |
| `bots/v15/params.py` | 묶음 `antilau`(`tiles`, `keep`, `mode`; 모두 끔이 기본), 표시 색. |
| `bots/v15/mapcfg.py` | senja: `antilau.tiles` = ((18,3): (21,9) 남), ((18,21): (21,16) 북); `antilau.mode` = lam.tier False, land.mines False, defense.rush_ammo 10⁶(대응 센티넬 없이 가시만), strike.depart_volt 10⁶(분대 출발 안 함). |

- **켜졌나**(옛·새 TF 인형 8판 모두): `antilau.mode on r21 … seen`, `antilau.sentinel build r21–22`, 코어 `on r22–26 core`, 빌더들 `bit` r23–27. 발사대는 r24–25에 깨짐(옛 인형 A: (21,14) r16–25).
- **잘못 켜졌나**: 처음 판은 코어가 그 줄의 아무 R_ETURRET에나 켰다 — CUTT 거너 (21,14) r70 / (21,11)로 CUTT 판 4 중 3에서 r71–75에 켜짐(결과는 그래도 W). 도장 AL_STAMP을 단 발사대 보고에만 켜도록 고친 뒤 senja 비TF 12판에서 0번.
- **노린 것**: 출처 = TF 모방 아님, 자체 가설(공격: 그들 발사대 끊기 + 수비 대답의 값 줄이기). 그 칸의 인형이 반응하지 않는다는 점은 조건 밖이다 — 인형은 발사대를 다시 짓지 않는다(대본의 발사대 짓기 1번). 서버의 TF가 같은 칸에 다시 지으면 우리 센티넬이 그대로 쏘지만, 다른 칸에 지으면 못 막는다.

## 3. 시험 (`--tle 10`, 씨앗 1–2)

**비TF 안전**(`res_fin2.jsonl`, v79log, senja 두 자리): 대 V75 거울 W 2 / L 2(V75 거울과 같은 판: B가 r196에 이김), RUSHT 4/4, CUTT 4/4 — 12판 모두 V75 판(`res_saf1.jsonl`의 v75 줄)과 승자·라운드·Ti까지 같고 모드 표시 0. 다른 6지도(aland, gotland, hallands, samso, fano, heimaey) 대 RUSHT 두 자리 12쌍: v79와 V75가 승자·라운드·Ti까지 같음(`res_fin.jsonl`; 그 지도에서는 `antilau`가 꺼져 있어 코드 길이 닿지 않음).

**팔들**(인형, 씨앗 1; 옛 TF 인형 `res_pup.jsonl`):

| 팔 | tf_senja_A | tf_senja_B | 메모 |
|---|---|---|---|
| R0 r0부터 rush 끔 | W 16,420 / 15,980 | L r184 코어 | 자리 B는 러시 대답이 있어야 산다 |
| R3 r0부터 lam.tier 끔 | L 16,150 / 17,720 | L 8,860 | |
| K1 발사대 센티넬만 | L 15,330 / 17,800 | W r283 TF 코어 | 발사대 r25에 깨짐 |
| T2 K1 + 모드(lam.tier, land.mines, rush_ammo) | L 16,390 | W 21,580 / 20,110 (씨앗 2 L 19,770) | |
| L14 T2 + 자리 A 착지 빌더 "from" 14 | **W 19,380 ×2** | W / L | (22,1)이 r13에 섬 |
| L14s L14 + depart_volt | **W 18,050 · 17,920** | **W 20,410 ×2** | 안전: CUTT 자리 A 0/2(V75 2/2) → 안 넣음 |
| **M0 = 최종**(T2 + depart_volt) | L 17,150 ×2 | **W 20,410 ×2** | |
| M1 M0 + "more" 센티넬(24,11)(23,11) 곧바로 | L r102 우리 코어 | W r181 | 이른 센티넬이 Ti를 먹어 러시 대답 못 함 |
| M2·M3 "more" r150 / r250부터 | L 16,930 / 16,970 | W 20,290–20,880 | TF 센티넬 (23,14) r204가 우리 (23,11)을 4–6라운드마다 깸 |
| Ma·Mb·Mc 모드 줄임 | L 13,980 / 13,520 / 15,960 | L / L / W r480 | rush_ammo가 자리 B의 열쇠 |
| Mf M0 + rush_spikes 1 | L 13,040 | W 19,570 | |

- 결과는 혼돈에 가깝다: 같은 뜻의 작은 차이(L10 대 L14: 착지 빌더 시작 r10 대 r14)가 자리 A를 6,870 대 19,380으로 가른다. 모드 내용은 "옛·새 인형 네 칸 가운데 가장 많이 이기고 비TF 판을 바꾸지 않는 것"으로 골랐다(M0).
- 자리 A를 이기는 유일한 팔(L14s)은 열림(r0–21) 자체를 바꿔 CUTT에 두 번 졌다(r204, r266 우리 코어; V75는 W). 열림은 TF를 알기 전이라 바꾸면 모든 상대에게 닿는다 — 넣지 않음.

## 4. 남은 것

- 옛 tf_senja_A(-630): 자리 A의 r25–r200 수입이 5 Ti/라운드로 낮음(모드가 켜진 뒤 (22,8) 하베스터가 r82로 밀림; V75 r25). 길: 모드가 켜질 때 하던 사슬을 끝내게 하기, 또는 (22,1)을 착지 빌더가 아닌 빌더에게 주는 열림(전 상대 시험 필요).
- 쓰지 않은 남은 Ti: 자리 B 씨앗 2(T2) r600부터 10k–20k Ti가 쌓였는데 push 펄스 빌더가 (22,24)에 닿지 못함(`pulse=646`, 로그 V3LOG) — 펄스 길 찾기 결함(미조사).
- 서버에서 볼 서명(예측): senja에서 TF와 붙으면 `antilau.mode on r2x … seen`, `antilau.sentinel build`, TF 발사대 r30 전 파괴; 자리 B에서 TF의 우리 쪽 하베스터 ((24,15), (23,15)) 0. 다른 팀과의 senja 판에는 그 표시가 없어야 한다(있으면 잘못 켜짐).

## 5. 명령 (레포 뿌리, S = 스크래치, E = experiments/2026-11-30-v79-senja-tf)

```
python3 -I experiments/2026-11-29-v37/mkup.py $S/u79 --src bots/v15                        # v75 = 이 짓기
UP=$S/u79 bash $E/pupall.sh TAG '1 2' NAME                                                # 팔 대 TF senja 인형(TEAMS, BASE 환경 변수)
python3 -I experiments/2026-11-30-gauntlet/run.py $S/up v79 $S/g --base v75 --maps senja --teams tf --seats A B --seeds 1 2 [--pupdir experiments/2026-11-30-v78-cells/puppets]
python3 -I $E/jobs.py senja 1,2 v75,rusht,cutt v79log > J; PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rep J > R; python3 -I experiments/2026-11-30-v78-cells/agg.py R v79log
python3 -I $E/out.py REPLAY A 0 999 antilau                                               # 스위치 표시
```
