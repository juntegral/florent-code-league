# 인형 관문(puppet gauntlet) — 상위 팀 × 지도 × 자리 칸마다 로컬 대리 상대 (2026-11-30)

맡은 일(메인 세션): TFP(`experiments/2026-11-30-v70-tfb/`, TF의 해독한 자리 A 판을 빌더마다 되풀이; fano 서버 패배를 r118 그대로 재현)를 일반화해, 상위 7팀이 우리를 이긴 서버 판(우리 판 ≥ 46)이 있는 모든 칸에 대리 상대("인형")를 만들고, 서버에 올리기 전에 칸별 고침을 시험할 수 있게 한다. 봇 동작(MAPCFG·params)은 건드리지 않음. 올리지 않음.

## 1. 쓰는 법 (레포 뿌리에서)

```
E=experiments/2026-11-30-gauntlet; S=<스크래치>
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15        # 시험할 봇 폴더(v65 = 활성 입구 V65)
python3 -I $E/run.py $S/up v65 $S/g [--maps M ...] [--teams tf clankers ...] [--seats A B] [--seeds 1 2] [--par 4] [--fid] [--md OUT.md]
python3 -I $E/summ.py $S/g/res.jsonl v65 [--md OUT.md]                   # 칸 요약·진 칸 순위
python3 -I $E/mkpup.py                                                    # 인형 대본을 다시 만듦(새 정찰 판이 들어왔을 때)
```

- `run.py`: 칸마다 인형 폴더를 `$S/g/pup/<칸>/`에 짓고(`--base`(기본 v65) 폴더의 `main.py` → `real_main.py`, `pup_main.py` → `main.py`, `pup_cfg.json` = 대본 + 지도 벽), BOT을 그 칸의 우리 자리에 앉혀 `fcode run --tle 10 --json`. 판마다 JSON 한 줄(`$S/g/res.jsonl`에 덧붙임), 끝에 칸 표(승패, Ti 우리/그들, 코어 파괴 라운드, 인형 오류·우리 Traceback·시간 초과).
- `--fid`: 그 칸의 원판(서버에서 진 우리 판)을 git에서 다시 지어(`$S/g/old/vNN`, v46 47b62a9·v47 a64ee63·v48 2d39b55 입구 v60, v49 a3f067f 입구 v65 — `ops/our_versions.json`의 code; 지은 폴더의 hash가 v47 6fb8dcc774b49def, v48 e8b23fb43347, v49 970dec4c8544로 서버 기록과 같음) 인형과 두고, 서버 판과 견줘 충실도를 매긴다.
  - **close**: 승자·승리 꼴이 같고, 코어 파괴면 라운드 차 ≤ max(30, 서버 라운드의 20%), r1000이면 Ti 차(그들−우리)가 서버와 max(1500, 30%) 안.
  - **winner**: 승자만 같음. **miss**: 승자가 다름.
- 칸 이름: `<팀>_<지도>_<우리 자리>`; 팀 `merch, fable, clankers, tf, o1`(Pantheon·Erebus는 v46 이상 진 판이 없어 칸 없음).
- 진단: `marks.py REPLAY [err alt skip throw inherit ...]`(인형 표시 수), `cmp.py 칸 REPLAY [-v]`(서버 판과 라운드별 Ti·하베스터, 대본 짓기 몇 개를 몇 라운드 늦게 놓았나, 빌더 수명), `diverge.py 칸 REPLAY`(서버 판과 처음 갈라진 라운드와 그 근처의 다른 사건).

## 2. 인형 (`mkpup.py`, `pup_main.py`, `puppets/*.json.gz`)

- **원판 고르기**: `ops/scoreboard_rows.jsonl`에서 상위 7팀, 우리 판 ≥ 46, 진 판(result 0), 정찰 리플레이가 있고 holdout이 아닌 판 가운데 우리 판이 가장 새 것(같으면 파일의 마지막 줄). `match_info`는 읽지 않음. 63칸, 압축 대본 합 0.8 MB(리플레이 아님).
- **대본**(TFP `mkscript.py`를 어느 자리에나): 상대 빌더마다 태어남(라운드·칸)과 걸음·던져짐·짓기(방향)·고치기·공격·부수기, 그리고 새로 넣은 두 가지 — **스스로 부숨**(피해·지뢰·낙하 없이 사라진 빌더; TF·Merch가 씀) 과 **부수기를 이동 전 칸으로도 찾기**(같은 라운드에 부수고 움직인 빌더를 놓치던 결함). 같은 라운드의 던져짐과 부수기는 던져짐을 먼저(발사대를 쓰고 바로 치우는 Clankers sognefjord 꼴). 서버 결과(승자, 꼴, 라운드, Ti 우리/그들, 첫 코어 피해)를 함께 적음.
- **되풀이**(`pup_main.py`): TFP와 같고, 일반화한 점은 이렇다.
  - 코어는 대본 순서대로 낳고 Voltium을 모두 탄으로. 서버 판의 마지막 라운드 뒤에는 바탕 봇(V65)의 코어가 맡음(계속 압박 = 우리 자신의 놀이).
  - 빌더 하나에 한 라운드 걸음 하나·행동 하나(같은 라운드의 짓기·걸음을 둘 다 함; 부수기는 행동 쿨다운을 쓰지 않음). 막힌 걸음은 돌아감(벽 + 본 것 기억, BFS, 적 가시가 닿는 칸은 피함). 늦어지면 다음 짓기까지 걸음을 건너뛰고 곧장 감.
  - 막힌 짓기: 우리 코어로 줄이 닿던 포탑은 줄이 닿는 가장 가까운 빈칸, 다른 포탑은 r² ≤ 9 안 같은 방향, 나머지는 몇 번 뒤 건너뜀.
  - **이어받기**: 단위끼리 파이썬 상태를 나누지 않으므로(시험으로 확인: 같은 pid라도 모듈 상태가 따로) 팀 저장소 칸으로 말함 — 칸 15 = 코어의 낳음 알림(대본 번호·첫 걸음·박동 칸), 칸 0–13 = 대본 빌더의 박동. 대본이 남은 빌더가 죽으면 코어가 새 빌더를 낳아 멈춘 곳부터 잇게 함(대본마다 3번까지). 서버에서는 같은 빌더가 오래 살았는데 로컬에서 일찍 죽어 경제가 끊기던 문제.
  - 지킴: 우리 센티넬·거너가 인형 코어를 겨누면 8걸음 안의 빌더가 대본을 멈추고 그것을 때림(서버의 그 팀은 코어가 거의 맞지 않았음).
  - 발사대: 대본의 던지기를 대본 라운드 −3…+10에, 곁의 어느 아군 빌더든, 목표 칸이 막히면 그 곁 칸으로.
  - 대본이 끝난 빌더: 우리 코어를 겨눈 포탑을 지은 빌더는 Ti가 되면 센티넬을 계속 짓고(TFP의 순회), 나머지는 바탕 봇의 빌더가 됨.
- 버린 것(시험 뒤): 대기 중 아무 손상 건물 고치기(서버에 없던 Ti 씀 → 갈라짐이 앞당겨짐), "반응 가시"(우리 빌더 곁에서 지은 가시를 표시해 그 자리에 우리가 없으면 건너뛰고 우리 빌더 곁에 대신 짓기 — 12칸 시험에서 close 2 → 0, 승자 맞힘 6 → 1로 나빠져 뺌).
- 바탕이 V65인 것이 뜻하는 것: 서버 판이 끝난 뒤(예: TF가 r118에 이긴 판에서 우리가 살아남으면 r119부터)와 대본이 끝난 빌더는 우리 V65의 놀이다. 그 부분의 결과는 그 팀의 놀이가 아니다(TFP 문서 4절 lofoten tfp2와 같은 "조건 밖").

## 3. 충실도 (원판 대 인형, 씨앗 1·2, 126판; `res_v65.jsonl`의 `bot` = vNN 줄)

- **승자를 맞힘 48 / 126판(38%), 그 가운데 close 17(13%). 두 씨앗 모두 승자를 맞힌 칸 21 / 63.** 판 252개 모두 인형 오류 0, 우리 Traceback 0, 우리 시간 초과 0, fcode 실패 0.
- 고침의 흐름: TFP를 그대로 일반화만 했을 때 clankers·merch × fano·gotland·aland·hallands 12칸(씨앗 1) close 0 / winner 6 / miss 6 → 대기 중 고치기를 빼고 지킴·이어받기·이동 전 부수기·가시 피하기를 넣은 전체 1회째 126판 close 10 / winner 26 / miss 90(29%) → 스스로 부숨, 부수기의 쿨다운, 발사대(곁의 아군·곁 칸), 던짐 먼저 넣은 2회째 close 17 / winner 31 / miss 78(38%). 2회째에 고쳐진 것: tf_oresund_A·tf_varanger_A(동점 판, Ti 25,330 / 64,430까지 같음), clankers·fable sognefjord, clankers·merch andoya(던지기 지도).
- **믿을 만한 칸(두 씨앗 close/winner, 21칸):** tf fano_B·heimaey_A·gotland_B·senja_A·senja_B·hallands_B·oresund_A·varanger_A·andoya_A·andoya_B·lofoten_B·tjorn_B, clankers aland_A·hallands_A·hallands_B·samso_B·andoya_A·sognefjord_A·sognefjord_B, fable sognefjord_A, merch andoya_A. 이 가운데 코어 파괴 판의 라운드까지 맞은 것은 tf_fano_B(r118 = 서버), tf_heimaey_A(r152 = 서버), tf_hallands_B 씨앗 2(r236 = 서버)뿐이다. 나머지 "winner"의 다수는 서버에서 r136–r434에 코어가 깨졌는데 로컬에서는 r1000 Ti 패로 끝난 판(인형의 공격이 서버보다 약함; 승자는 맞지만 꼴이 다름).
- **안 맞는 꼴(miss 78판)과 원인(확인한 것만):**
  1. 서버 판과 로컬 판은 처음 수십 라운드 같다가(예: clankers_hallands_A r59, merch_hallands_B r130, tf_tjorn_B r15까지 두 팀의 Ti·단위·건물·코어 HP가 같음, `diverge.py`) 한 라운드짜리 자원 도착 차이로 갈라진다(tf_tjorn_B r15: 사건·건물·방향이 모두 같은데 수집 Ti 10이 한 라운드 늦음 — 개체 id가 판마다 달라 생기는 엔진 쪽 순서 차이로 봄, 추론). 그 뒤로는 우리 봇이 다르게 놀고, 대본은 그것에 반응하지 않는다.
  2. 반응하는 수비가 없음: Clankers·Merch는 서버 판에서 가시를 19–42개 지었는데(우리 습격꾼 곁), 로컬에서는 같은 칸·라운드에 우리 습격꾼이 없어 그 가시가 쓸모없거나 못 지어진다. 그래서 원판(v46–49)이 인형의 코어를 깨는 miss가 많다(dovre·samso·senja·tjorn·fano·lofoten의 Clankers, Merch dovre·heimaey·tjorn, O(1) heimaey·tjorn, TF samso·sognefjord). 이 칸의 인형은 그 팀보다 약하다 — 인형에게 이겼다는 것은 증거가 아니다.
  3. tf_oresund_B·tf_varanger_B: 동점 깨기 판(서버 Ti 같음, 넷째 기준 동전). 로컬은 Ti 차 350(oresund) 또는 동전이 다르게 나옴.
- 해석의 규칙(제안): **그 칸의 인형에게 원판이 지는 칸에서만** 고침의 효과를 센다(인형에게 이기는 원판이 있는 칸에서 새 판이 이기는 것은 정보가 없다). 코어 파괴 라운드까지 맞는 칸(tf fano_B·heimaey_A·hallands_B)은 라운드·코어 HP도 견줄 수 있다.

## 4. 활성 판 V65 대 인형 (씨앗 1·2; 폴더 `mkup.py --src bots/v15`, 이 짓기 시점 v65 hash aaf6226994d7c4f5 — v70 MAPCFG 들어감)

- **126판 중 101승, 진 칸 14 / 63(두 씨앗 모두 진 칸 11).** 원판이 인형에게 졌던(= 믿을 만한) 21칸 가운데 V65가 뒤집은 칸: tf fano_B(r227·r250 이김; v70 문서와 같음)·tjorn_B(r248)·lofoten_B(r516)·andoya_A·andoya_B(r1000 Ti 15,820 대 720 등), clankers andoya_A·sognefjord_A·sognefjord_B, fable sognefjord_A, merch andoya_A — 10칸. 이 가운데 TF 셋(fano·tjorn·lofoten B)은 v70의 지뢰·tjorn 정석이 켜진 결과이고, 던지기 지도 다섯(andoya·sognefjord)은 원판 v46–49 뒤에 들어간 v51 던지기 지도 덮어쓰기 뒤의 판이다(어느 스위치가 켜졌는지는 여기서 보지 않음 — 미확인).
- 원판과 결과가 그대로인 칸(바뀐 것이 그 칸에 닿지 않음): tf heimaey_A(r152, 같은 판)·hallands_B(r304·r236, 같은 판)·gotland_B·senja_A·oresund_A·varanger_A, clankers aland_A·hallands_A·hallands_B·samso_B. tf senja_B는 여전히 지지만 우리 Ti가 9,710 → 17,100(그들 20,100).

### V65가 지는 칸, 순위 (진 씨앗 수 → 코어 파괴가 이른 것 → Ti 차가 큰 것)
| 순위 | 칸 | 진 씨앗 | 가장 이른 코어 파괴 | 가장 큰 Ti 차(그들−우리) | 충실도 |
|---|---|---|---|---|---|
| 1 | tf_heimaey_A | 2/2 | r152 | 600 | close close |
| 2 | tf_hallands_B | 2/2 | r236 | 2460 | winner close |
| 3 | clankers_hallands_B | 2/2 | - | 13680 | close close |
| 4 | clankers_aland_A | 2/2 | - | 11240 | winner winner |
| 5 | tf_gotland_B | 2/2 | - | 3620 | close close |
| 6 | tf_senja_B | 2/2 | - | 3020 | close close |
| 7 | clankers_hallands_A | 2/2 | - | 2670 | winner winner |
| 8 | tf_senja_A | 2/2 | - | 1280 | winner winner |
| 9 | clankers_samso_B | 2/2 | - | 510 | winner winner |
| 10 | tf_oresund_A | 2/2 | - | 0 | close close |
| 11 | tf_varanger_A | 2/2 | - | 0 | close close |
| 12 | clankers_gotland_B | 1/2 | - | 20460 | winner miss |
| 13 | clankers_heimaey_B | 1/2 | - | 13500 | winner miss |
| 14 | merch_hallands_A | 1/2 | - | 11390 | winner miss |

- 1–2위(tf heimaey_A r152, tf hallands_B r236)는 코어 파괴 라운드까지 서버와 같은 칸이다 — 고침을 시험하기에 가장 좋은 칸. 3·5·6위(clankers hallands_B, tf gotland_B·senja_B)는 close: Ti 차까지 서버 근처.
- 10·11위(tf oresund_A·varanger_A)는 Ti가 같고 동점 깨기에서 지는 판(서버와 같음). 12–14위는 씨앗 하나만 진 칸이고 그 씨앗에서 원판의 충실도가 miss라 약한 증거.
- 칸마다 서버 판과 우리 결과(전체 표, `summ.py`의 출력):

| 칸 | 원판 | 서버 | 충실도 (씨앗별) | 원판 대 인형 | v65 대 인형 |
|---|---|---|---|---|---|
| clankers_aland_A | v49 7184a3a4_g1 | L r1000 740/17810Ti | winner winner | L r1000 2720/13960Ti, L r1000 2720/13960Ti | L r1000 2720/13960Ti, L r1000 2720/13960Ti |
| clankers_aland_B | v47 5922bc8f_g7 | L r1000 960/21230Ti | miss miss | W r665 2770/780, W r622 2290/820 | W r251 1640/800, W r295 2350/800 |
| clankers_andoya_A | v49 7184a3a4_g2 | L r1000 70/17000Ti | winner winner | L r1000 6060/17000Ti, L r1000 10540/17000Ti | W r1000 17130/1310Ti, W r1000 17130/1310Ti |
| clankers_dovre_A | v49 1bda7682_g3 | L r1000 4920/11010Ti | miss miss | W r353 1860/820, W r353 1860/820 | W r353 1860/820, W r353 1860/820 |
| clankers_dovre_B | v49 fb8cbf17_g5 | L r1000 5860/6610Ti | miss miss | W r390 1920/450, W r390 1920/450 | W r390 1920/450, W r390 1920/450 |
| clankers_fano_A | v49 1bda7682_g2 | L r1000 0/13230Ti | miss miss | W r874 2160/2290, W r723 770/2380 | W r178 1110/270, W r215 1530/260 |
| clankers_fano_B | v49 fb8cbf17_g4 | L r1000 50/12660Ti | miss miss | W r439 280/3800, W r748 1940/4990 | W r229 1290/930, W r240 1080/900 |
| clankers_gotland_A | v49 7184a3a4_g3 | L r1000 4890/37320Ti | miss miss | W r374 12170/6800, W r374 12170/6800 | W r469 12890/13980, W r592 19760/15240 |
| clankers_gotland_B | v48 5accd2fe_g1 | L r1000 6690/38850Ti | winner miss | L r1000 4690/25150Ti, W r984 20460/18950 | L r1000 4690/25150Ti, W r984 20460/18950 |
| clankers_hallands_A | v49 1bda7682_g4 | L r1000 740/16580Ti | winner winner | L r1000 570/3170Ti, L r1000 810/3480Ti | L r1000 570/3170Ti, L r1000 810/3480Ti |
| clankers_hallands_B | v49 fb8cbf17_g6 | L r1000 1350/18890Ti | close close | L r1000 1170/14850Ti, L r1000 1170/14850Ti | L r1000 1170/14850Ti, L r1000 1170/14850Ti |
| clankers_heimaey_A | v49 1bda7682_g6 | L r1000 100/29580Ti | miss miss | W r872 3220/16870, W r586 3330/7300 | W r872 3220/16870, W r586 3330/7300 |
| clankers_heimaey_B | v48 898983c3_g6 | L r1000 340/28820Ti | winner miss | L r1000 330/13830Ti, W r849 360/12950 | L r1000 330/13830Ti, W r849 360/12950 |
| clankers_lofoten_A | v49 7184a3a4_g5 | L r1000 330/25580Ti | miss miss | W r1000 2660/2270, W r306 2270/360 | W r1000 4410/3360Ti, W r440 4010/360 |
| clankers_lofoten_B | v48 5accd2fe_g3 | L r1000 1800/26010Ti | miss miss | W r644 1360/710, W r787 1260/410 | W r303 2900/410, W r303 2900/410 |
| clankers_samso_A | v49 7184a3a4_g6 | L r1000 350/28140Ti | miss miss | W r207 2100/1060, W r245 1010/2240 | W r207 2100/1060, W r245 1010/2240 |
| clankers_samso_B | v48 5accd2fe_g4 | L r1000 730/28670Ti | winner winner | L r1000 1050/1560Ti, L r1000 1060/1560Ti | L r1000 1050/1560Ti, L r1000 1060/1560Ti |
| clankers_senja_B | v49 fb8cbf17_g2 | L r1000 3490/19720Ti | miss miss | W r137 460/1330, W r137 460/1330 | W r137 460/1330, W r137 460/1330 |
| clankers_sognefjord_A | v49 1bda7682_g7 | L r1000 550/19070Ti | winner winner | L r1000 16760/19070Ti, L r1000 16760/19070Ti | W r1000 16240/2140Ti, W r1000 16200/2160Ti |
| clankers_sognefjord_B | v48 898983c3_g7 | L r1000 2940/18980Ti | close winner | L r1000 7040/18980Ti, L r1000 9840/18980Ti | W r1000 13880/2210Ti, W r1000 13880/2210Ti |
| clankers_tjorn_A | v49 1bda7682_g5 | L r1000 600/11740Ti | miss miss | W r1000 3330/900Ti, W r366 2440/650 | W r616 2700/900, W r625 2810/900 |
| clankers_tjorn_B | v49 fb8cbf17_g7 | L r1000 90/2580Ti | miss miss | W r298 190/0, W r298 190/0 | W r128 280/0, W r128 280/0 |
| fable_andoya_A | v48 51d49e96_g5 | L r1000 3750/16740Ti | miss miss | W r1000 15860/4450Ti, W r1000 15670/4430Ti | W r223 2560/0, W r223 2570/0 |
| fable_fano_B | v46 4b5d4c88_g3 | L r1000 410/9440Ti | miss miss | W r139 1160/90, W r117 930/90 | W r161 1340/230, W r161 1340/230 |
| fable_gotland_A | v48 51d49e96_g6 | L r1000 9430/43470Ti | miss miss | W r424 14190/2210, W r397 13170/2000 | W r1000 37770/10870Ti, W r1000 37770/10860Ti |
| fable_sognefjord_A | v48 51d49e96_g3 | L r1000 520/18510Ti | winner winner | L r1000 10880/18460Ti, L r1000 10780/18460Ti | W r1000 14410/4390Ti, W r1000 13310/12150Ti |
| fable_tjorn_A | v48 51d49e96_g1 | L r140 90/590 | miss miss | W r201 1240/0, W r192 1230/0 | W r276 2160/0, W r155 670/0 |
| merch_aland_A | v48 419be704_g6 | L r371 170/4090 | miss miss | W r794 5330/4480, W r597 2810/3660 | W r794 5330/4480, W r597 2810/3660 |
| merch_aland_B | v46 bc11a618_g6 | L r1000 9640/13490Ti | miss miss | W r1000 9250/2430Ti, W r1000 9250/2430Ti | W r173 930/940, W r173 930/940 |
| merch_andoya_A | v48 419be704_g7 | L r182 270/2010 | winner winner | L r1000 5830/13570Ti, L r1000 8620/12890Ti | W r159 2050/740, W r159 2050/740 |
| merch_andoya_B | v46 bc11a618_g7 | L r1000 5300/16130Ti | miss miss | W r1000 11330/7250Ti, W r1000 11830/7250Ti | W r1000 16070/7250Ti, W r1000 16080/7250Ti |
| merch_dovre_A | v48 419be704_g1 | L r1000 4150/11780Ti | miss miss | W r386 3130/1930, W r386 3130/1930 | W r386 3130/1930, W r386 3130/1930 |
| merch_dovre_B | v46 bc11a618_g1 | L r1000 2120/14660Ti | miss miss | W r1000 6760/2780Ti, W r1000 6760/2780Ti | W r1000 6760/2780Ti, W r1000 6760/2780Ti |
| merch_hallands_A | v48 419be704_g2 | L r650 60/7330 | winner miss | L r1000 690/12080Ti, W r541 1400/3950 | L r1000 690/12080Ti, W r541 1400/3950 |
| merch_hallands_B | v46 bc11a618_g2 | L r1000 920/9680Ti | miss miss | W r587 2030/290, W r583 1550/3650 | W r351 3440/2630, W r343 3280/1890 |
| merch_heimaey_B | v46 bc11a618_g4 | L r327 1320/2950 | miss miss | W r386 3180/240, W r343 2370/240 | W r386 3180/240, W r343 2370/240 |
| merch_sognefjord_A | v48 419be704_g5 | L r1000 70/18580Ti | miss winner | W r1000 9550/9380Ti, L r1000 10580/11480Ti | W r1000 15010/5750Ti, W r1000 17300/5800Ti |
| merch_sognefjord_B | v46 bc11a618_g5 | L r1000 70/18610Ti | miss miss | W r1000 13020/7140Ti, W r1000 9790/9070Ti | W r1000 12090/1280Ti, W r1000 16110/1220Ti |
| merch_tjorn_B | v46 bc11a618_g3 | L r1000 3380/7620Ti | miss miss | W r275 1150/1000, W r595 3230/2540 | W r105 220/40, W r105 220/40 |
| o1_andoya_A | v46 28fb64ba_g5 | L r281 800/2060 | miss winner | W r1000 15090/13330Ti, L r1000 7180/12730Ti | W r1000 15690/960Ti, W r1000 15730/1980Ti |
| o1_gotland_A | v46 28fb64ba_g6 | L r1000 12920/23150Ti | miss miss | W r1000 18490/4240Ti, W r1000 18490/4240Ti | W r1000 38120/17400Ti, W r1000 38120/17400Ti |
| o1_heimaey_A | v46 28fb64ba_g2 | L r448 30/3800 | miss miss | W r525 1460/30, W r291 280/30 | W r525 1460/30, W r291 280/30 |
| o1_sognefjord_A | v46 28fb64ba_g3 | L r1000 440/16090Ti | miss miss | W r1000 16490/14590Ti, W r1000 16330/14580Ti | W r1000 17650/1720Ti, W r1000 17650/1720Ti |
| o1_tjorn_A | v46 28fb64ba_g1 | L r292 0/1380 | miss miss | W r400 2170/770, W r417 2390/770 | W r392 1740/1140, W r390 1720/1140 |
| tf_andoya_A | v49 c231e6b0_g4 | L r136 960/1390 | winner winner | L r1000 12180/17350Ti, L r1000 15720/17320Ti | W r1000 15820/720Ti, W r1000 16130/720Ti |
| tf_andoya_B | v49 6c961b16_g1 | L r174 1540/2080 | winner winner | L r1000 2480/16540Ti, L r1000 2480/16540Ti | W r1000 16300/770Ti, W r1000 16340/1330Ti |
| tf_fano_B | v49 2c27a529_g3 | L r118 0/250 | close close | L r118 0/250, L r118 0/250 | W r227 1460/210, W r250 1310/210 |
| tf_gotland_A | v49 c231e6b0_g5 | L r1000 39430/44520Ti | miss miss | W r463 16940/11980, W r463 16940/11980 | W r1000 43170/16250Ti, W r1000 43170/16250Ti |
| tf_gotland_B | v49 6c961b16_g2 | L r1000 41060/44540Ti | close close | L r1000 40920/44530Ti, L r1000 40910/44530Ti | L r1000 40920/44530Ti, L r1000 40910/44530Ti |
| tf_hallands_B | v49 2c27a529_g5 | L r236 740/2300 | winner close | L r304 740/3200, L r236 740/2300 | L r304 740/3200, L r236 740/2300 |
| tf_heimaey_A | v49 c231e6b0_g1 | L r152 330/930 | close close | L r152 330/930, L r152 330/930 | L r152 330/930, L r152 330/930 |
| tf_lofoten_A | v49 c231e6b0_g7 | L r1000 590/9030Ti | miss miss | W r1000 4180/3120Ti, W r406 2640/2590 | W r792 5690/2590, W r358 3030/1910 |
| tf_lofoten_B | v49 6c961b16_g4 | L r232 350/1580 | winner winner | L r1000 3160/9320Ti, L r1000 2780/9320Ti | W r516 7010/1300, W r516 7010/1300 |
| tf_oresund_A | v47 07e44ff8_g7 | L r1000 25330/25330Ti | close close | L r1000 25330/25330Ti, L r1000 25330/25330Ti | L r1000 25330/25330Ti, L r1000 25330/25330Ti |
| tf_oresund_B | v49 2c27a529_g2 | L r1000 25330/25330Ti | miss miss | W r1000 25330/24980Ti, W r1000 25330/24980Ti | W r1000 25330/24980Ti, W r1000 25330/24980Ti |
| tf_samso_A | v48 b74c29ed_g5 | L r199 950/2560 | miss miss | W r158 780/700, W r158 780/700 | W r158 780/700, W r158 780/700 |
| tf_senja_A | v48 b74c29ed_g7 | L r1000 11490/17760Ti | winner winner | L r1000 16440/17720Ti, L r1000 16450/17720Ti | L r1000 16440/17720Ti, L r1000 16450/17720Ti |
| tf_senja_B | v48 ce248a17_g1 | L r1000 6300/20130Ti | close close | L r1000 9710/20100Ti, L r1000 9710/20100Ti | L r1000 17100/20100Ti, L r1000 17100/20120Ti |
| tf_sognefjord_A | v49 c231e6b0_g2 | L r297 2110/3480 | miss miss | W r1000 18740/14810Ti, W r1000 14170/12320Ti | W r335 3570/890, W r373 3560/320 |
| tf_sognefjord_B | v48 b88d249a_g6 | L r193 240/1550 | miss miss | W r1000 16040/11820Ti, W r1000 16470/13910Ti | W r1000 13570/4870Ti, W r1000 13570/8410Ti |
| tf_tjorn_B | v49 2c27a529_g6 | L r434 0/3030 | winner winner | L r1000 1590/4840Ti, L r1000 1590/4840Ti | W r248 580/950, W r248 580/950 |
| tf_varanger_A | v49 c231e6b0_g6 | L r1000 64430/64430Ti | close close | L r1000 64430/64430Ti, L r1000 64430/64430Ti | L r1000 64430/64430Ti, L r1000 64430/64430Ti |
| tf_varanger_B | v46 cc9709ff_g5 | L r1000 64430/64430Ti | miss close | W r1000 64430/64430Ti, L r1000 64430/64430Ti | W r1000 64430/64430Ti, W r1000 64430/64430Ti |


## 5. 명령과 비용

- 전체: `python3 -I experiments/2026-11-30-gauntlet/run.py $S/up v65 $S/full2 --fid --par 4 --seeds 1 2`(252판, 이 컨테이너에서 다른 짓기와 CPU를 나눠 약 45분), `python3 -I experiments/2026-11-30-gauntlet/summ.py $S/full2/res.jsonl v65`. 결과 줄은 `res_v65.jsonl`(리플레이는 스크래치에만, 커밋하지 않음).
- 한 칸만: `run.py $S/up v65 $S/x --teams tf --maps heimaey --seats A`(몇 초–1분).
- 한계(미확인 포함): 인형은 그 팀의 서버 판 하나만 안다(그 팀이 판을 바꾸면 다시 `mkpup.py`); 반응 수비·재건이 없어 경제 칸의 인형은 약하다; 서버 판 끝 뒤와 대본이 끝난 빌더는 V65다.

## v58 (server version 58)

활성 입구 v75(`mkup.py --src bots/v15`, `--base v75`, 시드 1·2, `--tle 10`, 동시 3판)로 인형 관문 전부를 돌림: 기존 63칸(126판) + 새 TF 인형 12칸(24판, `experiments/2026-11-30-v77-newtf/puppets`). 결과 줄: `res_v58.jsonl`(`src` = old/newtf). **전체 139승 / 150판**, 진 칸 6. 예외·시간 초과는 각 줄의 `our_tb`·`our_tle`(0이 아닌 줄 0).

충실한 칸 표시(O) = 위 3절의 믿을 만한 21칸(기존 인형) 또는 새 TF 인형(서버 수치와 같음; oresund는 인형 결함이라 X). 진 칸 순위(충실한 칸 먼저, 진 씨앗 수 순):

| 순위 | 칸 | 충실 | 인형 | 진 판(씨앗: 코어 파괴 라운드/종료, 우리 Ti 대 그들) |
|---|---|---|---|---|
| 1 | clankers_aland_A | O | old | s1: r1000 titani 2680/13960; s2: r1000 titani 2680/13960 |
| 2 | tf_hallands_B | O | newtf | s1: r506 core_d 1420/6360; s2: r506 core_d 1420/6360 |
| 3 | tf_senja_A | O | old | s1: r1000 titani 13760/17710; s2: r1000 titani 13760/17710 |
| 4 | tf_senja_B | O | old | s1: r1000 titani 8860/20120; s2: r1000 titani 11330/20100 |
| 5 | clankers_heimaey_B | X | old | s1: r1000 titani 1090/9310; s2: r1000 titani 1260/9310 |
| 6 | merch_hallands_A | X | old | s2: r1000 titani 710/3260 |

