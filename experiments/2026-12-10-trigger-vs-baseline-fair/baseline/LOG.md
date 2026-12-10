# 작업 기록

작업 폴더: `scratchpad/fair/base` (모든 명령은 여기서 실행). 폴더 밖 파일 읽기, git, 네트워크, 봇 실행은 하지 않았다.

**실패한 명령: 1개**
- `python3 -I tools/replay/graphfeat.py replays/13186980-..._game_5.replay26 --team B --round 400 --out ...` → `graphfeat: cannot read the sealed map list; refusing` (exit 1). 이 도구는 작업 폴더 밖 `harness/pool_split.json`을 읽어야 돌아간다(graphfeat.py:562-567). 지침상 폴더 밖 파일을 읽지 않으므로 우회하지 않았다. 대신 같은 규칙(doc:1159, 1167, 1169, 1183, 1219, 1223)으로 줄 흐름만 세는 `out/flow.py`를 짰다. `textgrid.py`는 `render.Game`을 직접 써서 이 가드 없이 돌았다.

내가 짠 스크립트(모두 `out/`, 표준 라이브러리와 `tools/replay/render.Game`만 씀):
- `curves.py` 판별 체크포인트 곡선(재고, 수집, 구간 속도, H/C/S/B, 포탑, 코어 HP)
- `births.py` 종류별 출생·죽음 수(100라운드 묶음)
- `botpos.py` 일꾼 위치 추적
- `flow.py` 한 라운드의 입구별 하베스터 수와 수집 상한
- `joinfull.py` 하베스터를 지을 때 이미 4개 이상이던 입구에 붙었는지
- `firstharv.py` 첫 하베스터들(광석 종류, 코어 거리, 죽은 라운드)
- `rebuilds.py` 적 사격에 죽고 같은 칸에 다시 지은 건물

## 1. 해독과 꼬리표 (7판)

```
for g in <7판>; do python3 -I tools/replay/decode.py replays/$id.replay26 --out out/dec/<8자>_<n>.json --entities
                  python3 -I tools/replay/losstag.py replays/$id.replay26 --us $us --out out/dec/<8자>_<n>.tag.json; done
```
```
13186980_5 1000r A승 titanium_collected   tags ECONOMY_RACE            us 56440 / them 64990
13186980_4 1000r A승 titanium_collected   tags LATE_TITANIUM, SPIKE_STRANGLE r127, STRIKE_FAILED r62   us 0 / them 13780
13186980_3 1000r A승 titanium_collected   tags LATE_TITANIUM, SPIKE_STRANGLE r81, STRIKE_FAILED r285   us 1180 / them 21960
dbd5a2ec_6  164r A승 core_destroyed       tags CORE_RUSHED r110 (sentinel)   us 1880 / them 1410 수집
dbd5a2ec_5  176r A승 core_destroyed       tags CORE_RUSHED r104 (sentinel)   us 1480 / them 1590 수집
dbd5a2ec_3 1000r A승 titanium_collected   tags ECONOMY_RACE            us 35860 / them 64480
8eecc810_1 1000r B승 titanium_collected   tags ECONOMY_RACE            us 40890 / them 64480
```
- 우리 쪽 시간 초과·stdout 오류: 7판 모두 0. inari의 `tle` 사건 47건은 모두 상대(A) 것이다(r202~339).
- dbd5a2ec_3의 A와 8eecc810_1의 B(상대 둘, 같은 varanger)는 곡선이 라운드마다 같다(r100 3330, r200 10070, 끝 64480). 같은 봇으로 본다.

## 2. 묶음과 첫 갈림

| 판 | 묶음 | 첫 갈림 | 근거 |
|---|---|---|---|
| 8eecc810_1 varanger | 경제 | r30~100 속도 11→30 대 19→57.6. r100에 입구 상한 도달 | curves, flow |
| dbd5a2ec_3 varanger | 경제 | 같음(r100 우리 34.0 대 57.6). r100부터 상한 40 고정 | curves, flow r30~300 |
| 13186980_5 inari | 경제 | r300까지 우리가 앞섬(14,500 대 13,250). r300 이후 우리 60 고정, 상대 65~79 + 재고 소진 | curves, flow, births |
| 13186980_3 aland | 가시 | r62~98 적 일꾼이 집 광석 옆에 가시(24,17)(29,23)(25,29) → r100 수집 830에서 멈춤 | textgrid, 적 가시 수명 |
| 13186980_4 fano | 가시 | r5/r8 첫 하베스터 둘이 중앙 볼티움, r24 가시에 죽음 → Ti 수집 0으로 끝 | firstharv, textgrid |
| dbd5a2ec_6 sognefjord | 코어 | r100 적 일꾼이 코어 옆(34,11), Ti 28 → r109부터 센티넬 6기 | textgrid, 수명 |
| dbd5a2ec_5 samso | 코어 | r101~173 (15,14) 재건 17회가 Ti를 태움, r104부터 코어 피해 | rebuilds, 사건 |

## 3. 경제 곡선과 입구 상한

`python3 -I out/curves.py out/dec/<판>.json <우리>` 발췌:
```
13186980_5 r300 us col 14500 rate 59.5 H=40 C=208 | them 13250 rate 64.7 H=30 C=147
           r999 us ti 34647 col 56440 rate 60.0   | them ti 2318 col 64990 rate 73.7
8eecc810_1 r100 us col 2130 rate 30.0 H=20 C=85   | them 3330 rate 57.6 H=24 S=21
           r999 us ti 37355 col 40890 rate 44.2 H=28 C=186 B=8 | them ti 170 col 64480 rate 72.3
dbd5a2ec_3 r999 us ti 31597 col 35860 rate 37.7 H=29 C=195 B=8 [min18] | them col 64480
```
`python3 -I out/flow.py <REPLAY> <TEAM> <R>`:
```
dbd5a2ec_3 B r300: harvesters 28, inlets 4: (31,33) 12, (32,34) 10, (32,31) 9, (33,31) 5 -> bound 40.0 (free-flow 70.0)
  r30 bound 15.0 | r60 37.5 | r100 40.0 | r150 37.5 | r200 40.0 | r300 40.0
8eecc810_1 A r500: harvesters 28, inlets 5: 11, 9, 4, 4, 4; no path (10,11)(12,16)(20,8) -> bound 50.0
8eecc810_1 B r500 (상대): inlets 7: 6, 6, 4, 4, 4, 3, 1 -> bound 60.0
13186980_5 B r600: harvesters 40, inlets 6: 12, 11, 10, 6, 5, 5 -> bound 60.0 (free-flow 100.0)
13186980_5 A r600 (상대): harvesters 30, inlets 8 -> bound 75.0
```
상한과 실제 속도: inari 우리 60/60.0, varanger 우리 50/44.2, 40/37.7, 상대 60 + 펄스 7.5 = 67.5.

`python3 -I out/joinfull.py <REPLAY> <TEAM> <R>` 마지막 줄:
```
dbd5a2ec_3 B 300: harvesters 23, built onto an inlet already at >= 4: 8
8eecc810_1 A 300: harvesters 22, built onto an inlet already at >= 4: 2
13186980_5 B 280: harvesters 40, built onto an inlet already at >= 4: 11
```

## 4. 펄스(하베스터 재건)

`python3 -I out/births.py out/dec/<판>.json`:
```
8eecc810_1 A harvester born {0: 20, 100: 14, 200: 5}            (r300 이후 0)
8eecc810_1 B harvester born {0: 39, 100..800: 100 each, 900: 163}
dbd5a2ec_3 B harvester born {0: 20, 100: 17, 200: 2, 300: 1}
13186980_5 B harvester born {..., 300: 100, 400: 47}            (r446 이후 0)
13186980_5 A harvester born {..., 400: 47, 500: 200, 600: 195, 700: 96, 800: 92, 900: 99}
```
상대 펄스 칸(8eecc810 B, r100 이후 재건): `[((28, 34), 895), ((27, 34), 65), ...]`. textgrid r500 crop 26,26,35,35에서 (28,34)→(29..31,34) 동향→(32,34) 북향→코어이고, `flow.py` 기준 그 입구가 받는 하베스터는 1개다.
inari 우리 펄스: 164회 모두 (39,21), r283~446. `out/botpos.py ... B 440 999 20` → r500~980 `1397:(27,23)` 정지. r480~500에 (42,19)에서 (27,23)으로 걸어감.

## 5. TF 코어 파괴 두 판

sognefjord 적 포탑(수명 질의): launcher (5,11)(11,11)(16,12)(22,12) r1~9, launcher (16,11) r34~, spike (28,12) r9~24, sentinel (35,12)W r109, (33,16)N r117, (33,14)N r122, (33,15)N r133, (29,15)NE r140, (30,15)NE r158. 우리 sentinel r120, r124, r129, r144, r156.
`out/curves.py out/dec/dbd5a2ec_6.json B 10,...,160`: r100 ti=28 hp=500, r110 ti=168 hp=482, r140 hp=376, r150 hp=200, r160 hp=60.

samso: 적 sentinel (10,14)E r70~, (25,20)W r103, (22,25)N r154, (25,24)NW r161, (21,25)N r166, (21,24)N r170, (17,23)NE r174. 적 직선 사격 76회 중 (10,14)가 34회.
`python3 -I out/rebuilds.py out/dec/dbd5a2ec_5.json B` → `(15,14) harvester placed 17 killed 17 by {'sentinel': 34}`.
사건(r101~123): `[101,'place',...,'harvester',15,14,30]`, `[101,'fire','A','sentinel',10,14,15,14]`, `[101,'damage',...,-18,12]`, `[103,'fire',...]`, `[103,'damage',...,-18,-6]`, `[103,'remove',...]`. r106·111·116·121에 같은 주기로 되풀이.
r95 이후 우리 배치: `Counter({'harvester': 15, 'sentinel': 1})`. r100~170 우리 Ti 73~184, 탄약 280→950.

## 6. fano

`python3 -I out/firstharv.py out/dec/13186980_4.json B 10`:
```
r  5 ( 9, 8) Volt died 24  own-core 3
r  8 ( 8, 8) Volt died 24  own-core 3
r 44 (14, 7) Ti died None  own-core 4
r112/128/529/705 (8|9, 8) Volt, all killed
```
(14,7) 둘레 수명: `B harvester (14,7) None 44 None`, `A conveyor (11,4) west 44`, `A harvester (11,5) 46`, `A conveyor (12,4) west 47`, `(12,5) north 49`, `(13,5) west 53`, `(14,5) west 55`, `(14,6) north 57 None`. 우리 컨베이어는 (14,7) 둘레에 한 번도 생기지 않았다.
`out/curves.py`: 우리 col=0, r10부터 r999까지.

## 7. aland

적 가시(코어 체비셰프 ≤10) 수명: `(29,23) cheb 4 76→695`, `(25,29) cheb 2 89→395`, `(24,26) 352→449`, `(25,28) 363→410` …
`aland enemy heals on (25,29): 21 rounds 96 - 121`
`damage events on it [(94,28),(98,28),(102,28),(106,28),(110,28),(114,28),(118,28),(383,28),(387,16),(391,4),(395,-8)]`
우리 가시 (26,30) r93~122(hp_min 0), (26,29) r382~396, 다시 r401~.
`firstharv.py`: 집 하베스터 (24,29) r5→98, (29,24) r7→85 죽음. `curves.py`: col r100 830 → r999 1180.

## 8. 읽은 코드

`src/bots/v16/` 전부: main, const, core, log, comms, econ, builder, defense, raid, mem, nav(hop.py, turret.py는 카드와 무관해 읽지 않음).
카드가 기대는 줄: econ.py:24, 92, 128-131, 186-209, 291-298, 337-345, 363-404(395); defense.py:78-85, 91-106, 243-257, 283-302, 433; nav.py:245-311(262); mem.py:27, 207-229, 315-358; builder.py:171-186.

## 9. 다루지 않은 것·미확인
- 서버 판에는 일꾼 DL 줄이 없다(log.py 머리말). 그래서 일꾼 기억(mem.harv, load)의 실제 값은 모두 미확인이다.
- resource move가 실제로 어느 코어에 들어갔는지(카드 6)는 해독기가 라운드별로 남기지 않아 줄 모양으로만 추론했다.
- 지뢰: 전투 4판에서 우리 지뢰는 0개였고, 평화로운 varanger/inari에서는 13~19개였다(`defense.py:433`이 재고 300 이상일 때만 깐다). TF 판에서 코어 사선 칸을 막았을지는 확인하지 못해 카드로 내지 않았다.
