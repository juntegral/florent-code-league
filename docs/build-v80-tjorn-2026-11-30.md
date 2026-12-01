# v80 짓기: tjorn — 자리 A에 이긴 팀의 정석 (2026-11-30)

올리지 않음. 활성 입구 그대로(`main_v75.py`, V75 + MAPCFG). 실험 폴더 `experiments/2026-11-30-v80-tjorn/`. 최종 폴더 `mkup.py --src bots/v15`의 v75 hash `269b40dfbcfebfc8`(49 파일; 시험한 폴더 K70과 `diff -rq` 같음).

## 결과 한 줄

**동작 변화 1개(tjorn 자리 A만): 자리 A(코어 (3,13))가 보통 놀이 대신 Clankers의 자리 A 순서(서버 558aed11 game 3, 우리 v60을 13,380 Ti로 이긴 판)를 r70까지 따르고(`race_sched_v80.py`, 자리 설정 sched_cap 70·sched_hold 70), 그 뒤 race.adopt가 이어받는다.** 자리 B는 v70 손 순서 그대로(같은 판: 승자·라운드·Ti까지 같음). 다른 지도는 코드 길이 닿지 않음(aland·senja·fano 대 RUSHT 두 자리 6쌍 같음).

| 칸(tjorn, 우리 자리 A) | V75(전) 씨앗 1 / 2 | v80(후) 씨앗 1 / 2 |
|---|---|---|
| V75 거울(상대 V75 자리 B) | L 5,050/5,790 Ti · L r430 코어 2,240/1,770 | L r921 코어 8,440/1,840 · **W r881 8,410/530** |
| RUSHT | L r267 0/140 · L r303 0/200 | L r526 0/3,970 · L r993 0/9,810 |
| CUTT | W r382 2,860/760 · W r291 1,690/870 | W r1000 4,460/2,390 · W r1000 2,740/2,390 |
| 인형 tf_tjorn_A(충실, v58 373100f4_g4) | L 4,280/8,930 · L 3,750/8,930 | **W r344 2,090/370 · W r347 2,120/370** |
| 인형 pantheon_tjorn_A(v59 f43b96eb_g6) | L 3,020/4,340 · W r915 | L 60/6,630 · W r892 |
| 인형 o1_tjorn_A(약함, v59 35213180_g3) | W r391 · W r391 | **L 0/2,120** · W 3,250/40 |
| 인형 clankers_tjorn_A(약함, v58 20cebd2e_g7) | W r589 · W r589 | **L 290/3,470** · W r846 |
| 인형 coreflood / fable / merch _tjorn_A | W ×6 | W ×6 |

- 받아들인 기준(맡긴 일의 규칙): tjorn에서 지금보다 낫고(거울 0/2 → 1/2, TF 인형 0/2 → 2/2), RUSHT·CUTT·거울에 새 패 없음(RUSHT는 전에도 0/2). 자리 B 6판(RUSHT·CUTT·거울)은 V75와 승자·라운드·Ti까지 같음.
- **위험(숨기지 않음):** 약한 인형 둘(o1·clankers, 관문 README 3절 "miss" 꼴)에서 씨앗 1이 W → L. 둘 다 상대가 r17–22에 우리 가운데 광석 곁에 가시·거너를 세워 순서의 가운데 줄이 막히고(b1 `race-drop … i=44/67`), 순서가 STUCK 25로 늦어진 판이다. 서버의 그 팀이 이렇게 놀면 v80이 V75보다 나쁠 수 있다. V75도 서버에서 이 둘에게 0 Ti로 졌으므로(아래 표) 잃을 것은 적다고 보지만, 이것은 추론이다.
- 거울 씨앗 1의 r921 패는 V75 B의 tl.plan(끝내기 센티넬 r888–913)이 포탑 없는 우리 코어를 깬 것이다 — 순서가 끝난 지 850라운드 뒤의 보통 놀이(양쪽 V75) 문제이고, 이 짓기 밖.
- 예외·시간 초과: 이 짓기의 판(rungames 59판, 인형 42판) Traceback 0, V3 errors 0, over10 0, tled 0, 인형 오류 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0.

## 1. 해독 (서버 tjorn 패, v55–v60 대 상위 팀 19판; `server_table.md`, `table.py`, `summ.py`)

리플레이는 `fcode match replay`로 받아 `tools/replay/decode.py --entities`로 풀었다(holdout 아님: tjorn의 held-out 짝 넷은 상위 7팀이 아님). 지도: 22×18, 코어 A (3,13)·B (17,13), x 거울 대칭. Ti 광석은 한쪽에 7칸 — 가운데 아래 1칸(A (8,16), B (13,16); 곁의 (9,15)(9,16)/(12,15)(12,16)은 Voltium)과 **위쪽 구석 6칸**(A (0,0)(0,1)(5,0)(5,1)(6,0)(6,1), B는 x 거울).

| 자리 | 판 | Ti r200 우리/그들 | 첫 Ti 하베스터 우리/그들 | 첫 위쪽 광석 하베스터 우리/그들 |
|---|---|---|---|---|
| A | 11판(TF 3, O(1) 2, Clankers 2, Pantheon, Fable, Merch, Coreflood) | **0 (7판)**, 50, 280, 790 / 430–1,640 | r56–r992 또는 없음 / r7–23 | r56(Fable), r71(Coreflood), r208, 나머지 없음 / r17–100 |
| B | 8판(TF 3, Clankers, Coreflood, Fable, O(1), Merch W) | 0–460 / 250–1,710 | r12–14(v70 손 순서) / r7–20 | **없음 또는 r762 이상** / r35–72 |

### 공통 원인이 있나 — 있다: 위쪽 구석 Ti에 가지 않는다

- 상위 팀은 우리를 이긴 18판 가운데 17판에서 자기 쪽 위쪽 구석 Ti를 r17–r100에 하베스터로 잡고(예외: Fable 자리 A가 r120에 코어를 깬 판) 줄을 코어로 잇는다. 우리는 19판 중 r100 전에 잡은 판이 하나(Fable 자리 A r56)이고, 그 판은 우리 Ti가 3,030 > 1,160이었다(센티넬로 r438 코어 잃음).
- 자리 A는 손 순서가 없어(v70 문서: "Seat A has no entry") 보통 놀이를 하고, 그 보통 놀이가 첫 하베스터를 Voltium (9,15)에 둔다(r35–r96). Ti는 r200까지 11판 중 7판 0. 이것이 자리 A 패의 공통 원인이다.
- 자리 B는 v70 손 순서로 가운데 Ti (13,16)를 r12에 잡지만 그 하나뿐이고, Clankers (11,16) r13·(12,17) r16, O(1) (11,16) r17·(14,16) r24, Fable (15,14) r8·(13,14) r12 가시가 그것을 r22–r100에 끊는다.
- 진 꼴은 둘이다: 경제 경주(Clankers·Coreflood·Merch, r1000 Ti 9,870–13,380 대 50–3,170)와 코어 파괴(TF r154–554: 던진 센티넬 (7,10)/(14,10) r9가 r17부터 코어를 쏨; O(1)·Pantheon·Fable r120–780: 센티넬·거너). Ti 동점 깨기(r1000 동점)는 0판. 착지 지뢰·줄 끊기만으로 진 판은 없다(끊긴 줄은 경제 패의 한 부분).

### 이긴 팀에게서 옮길 것 — Clankers 자리 A 순서(조건과 함께)

- 서버에서 우리를 이긴 자리 A 경제 가운데 가장 큰 것: Clankers 558aed11_g3(13,380). 빌더 4(r0–3). b2가 가운데 줄 (5,14)W…(8,14)W·(8,15)N r9–17, b1이 상대 가운데 광석 곁 가시 (11,16) r13·(12,17) r16(우리 B 하베스터를 r22·r85에 죽인 것) 뒤 Ti (8,16) r20, b3가 x=0 줄 (3,12)S…(0,2)S r24–45, b1·b2가 위쪽 Ti (0,1) r48·(0,0) r55·(5,0) r62·(5,1) r63. 
- 옮긴 것: 이 순서를 r70까지(위쪽 하베스터 넷이 서는 라운드 뒤), 자리 설정 cap·hold 70(자리 B의 40과 같은 꼴). 켜는 조건: tjorn 자리 A(코어 (3,13))뿐. 벗어나는 조건: 코어는 적을 보면(r² 36) 바로, 빌더는 r70 뒤 또는 hold 뒤 적을 보면; 그 뒤 race.adopt가 빌더·하베스터를 이어받는다. 순서가 막힌 동작은 25라운드 뒤 건너뜀(race_sched STUCK).
- 켜졌나(표시): `race tjorn core r0 src=558aed11…`, `race-drop tjorn core r10–12 enemy`, `race-drop tjorn b<k> r71 end|enemy`, `race-adopt …` — v80 자리 A 판 모두에 있음(`res_a1.jsonl`의 marks). 자리 B 판의 표시는 예전 `src=v70 hand order` 그대로.
- 노린 숫자를 했나: 거울 대 자리 A Ti 5,050 / 2,240(V75) → 8,440 / 8,410; CUTT 2,860 / 1,690 → 4,460 / 2,740; TF 인형 4,280 / 3,750 → 2,090 / 2,120이지만 r344에 TF 코어를 깸. RUSHT에게는 0 Ti 그대로(가운데가 r17 가시에 막힘).

## 2. 해 본 팔 (자리 A, 씨앗 1·2; `mk80.py`의 V)

| 팔 | 거울 | RUSHT | CUTT | 판정 |
|---|---|---|---|---|
| V75 | 0/2 | 0/2 | 2/2 | 기준 |
| K40(cap 40) | 2/2 | 0/2 | **0/2** | CUTT 새 패 → 안 넣음 |
| **K70(cap 70)** | **1/2** | 0/2 | 2/2 | 넣음 |
| K100(cap 100) | 2/2 | 0/2 | **0/2** | CUTT 새 패 → 안 넣음 |
| K70n(가시 뺌) | 0/2 | 0/2 | 0/2 | 안 넣음 |
| F70(Coreflood 3a4404ec_g6 순서) | 0/2 | 0/2 | 0/2 | 안 넣음 |

- K70 대 RUSHT 씨앗 1은 따로 한 판(`t1`): L r526 0/3,970(V75 L r267 0/140).
- 자리 B 손 순서를 Clankers 순서의 x 거울로 바꾸는 팔(K70m)은 지었지만 시간 안에 돌리지 않았다(자리 B land.mines의 x=21 지뢰가 거울 줄과 겹침 — 다음 짓기 후보).

## 3. 바꾼 것

| 파일 | 내용 |
|---|---|
| `bots/v15/race_sched_v80.py` | `SCHEDS_V80["tjorn"]`: (3,13) = Clankers 자리 A 순서 r0–70 + `race: {sched_cap: 70, sched_hold: 70}`; (17,13) = `SCHEDS_V70`의 것 그대로 |
| `bots/v15/race_sched.py` | `from race_sched_v80 import SCHEDS_V80`, `SCHEDS.update(SCHEDS_V80)`(같은 지도 열쇠라 dict(**)로 못 합침) |
| `mapcfg.py` | 바꾸지 않음(tjorn은 이미 race.sched "tjorn"·race.adopt) |

## 4. 명령 (레포 뿌리, S = 스크래치, E = experiments/2026-11-30-v80-tjorn)

```
.venv/bin/fcode match replay <match> --game N --output $S/rep/<match>_game_N.replay26     # 19판
python3 -I tools/replay/decode.py REPLAY --out $S/dec/<gid>.json --entities
python3 -I $E/table.py $S/dec; python3 -I $E/summ.py [팀]                               # 1절 (summ.py는 경로가 스크래치에 박힘)
python3 -I experiments/2026-11-29-v61-race/extract_sched.py REPLAY A OUT.json; .../make_data.py $E/data/tjorn_<g>_A_data.py tjorn:OUT.json
python3 -I $E/mkpup80.py $S/rep                                                          # 인형 13칸 → $E/puppets
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15; python3 -I $E/mk80.py $S/up/v75 $S/up K40 K70 K100 K70n F70 K70m
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rep_a1 $E/jobs_a1.txt > res_a1.jsonl   # jobs_b.txt 같음
python3 -I experiments/2026-11-30-v78-cells/agg.py res_a1.jsonl v75 K70
bash $E/pup.sh A "1 2" v75 K70                                                           # 인형 (gauntlet run.py --base v75 --pupdir $E/puppets)
python3 -I $E/mk80.py --write K70                                                        # bots/v15/race_sched_v80.py + race_sched.py
```

## 서버 v61 결과 (tjorn 자리 A, 서버 3판; 2026-11-30 읽기·셈만, 봇 코드 변경 없음)

`ops/scoreboard_rows.jsonl`에서 ver 61 · tjorn · 자리 A는 **3판**뿐이다(전부 패). 요청에 있던 TF 자리 A 판은 없다: ver 61 TF tjorn 3판(`1fb5195b` g6, `5fa0e69a` g4, `b6f4b21c` g2)은 모두 **자리 B**다(r554·r154·r554 코어 파괴 패). 리플레이는 `fcode match replay` + `tools/replay/decode.py --entities`로 풀었다(`overlays()`로도 봇 stdout 0건). 위쪽 구석 Ti = A (0,0)(0,1)(5,0)(5,1)(6,0)(6,1).

| 판 (상대) | (a) race 표시 | (b) Ti 수집 r100 / r200 / 끝, 우리 대 그들 | (c) 위쪽 구석 하베스터 | (d) 상대 r1–70 (인형과 다른 것) | (e) 끝 |
|---|---|---|---|---|---|
| `520111ec` g7 (Clankers) | 서버 리플레이엔 stdout이 없어 **표시 확인 불가**. 행동상 켜짐(가시 (11,16) r13·(12,17) r16, 하베스터 (8,16) r32) | 160/360 · 160/1,800 · 160/11,720 | (0,1) r60 → r72 죽음; (5,0) r864 | 가시 (4,1) r61·(1,1) r63이 위쪽 구석 하베스터를 잡음(우리 빌더 r64·65 사망); 가시 (10,17) r16; x=0 줄·가운데 광석엔 없음 | Ti 경주 r1000, 코어 안 깨짐(500/500) |
| `7cbefafc` g1 (Coreflood) | 확인 불가. 행동상 켜짐(가시 (11,16) r13·(12,17) r16, 하베스터 (8,16) r20) | 0/0 · 0/30 · 310/450 | (0,1) r904, (5,1) r948 (r100 전 0) | 가시 (6,15) r14·(7,15) r16(우리 가운데 광석 곁) → 하베스터 (8,16) r29 사망, 빌더 r29·39 사망; 가시 (4,11) r30·**(0,11) r33(x=0 줄)**·(1,8) r56 | Ti 경주 r1000, 코어 무사. 졌지만 310 대 450 |
| `eeacdb3d` g5 (Merch Trader) | 확인 불가. 행동상 **안 켜지거나 바로 떨어짐**(적 센터 가시 없음, 하베스터 0, 발사기 (6,15) r40) | 0/290 · 0/1,060 · 0/11,180 | 0 | 가시 (7,15) r20·(6,13) r24·(4,11) r29·(7,14) r42(코어 둘레·가운데 광석 곁), 센티넬로 코어 r229–999 피해(최저 316/500); 빌더 r37·40 사망 | Ti 경주 r1000, 코어 무사 |

- race-drop의 라운드·이유는 서버 리플레이에 stdout이 없어 셀 수 없다(미확인). 위 "행동상"은 가시·하베스터 위치로 한 추론이다.
- 우리 Ti가 r200에 0 대 상대 30–1,800이고, 세 판 모두 위쪽 구석 하베스터는 r100 전에 서지 않았거나(Coreflood·Merch) r60에 서서 12라운드 만에 죽었다(Clankers).

**결론.** 순서가 끝까지 돌아 졌다기보다 **초반(r14–r65)에 상대 가시가 끊어서** 졌다. 세 판 모두 r13–r42 사이 상대 가시가 우리 가운데 광석·코어 둘레(Coreflood는 x=0 줄 (0,11) r33까지)에 서서 빌더를 r29–65에 잃고, 위쪽 구석 Ti는 0–1개를 잠깐 잡았다가 잃었다. 순서는 Clankers 한 판을 그대로 따르는 고정 길이라, 상대의 가시가 그 길에 놓이면 막히고(STUCK 25) 이어받는 adopt는 가시를 피해 위쪽 구석으로 새로 길을 내지 못한다(추론). 로컬에서 TF 인형을 이긴 것은 그 인형이 가운데 가시를 안 놓기 때문이다. 가장 그럴듯한 단일 수정: **순서/adopt가 상대 가시를 본 첫 라운드(우리 가운데·x=0 줄 칸에서 r≤2)에 그 칸을 피해 위쪽 구석 Ti 칸으로 길을 다시 잡는 것**(추론; 서버 3판으로 확정한 것은 아님).

## v81 다시 잡기 (2026-11-30; 올리지 않음, 스위치 둘 다 꺼 둠)

**결론: 동작 변화 0개(활성 봇과 같음).** 막힌 걸음을 다시 잡는 장치 둘을 지었지만, 둘 다 tjorn 자리 A에서 CUTT 2/2 승 → 0/2 패를 만들어 켜지 않았다. 코드와 스위치(`race.reroute`, `lam.starve`)는 기본값 꺼짐으로 남긴다. 실험 폴더 `experiments/2026-11-30-v81-tjorn/`.

### 재현
- 서버 v61 자리 A 세 판(`520111ec` g7 Clankers, `7cbefafc` g1 Coreflood, `eeacdb3d` g5 Merch)의 리플레이로 인형 셋을 만들었다(`mkpup81.py`, 같은 칸·라운드의 가시를 그대로 놓음; `puppets/*61_tjorn_A.json.gz`).
- v80(활성) 대 인형: Coreflood에서 r200 Ti 0, 첫 Ti 하베스터 r332·r415, Clankers r200 Ti 160(위쪽 (0,1) r60 → r72 죽음). Merch 인형은 r170에 우리가 코어를 깨서 막힘이 재현되지 않음(인형은 대본이 끝나면 v75로 논다 — 서버 경주와 다름).
- 원인(로그 `DL econ.lambda tier hold 7+104 ti=17…106`): r71 뒤 adopt 빌더는 위쪽 구석 줄을 계획하지만(`chain.plan risk 0,1 detour`), 우리 코어 곁 적 가시가 위협 비트를 켜서 모든 하베스터·줄 짓기가 R* = 가시 2개 값(104–128 Ti)을 남겨야 하고, 그동안 unspike 가시·발사기·습격·다시 뽑기가 재고를 먼저 써서 재고가 5–106에 머문다. 순서 쪽에서는 빌더가 가시 곁을 그대로 걸어 r29·r39에 둘을 잃는다.

### 지은 것 (꺼짐)
| 스위치 | 내용 | 표시 |
|---|---|---|
| `race.reroute`(자리 dict) | 내 반쪽의 다음 6걸음·내 칸이 적 건물 위나 적 가시 r² 2 안이면 그 걸음들을 건너뛰고 막히지 않은 뒤 걸음 칸으로 8방향 우회해 걸어가 순서를 잇는다; 갈 곳이 없거나 12라운드 못 다가가면 adopt로 떨어짐 | `race-reroute <map> b<k> r<R> spike\|bld\|unit x,y i=../.. -> j`, `... rejoin i=..` |
| `lam.starve` (N, 코어들) | 빌더 기억에 내 Ti 하베스터가 N개 미만이면 하베스터·줄 짓기가 R*를 남기지 않음 | `starve-build b<k> r<R> hv=n ti=..` |

### 전/후 (tjorn 우리 자리 A, 씨앗 1 / 2)
| 상대 | v80(활성) | v81a(떨어뜨리기+starve) | v81(우회+starve) | v81n(우회만) |
|---|---|---|---|---|
| RUSHT | L r526 0 Ti · L r993 0 | L r148 210 · L r148 210 | L r176 0 · L r176 0 | L r160 0 · L r180 0 |
| CUTT | **W r1000 4,460 · W 2,740** | L 5,420/9,380 · L r265 | **L r303 · L r301** | **L r314 · L r248** |
| V75 거울 | L r921 8,440 · W r881 8,410 | 같음 | 같음 | 같음 |
| 인형 clankers61 (Ti r200 / 끝) | 160 / 180 · 160 / 570 | 550 / 700 | 390 / 1,780 | 340 / 350 |
| 인형 coreflood61 | 0 / 1,490 · 0 / 4,200 | 10 / 1,400 · 10 / 1,840 | 0 / 820 · 10 / 270 | 0 / 1,420 · 30 / 1,800 |
| 인형 merch61 | 1,320 / 1,320 | 1,700 / 2,060 | 1,320 (안 켜짐) | 1,320 (안 켜짐) |

- 인형 판은 모두 우리 승(코어 파괴, r170–r921)이라 끝 Ti는 판 길이에 따라 다르다. r200 Ti로 보면 Clankers 인형만 160 → 340–550으로 올랐고 Coreflood 인형은 0 그대로다(가시 (6,15)(7,15)(4,11)(0,11)(1,8)(1,10)이 위쪽 구석으로 가는 두 길을 다 막고, 재고가 줄·가시에 먼저 쓰임).
- CUTT 패의 원인: CUTT가 r24에 우리 가운데 광석 (8,16)에 거너를, r26에 (10,17)에 가시를 놓는다. 우회는 b1이 그 걸음을 건너뛰게 하고(v80은 25라운드 기다림), starve는 위협 중에도 줄을 지어 답할 재고를 없앤다. 둘 다 따로 켜도 CUTT 0/2.
- 다른 지도(aland·senja·fano 대 RUSHT 두 자리, 씨앗 1): v81a 켬 상태로도 승자·라운드·Ti 같음. 꺼 둔 최종 코드(hash `d4298eef09c4a155`)는 tjorn 대 CUTT 씨앗 1·2, RUSHT 씨앗 1, 거울 씨앗 2에서 v80과 승자·라운드·Ti까지 같음.
- 예외·시간 초과: 이 짓기의 판 모두 Traceback 0, tled 0, 인형 오류 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0.

### 다음 후보 (추론)
- 우회는 "건너뛰기"가 아니라 가시를 깨는 빌더 공격(2 Ti)·위협 범위가 넓은 거너를 피하는 길 찾기가 필요하다. starve는 위협이 코어를 칠 수 있는 것(거너·센티넬·러시)일 때는 꺼야 한다 — 가시만 본 판(코어를 못 침, R-spike 코어 제외 r² 2)에서만 켜는 조건이 다음 시험.

명령: `python3 -I $E/mkpup81.py $S/v61/rep`; `python3 -I experiments/2026-11-30-gauntlet/run.py $S/up <bot> $S/g_<bot> --base v75 --maps tjorn --seats A --seeds 1 2 --pupdir $E/puppets`; `PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/up $S/rg $E/jobs*.txt > $E/res*.jsonl`; `python3 -I $E/summ81.py`, `python3 -I $E/ana81.py A REPLAY... [--q]`.
- 결과 파일: `res.jsonl`의 `v81`은 표의 v81a(그때 `v81r` = 떨어뜨리기만), `res2` = v81, `res3` = v81n, `res4` = 꺼 둔 최종 코드(`v81off`). 인형 판 표는 gauntlet 출력(스크래치)에서 옮김.
