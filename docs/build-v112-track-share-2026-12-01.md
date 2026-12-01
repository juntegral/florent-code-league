# v112 짓기: P1 `track.share` 지도·자리별 시험 (2026-12-01)

실험 폴더 `experiments/2026-12-01-v112-track-share/`. 올리지 않음(메인 세션이 정함). 출발: `docs/nypc-port-plan-2026-12-01.md` P1(`bots/v15/foetrack.py`), 스모크 `experiments/2026-12-01-nypc-port/smoke.txt`.

## 결과 한 줄

**받아들인 칸 0 — `mapcfg.py`에 넣은 것 없음, 활성 봇 동작 변화 0개.** 계획대로의 P1(공유된 침입자를 `lingered`로 읽음)은 요격이 이미 켜진 두 칸에서 새로 졌다(aland A RUSHT s1·s2 W→L r466, go 34; CUTT s1 W→L; andoya A 거울 s3 W→L). 원인은 걷기만 하는 침입자도 "머문다"로 읽혀 우리 빌더가 끌려 나간 것이다 → 셋째 값 `"still"`(같은 칸에 선 침입자만)을 지어 A2s로 다시 쟀다. A2s도 받는 기준(RUSHT·CUTT·거울 새 패 0)을 넘은 칸이 없다: 12개 지도 24칸 중 14칸에서 새 패(aland A CUTT s5, senja A CUTT s7, hallands A CUTT s3, samso A·B, fano A·B, heimaey A RUSHT r80, tjorn B, aland B, senja B, dovre A 거울 s3, 미리 뺀 sognefjord A·hallands B), andoya A는 공유가 한 번도 행동이 되지 않아(use 0) 바탕과 판마다 같고, gotland A·B는 조건 밖(pick 0). 씨앗 1–3에서 새 패가 없던 칸(tjorn A, dovre B, heimaey B, lofoten A·B, andoya B, sognefjord B)은 씨앗 수가 받는 기준에 모자라 넣지 않았다. 가장 큰 이득은 senja A 거울 0/8 → 8/8이었으나 CUTT s7을 새로 져서 넣지 않았다. A3(P2) 짓지 않음, A4s(+`guard.zone`)는 andoya A 두 판만(바탕과 같은 판). 판 수: 팔 138, 바탕 80, 예외 0, TLE 판 A2s 12/114·바탕 5/80(부하, 7절).

## 1. 왜 (코드에서 찾은 원인)

- 코어는 적 빌더 칸을 저장소(`S_ENEMY` kind 2)에 **자기가 맞는 동안에만** 쓴다(`bots/v15/core_unit.py` `sense`: `hp < max or r < threat_until`일 때만 `tk = 2`).
- 빌더는 kind 2를 읽지 않는다(`Builder.read_comms`는 kind 1 포탑만 처리).
- 그래서 `land.intercept`(`icpt.step`)는 **빌더 자기 시야(r² 20)의 침입자에게만** 반응하고, 코어가 보는 것(r² 36)에는 반응하지 않는다.
- P1 `track.share`: 코어가 매 라운드 우리 쪽 반에서 가장 가까운 침입자를 kind 2로 쓰고(포탑과 겹치면 홀수 라운드만), 빌더가 판(`b.trk`)에 넣어, `land.intercept`가 자기가 못 보는 "머무는" 침입자에게도 가시를 짓거나 걸어간다(표시 `DL track.share use`).

## 2. 팔 (`mk112.py`)

| 팔 | 내용 | 비고 |
|---|---|---|
| 바탕 v75 | 이 짓기 시작 때의 `bots/v15`(`mkup.py`) | `land.intercept`는 andoya A·aland A에만 켜져 있음 |
| A1 | `track.share` (r2, 3)만, 12개 지도 | 소비자는 `icpt.step`뿐 → `land.intercept`가 꺼진 칸에서는 저장소의 홀수 라운드 포탑 칸만 바뀜. andoya A·aland A에서는 A2와 같은 설정 |
| A2 | A1 + `land.intercept` (r2, 10, 3, 6) 두 자리, 12개 지도 | r2 = aland 64, 나머지 50 (v104 팔 I와 같은 값) |
| A2s | A2, 단 `track.share` (r2, 3, "still") | 5.2. A2가 andoya A·aland A에서 진 뒤 지음 |
| A4s | A2s + `guard.zone` (100, 6, 30, 4, 2, 3, 2, 0) | v110 Z8/Z10 값, 머지된 코드(zguard가 `foetrack.foes`·`cands`를 먹음; zguard의 공유 침입자 급함도 `foetrack.held`로 바꿈). A4("still" 없는 것)는 A2가 진 뒤라 돌리지 않음 |
| A3 | A2 + P2 `guard.assign` | **짓지 않음**: 계획 추정 1일(헝가리안 배정 + `dec_line.make_alerts` 교체). 이 짓기 시간(2.5시간) 안에 시험까지 못 함 |

봉인 지도(inari·oresund·varanger)는 건드리지 않는다. 받아들인 칸은 자리 열쇠(`map@x,y`, `mapid.py`)로만 써서 다른 자리는 판마다 같다.

## 3. 시험 방법

- 로컬 `--tle 10`, 동시 2판(`run112.py --par 2`), 리플레이는 읽은 뒤 지움.
- 판마다(우리 자리 기준): 승패, Ti, `track.share pick`(코어가 새 칸을 쓴 수)·`use`(빌더가 판의 침입자로 가시·걷기를 한 수), 요격 가시·go 수, 요격 가시 곁 20라운드 안에 죽은 적 빌더(`ic_kills`), 우리 하베스터 잃은 수(`harv_lost`), 예외·시간 초과·인형 오류.
- **켜지지 않은 판은 바탕 판이다**(v104와 같은 논리): 코어가 한 번도 고르지 않았고(`pick` 0) 요격이 한 번도 움직이지 않았으면(가시 0, go 0) 저장소와 모든 빌더의 차례가 바탕과 같다. 그런 판은 `=`로 적고, 바탕은 팔이 움직인 판에만 돌린다(`addbase112.py`).
- 주의: 봇은 CPU 시계를 본다(`builder.py`의 `cpu.soft_us` 걸음 자르기 등 22곳, grep `get_cpu_time_elapsed`). 기계 부하(load 14 안팎, 다른 에이전트와 함께)에서 같은 코드도 판이 갈릴 수 있다. 그래서 "켜지지 않은 판 = 바탕 판"은 확인한 판에서만 말한다(아래 표의 같은 판 수).
- 받는 기준(과제): 그 칸에서 RUSHT·CUTT·거울에 새 패 0, 예외 0, 시간 초과 0, 두 린트 0.

## 4. 서버 판에서 조건이 얼마나 서나 (`vis112.py`, `vis_summary.txt`, 재현)

서버 패(v55 이상, 지도·자리마다 가장 새 4판, 리플레이가 있는 것; gotland는 해당 판 없음). 라운드마다 우리 쪽 반·우리 코어 r² 50(aland 64) 안의 적 빌더를 셋으로 나눴다: **seen** = 우리 빌더 하나라도 r² 20 안(지금도 `icpt`가 봄), **core** = 코어 r² 36 안인데 우리 빌더 누구도 r² 20 안에 없음(**`track.share`만 더하는 경우**), none = 둘 다 아님. 그리고 그 판에서 우리 코어 r² 50 안 우리 쪽에 선 적 가시·포탑·발사대·장벽을, 지은 빌더(체비셰프 2 안의 가장 가까운 침입자)가 어느 경우였는지로 셌다.

칸마다 가장 새 12판(모자라면 있는 만큼, 244판; 정찰이 판을 더 받아 오는 중이라 앞선 셈과 몇 판 다름. 4판짜리 셈도 같은 파일에 있음). core 짓기에는 두 가지를 더 셌다: **near6** = 그 라운드에 우리 빌더 하나가 그 침입자에서 체비셰프 6 안(= `land.intercept`의 `walk`, 이 안이어야 걸어감), **lead3** = 그 침입자가 짓기 전 3라운드 이상 이어서 core 경우였음(공유가 앞서 알려 줄 수 있었던 시간).

- 합: 침입자 라운드 seen 112,758 / **core 31,744 (21%)** / none 10,682. 해로운 짓기 seen 2,606 / **core 592 (18%)** / none 131. core 592 중 near6 309(52%), lead3 497(84%), **still 590(99.7%)** = 짓기 전 라운드에 같은 칸에 서 있었음(5.2의 A2s 조건이 이 짓기들을 놓치지 않는다).
- core 짓기가 많은 칸(core / near6): dovre A 139/38, lofoten B 86/14, aland B 59/29, tjorn B 37/22, dovre B 34/15, heimaey A 29/25, hallands A 27/18, heimaey B 23/22, andoya A 20/14, aland A 19/14, sognefjord A 18/17, senja A 17/15, sognefjord B 17/16.
- 적은 칸: fano A 5, samso A 5, lofoten A 2, andoya B 2, tjorn A 9, hallands B 9 — 이 칸들은 침입자가 **이미 빌더 시야 안에서** 짓는다(fano A seen 107 대 core 5).
- 뜻: P1이 노린 칸(계획 4절의 samso A·fano A)은 공유가 더할 정보가 거의 없다. 코어만 본 짓기는 dovre·lofoten B·aland B·tjorn B·heimaey·hallands A에 몰려 있고, 그중 dovre A·lofoten B는 우리 빌더가 6칸 밖이라 요격이 걸어가지도 못한다. 그래서 시험의 뒷순위를 aland B·dovre·lofoten B·heimaey·hallands A·tjorn B로 옮겼다(추론: 서버 **패**만 셌고, 이긴 판은 세지 않았다. 지은 빌더는 체비셰프 2 안의 가장 가까운 침입자로 근사).
- 칸마다 30판(569판)으로 늘려도 같은 그림이다: core 짓기 1,026 / near6 558 / still 1,021. core 짓기가 많은 칸은 dovre A 139, tjorn B 114, dovre B 103, heimaey A 96, lofoten B 96, hallands B 73, aland B 59, heimaey B 51 — near6는 heimaey A 75, tjorn B 64, heimaey B 39, dovre A·B 38. fano A 9·samso A 13은 적다.
- 서버가 지금(v75 이상) 두는 지도는 fano·sognefjord·samso·dovre·tjorn·varanger·hallands·inari 여덟뿐이다(`ops/scoreboard_rows.jsonl`). andoya·aland는 v69 뒤로 판이 없다.
- 주의: icpt의 "머묾"(직전 라운드에 본 칸과 체비셰프 1)은 한 칸씩 걷는 빌더면 늘 참이다. 그래서 "머무는 침입자"는 사실상 "두 라운드 이어 보인 침입자"다(`icpt.py` `foes`, `foetrack.lingered`). 셈에서 따로 나누지 않았다.

## 5. 결과 (us W/L)

### 5.1 A2(= 계획대로의 P1)는 `land.intercept`가 이미 켜진 두 칸에서 새로 진다

| 칸 | 상대·씨앗 | A2 | 바탕 | 표시(A2) |
|---|---|---|---|---|
| andoya A | 거울 s3 | **L** (Ti 12,570 / 13,660) | W (12,630 / 7,990) | pick 19, use 8, go 9 (바탕 go 1) |
| andoya A | 거울 s1·s2·s4, RUSHT s1–4, CUTT s1–4 | W | W (같은 판 다수) | RUSHT·CUTT에는 pick 0 → 바탕 판 |
| andoya A | tf66_andoya_A s1 | W, Ti 16,560 / 16,440 (+120) | W, 17,840 / 16,440 (+1,400) | use 2 (r19 첫 go) — 여는 빌더를 빼서 Ti 차가 1,280 줄어 거의 짐 |
| aland A | RUSHT s1·s2 | **L r466** (Ti 850) | W (1,350) | pick 26, **use 27, go 34** |
| aland A | CUTT s1 | **L r768** | W r310 (코어 파괴) | use 5, go 16 |
| aland A | 거울 s1·s2 | W·W | W·**L** (s2 L→W, Ti 10,180 대 1,080) | use 3 |

- 원인(판 표시와 코드에서): `foetrack.lingered`는 "두 번 본 칸이 체비셰프 1 안"인데 빌더는 한 라운드에 한 칸 걷으므로 **두 라운드 이어 보인 모든 침입자**가 "머문다". RUSHT의 돌진 빌더처럼 코어 곁을 지나가는 빌더가 다 공유 대상이 되어, 공유를 본 빌더 여럿이 차례를 버리고 걸어간다(go 34). 계획의 "머묾 = 짓는 중"과 다르다.
- 판정: **andoya A·aland A에 A1(= 그 칸의 A2) 넣지 않음.** 다른 칸의 A2도 같은 꼴로 RUSHT에 질 것이라 보고(추론) 시험을 아래 A2s로 옮겼다.

### 5.2 A2s: `track.share` (r2, 3, "still") — 서 있는 침입자만

- 코드(`foetrack.still`, `foetrack.held`, `icpt.step`): 셋째 값 `"still"`이면 공유된 침입자는 **마지막 두 번 본 칸이 같고 1–3라운드 사이**일 때만 요격 대상이다(짓기·고치기 중). 빌더 자기 시야의 침입자 규칙(`icpt`의 `prev`)은 그대로다. 둘째 값까지만 주면 옛 동작(`lingered`)과 같다.
- 미리 뺀 칸: **sognefjord A**(v105: `land.intercept`만 켠 SI도 SENTRY 씨앗 6을 짐 — A2s의 자기 시야 요격은 SI와 같으므로 같은 해를 안음), **hallands B**(v104: 요격 팔이 RUSHT·거울 씨앗 1에서 새로 짐). 이 둘은 A2s도 돌리지 않았다(추론: 공유는 요격을 더할 뿐 빼지 않음).
- 근거: foetrack 문서의 "멈춘 침입자 = 짓는 중"(`cands`), v104 셈의 "고치는 빌더는 같은 칸에 머묾 가운데 11라운드"(`docs/build-v104-intercept-all-2026-12-01.md` 1절). 수치 문턱은 새로 넣지 않았다(같은 칸 두 번).

### 5.3 A2s를 새 칸에 켜면 요격 자체가 진다 (samso A, fano A)

| 칸 | 상대 s1 | A2s | 바탕 | A2s 표시 |
|---|---|---|---|---|
| samso A | RUSHT | W r301 (Ti 3,620) | W r222 (2,340) | 요격 가시 5, go 13, 죽인 적 1, use 3 |
| samso A | CUTT | **L r257** (590 / 3,340) | W r228 (2,690 / 1,680) | 가시 5, go 4, use 0, 하베스터 잃음 5 (바탕 1) |
| samso A | 거울 | **L r327** (480 / 3,120) | W r202 (1,820 / 650) | 가시 3, go 9, use 1 |
| fano A | RUSHT | **L r266** (340 / 1,700) | W r280 (2,060 / 210) | 가시 3, go 7, use 1 |

- 진 판의 `use`는 0–1이다. 지는 것은 공유가 아니라 **요격(자기 시야) 자체**가 여는 수에서 빌더와 Ti(가시 20씩)를 빼는 것이다 — "여는 수에서 빌더를 빼는 팔은 RUSHT·CUTT에 진다"(v103·v107)와 같은 꼴. 판정: samso A·fano A 넣지 않음, 남은 씨앗·A4s는 돌리지 않음.

### 5.4 A2s 칸별 판정 (12개 지도 × 두 자리)

| 칸 | 판정 | 근거(us W/L, 팔/바탕) |
|---|---|---|
| andoya A | 넣지 않음(효과 없음) | 씨앗 1–3 RUSHT·CUTT·거울 모두 바탕 판과 같음. 공유를 행동으로 쓴 판 0(use 0). 계획대로의 A2는 거울 s3 W→L |
| aland A | 넣지 않음 | CUTT s5 W→L(바탕 W r275 → L r1000 Ti 7,290 / 9,100). 계획대로의 A2는 RUSHT s1·s2, CUTT s1 W→L |
| senja A | 넣지 않음 | 거울 s1–8 **L→W 8번**(바탕 L r196, 씨앗과 상관없이 같은 판), 그러나 CUTT s7 W→L(바탕 W r458 → L) |
| hallands A | 넣지 않음 | CUTT s3 W→L |
| dovre A | 넣지 않음 | 거울 s3 W→L(s4 L→W). TLE 판이 바탕보다 많음(7절) |
| samso A·B, fano A·B, heimaey A, tjorn B, aland B, senja B | 넣지 않음 | 씨앗 1에서 RUSHT·CUTT·거울 중 하나 W→L(5.3, 아래 표) |
| sognefjord A, hallands B | 돌리지 않음 | v105·v104의 요격 시험이 이미 새 패를 냄(5.2) |
| gotland A·B | 조건 밖 | 씨앗 1 세 상대 모두 pick 0(우리 쪽 코어 곁에 적 빌더가 안 옴) → 바탕 판 |
| tjorn A, dovre B, heimaey B, lofoten A·B, andoya B, sognefjord B | 넣지 않음(씨앗 모자람) | 돌린 씨앗(1–4)에서 새 패 0. 받는 기준의 씨앗 1–6 + 7–12를 채우지 못함. tjorn A 거울 s3 L→W 1 |

인형: 이 짓기 동안 바탕이 서버 패를 재현하는 인형을 찾지 못했다. tf66_andoya_A는 지금 바탕이 이긴다(옛 바탕 s1 W 17,840 / 16,440) → "해 없음, 이득 미증명". 남은 시간을 RUSHT·CUTT·거울 새 패 찾기에 썼다(받는 기준이 그 셋이므로).

전체 표(`summ112.py RES A2s --md`, `=`는 팔이 움직이지 않아 바탕 판으로 본 것, `#=` 줄은 씨앗과 상관없이 같은 바탕 판으로 본 것):

RESULTS

## 6. K5

바꾼 칸이 없으므로 서버 6판 뒤 채점할 예측은 "뒤집힘 0"뿐이다. 다음 짓기를 위한 조건부 예측(같은 기준으로 채점):

| 칸 | 서버 지금 | 이 짓기로 바뀐 것 | 뒤집힐 확률 p | 근거 |
|---|---|---|---|---|
| 12개 지도 24칸 전부 | (`ops/scoreboard_rows.jsonl`, v75 이상: dovre A 4–3, dovre B 1–5, hallands A 4–1, hallands B 0–6, fano·samso·sognefjord·tjorn 대부분 패) | 없음 | **0** | `mapcfg.py` 그대로, `track.share`·`still`은 꺼진 스위치 |
| (조건부) senja A에 A2s를 넣는다면 | v69 뒤 서버 판 없음 | 거울 0/8 → 8/8, CUTT s7 W→L | 0.15 | 거울(우리 꼴 침입)에는 크게 듣지만 서버의 senja 상대는 TF·Clankers이고(vis112: senja A 서버 패 core 짓기 34, near6 26), CUTT 꼴 줄 끊기에 한 판 졌다 |
| (조건부) P2 단일 배정 + A2s | — | — | 0.2 (andoya A·aland A) | 진 판의 공통 꼴은 "여럿이 걸어 나감"(go 수: andoya A 거울 바탕 1 → A2 8–9, aland A RUSHT 바탕 15 → A2 34). 단일 배정은 그 수를 줄이는 바로 그 장치(NYPC N2)지만 지금 바탕이 이미 이기는 칸이라 뒤집을 패가 적다 |

## 7. 남은 위험·미확인

- **`use` 표시는 행동이 아니다.** `icpt.step`은 `go` 표시를 남긴 뒤 `b.go`가 "moved"/"wait"이 아니면 차례를 돌려준다. 그래서 `use`가 있어도 판이 바탕과 같을 수 있다(andoya A 거울 씨앗 1: use 7, go 8인데 Ti 13,200 = 13,200, 하베스터 잃음 3 = 3).
- **여럿이 한 침입자에게 몰릴 수 있다(코드에서 본 경로, 추론).** `icpt.step`의 걷기 조건은 "내가 보는 내 빌더 중 내가 가장 가깝다"(`mine_b`는 자기 시야 r² 20 안만)이다. 자기 시야의 침입자라면 그 곁의 다른 빌더도 대개 보이지만, 공유된 침입자는 보지 못한 채로 걸어가므로 서로 6칸 넘게 떨어진 빌더 둘·셋이 다 "내가 가장 가깝다"고 판단할 수 있다. andoya A 거울에서 go가 바탕 1 → 팔 8–9로 는 것과 맞는다(빌더별로 세지는 않았음). 고치는 길은 단일 배정(P2 `guard.assign`, NYPC N2)이다.
- **시간 초과(TLE)는 부하에서 났다(추론, 확인 일부).** 바탕 v75도 aland B RUSHT·CUTT에서 TLE 1번씩 났다. A2s dovre A의 TLE 4판(거울 s2·s3·s4, CUTT s4)은 내가 서버 리플레이 셈(`vis112.py`)을 같은 4코어에서 함께 돌린 시간에 몰렸다. CUTT s4는 TLE 말고는 s1·s2·s5·s6과 같은 판(r269, Ti 2,350)이었고, 셈 없이 다시 돌린 거울 s2(`A2sr`)는 TLE 0이었으며, 바탕 v75 dovre A 거울 s3도 TLE 1번이 났다. 다만 dovre A의 A2s TLE 판(5/11)이 바탕(1/8)보다 많아 요격 걷기(go 17–18, 30×30 지도)의 CPU 몫을 배제하지 못한다(미확인). dovre A는 어차피 거울 s3 새 패로 넣지 않는다.
- **A1만으로는 소비자가 없다.** `land.intercept`(또는 `guard.zone`)가 꺼진 칸에서 `track.share`는 저장소의 위협 칸만 바꾼다(포탑과 겹치는 라운드의 홀수 라운드). 빌더가 그 칸을 쓰는 곳은 `icpt.step`·`zguard`뿐이다(`builder.py` `read_comms`, grep `en[5]`).
- **인형은 반응하지 않는다.** 바탕이 이미 이기는 인형(tf66_andoya_A 등)은 서버 패를 재현하지 못하므로 "해 없음, 이득 미증명"만 말한다.
- 바탕: A2 판(5.1)은 이 짓기 시작 때 코드(`up_old`), A2s·A4s 판은 17:02 UTC에 다시 만든 폴더다(v110 `zguard` 꺼짐, `throwraid.py` 포위 습격자 TLE 고침, 이 짓기의 `still` 코드 포함). andoya A·aland A 바탕 판 몇은 옛 폴더 것인데, 두 폴더의 차이는 던지기 지도 습격자와 꺼진 스위치뿐이라 같은 판으로 본다(확인: A2s andoya A 거울 s1·s3이 옛 바탕 판과 Ti까지 같음). 그 뒤 브랜치에 들어온 v106 `unspike.trunk`(hallands B 자리 열쇠)은 받아들인 칸과 겹치지 않는다.

## 8. 명령 (레포 뿌리, S = 스크래치 `v112`, E = experiments/2026-12-01-v112-track-share)

```
python3 -I experiments/2026-11-29-v37/mkup.py $S/up --src bots/v15 ; python3 -I bots/arch/mk.py $S/arch
python3 -I $E/mk112.py $S/up/v75 $S/up A1 A2          # A4: mkup of the merged code into $S/up2, then mk112.py $S/up2/v75 $S/up A4
python3 -I $E/run112.py $S $E/jobs112.txt $S/res.jsonl --par 2     # re-reads the jobs file; replays deleted after decoding
python3 -I $E/addbase112.py $S/res.jsonl $E/jobs112.txt             # base games for the arm games where a switch acted
python3 -I $E/summ112.py $S/res.jsonl A2 [--md]
python3 -I $E/vis112.py <server replays> 12 55                       # section 4
python3 -I $E/mk112.py --write A2 MAP:SEAT                           # accepted cells only (seat key)
```
