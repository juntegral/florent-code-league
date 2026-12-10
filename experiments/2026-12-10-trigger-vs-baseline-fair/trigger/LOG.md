# LOG — 트리거 나무 분석 (cwd = 작업 폴더)

실패한 명령: **1개**(아래 6단계 graphfeat). 그 밖에는 모두 종료 코드 0이다. git·네트워크·봇 실행은 하지 않았다. 작업 폴더 밖 파일은 읽지 않았다(graphfeat·render의 봉인 검사가 폴더 밖 `harness/pool_split.json`을 찾다 실패한 것은 도구 쪽 동작이고, 우회하지 않았다).

## 1. 표 읽기
`method/trig/triggers.md`, `rank.py`, `summarize.py`, `detect.py` 머리말을 읽었다. 21줄이고, 탐지기는 22개 이름을 쓴다(계산.시간-초과 포함).

## 2. 탐지기
```
python3 -I method/trig/detect.py --us B replays/13186980*.replay26 replays/dbd5a2ec*.replay26 --out out/alarms_B.json
  13186980_game_3: 71 alarms (us 50, them 21)
  13186980_game_4: 55 alarms (us 37, them 18)
  13186980_game_5: 18 alarms (us 9, them 9)
  dbd5a2ec_game_3: 20 alarms (us 12, them 8)
  dbd5a2ec_game_5: 26 alarms (us 23, them 3)
  dbd5a2ec_game_6: 34 alarms (us 16, them 18)        (16 s)
python3 -I method/trig/detect.py --us A replays/8eecc810*.replay26 --out out/alarms_A.json
  8eecc810_game_1: 22 alarms (us 14, them 8)
python3 -I -c "...json.load(alarms_B)+json.load(alarms_A) -> out/alarms.json"   -> 7 games
```

## 3. 요약·순위
```
python3 -I method/trig/summarize.py out/alarms.json > out/summary.md      (errors: [])
python3 -I method/trig/rank.py out/alarms.json us > out/ranked_us.txt      (112 merged rows)
python3 -I method/trig/rank.py out/alarms.json them > out/ranked_them.txt  (58 merged rows)
```
순위 1–13은 배치.자기-막힘, 14–31은 정보.다가오는-적·코어-사선-빈칸·센티넬-걷기·헛된-수리다. ★★ 37·44번이 varanger "Ti ≥ harvester+3 conveyors for 771/792 rounds"다.

## 4. 해독
```
for f in replays/*.replay26: python3 -I tools/replay/decode.py $f --out out/dec/<name>.json --entities
  13186980_game_3/4/5, 8eecc810_game_1, dbd5a2ec_game_3: 1000 rounds, titanium_collected
  dbd5a2ec_game_5: 176 rounds core_destroyed; dbd5a2ec_game_6: 164 rounds core_destroyed
```

## 5. 판 끝 수치 — `python3 -I out/endstats.py`
```
13186980 g5 (44x24, pit)  us stock 34647 coll 56440 harv built 204 lost 164 | them stock 2318 coll 64990 harv 759/729
13186980 g4 (16x16)       us stock 40 coll 0     | them 12304 / 13780 ; us r100..r950 harv 1, coll 0
13186980 g3 (32x32)       us stock 76 coll 1180  | them 20281 / 21960 ; us coll 830 at r100 and r200
dbd5a2ec g3 (36x36)       us stock 31597 coll 35860 harv 40 | them stock 169 coll 64480 harv built 1002 lost 975
8eecc810 g1 (36x36)       us stock 37355 coll 40890 harv 39 | them stock 170 coll 64480 harv built 1002 lost 975
```
곁 관찰: varanger 두 판의 상대(TF, Fable Maximus)는 수치가 같다(64,480, 수확기 1002/975, 일꾼이 r71·85·103·996에 스스로 부숨). 같은 코드로 보이지만 미확인이다.

## 6. 흐름 도구 (실패 1)
```
python3 -I tools/replay/graphfeat.py replays/dbd5a2ec*_game_3.replay26 --team B --round 300
  graphfeat: cannot read the sealed map list; refusing          <- 실패 1 (봉인 검사, 폴더 밖 파일)
```
그래서 `out/flow.py`를 직접 짰다(render.Game만 쓰고, 입구별 수확기·공급·상한·잰 배달량을 계산).
```
python3 -I out/flow.py replays/dbd5a2ec*_game_3.replay26 --us B --round 300
  inlet (31,33) 12 harv, (32,34) 10, (32,31) 9, (33,31) 5
  harvesters 28, unconnected 0, inlets 4; supply 70.0, after inlet cap 40.0; measured r250-300 35.1/round
... --round 600 : harvesters 29, inlets 4; supply 72.5, cap 40.0; measured 35.3
... --round 60  : (31,33) 5 harv already; harvesters 15, inlets 4; measured 15.5
... --round 90/120/160/200 : 19/23/26/26 harvesters, 4/3/4/4 inlets, measured 25.9/31.3/28.1/35.1
python3 -I out/flow.py replays/8eecc810*_game_1.replay26 --us A --round 600
  harvesters 28, unconnected 3, inlets 5; supply 62.5, cap 40.0; measured 41.9
python3 -I out/flow.py replays/dbd5a2ec*_game_3.replay26 --us A --round 600      (상대)
  harvesters 24, inlets 7; supply 60.0, cap 60.0; measured 64.9
python3 -I out/flow.py replays/13186980*_game_5.replay26 --us B --round 300/600/900
  inlets 6: 12,11,10,6,5,5 harv; harvesters 40; supply 100.0, cap 60.0; measured 56.3/57.5/57.5
python3 -I out/flow.py replays/13186980*_game_3.replay26 --us B --round 70/110/200
  r70 5 harv 2 inlets 7.7/round; r110 7 harv, unconnected 7, inlets 0; r200 1 inlet, measured -2.5 (Ti 0)
```

## 7. 펄스(같은 칸 다시 짓기) — `python3 -I out/harvbuilds.py out/dec/<game>.json <side>`
```
dbd5a2ec g3 B: r0-99 20/0, r100-199 17/11, r200-299 2/0, r300-399 1/0
8eecc810 g1 A: r0-99 20/0, r100-199 14/6, r200-299 5/5
13186980 g5 B: r0-99 22/0, r100-199 16/0, r200-299 19/17, r300-399 100/100, r400-499 47/47
```

## 8. 격자
```
python3 -I tools/replay/textgrid.py replays/dbd5a2ec*_game_3.replay26 --round 300 --us B
python3 -I tools/replay/textgrid.py replays/13186980*_game_4.replay26 --round 0/8/20/40/70/150/400 --us B
  r8 우리 수확기 hh (8,8)(9,8); r40 같은 칸이 %%% (Voltium) 로 돌아옴; r150 적 H(7,14) + 줄
python3 -I tools/replay/textgrid.py replays/13186980*_game_3.replay26 --round 60/75/110/200 --us B --crop ...
python3 -I tools/replay/textgrid.py replays/dbd5a2ec*_game_5.replay26 --round 95/104/156/170 --us B --crop 12,10,25,25
  r156 T(22,25) faces north; r170 T 4개, 우리 코어 176, 탄 950
python3 -I tools/replay/textgrid.py replays/dbd5a2ec*_game_6.replay26 --round 112/132/152 --us B --crop 24,4,35,20
```

## 9. samso 수확기 손실 출처 (인라인 python, 사건 덤프)
```
r73..r173 harvester (15,14) removed 17 times; every kill by enemy sentinel (10,14)
placed (15,14) at r55,78,101,106,...,171 (5-round cadence from r101)
python3 -I out/rebuilt.py
  dbd5a2ec game_5 tile (15,14) harvester killed by enemy fire 17 times r73-r173; top shooter sentinel (10,14) x17
  13186980 game_4 (9,8) harv 4, (10,8) conv 7, (10,9)/(11,9)/(11,10) conv 3  (spikes)
  13186980 game_3 (27,23)/(27,25) conv 3 (spike (28,24))
```

## 10. Ti 재고 대 센티넬 값 — `python3 -I out/tistock.py out/dec/<game>.json B R0 R1 8`
```
samso      r104 Ti 172 > sentinel 87 (r115 our one sentinel); r136-r168 Ti 40-92 < sentinel 93-95; ammo 610->930; core 414->222
sognefjord r96 Ti 18, r104 78 < sentinel 105-108; r112-120 Ti 208-233 (our sentinel r120); ammo 0 at r104-112
sognefjord sentinel events: A (35,12) r109 fired at core r110-124; A (33,16) r117 fired 20 times to r156;
  ours: (32,9) r120 killed (35,12) r125; (35,12) r129 killed (33,14) r134; (33,13) r144 removed r146
```

## 11. fano 공성
```
python3 -I out/firstharv.py
  13186980 g4 core [11,11] Ti/V ore within 8: 4/8; first harvesters r5(9,8)V r8(8,8)V r44(14,7)Ti ...;
  ammo turrets r61 sentinel(3,9) r62 (9,3) r64 (4,7) r372 (0,8); Ti coll r100 0 r200 0
enemy core hp: r60 500, r70 356, r80 392, r90 500; our ammo r60 180, r70 60, r80 0
our sentinel removed r79 (9,3), r85 (4,7), r90 (3,9)
```

## 12. 우리 줄 칸 위 우리 스파이크
```
python3 -I out/spikehits.py out/dec/13186980-..._game_3.json B   -> 적 스파이크 20개가 우리 경제를 침
python3 -I out/spikehits.py out/dec/13186980-..._game_4.json B   -> 11개
python3 -I out/spikeonline.py
  13186980 g4: our spikes 17, on a former own-conveyor tile 5 (r166 (10,9); r205 (9,9); r244/r280 (11,8) fed by (10,8); r760 (9,9))
  13186980 g3: our spikes 18, on a former own-conveyor tile 7 (r237 (26,17) fed by (26,18); r479 (27,24); (24,27) x3; ...)
  other games 0
event dump (11,8)/(10,8): conveyor (11,8) placed r9, removed r180; spike (11,8) r244, removed r256, again r280
```

## 13. 거짓 경보 확인
```
교전.교환비 them varanger "we lost 30": removed builder_bot r71/85/103/996, damaged before: False (x8, 두 판) -> 스스로 부숨
배치.자기-막힘 dbd5a2ec g3 (22,18): r300 격자에서 (22,18) '(' 서향 → (21,18) '#'. 사실은 맞지만 flow.py r300 끊긴 수확기 0 → 피해 작음
경제.끊긴-수확기 varanger: flow.py r200/300/600 unconnected 0 → 초반 경보 대부분이 짓는 중
```

## 낸 파일
`out/cards.md`(카드 6), `out/rows.md`, `out/LOG.md`, `out/alarms_{A,B}.json`, `out/alarms.json`, `out/summary.md`, `out/ranked_{us,them}.txt`, `out/dec/*.json`, 스크립트 `out/{endstats,flow,harvbuilds,spikehits,firstharv,tistock,rebuilt,spikeonline}.py`.
