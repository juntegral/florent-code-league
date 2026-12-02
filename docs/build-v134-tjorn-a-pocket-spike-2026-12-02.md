# v134 짓기: tjorn 자리 A — 주머니 (7,10)에 자리 B의 답을 그대로 (2026-12-02)

실험 폴더 `experiments/2026-12-02-v134-tjorn-a-pocket-spike/`. 올리지 않음(메인이 올림). 출처: 사용자 기보 리뷰 2026-12-02 00:2x UTC(`docs/RULINGS.md`, 말 그대로) "(가) 스파이크를 먼저 그 길목에 배치", 앞 짓기 `docs/build-v129-tjorn-choke-2026-12-02.md`, 지도 해석 `docs/choke-graph-2026-12-02.md`.

## 0. 요약

@@SUMMARY@@

## 1. 자리 B의 답은 어디서 오나 (로컬 해독, 바탕 = 이 짓기 전 머리 123d009)

바탕 대 TF 인형 tf92b(자리 B) 씨앗 1의 우리 표시(`pocket134.py REPLAY B --marks`):

```
r6  race-drop tjorn core r6 enemy            (코어가 r² 36 안에 TF 일꾼을 봄 → S_CTRL DROP)
r6  race-adopt tjorn core r6 workers=1       (race 일꾼은 일꾼 0 하나뿐)
r9  DL defense.rush open r9 b2@9 ... 14,10   (r8-10에 새로 낳은 일꾼 b1 b2 b3이 그 보초에 rush를 엶)
r16 DL defense.rush spike r16 b2@9 ... 15,9  (가시 (15,9))
r25 DL defense.rush sentinel r25 b1@8 ... 16,8  (맞보초 (16,8) 남서향)
```

- TF 보초 (14,10)은 r9–28(서버 19/19 r25에 죽음). 우리 r100 Ti 모음 210(서버와 같음).
- 즉 자리 B의 (15,9) r16과 맞보초는 **race 순서 데이터가 아니라 보통 수비 `defense.rush`(`bots/v15/defend.py` `rush()`)**다. 순서(v123 = v70 손 순서 + 지뢰, `race_sched_v123.py`)에는 (15,9)도 (17,10)도 없다. 조건 셋: (1) race 순서가 일꾼 하나뿐이라 코어가 r6 DROP 뒤 r8–10에 자유 일꾼 셋을 낳음, (2) Ti 346–467, (3) Voltium 하베스터 (12,15)가 r12쯤 서서 r21부터 탄약(20–40)이 있어 맞보초를 지을 수 있음.

자리 A의 같은 판(바탕 대 tf92a 씨앗 1):

```
r6  race-drop tjorn core r6 enemy
r6  race-adopt tjorn core r6 workers=4       (v84 순서의 race 일꾼 넷이 모두 일꾼 자리를 차지)
r19 DL defense.rush open r19 b5@19 ... 7,10  (r17/r18에야 새 일꾼 둘 — 코어가 맞은 뒤의 alarm 몫)
r43 DL defense.rush open r43 b4@18 ... 7,10
r50 DL defense.rush spike r50 b4@18 ... 6,9  (첫 가시가 r50)
r71 race-drop tjorn b0..b3 r71               (race 일꾼 넷은 r71까지 순서를 지킴)
```

- 그 사이 r17·r18에 난 두 일꾼은 (5,14)·(5,15)에서 r19–r43 코어만 고쳤다(`paths.py` 경로: 25라운드 제자리). Ti는 r6–r15 354–364로 남아 있었고(쓸 일꾼이 없음), r18 뒤 107–124(고치기 Ti를 남기는 rush_heal_keep에 가시값이 못 미침). 탄약은 r0–r60 내내 0(순서에 Voltium 하베스터 없음) → 맞보초는 지을 수 없다.
- 서버 2bda05fc g5(v93, 자리 A 승)도 같은 모양: 우리 첫 가시 (6,9) r51, (8,11) r88, 보초 r101에 부서짐.
- 그래서 자리 A에 빠진 것은 규칙이 아니라 **r9–r16에 집에 있는 자유 일꾼 하나**다. 탄약이 없으니 자리 B의 둘째 수(맞보초)는 못 옮기고, 가시 둘로 대신한다: (7,10)을 치는 우리 쪽 칸은 (6,9)·(6,11)뿐이고(나머지 (8,10)·(8,11)은 벽 너머), 가시 둘이면 12×2/4 = 6/라운드로 고치는 일꾼 하나의 4/라운드를 넘는다(R-SPK-01, R-HEAL-01; 사용자 말 "두 인접한 공간 중 메인 코어에 가까운 공간 둘에 스파이크").

### 1.1 거울 확인

tjorn은 x 거울이고 **x' = 21 − x**다(20 − x가 아님): 코어 (3,13) 2×2는 x 3..4, (17,13)은 x 17..18 → 3↔18, 4↔17. 주머니 (7,10)↔(14,10), 문 (8,10)↔(13,10), 도구의 D 칸 (6,9)↔(15,9)(`python3 -I tools/chokes.py tjorn`의 두 자리 표가 같은 수를 줌). 그래서 B의 가시 (15,9)의 거울은 (6,9), 서버 맞보초 (17,10)의 거울은 (4,10)(동향이면 (7,10)·(8,10)을 함께 지나는 줄), 로컬 맞보초 (16,8)의 거울은 (5,8)이다.

## 2. 짓기 (`bots/v15/pocket.py` "walk", `bots/v15/mapcfg.py` 끝)

```
MAPCFG["tjorn@3,13"] = dict(MAPCFG.get("tjorn@3,13", {}), **{"pocket.spike": (6, (5, 12), None, (7, 10), (8, 10),
                                                                             {"walk": ((6, 11), (6, 9)), "by": 30})})
```

- 문(Hook, 코어 차례 앞): r6–r30의 코어 차례마다, **우리 코어가 (7,10)에 적 건물을 보는 첫 라운드**에 (5,12)에 일꾼 하나를 낳는다(Ti ≥ 일꾼 + 가시 2 + 20; 모자라면 다음 라운드에 다시; 한 판에 한 번). 코어 시야 r² 36 안: (7,10)은 코어 (3,13)에서 d² 18. TF는 r9에 지으므로 r10에 낳음.
- 걷는 일꾼(`PocketWalker`; 첫 차례에 (5,12)에 있고 (7,10)에 적 건물이나 (8,10)에 적 일꾼이 보이는 일꾼): (6,11)의 동서남북 이웃 (5,11)·(6,12) 중 하나로 걸어 가시, 그다음 (6,9)의 유일한 이웃 (5,9)로 걸어 가시. 이미 내 가시가 있거나 다른 건물이 있는 칸은 건너뜀, 한 칸이 12라운드 안에 안 되면 건너뜀. (7,10)에 적 건물도 (8,10)에 적 일꾼도 안 보이면 남은 칸을 짓지 않고 끝("clear"). 끝나면(다 지음 / clear / 25라운드) 보통 일꾼(`builder.Builder`)으로 이어 놂 — 그 뒤의 고치기·rush는 보통 수비.
- 왜 (6,11) 먼저: (5,12)에서 한 걸음(r11 이동, r12 가시)이고, (6,9)는 (5,9)까지 다섯 걸음. 거꾸로(W2: (4,12)에서 (6,9) 먼저)는 tf92a 씨앗 1에서 보초가 r24에 죽어 W1(r20)보다 늦었다(옛 문 "S 일꾼"으로 r9 낳음; 3.3절). (6,11)은 남서향 보초의 줄 위 칸이라 보초가 그 가시를 쏠 수도 있다(위험 5절).
- 문을 "(7,10)의 적 건물"로만 둔 까닭: 처음 꼴(문에 "(8,10)의 적 일꾼"도 넣음)의 첫 판에서 SENTRY의 일꾼이 r25에 (8,10)을 지나갔다(그 판은 Ti가 모자라 낳지 않아 바탕과 같았음). 지나가는 일꾼에 Ti를 쓰지 않고, 실제 위협(그 칸의 건물)에만 답한다 — 자리 B의 rush도 건물(보초)에 열린다. 값: TF에 대해 1라운드 늦음(r9 → r10 낳음).
- 켜짐 표시: stdout `DL pocket.spike spawn r.. c .. 5,12 walk at=5,12 ti=..`, `DL pocket.spike spike r.. b?@.. 6,11 walk at=6,11 ti=..`, `... 6,9 walk at=6,9 ...`, `DL pocket.spike free ... walk done|clear|time`, 같은 색 점(`params.DL_COLOURS` (246, g, 200)). 리플레이: 우리 가시 (6,11)·(6,9)가 r10–r20에 섬.
- 다른 칸·자리: `pocket.spike`는 `tjorn@3,13`에만 있다. (7,10)에 r30까지 적 건물이 없는 판은 바탕과 판까지 같다(코드상 Hook은 `held`만 보고 아무것도 안 함; 4절에서 판으로 확인).
- 안 건드린 것: tjorn A의 race 순서(v84, race.tree 꺼짐 v93부터), v112 `track.share`/`land.intercept`, v119 `track.word "free"`, v85 `lam.size`. 자리 B(`tjorn@17,13`)는 그대로.

## 3. 시험

@@TESTS@@

## 4. 판정, K5, 위험

@@VERDICT@@

## 5. 다시 돌리는 법

```
S=<스크래치>; E=experiments/2026-12-02-v134-tjorn-a-pocket-spike
python3 -I experiments/2026-11-29-v37/mkup.py $S/b 123d009 && mkdir -p $S/up && cp -r $S/b/v75 $S/up/v75     # 바탕 = 이 짓기 전 머리
python3 -I experiments/2026-11-29-v37/mkup.py $S/b4 --src bots/v15 && cp -r $S/b4/v75 $S/up/W1              # 팔 = 이 짓기의 머리
python3 -I $E/mk134.py $S/b4/v75 $S/up W2 W9                       # 다른 칸 순서(3.3절; 옛 문으로 시험한 꼴)
python3 -I bots/arch/mk.py $S/arch --src bots/v15                  # RUSHT CUTT SPIKER SENTRY
python3 -I $E/mkjobs134.py $E
python3 -I $E/run134.py $S $E/jobs_v134.txt $E/res_v134.jsonl --par 2        # 씨앗 1-6 (+ 같음 시험)
python3 -I $E/run134.py $S $E/jobs_fresh134.txt $E/res_fresh134.jsonl --par 2  # 씨앗 7-12
python3 -I $E/sum134.py $E/res_v134.jsonl --arm W1
python3 -I $E/pocket134.py <리플레이> A --marks --late 60          # 한 판의 주머니 숫자와 표시
```
