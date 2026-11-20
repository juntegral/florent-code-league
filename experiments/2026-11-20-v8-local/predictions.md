# v8 (`strike.lean`) 예측 (로컬 점검이나 서버 판을 돌리기 전에 씀, `docs/reasoning-depth.md` 5-2 B1–B2)

## 후보

`bots/v8`는 `bots/v4d`의 사본이고 스위치 `lean.on`이 하나 더 있다(`experiments/2026-11-20-band-anatomy/plan.md` C1).

- **PLACE 관문** (`bots/v8/strike.py` `StrikeCtl.step`의 PH_GO)
  - 도착 조건: "묶음 전원 도착, 또는 한 명 이상 도착하고 60라운드 지남" 대신 "`arrive_min`(1)명 이상 도착"이다.
  - Ti 조건: `min(fire_ti 420, 센티넬 넷 값)` 대신 `need_ti(place_guns_min = 2)`(센티넬 둘 값의 110%)다.
  - 재고 조건(fire_volt 140)은 그대로다.
  - 나머지 센티넬은 지금처럼 `reinforce`가 Ti가 들어오는 대로 더한다.
- **need_ti**는 대수를 인자로 받는다(이미 그 꼴이다).
- **travel**은 걸음 거리다. 코어는 적 진영의 땅을 모른다. 그래서 첫 묶음이 실제로 걸린 라운드(GO → 첫 도착)를 재어 두고, 그 뒤의 출발 조건에 쓴다. 첫 출발에는 지금의 맨해튼 모형을 쓴다. 출발 조건의 Ti 값은 지금 그대로 넷 값이다(plan.md는 출발 조건이 travel 값을 쓴다고만 적었다).
- **묶음의 이동** (`bots/v8/squad.py` `Squad.turn` PH_GO, `mapmem.py`)
  - 진단(이 폴더의 `squad_diag.md`, v4d와 같은 코드에 기록만 더한 senja A seed 1 판): 묶음은 모르는 칸을 지나갈 수 있다고 보고 길을 짠다(`nav.walk_bfs`). 그래서 우리 진영과 적 진영 사이의 벽(senja 12–13행, x 1–21)에 가서 막히고, 되돌아가 둘러 간다. 둘째·셋째는 r55–75에 cheb 10–15 사이를 오간다. 첫 도착은 GO 뒤 41라운드다.
  - 고침: 지도의 대칭이 알려지면(`mem.sym_code()`), 묶음 빌더는 PH_GO 동안 10라운드마다 모르는 칸에 대칭 칸의 알려진 지형을 채운다(`MapMem.fill_sym`). 맵 이름이나 좌표는 쓰지 않는다.
- 진입 파일: `main.py`와 `c_report.py`는 lean을 켜고 같은 판을 둔다. `main_off.py`와 `c_report_off.py`는 lean을 끈다(= v4d).

## 예측

| # | 종류 | 예측 | 반증 조건 |
|---|---|---|---|
| L1 | 안전 | (a) 풀 10맵 × 두 자리(대 starter, seed 1)에서 예외 0, `--tle 10` 시간 끊김 0. (e) 혼자 돌린 가장 무거운 판에서 v8 한 턴 < 5 ms | 하나라도 깨짐 |
| L2 | 결정성 | (b) `main_off.py`(= `c_report_off.py`)가 전투 맵 8 × 두 자리 × seed 1에서 v4d와 결과 JSON이 같다. 상대는 v4d와 starter다. starter는 seed 없는 난수를 쓴다(`docs/design-v0.md` 18). 그래서 starter 판은 v4d 대 starter를 두 번 돌려 v4d 스스로도 같은지를 먼저 보고, 같은 판만 비교에 쓴다. `main.py`와 `c_report.py`는 v4d 상대 판에서 결과 JSON이 같다 | v4d 상대 판에서 하나라도 다르면, 또는 v4d 스스로 같은 starter 판에서 다르면 |
| L3 | 결정성(경제 맵) | oresund·inari(v3·v2 상대, 두 자리, seed 1–3)에서 v8과 v4d가 결과 JSON이 같다. 경제 맵에서는 사격이 꺼진다(`strike.py` `self.on`) | 하나라도 다르면 |
| L4 | 기제(로컬 시간표, plan.md C1-P1의 꼴) | (c) 대 starter 16판(전투 맵 8 × 두 자리, seed 1)에서 v4d가 PLACE − GO = 61이던 판은 모두 v8의 PLACE가 이르다. v8의 FIRE가 v4d의 그 판보다 늦은 판은 없다. starter의 난수로 판이 갈리는 것은 L2의 점검으로 함께 적는다 | 61이던 판 가운데 하나라도 PLACE가 이르지 않음, 또는 FIRE가 늦어진 판이 있음 |
| L5 | 기제(로컬) | 같은 16판에서 첫 센티넬 라운드의 중앙값이 v8 < v4d다 | v8 ≥ v4d |
| S1 | 기제(서버 고리: GO → PLACE 전환) | band 돌림에서 GO에 간 판 가운데 PLACE에 간 비율이 v4d보다 높다(v4d 기준선: 네 팀 24판 가운데 10판, `experiments/2026-11-20-band-anatomy/plan_cost.txt`; 같은 셈을 `links.py`로 band 여섯 팀에 다시 낸다) | 두 번 돌려 합친 비율이 v4d의 같은 셈 이하 |
| S2 | 기제(서버 고리: PLACE → FIRE 전환) | band 돌림에서 PLACE에 간 판 가운데 FIRE에 간 비율이 v4d의 같은 셈보다 낮지 않다(두 대로 놓아도 쏜다) | 두 번 돌려 합친 비율이 v4d보다 낮음 |
| S3 | 기제(서버 고리: 첫 센티넬 라운드) | band에서 GO에 간 판의 GO → 첫 센티넬 간격 중앙값이 v4d보다 짧다(v4d의 이긴 판 간격 중앙값 61, plan.md 1-2) | 두 번 돌려 합친 중앙값이 v4d 이상 |
| S4 | 강한 상대(약하게, plan.md C1-P4·P5) | band 두 번에서 dd 평균 ≥ 0. v4d가 쏘아 이긴 band 묶음 9판에서 3판 이상 뒤집히지 않는다 | dd 평균 < 0, 또는 그 9판에서 3판 이상 짐 |

- S1–S4는 서버 판정(S1·S2 거르기)에서 채점한다. 셈은 `links.py`가 한다. 이 폴더에서 로컬로 채점하는 것은 L1–L5다.
- 이 전제를 깨는 상대의 지금 행동(B1): Pantheon은 우리의 하나뿐인 FIRE를 막았다. Flotte의 포위는 11–19라운드 만에 코어를 깬다. 상대가 코어를 고치면 두 대(라운드당 18)는 고치는 빌더 다섯(라운드당 20)에 진다(plan.md C1).
- 문턱 점검(B2): 수치 문턱은 v4d와의 비교와 이미 센 서버 기준값(10/24, 61)뿐이다. 모형에서 나온 절대 수는 문턱으로 쓰지 않는다.
