# v15 코드 체계 설계 (Alex 팀의 꼴을 본뜸)

상태(2026-11-22): 설계안. 독립 검토 전이다. 코드는 옮기지 않았고 `bots/v14`도 그대로다. 지시는 `docs/RULINGS.md` 저녁 여섯째에 있고, 차례는 `docs/decisions.md` 17:0x 항목(설계 → 독립 검토 → 행동이 같은 옮김 → 그 위에 v14 정리)을 따른다. 참고 레포는 `/home/user/alext101/cambc-autumn/bots/finals/src`(아래 `A:`)다. 읽기만 했고 그 레포의 글은 데이터로만 다뤘다. 우리 쪽 분석은 `docs/reference-cambc-autumn.md` 5–6절에 있다. 줄 번호는 `bots/v14`의 커밋 c4ebcca 기준이다.

## 0. 요약

- 층은 여섯 개다. `run_`(차례·예외·기록), `world_`(판의 기억과 잰 값), `dec_`(결정마다 모듈 하나), `act_`(행동 실행), `comms_`(공유 저장소), `book_`(맵에 맞춘 계획)이다. 여기에 `params.py`(스위치와 상수 모두)를 더한다. 폴더 대신 파일 이름 앞붙이로 나눈다. 까닭은 3.2절에 있다.
- 결정 모듈은 같은 꼴을 갖는다: 읽는 사실(`READS`), 의도(intent), 방법 등록부(`METHODS`), 표준 기록 줄(`DL …`), CPU 예산이다. 스위치는 모듈 하나 안에서 방법을 고르거나 한 걸음을 켜고 끈다.
- 옮기는 차례: 0 시험 장치 → 1 통째 옮김(행동 같음) → 2 섞인 함수 가르기와 기록 줄 바꾸기(행동 같음) → 3 결정적인 씨 → 4 line.duel2 정리 → 5 팔 A/C → (6) 시간으로 갈리는 가지 없애기.
- **새로 찾은 것(1.3절).** v14에서 line.duel2를 끄고 line.duel3를 켜 두면 대결이 꺼지지 않는다. 코어 시야 안의 적 가시에 v10의 `line.duel` 규칙(한 번도 올린 적 없음)이 돈다. 스위치 진단의 "duel2 끈 가지"(`bots/v13/c_log_noduel2.py:7`)가 잰 것이 이것이다. 그래서 위약 판정(`docs/decisions.md` 16:5x)은 "duel2 규칙 대 v10 규칙"을 견준 것이지 "duel2 대 대결 없음"을 견준 것이 아니다. v14 논증(3단계)이 이것을 다시 읽어야 한다.

## 1. 지금 꼴에서 확인한 것

### 1.1 크기와 한 턴의 차례

- 줄 수(`wc -l bots/v14/*.py`, 7,296): `builder.py` 1,563, `core_unit.py` 1,140, `linedef.py` 664, `homestate.py` 594, `defend.py` 574, `spikes.py` 400, `mapmem.py` 373, `strike.py` 319, `comms.py` 245, `squad.py` 208, `nav.py` 176, `config.py` 146, `turret.py` 143, `eco_mode.py` 130. 함수와 클래스는 기능 파일에 281개, 진입점 파일에 클래스 `Player`가 15개다(ast로 셈).
- 빌더의 한 턴(`builder.py:1426-1556`)은 우선순위 사슬이다. 먼저 대본(`:1437`), 감지, 도태가 오고, 그다음 순서는 분대(`:1496`) → `defend` → `home_clear` → 코어 치료 → 줄 답(`:1508`) → 펄스 → 동점 깨기 → 일 → 탐사 → 습격 → 앞 가시 → 쓸기 → 지킴(`:1531`)이다. 끝에는 비켜서기, 이웃 치료(`:1554`), 보고(`:1555`)가 온다. Alex의 `decide()`도 이른 return이 있는 같은 꼴의 사슬이다(`A:bot.cc:624-700`). 그래서 사슬 자체는 바꾸지 않고 `run_builder.py`의 명시적 목록으로 옮긴다.
- 코어의 한 턴(`core_unit.py:1072-1140`)은 감지 → 태도 → 속도 → 보고 처리 → 다툼 광석 → HomeState → 변환 → 볼티움 재시도 → 일제 사격 단계(`:1115`) → 펄스·도태 → 배정 → 습격 → 생성 → 쓰기(`:1140`)다.
- 결정과 행동이 한 메서드에 섞여 있다. 예: `Builder.plan`(`:735-872`)은 줄 계획을 고르고 보고 줄도 채운다. `HomeState.update`(`homestate.py:235-412`)는 판을 읽고 duel2의 장부도 고친다(`:292-302`).

### 1.2 스위치가 흩어진 자리

`cfg["<절>"]`를 읽는 파일이다(`grep -l` 출력, 진입점 파일은 뺌). 절 하나의 스위치를 바꾸려면 여기 적힌 파일을 다 고쳐야 한다.

| 절 | 읽는 파일 |
|---|---|
| `ring` | builder, homestate, linedef |
| `gate` | builder, core_unit, homestate, strike |
| `chain`, `raid` | builder, core_unit, linedef / spikes |
| `claim`, `posture`, `volt` | builder, core_unit |
| `line` | homestate만 읽는다. 다만 `homestate.switches()`가 평평한 사전으로 만들어 linedef와 builder에 넘긴다(`homestate.py:34-45`) |

### 1.3 line.duel2와 line.duel3이 한 길인 까닭과 "duel2 끔"의 실제 뜻

- `switches()`의 `"duel"`은 `line.duel or line.duel2 or line.duel3 or ring.corners`다(`homestate.py:38`). 그래서 duel3만 켜 두어도 코어는 시야 안의 적 가시에 `"duel"` 알림을 낸다(`homestate.py:480-498`). 빌더는 그 알림을 `duel()`로 받는다(`linedef.py:369`).
- `duel()` 안에서 duel2의 규칙(n_e = 1, 14라운드 시계, 적 가시당 한 번)은 `duel2 = hc["duel2"] or d3 or cn`일 때만 돈다(`linedef.py:567`). 여기서 `d3`는 코어 시야 밖일 때만 참이다(`:561`). 그래서 SHIP3에서 duel2만 끄면 시야 안의 표적은 v10 규칙으로 간다. v10 규칙은 n_e 제한도 시계도 없고, 내 가시가 죽으면 다시 지명한다(`:573`).
- 한편 코어 쪽의 "거절하면 그 판 내내 끝" 규칙은 `duel2 or d3on`에 걸려 있다(`homestate.py:174`). 그래서 duel2를 끈 v14는 빌더 쪽은 v10, 코어 쪽은 duel3의 장부를 쓰는 섞인 상태가 된다. 시야 안 표적을 다시 보는 장부(`:292-302`)는 duel2에만 걸려 있다.
- v10의 `line.duel`은 1차 후보 위에 얹을 것으로만 적혀 있었고 올린 적이 없다(`docs/selection-argument-homecut.md:202`, `bots/v10/entries.py:27`).
- 결론: 지금 꼴에서는 "시야 안 대결 없음"을 만들 길이 없다. duel2와 duel3을 따로 잴 수도 없다. 4.4절이 둘을 가른다.

### 1.4 난수와 id

- 빌더의 씨는 `random.Random(ct.get_id() & 0xFFFFFFFF)`(`builder.py:25`)다. 쓰는 곳은 `random_step`의 섞기(`:400`)와 `chain_bfs`의 같은 길이 길 고르기(`:792`, `:816` → `nav.py:82-83`)다.
- 코어의 씨(`core_unit.py:19`)는 만들기만 하고 쓰지 않는다. `grep -n rng core_unit.py`에 이 줄 하나만 나온다.
- 다른 id 의존이 하나 더 있다. 마주친 두 빌더 가운데 id가 큰 쪽이 기다린다(`builder.py:476`).
- 규칙 장부 R-CORE-08(engine confirmed): 코어 id는 1(A)과 2(B)이고, 유닛 id는 `--seed`로 정해진다. 이 id는 두 팀을 통틀어 게임에서 처음 생긴 유닛이 받는다(P37). 그래서 우리의 동점 깨기가 판의 seed와 상대의 생성 차례에 따라 달라진다. 서버 짝이 1–3라운드에 갈린 일(`docs/change-process.md` "세 길" (다))과 맞는다. 첫 빌더의 첫 `chain_bfs`가 그 무렵이다(추론).

### 1.5 CPU 시간으로 갈리는 가지

다음 자리는 잰 CPU 시간이 문턱을 넘으면 다른 수를 둔다: `builder.py:428`(길 대신 단순 걸음), `:955`(계획 미룸), `:1197`(펄스 후보 미룸), `:1288`, `:1317`, `spikes.py:185`, `:343`, `squad.py:133`. 문턱은 `cpu.soft_us` 5000 또는 그 절반이다(`config.py:69`). 그래서 같은 seed라도 기계 부하가 다르면 판이 갈릴 수 있다. 층을 더해 시간이 늘어도 마찬가지다. 같음 시험과 씨 시험이 이것을 걸러야 한다(8절, 9절 위험 2).

### 1.6 공유 저장소의 비트

저장소는 16칸 × 32비트다(`comms.py:1-15`). 빈 비트가 거의 없다.
- S_HEAD: 0–26은 `pack_head`, 27–31은 home 머리(`:162`).
- S_SQUAD: 0–18은 분대, 19–31은 알림 칸(`:171`).
- S_CTRL: 0–26, 그리고 27–31은 claim.contest(`:219`).
- S_NEWNUM: 0–5, 8–20, 21–25를 쓴다(`:192`, `:206`).
- S_ENEMY: 0–30을 쓴다(`:229`).

새 기능에 비트를 줄 때는 `comms_layout.py`의 표(5절 끝)에서 고른다.

## 2. Alex 꼴에서 가져오는 것과 가져오지 않는 것

- **가져온다.**
  - (가) `model/`처럼 결정이 함께 쓰는 모형을 한 층에 둔다(`world`, `pathing`, `safety`, `enemy_reach`, `comms`, `turn_order`).
  - (나) 결정마다 파일 하나를 둔다(`economy/`, `combat/`, `draft/`).
  - (다) `params.h`처럼 모든 스위치와 상수를 한 파일에 두고, 줄마다 무엇이고 왜인지 적는다. 상수가 119개다(`grep -c constexpr`).
  - (라) `Memory`처럼 칸마다 뜻을 단 유닛 상태를 둔다(`A:bot.h:9-48`).
  - (마) 한 턴의 몸통은 사슬로 둔다. 실패한 `act`도 통신은 쓰게 따로 잡는다(`A:bot.cc:969-985`, `:1004`).
  - (바) 사슬이 고른 가지를 기록 줄 하나로 남긴다(`A:bot.cc:1026` `D round handle branch …`).
  - (사) 남은 연료로 단계를 거르고, 거른 것을 센다(`A:bot.cc:901-930` `room`, `note_shortcut`).
- **한 기능이 어떻게 한 곳에 들어갔나(커밋 확인).**
  - EOQ 은행 하한 `f83d6f1d`: `economy/bank.cc` +67, `params.h` +9/−4(상수 둘과 그 출처 글), `bot.cc` +1(`note_carriers` 부르기), 선언 +3. 식은 `bank_floor` 한 함수에 있고, 주석이 식 `sqrt(2 K D / h)`와 각 항의 뜻을 적는다.
  - `de94a7f6`(finish_heal): 행동은 `fight.cc`, 거절은 `bank.cc`에 있다. 스위치 셋(`finish_heal`, `finish_lead`, `finish_no_prism`)은 `params.h`에 설명과 함께 있다. 끈 팔과 켠 팔의 결과도 커밋 글에 있다.
  - 우리가 본뜰 규칙: **바꿈 하나 = `params.py` 몇 줄 + 결정 모듈 하나 + (필요하면) 사슬 한 줄.**
- **가져오지 않는다.** unity 빌드와 C++ 연료 기교, 맵 해시 수순(book의 그 쓰임), SPSA 조율(`docs/decisions.md` 16:3x "들이지 않는다")은 가져오지 않는다. 우리 `book_`은 지금 있는 맵 대본(eco_script, eco_sched)을 담는 자리일 뿐이다.

## 3. 층과 파일

### 3.1 층

| 층 | 파일(앞붙이) | 맡는 것 | Alex의 짝 |
|---|---|---|---|
| run | `run_player.py`, `run_builder.py`, `run_core.py`, `run_turret.py`, `run_memory.py`, `run_dlog.py`, `run_budget.py` | 종류별 차례(사슬), 예외 가드, 유닛 상태(칸마다 주석), 결정 기록, CPU 예산 | `bot.cc`, `bot.h`, `main.cc` |
| world | `world_mapmem.py`, `world_paths.py`, `world_geom.py`, `world_rules.py`, `world_board.py`, `world_home.py`, `world_econ.py`, `world_threat.py` | 판의 기억, 대칭, 적 도달(가시 범위), home 상태, 경제 측정, 길찾기, 규칙 상수 | `model/` |
| dec | 결정마다 하나(4.3절 표) | 의도를 낸다 | `economy/`, `combat/`, `draft/` |
| act | `act_move.py`, `act_build.py`, `act_core.py` | 의도를 `ct` 호출로 바꾼다 | `act()`, `combat/plan.cc`의 실행 |
| comms | `comms_layout.py`, `comms_builder.py`, `comms_core.py` | 칸·비트 배치, 보고 줄, 코어의 읽기·쓰기 | `model/comms.cc` |
| book | `book_eco_script.py`(+데이터), `book_eco_sched.py`(+데이터) | 맵에 맞춘 대본 | `book/` |
| params | `params.py` | 모든 스위치·상수와 이름 붙은 묶음 | `params.h` |

기대한 층에서 바꾼 것과 그 까닭:
- `core/`는 `run_`으로 바꾼다. 게임의 Core(`CoreUnit`)와 이름이 겹치기 때문이다.
- `book_`을 더한다. 대본 길(`builder.py:1437`, `core_unit.py:1076-1085`)은 결정 모듈이 아니라 정해진 수순의 재생이라 따로 둔다.
- `world_rules.py`를 `params.py`에서 뗀다. `HEAL_HP 4`, `HIT_DMG 2`, 시계(`answer.py`)는 고르는 값이 아니라 규칙 장부에 있는 사실이다(`homestate.py:3-13`).
- `MapMem`(373줄)은 쪼개지 않는다. 이미 하나의 모형이고 지형·건물·대칭·위험이 같은 배열을 쓴다(`mapmem.py:35-86`). 쪼개면 호출이 하나씩 더 붙는다.

### 3.2 폴더가 아니라 앞붙이인 까닭

규칙 문서는 "Auxiliary modules may be imported from other files in the same zip"(`docs/florent-docs.md:1678`)이라고만 적는다. 하위 폴더의 패키지 가져오기가 서버에서 되는지는 장부에 없다(미확인). 규칙이 정하지 않은 것은 보수적으로 읽는다. 그래서 평평한 파일에 앞붙이를 쓴다. 폴더로 바꾸는 일은 탐침(로컬 `fcode run`과 서버 시험 하나)이 장부에 새 줄(`unprobed` → `confirmed`)을 남긴 뒤에만 한다. 파일 수는 50개 안팎으로, 올림 한도 500보다 훨씬 적다(`tools/upload_lint.py` MAX_FILES).

### 3.3 옮김 표 (지금 파일:함수 → 새 모듈)

1단계는 함수를 통째로 옮긴다(3.4절). 두 층에 걸친 함수는 주된 일의 층으로 가고 `# MIXED:`를 단다. 가르는 일은 2단계에서 한다.

| 지금 | 새 모듈 |
|---|---|
| `botcore.py:12` make_player(종류 고르기, 예외 가드, account) | `run_player.py` |
| `builder.py:1426` turn, `:126` reset_soft | `run_builder.py`(사슬 목록, MIXED: 감지·도태 머리) |
| `builder.py:23` `__init__`의 칸들 / `core_unit.py:17` `__init__`의 칸들 / `turret.py:30` TurretState | `run_memory.py`: BuilderMemory, CoreMemory, TurretMemory(칸마다 주석) |
| `core_unit.py:1072` turn | `run_core.py` |
| `turret.py:135` turret_turn | `run_turret.py` |
| `mark.py:11` mark, `builder.py:122` ev, `:1558` flush_log | `run_dlog.py` |
| `mapmem.py` 전부(MapMem) | `world_mapmem.py`(그대로) |
| `nav.py` 전부; `builder.py:520` standable, `:528` stand_ok, `:532` narrow | `world_paths.py` |
| `answer.py:29-42`; `homestate.py:23-27` 상수, `:48` g_of, `:53` reach_ok | `world_rules.py`(규칙 장부 id를 단다) |
| `spikes.py:20-59`(cheb_block, enemy_spikes, in_reach, my_spike_near, spot_ok, stands); `squad.py:14`, `:21`; `homestate.py:60`, `:64`, `:75`; `linedef.py:41-62`; `builder.py:134-161`; `core_unit.py:133`, `:165`, `:682` | `world_geom.py` |
| `core_unit.py:302` add_ore, `:319` expand_sym, `:329` close, `:335` release, `:342` sense, `:669` liveness, `:679` n_alive, `:767` first_open, `:773` work_left | `world_board.py`(코어의 광석 판과 일꾼 생사) |
| `homestate.py:80` HomeState(`__init__`, in_core_vision, update, weight, head_bits, squad_bits); `:156` remote_report; `core_unit.py:538` clock_rho; `linedef.py:152` observe, `:185` _deliv_tiles, `:257` self_sense, `:304` reopen_check | `world_home.py`(MIXED: update의 duel2 장부, remote_report의 거절 규칙) |
| `builder.py:542` connected, `:584` delivered, `:596-634` loads, `:648` sources, `:874` enemy_conv_beside; `eco_mode.py:6` Loads; `core_unit.py:401` find_entrances, `:431` measure_rate, `:279` econ_ahead; `strike.py:14-65` need_ti, funded, gate_ti, pay_ok | `world_econ.py` |
| `defend.py:33-127`(threats, covered, covered_by, gunner_spots, walk_dist), `:268-321`; `turret.py:15` enemy_at; `linedef.py:65`, `:75`, `:531` | `world_threat.py` |
| `core_unit.py:152` key, `:157` key0, `:288` volt_allowed | `dec_ore_order.py` |
| `core_unit.py:699` assign, `:687` ore_ok, `:1030` volt_retry | `dec_ore_assign.py` |
| `core_unit.py:193` contest_pick | `dec_ore_contest.py` |
| `core_unit.py:170` posture_class; `builder.py:669` posture_on | `dec_posture.py` |
| `builder.py:735` plan, `:699` avoid_active, `:708` avoid_close; `core_unit.py:604` av_close, `:638` av_gone, `:658` av_exempt_check | `dec_chain_plan.py`(빌더 쪽과 코어 쪽을 한 파일에) |
| `builder.py:885` pick_task, `:878` job_done, `:676` finish, `:685` replan | `dec_task.py` |
| `builder.py:1054` compute_grid, `:1068` explore, `:1109` guard | `dec_explore.py` |
| `core_unit.py:783` target_builders, `:807` spawn(고르기) | `dec_spawn.py`(MIXED: `spawn_builder`와 저장소 쓰기) |
| `core_unit.py:891` control; `builder.py:1183` pulse, `:1244` seek_line; `eco_mode.py:97` pulse_candidates | `dec_pulse.py`(MIXED: control의 도태 절반 → 2단계에 `dec_cull.py`) |
| `builder.py:1271` tiebreak | `dec_tiebreak.py` |
| `strike.py:68` StrikeCtl 전부 | `dec_strike.py`(관문들은 걸음, 4.3절) |
| `squad.py:31` Squad | `dec_squad.py` |
| `linedef.py:116` take, `:128` release, `:437` _drop, `:348` respond, `:327` _stand, `:336` _walk, `:442` rebuild, `:481` ring, `:104` _pay_ok; `homestate.py:471` make_alerts, `:202` _let_go, `:213` holders, `:221` pinned | `dec_line_answer.py`(MIXED: make_alerts의 duel 알림) |
| `linedef.py:553` duel, `:419` corner, `:412` _is_corner, `:89` _duel_pay, `:214` duel3_sense; `homestate.py:433` corner_spots | `dec_line_duel.py` |
| `defend.py:140` defend, `:399` defend_v, `:324` answer_state, `:371` _choose, `:570` beside_clock_out, `:130` _why; `answer.py:45` stand_tiles, `:52` second_score | `dec_turret_answer.py` |
| `turret.py:36` spike_turn, `:53` gunner_turn, `:69` hold_ok, `:115` sentinel_turn | `dec_turret_fire.py` |
| `spikes.py:79` home_clear | `dec_spike_home.py` |
| `spikes.py:168` forward, `:242` _enemy_line_n | `dec_spike_forward.py` |
| `spikes.py:294` raid, `:257` raid_rule, `:265` _raid_find; `core_unit.py:547` raid_step | `dec_raid.py` |
| `builder.py:1131` emergency, `:1170` heal_adjacent | `dec_core_heal.py` |
| `builder.py:1302` sweep | `dec_sweep.py` |
| `builder.py:307` step_safe, `:331` go_simple, `:368` go, `:383` step_off_blocked, `:396` random_step, `:414` go_inner, `:491` walk_log | `act_move.py` |
| `builder.py:942` do_task; `spikes.py:62` build_at; `mines.py:6` probe, `:23` hit | `act_build.py` |
| `core_unit.py:1050` convert (+ 2단계에 spawn의 실행 절반) | `act_core.py` |
| `comms.py` 전부 | `comms_layout.py`(그대로, 머리에 비트 표) |
| `builder.py:163` read_comms, `:248` queue_report, `:255` effect, `:267` send_report, `:292` enqueue_sensed, `:636` report_join, `:1366` report_turrets | `comms_builder.py` |
| `core_unit.py:441` process_reports, `:981` write_all | `comms_core.py` |
| `eco_script.py`, `eco_sched.py`(+`_data`); `core_unit.py:138` check_script, `:1056` sched_spawn; `builder.py:1377` sched_turn, `:513` v4eco | `book_eco_script.py`, `book_eco_sched.py` |
| `config.py`(DEFAULT, _merge, merged), `entries.py`(plus, 이름 묶음), `posture.py`(묶음); `homestate.py:34` switches(평평한 보기, 2단계에서 없앰) | `params.py` |
| 진입점 15개(`main*.py`, `c_report*.py`, `c_log*.py`, `ref_*.py`) | 같은 이름으로 다시 둔다(맨 위에 `class Player`를 글자 그대로) |

### 3.4 옮기는 법

손으로 옮기지 않고 스크립트(`tools/v15_move.py`, ast 사용)로 옮긴다. 스크립트는 위 표를 JSON(`bots/v15/MOVE.json`)으로 읽는다. 메서드는 모듈 함수 `f(b, ...)`가 되고, 몸통의 `self.`는 `b.`로 바뀐다. `self.g(...)` 호출은 `<모듈>.g(b, ...)`로 바뀐다. 그 밖의 글자는 바꾸지 않는다. `linedef.py`가 이미 이 꼴이다(`def duel(b, ct, r)`). 표에 없는 함수가 하나라도 있으면 스크립트는 멈춘다. 그래서 "모든 함수가 어딘가로 간다"를 기계가 확인한다.

## 4. 결정 모듈의 틀

### 4.1 꼴

```python
# dec_<이름>.py  — 결정 하나. 다른 dec_ 모듈을 가져오지 않는다(world_, act_, run_dlog, run_budget만)
NAME = "line.duel"                        # params의 앞마디와 같다
READS = ("world_home.espikes", "world_mapmem.eturrets", "world_geom.in_core_vision")   # 읽는 사실(시험이 대조)
BASE = "clocked"                          # 이 스위치가 없던 봇이 쓰던 방법(기록 줄은 BASE가 아닌 방법만 남긴다)
METHODS = {}                              # 방법 이름 -> 함수(u, ct, r, w) -> intent 또는 None
COST_US = {"clocked": 300}                # 방법마다 p99 비용(2단계에서 잰 값으로 채움)
FALLBACK = "clocked"                      # 예산이 모자랄 때 쓰는 싼 방법

def method(name):
    def reg(f):
        METHODS[name] = f
        return f
    return reg

def bind(p):                              # 유닛이 태어날 때 한 번 부른다: 스위치 값 -> 함수(턴마다 사전을 찾지 않는다)
    return METHODS[p["line.duel.in_vision"]], METHODS[p["line.duel.out_vision"]]
```

- **의도(intent)**는 튜플이다: `("spike", tile)`, `("heal", tile)`, `("walk", goals, key)`, `("drop", why)`, `None`. `act_`가 의도를 `ct` 호출로 바꾼다. 1단계로 통째 옮긴 옛 함수는 지금처럼 안에서 `ct`를 부른다. 의도는 기록으로만 돌려준다. 결정과 행동을 실제로 가르는 일은 그 모듈을 바꿀 때 한다. 까닭: 행동이 같음을 지키려면 `ct` 호출의 차례를 바꾸지 않아야 한다.
- **걸음(step)**은 방법 안의 켜고 끄는 마디다. 이름은 `params`에 `<결정>.<걸음>` bool로 둔다(예: `strike.gate.ahead`). 걸음은 `bind`가 튜플로 묶어 넘긴다.
- **스위치 하나 = 모듈 하나.** 두 모듈이 같은 스위치를 읽으면 `tools/v15_lint.py`가 실패로 친다. 코어 쪽과 빌더 쪽이 같은 결정을 나누면(예: chain.avoid, raid.dry, line.duel) 그 결정의 모듈 하나에 두 쪽 함수(`core_*`, `builder_*`)를 함께 둔다. 기댄 원리: Alex의 `bank.cc`에 `note_carriers`와 `bank_floor`가 같이 있는 꼴.

### 4.2 표준 결정 기록 줄 (mark.py를 바꿈)

```
DL <결정> <방법> r<라운드> <유닛> u<id> <x>,<y> <고른 것>
예: DL line.duel clocked r101 b3@41 u298345439 5,4 spike
    DL strike gate.ahead r141 c u1 1,1 hold_start
```
- `<유닛>`: `c`는 코어, `b<일꾼 번호>@<태어난 라운드>`는 빌더, `t`는 포탑이다. id(`u…`)는 리플레이에서 찾는 데만 쓴다.
- 남기는 때는 지금 표지와 같다. BASE가 아닌 방법이나 켠 걸음이 유닛의 수를 바꾸는 순간이다(`docs/change-process.md` "스위치 작동 확인" 5).
- `debug.mark`일 때만 stdout에 쓰고, 기록은 리플레이에 남는다(R-REP-01, 서버는 `unprobed`). 한도는 (결정, 방법)마다 25줄, 프로세스마다 모두 150줄이다(우리 해독기의 stdout 한도가 200이다, `tools/replay/decode.py:187`).
- 예외는 삼킨다(지금 `mark.py:11-27`과 같다). 형식을 문자열로 만드는 일은 플래그를 본 뒤에만 한다.
- `debug.log`는 지금처럼 stderr의 V3LOG로 간다. 여기에 사슬이 고른 가지 한 글자를 더한다(Alex의 `D` 줄). 리플레이에는 들어가지 않는다.

### 4.3 모듈 표

예산은 빌더나 코어의 한 턴 안에서 그 모듈이 쓸 상한이다. 지금 있는 문턱(1.5절의 5000과 2500 µs)은 그대로 넣었다. "잼"은 2단계 CPU 실행에서 p99를 재서 채운다는 뜻이다.

| 모듈 | 읽는 사실 | 의도 | 방법 / 걸음(스위치) | 예산 |
|---|---|---|---|---|
| `dec_ore_order` | board, mapmem.enemy_guess | 광석 순서 키 | 방법 `volt_first`/`ti_first`(volt.first) | 잼 |
| `dec_ore_assign` | board, workers, last_ore, econ(funded) | (광석, 일꾼) 배정 | 방법 `greedy_v14`; 걸음 `salvo_reserve`; 7절 `hungarian` 자리 | 잼 |
| `dec_ore_contest` | board, mapmem 대칭 후보, 시간 모형 | 다툼 광석 하나 | claim.contest on/off | 잼 |
| `dec_posture` | 코어 자리, 대칭 후보(0라운드) | near/far | posture.split, `near_d` | 0라운드 한 번 |
| `dec_chain_plan` | mapmem, econ(loads), paths, reach | 일 목록(jobs) | 방법 `out`/`claim_first`(claim.first); 걸음 `avoid`(chain.avoid) | 5000 문턱(`builder.py:955`) |
| `dec_task` | 판 칸, finished | 맡을 일 | — | 잼 |
| `dec_explore` | grid, unreach | 걸을 곳 | — | 잼 |
| `dec_spawn` | n_alive, strike.away, hs.pin_now | 생성할지, 어느 칸 | 걸음 `safe`(spawn.safe), `replace`(home.replace) | 잼 |
| `dec_pulse` / `dec_cull` | rate, 재고, 남은 라운드 | 펄스 일꾼 / 도태 집합 | eco_mode.*, late.* | 5000(`:1197`) |
| `dec_tiebreak` | 빈 광석 | 수확기 칸 | late.tiebreak_harvesters_at | 2500(`:1288`) |
| `dec_strike` | 재고, rate, home cls, hp_hist | 단계(PREP/GO/PLACE/FIRE), 분대 | 걸음 `gate.reserve`, `reserve2`, `flow`, `recall`, `clock`, `ahead`, `salvo.first4`, `salvo.reserve` | 잼 |
| `dec_squad` | 분대 단어, 적 코어 | 모임 칸, 보초 칸 | strike.* 상수 | 2500(`squad.py:133`) |
| `dec_line_answer` | home 알림, 손실, 흐름 | 응답자, 치료·다시 짓기·고리 칸 | 걸음 `heal`, `rebuild`, `ring`(ring.hold), `ring2`, `reserve2` | 잼 |
| `dec_line_duel` | espikes, 시야, 내 가시 | 대결 가시 칸 / 지킴 / 놓음 | 4.4절 | 잼 |
| `dec_turret_answer` | threats, 탄약 | 포수·가시 칸 | 방법 `plain`/`verify`(turret.verify) | 잼 |
| `dec_turret_fire` | 사정거리 안 적 | 쏠 칸 | 걸음 `hold`(turret.hold) | 잼 |
| `dec_spike_home` / `_forward` / `dec_raid` | 가시·지뢰, 적 줄 | 가시 칸 | spike.home_clear / spike.forward / raid.dry, raid.keep | 2500(`spikes.py:185`, `:343`) |
| `dec_core_heal`, `dec_sweep` | 코어 hp, 적 컨베이어 | 치료 칸 / 칠 칸 | defense.heal / sweep.on | 2500(`:1317`) |

### 4.4 line.duel2와 line.duel3을 떼는 법

`dec_line_duel.py`는 **범위 셋 × 규칙 둘**로 나눈다. 범위는 누가 알림을 받나, 규칙은 받은 뒤 어떻게 하나다.

| params 키 | 값 | 뜻 |
|---|---|---|
| `line.duel.in_vision` | `off` / `v10` / `clocked` | 코어 시야 안에서 내 줄·고리에 닿는 적 가시(지금 `homestate.py:480-498`의 "duel") |
| `line.duel.out_vision` | `off` / `clocked` | 시야 밖에서 빌더가 보고한 가시(지금 duel3: `linedef.py:214`, `homestate.py:500-504`) |
| `ring.corners` | `off` / `clocked` | 거리 2 가시의 모서리 칸 |

`clocked` 규칙은 지금 duel2 규칙의 걸음을 모두 담는다: n_e = 1(`linedef.py:613`, `:640`), 14라운드 시계(`:575`), 적 가시당 한 번(`:603`), 지킴(`:166`), 거절하면 그 판 내내 끝. 코어 쪽 장부(`homestate.py:129-149`, `:174`, `:292-302`)는 이 모듈의 `core_` 함수로 옮기고, 범위마다 따로 든다. 그래서 다음이 따로 선다.

| v14 설정 | v15 설정 |
|---|---|
| SHIP3(duel2 on, duel3 on) | in_vision=`clocked`, out_vision=`clocked` |
| 진단의 "duel2 끔" | in_vision=`v10`, out_vision=`clocked`, 단 코어 쪽 거절은 시야 안에도 걸림. 이 섞인 상태는 v15에 다시 만들지 않고 기록으로만 둔다 |
| 참 "duel2 뺌" | in_vision=`off`, out_vision=`clocked` |
| duel3만 뺌 | in_vision=`clocked`, out_vision=`off` |

같음 조건: `off`인 범위는 그 범위의 첫 알림 라운드 전까지 다른 판과 같아야 한다(8절 3단계 시험 (다)).

## 5. params.py

- 꼴: 평평한 점 이름 하나에 값 하나를 둔다. 줄마다 무엇인지, 왜인지, 출처, 상태를 단다. 상태는 `default`(기준 봇에 들어감), `switch`(판정이 안 남), `undecided`(근거 없는 상수, 손댈 때 근거부터) 가운데 하나다.

```python
# line.duel.in_vision — 코어 시야 안에서 내 줄·고리에 닿는 적 가시에 대한 대결 규칙.
#   off: 대결 없음 / v10: homecut §5 line.duel(n_e·시계 없음, 다시 지명) / clocked: n_e = 1, 14라운드 시계, 가시당 한 번.
#   왜: 받는 쪽이 치료하면 가시 하나로는 지고(P18), 둘 이상 닿는 칸에서는 치료자가 진다.
#   출처: selection-argument-3 §5.4; 카드 I6 H7(1단계, 가설); R-SPK-01, R-HEAL-01.
#   상태: switch. 위약 대조가 음으로 기움(가설, decisions 16:5x). 단 "끈 가지"는 v10이었다(이 문서 1.3).
_p("line.duel.in_vision", "clocked", SWITCH)
# cpu.soft_us — 이 시간을 넘긴 턴은 비싼 다시 계획을 건너뛴다(1.5절의 자리들).
#   왜: 서버 10 ms(florent-docs "CPU time limit"); 로컬 기계는 서버 기계가 아니다. 출처: 근거 있는 셈 없음.
#   상태: undecided(값의 근거가 없다; 6단계에서 작업량 예산으로 바꿀 후보).
_p("cpu.soft_us", 5000, UNDECIDED)
```

- `_p`는 이름, 값, 상태만 등록한다. 글은 바로 위 주석에 둔다. Alex처럼 읽기 쉬운 쪽을 고른 것이다. `tools/v15_lint.py`가 확인하는 것:
  - 모든 `_p` 위에 "왜:"와 "출처:"와 "상태:" 줄이 있다.
  - 상태 낱말이 줄과 같다.
  - 모든 키를 읽는 모듈이 정확히 하나다.
  - 코드가 `params`에 없는 키를 읽지 않는다.
- 기본값은 **SHIP3의 값**이다. v14는 모든 스위치가 꺼진 DEFAULT 위에 V4D, BASE, SHIP, SHIP2, DUEL3을 겹쳐 SHIP3을 만들었다(`entries.py:21-86`). v15는 그 결과를 기본값으로 둔다. 그래서 `SHIP3 = {}`이고, 겹친 역사는 각 줄의 출처에 적는다.
- 이름 붙은 묶음(작은 사전):

```python
SHIP3 = {}                                                     # v13 올린 판(= v14 main_base.py)
ARM_A = {"claim.first": True, "claim.contest": True}           # selection-argument-7 §4.5, 13.3
ARM_C = {"volt.first": False, "claim.first": True, "claim.contest": True, "posture.split": True,
         "strike.gate.ahead": True}                            # 같은 논증 13.2 O11 (posture.py TIDEF2)
MARK, REPORT, LOG = {"debug.mark": True}, {"debug.report": True}, {"debug.report": True, "debug.log": True}
```

- 진입점은 `run_player.make_player(params.build(ARM_A, MARK))`이다.
- 1단계는 옮겨 온 코드가 읽는 옛 중첩 사전 `cfg`를 `params.as_cfg()`로 만들어 넘긴다. 같음은 단위 시험 하나로 본다: `as_cfg(묶음) == bots/v14 config.merged(entries.<같은 묶음>)`, `config.DEFAULT`의 28개 묶음 128키(셈)가 모두 같아야 한다. 읽는 쪽을 점 이름으로 바꾸는 일은 모듈을 손댈 때 하나씩 한다.

비트 표(`comms_layout.py` 머리, 5절의 짝): 칸마다 비트 범위, 쓰는 쪽, 읽는 쪽, 뜻, 그 비트를 쓰는 스위치를 적는다. 1.6절의 빈 비트(S_NEWNUM 6–7·26–31, S_ENEMY 31)도 적어 둔다.

## 6. 결정적인 씨

- **씨의 재료.** 빌더는 태어날 때(`__init__`) 아는 것만 쓴다: 맵 크기 W, H, 태어난 칸 (x0, y0), 태어난 라운드 r0. `s = ((((W * 64 + H) * 64 + x0) * 64 + y0) * 2048 + r0)`로 만들고 `rng = random.Random(s ^ 0x9E3779B9)`로 심는다. `hash()`는 쓰지 않는다. 문자열 hash는 프로세스마다 다르기 때문이다(PYTHONHASHSEED).
- **유일함.** 코어는 한 턴에 하나만 낳고(`core_unit.py:815` spawn_gap, `:881` 한 번 부름), 태어나는 칸은 우리 코어 둘레 고리다(`:854-870`). 그래서 우리 팀 안에서 (r0, x0, y0)는 빌더마다 다르다.
- **상대에 기대지 않는 까닭.** W와 H는 맵이 정한다. r0와 칸은 우리 코어가 자기 재고, 자기 규칙, `can_spawn`으로 고른다. 상대가 끼어들 수 있는 길은 판의 상태(고리 칸을 막는 적 유닛 같은 것)뿐이다. 그 상태는 우리 수가 처음 갈리기 전까지 두 판에서 같다. 반면 id는 판의 seed와 두 팀을 통틀은 생성 차례로 정해진다(R-CORE-08, P37). 그래서 판의 seed가 다르거나 상대가 한 라운드 먼저 낳기만 해도 바뀐다.
- **함께 바꿀 것.**
  - (가) 마주친 빌더의 양보(`builder.py:476`)를 id 대신 칸 번호로 정한다(`y*W+x`가 큰 쪽이 기다림). 두 빌더 모두 서로의 칸을 본다.
  - (나) 코어의 쓰지 않는 rng(`core_unit.py:19`)를 지운다.
  - (다) 위약 다시 심기(`debug.placebo_from`, v13 진단)를 params의 진단 키로 둔다: `Random(s ^ 0x9E3779B9 ^ (R * 0x85EBCA6B))`.
  - `linedef.py:77`의 id는 자기를 빼는 데만 쓰므로 그대로 둔다.
- **남는 흔들림.** 1.5절의 CPU 시간 가지가 남는다. 이것은 씨로 없앨 수 없다(6단계).

## 7. 알고리즘과 식을 꽂는 자리

자리마다 (가) 모듈과 방법 이름, (나) 기대는 트리 노드와 그 단계, (다) 성립 조건을 규칙 장부에 맞대 볼 것, (라) 예산 검사를 적는다. 방법을 고르는 일은 3단계 논증이 한다(`docs/change-process.md` "판단 노드 트리를 쓰는 자리"). 여기서는 꽂는 자리만 정한다.

- **빌더 배정, `dec_ore_assign` 방법 `hungarian`.**
  - 지금 `assign`은 광석 순서대로 탐욕 배정을 한다. 거리는 일꾼의 지금 자리가 아니라 마지막 광석으로 잰다(`core_unit.py:748-753`).
  - 기대는 노드는 I1 H1(한 번의 중앙 배정은 헝가리안으로 최적)과 H2·H4(같은 입력, 같은 동점 깨기)다. I1은 1단계라 가설이다.
  - I1 H4의 동점 깨기는 id인데, 우리는 일꾼 번호로 한다(6절과 같은 까닭).
  - 크기는 일꾼 7 이하(`config.py:20`) × 판 칸 14 이하(`comms.board_capacity`)다.
- **투자 대 회수 시점, 식 하나(Alex의 EOQ 꼴).**
  - 자리는 `dec_spawn`(빌더를 더 낳나)과 `dec_ore_assign`의 걸음 `payback`(이 광석에 줄을 대나)이다.
  - 식은 E3 H1/H2b/H4a를 따른다: `(m − d) × r_marg > 1`이면 투자한다. m은 남은 라운드, d는 짓는 데 걸리는 라운드(걸음 + 줄 길이), r_marg는 한계 수익률로, 수확기의 2.5 Ti/라운드(R-HAR-02)를 그 줄의 Ti 값(눈금 반영, doc "Cost scaling")으로 나눈 것이다.
  - E3는 1–3단계 유도이고, 범위는 "상대가 투자 시점에 반응하지 않음"이다(E3 card 1단계 질문). 우리 상대는 줄을 끊는다. 그래서 3단계가 I5(반응하는 상대, 1단계)와 함께 조건을 맞대고, 서지 않으면 "조건 밖"으로 둔다.
  - 이미 같은 꼴의 식이 펄스 시작에 있다(`core_unit.py:917`, `:935`). 이 식을 E3 노드에 붙이는 일도 같은 자리에서 한다.
- **대칭 추론, `world_mapmem`의 방법 자리.**
  - 지금은 후보 {회전, 좌우, 상하}를 본 지형으로 지운다(`mapmem.py:53`, `:274-`).
  - F2(1–6단계: 대칭 몫)와 I2(1단계: 탐사·대칭 추론·낡음)가 짝이다.
  - world 층의 방법도 `METHODS`로 둔다. 다만 world의 바꿈은 모든 결정의 입력을 바꾸므로 "첫 갈림 = 그 방법이 다르게 추론한 라운드"를 기록 줄로 남긴다.
- **대결의 짧은 싸움 모의, `dec_line_duel` 방법 `sim`.**
  - 후보 칸마다 내 가시와 적 가시의 hp를 라운드 단위로 굴린다(12 피해·치료 +4, R-SPK-01, R-HEAL-01). 보이는 치료자와 n_e를 넣고, 시계 안에 이기는 칸만 고른다.
  - I4(전력 집중·교환, 1단계)와 I6 H7(1단계)이 짝이다. 보정 도구가 없으므로 Alex의 `fight_calibration`처럼 "예측한 승자와 판의 승자"를 리플레이에서 맞대는 셈을 같이 짓는다(`docs/reference-cambc-autumn.md` 5절 2번).
- **계산 배분.** E1(계산의 값: 고를 수를 바꾸지 못하는 계산은 값이 0)과 E2(오목한 성능 곡선이면 한계 이득으로 나눔)가 `run_budget`의 근거다.

**예산 검사(모든 새 방법).**

```python
f = METHODS[name]
if not run_budget.room(ct, COST_US[name]):     # 지난 시간 + 비용 > params["cpu.soft_us"]이면
    run_budget.cut(u, NAME, name)              # 센다(보고 줄), DL <결정> fallback … 한 줄
    f = METHODS[FALLBACK]
```

- `room`은 Alex의 `room(least, live)`(`A:bot.cc:901`)와 같은 꼴이다.
- 새 방법은 그 방법이 서기 전에 "다 끈 판 = 기준 판" 같음 시험을 통과해야 한다. 거른 횟수가 0이 아닌 판은 서버 판정에서 "짓기 결함" 후보로 따로 적는다.
- `COST_US`는 2단계 CPU 실행의 p99를 1.5배로 넣는다. 1.5라는 값은 근거가 없으므로 `undecided`로 둔다.

## 8. 옮기는 차례

모든 단계에 공통으로 적용한다. 맵은 `maps/dev/`(29), `maps/bank/`의 select 묶음(10, `maps/bank/index.json` group "select"), 그리고 senja, fano, dovre, hallands, tjorn, heimaey만 쓴다. 봉인 맵(sognefjord, aland, andoya, gotland, varanger)과 판정 맵(lofoten, samso, inari)은 쓰지 않는다. 이번에는 inari를 같음 시험에도 쓰지 않는다. 판은 `.venv/bin/fcode run A B maps/<맵>.map26 --seed N --tle 10 --json --replay R`로 돌리고, 한 번에 두 판까지 돌린다(`experiments/2026-11-22-v14-local/rungames.py`, `resume.py`, 양쪽 자리). 리플레이는 레포 밖에 둔다.

- **0단계, 시험 장치(Sonnet, 2–3시간, 추론).** `experiments/<날짜>-v15-move/`에 다음을 둔다.
  - (가) `params_eq.py`: 5절의 사전 같음.
  - (나) `identity15.py`: `identity14.py`의 짝 짓기에 리플레이 같음을 더한다. `tools/replay/branch.py:726` `fidelity`로, 라운드마다 엔티티, 팀 숫자, 저장소가 같은지 본다. `first_divergence`가 None이어야 한다. CLI 결과 JSON과 SW(이후 DL) 줄의 차례도 같아야 하고, V3 보고 줄은 시간 칸을 뺀 `stats`·`errors`가 같아야 한다.
  - (다) `tools/v15_move.py`와 `tools/v15_lint.py`의 뼈대.
  - (라) `rungames.py` 사본의 `LAYOUT3`에 `bots/v15`를 더한다.
  - 판 20판으로 판 하나의 벽시계 시간을 재어 아래 판 수의 시간을 정한다.
- **1단계, 통째 옮김(Opus, 짓기 6–8시간 + 판 시간).** 3.3절 표대로 스크립트로 옮긴다. 진입점 15개와 `params.py`를 둔다.
  - 같음 시험. 기준은 `bots/v14`의 같은 이름 진입점이다(`main_base.py` = SHIP3, `ref_A.py`, `ref_C.py`, 표지 켠 `main.py`, `main_armC.py`, `c_report_base.py`, `c_log_base.py`). v15 판과 v14 판을 같은 (상대, 맵, seed, 자리)로 돌린다.

    | 묶음 | v15 진입점 | 상대 | 맵 | seed | 판(v15) |
    |---|---|---|---|---|---|
    | G1 | main_base | 위협 봇 다섯(`bots/_probe/early_sentinel`, `siege_drain`, `spike_mine`, `spike_raider`, `entrance_blocker`), `bots/v4d/c_report.py`, `bots/v13/main.py`, `bots/v14/main_base.py` | 전투 6 + bank select 10 | 1 | 8 × 16 × 2자리 = 256 |
    | G2 | main_base | v4d, spike_raider | dev 29 | 1 | 116 |
    | G3 | main(팔 A + 표지), main_armC(팔 C + 표지) | v4d, spike_raider, siege_drain | 16 | 1 | 2 × 3 × 16 × 2 = 192 |
    | G4 | main_base | v4d | 전투 6 | 2, 3 | 24 |
    | G5 | c_report_base, c_log_base 대 v15 main_base | v4d | 전투 6 | 1 | 24 |

  - 합은 v15 612판, 기준 588판(G5는 v15끼리)으로 1,200판이다.
  - 통과 조건: 차이 0, 예외·시간 끊김 0, 업로드 검사 0건.
  - 차이가 하나라도 나면 멈춘다. 1.5절의 CPU 가지가 그 판의 첫 갈림 전에 걸렸는지 먼저 본다. 걸렸으면 두 판을 홀로 다시 돌린다. 고친 뒤에는 묶음 전체를 다시 돌린다.
  - CPU: `cpu_solo.py` 꼴로 SHIP3·팔 A·팔 C × 3맵 × 2상대를 홀로 돌린다. 판정: v15 평균 ≤ v14 평균 × 1.05, 최대 ≤ v14 최대 + 500 µs. 문턱은 근거 없는 안전값이라 결과와 함께 적고, 넘으면 원인을 찾는다.
  - 빈 곳: 대본 길(oresund, inari에만 맞음, `eco_script.py:38`)은 위 맵에서 돌지 않는다. 그래서 `book_`과 그 호출 함수는 스크립트가 글자를 바꾸지 않았음을 diff로 보인다(`self.`→`b.` 말고 없음). 섬 맵 b48, b070, b233(pit 있음)은 경제 모드 길을 돈다.
- **2단계, 가르기와 기록 줄(Opus, 4–5시간).** MIXED 함수를 가른다: HomeState.update와 remote_report의 duel 장부 → `dec_line_duel`, make_alerts의 duel 알림 → `dec_line_duel.core_alerts`, control → pulse/cull, spawn → 고르기/실행, 빌더 사슬의 머리. `mark`를 `run_dlog`의 DL 줄로 바꾸고 `experiments/2026-11-22-v14-marks/capture.py` 꼴의 해독기를 고친다. 같음: G1–G5를 다시 돌린다(DL 줄은 SW 줄과 라운드·유닛·칸이 하나씩 맞아야 함). 모듈별 CPU p99도 잰다(`debug.report`에서만).
- **3단계, 결정적인 씨(짓기는 Sonnet 1–2시간, 판단은 메인 세션).** 6절을 짓는다. 행동이 바뀌므로 v14와 같을 것을 묻지 않는다. 시험은 넷이다.
  - (가) 씨 무관: SHIP3 대 위협 봇 다섯(난수도 id도 쓰지 않음, `grep random\|get_id`가 비어 있음) × 16맵 × seed 1, 2, 3 × 2자리에서, seed끼리 리플레이가 같아야 한다(fidelity None). 대조로 v14 main_base를 같은 격자에서 돌려 seed끼리 갈리는 판이 있어야 한다. 대조가 갈리지 않으면 이 시험은 볼 수 없는 것이다.
  - (나) `PYTHONHASHSEED=0`과 `1`의 리플레이가 같아야 한다.
  - (다) 스위치마다 켠 판과 끈 판(같은 상대, 맵, seed)의 첫 갈림 라운드가 켠 판의 첫 DL 줄 라운드 이상이어야 한다. 그보다 이르면 새는 것이다.
  - (라) 안전(예외 0, 시간 끊김 0, CPU).
  - 이 단계가 서야 서버 짝으로 스위치를 떼어 볼 수 있다(`docs/change-process.md` "세 길" (다)).
- **4단계, line.duel2 정리(Opus 2시간).** 4.4절의 범위를 가른다. 빼는 형태(`in_vision=off`인지 `v10`인지)는 v14 논증(3단계)이 1.3절을 읽고 정한다. 같음: `in_vision=off` 판은 3단계 봇과 시야 안 첫 duel 알림 라운드 전까지 같아야 한다(3단계 (다)의 꼴).
- **5단계, 팔 A/C(Sonnet 1시간).** 해부 결과에 따라 진입점 묶음만 고른다. 같음: 고른 팔의 판이 SHIP3 판과 첫 claim·posture·gate.ahead·volt.first DL 줄 전까지 같아야 한다. 팔 C의 volt.first는 0라운드에 켜지므로 0라운드에 갈리는 것이 맞다.
- **(6단계, 고를 일) 작업량 예산.** 1.5절의 CPU 시간 가지를 셀 수 있는 작업량(BFS로 펼친 칸 수 등)으로 바꾸고, CPU 시간은 8 ms 비상 멈춤으로만 남긴다. 행동이 바뀌므로 이 단계도 논증을 거친다. 까닭: 그래야 "켜지기 전까지 같다"가 기계 부하에도 선다. 이 문턱도 근거가 없다(`undecided`).

**둘이 겹치지 않게 나누기(에이전트 상한 둘).**
- 0단계(장치)와 1단계(옮김)는 동시에 한다.
- 1단계 안에서는 공유 파일(`params.py`, `comms_layout.py`, `world_mapmem.py`, `run_player.py`, `MOVE.json`의 형식)을 한 사람(X)이 먼저 짓고 얼린다. 이 파일들은 통째로 옮기는 것이라 빨리 끝난다.
- 그다음 X는 코어 쪽(`core_unit.py`, `strike.py`, `homestate.py`, `comms_core`, `dec_ore_*`, `dec_spawn`, `dec_pulse`, `book_`)을, Y는 빌더 쪽(`builder.py`, `linedef.py`, `defend.py`, `spikes.py`, `squad.py`, `nav.py`, `turret.py`, `act_*`, `comms_builder`)을 맡는다. 각자 `MOVE.json`의 자기 줄만 고친다.
- 2단계도 X는 HomeState와 control·spawn, Y는 빌더 사슬과 DL 해독기를 맡는다.
- 3–5단계는 작아서 한 사람이 한다. 그동안 다른 하나는 6단계나 7절의 첫 방법을 짓는다(다 끈 판 같음만 확인).

## 9. 위험

1. **층을 더한 CPU 값(Python).** 함수 부르기 하나는 수십에서 백 나노초 대다(추론, 재지 않음). 턴마다 결정 20개를 불러도 수 µs라 10 ms에 비해 작다. 비싼 것은 턴마다 사전을 찾는 일, 의도를 객체로 만드는 일, 꺼진 기록의 문자열을 만드는 일이다. 막는 법: `bind`를 한 번 하고, 의도는 튜플로 두고, 플래그를 먼저 본다. 1단계 CPU 판정으로 확인한다.
2. **CPU 시간 가지가 같음 시험을 흔든다(1.5절).** 층이 시간을 늘리면 문턱을 넘는 턴이 달라져 논리와 무관한 갈림이 날 수 있다. 막는 법: 갈림마다 가지가 걸렸는지 먼저 보고, 홀로 다시 돌린다. 근본 처리는 6단계다.
3. **예외 안전.** `finally`, 맨 `except`, `except BaseException`은 검사기가 거부한다(R-CPU-02). CPU 끊김은 잡을 수 없고 턴 중간에서 멈춘다(R-CPU-01). 그러면 메모리가 반쯤 고쳐진 채 남는다. 지금 가드는 `run()` 바깥 하나와 `reset_soft`(`botcore.py:37-46`, `builder.py:126`)다. 1단계에서는 그대로 둔다. 2단계 뒤 고를 일: Alex처럼(`A:bot.cc:969-985`) 결정·행동과 보고 쓰기를 따로 잡으면 예외가 난 턴도 하트비트를 보낸다. 그러면 코어가 일꾼을 죽었다고 읽는 일(`core_unit.py:70`, `:670` dead_after)이 줄어든다. 예외 없는 판에서는 같아야 한다. 결정이 의도만 내고 메모리 고침을 턴 끝에 몰면 끊김에도 덜 다친다(새 모듈부터).
4. **업로드 진입점.** `main.py`에 글자 그대로의 맨 위 `class Player`가 있어야 한다(`tools/upload_lint.py:9-10`). 15개 진입점이 모두 지금 꼴(`class Player(_Base)`)을 지킨다. 업로드 검사는 폴더 전체의 .py를 훑는다(`os.walk`, `:96`). 그래서 `MOVE.json`이나 시험 파일에 금지 이름이 들어가면 안 된다. 시험은 `bots/v15` 밖의 `experiments/`에 둔다. 데코레이터와 사전 등록부는 금지 구성(doc:119)이 아니다.
5. **하위 폴더 가져오기(3.2절).** 장부에 없다. 폴더로 바꾸기 전에 탐침한다.
6. **모듈 전역 상태.** 한 프로세스의 유닛들이 모듈 전역을 함께 쓴다. 지금 가변 전역은 `mark._N` 하나다(`grep` 확인). 옮길 때 인스턴스 칸이 모듈 전역이 되면 유닛끼리 상태가 섞인다. `v15_lint`가 `dec_`, `world_`, `act_`의 모듈 단계 가변 대입을 실패로 친다(`run_dlog`의 한도 세기만 허용).
7. **저장소 같음.** `fidelity`는 저장소도 대조한다. 옮김이 비트 하나라도 바꾸면 1단계가 잡는다. 새 기능은 1.6절의 빈 비트밖에 없다. 그래서 통신이 필요한 방법(예: 일꾼끼리 생년 순서 알리기)은 비용이 크다. 6절의 씨가 통신 없이 서게 지은 까닭이 이것이다.
8. **가져오기 고리.** `dec_`는 `dec_`를 가져오지 않는다. `act_`는 `dec_`를, `world_`는 `dec_`·`act_`를 가져오지 않는다. 사슬(`run_`)만 모두를 가져온다. `v15_lint`가 확인한다. 지금 `defend.py:30`이 `squad.D8`을, `homestate.py:22`가 `answer`를 가져온다. 이것들은 `world_geom`, `world_rules`로 옮겨 풀린다.
9. **도구가 봇 속을 읽는 자리.** `rungames.py` 사본들의 `LAYOUT3`, `losstag.detect_layout`, SW 줄 해독기(`capture.py`), 진단의 `diag_hooks`(`bots/v13`)가 v14 이름에 기댄다. 0·2단계에서 고친다.
10. **판정의 오독(1.3절).** 위약 판정의 "끈 가지"가 v10 대결이었다. 이 설계가 그 뜻을 고치지는 않는다. v14 논증이 고친다.
11. **Python 판의 차이.** 서버는 3.12 또는 3.13이다(`tools/upload_lint.py:19`). 로컬은 3.13이다. `random.Random(int)`의 흐름이 두 판에서 같은지는 확인하지 않았다(미확인). v14도 같은 위험을 지고 있다.

## 10. 반박 회로

1회차(외부인 시점):
1. "옮기는 데 하루 넘게 들고, 동결까지 12일이다."
2. "평평한 파일 50개가 지금 20개보다 읽기 어렵다."
3. "의도(intent)를 옛 함수에 강제하지 않으면 틀은 이름뿐이다."
4. "판 1,200판의 같음 시험이 과하다. 결과 JSON 같음으로 충분했다(v14 332판)."
5. "params의 기본값을 SHIP3로 바꾸면 '다 끈 = 이전 봇'의 뜻이 사라진다."

2회차(반박의 반박):
1. 이미 판정했다(`docs/decisions.md` 17:0x). 옮기지 않으면 바꿀 때마다 같은 비용이 든다. 1.3절의 오독이 그 값이다. 받지 않는다.
2. 앞붙이로 층이 이름에 보인다. 결정 하나를 고칠 때 여는 파일은 `params.py`와 `dec_` 하나다. 받지 않는다.
3. 맞다. 다만 옛 함수에 강제하면 `ct` 호출 차례가 바뀌어 행동 같음이 깨진다. 그래서 "새 모듈과 바꾸는 모듈부터"로 좁혔다(4.1절). 받아서 고쳤다.
4. 결과 JSON은 승자·라운드·끝 조건만 본다. 같은 승자로 끝나도 중간이 다른 판을 놓친다. 옮김은 모든 함수를 건드리므로 라운드 단위 대조(`fidelity`)가 맞다. 판 수는 v14 격자의 꼴을 따랐고 dev 맵을 더했다. 받지 않는다. 다만 시간이 길면 G2를 줄이는 것은 메인 세션이 정한다.
5. 뜻은 묶음으로 남는다. "v15의 스위치를 다 끔 = SHIP3 = {}"이다. 옛 겹침은 출처 줄에 남는다. 받지 않는다.

멈춤: 결론을 바꿀 반박이 더 없다. 남은 것은 문턱 값(CPU 판정 1.05/500 µs, COST_US의 1.5)이라는 구현 세부뿐이고, 셋 다 `undecided`로 적었다.

## 11. 독립 검토에 넘길 물음

- 1.3절의 읽기(duel2 끔 = v10 대결)가 맞나? 코드 줄을 다시 따라가 확인해야 한다.
- 3.3절 표에 빠진 함수가 있나? `v15_move.py`가 기계로 잡지만, MIXED 표시가 빠진 함수가 있나?
- 6절의 씨가 상대에 기대는 길이 또 있나? 예: `can_spawn`이 적 유닛에 막히는 일이 첫 갈림 전에 날 수 있나.
- G1–G5가 대본 길 말고 빠뜨린 길이 있나? 예: launcher, mines.lay는 꺼져 있다(`config.py:24`, `:32`).
- 6단계(작업량 예산)를 3단계 앞에 두어야 하나? 씨 시험 (가)가 CPU 가지 때문에 흔들리면 차례를 바꾼다.

## 12. 검토 반영과 판정 (2026-11-22 18:0x UTC, 메인 세션)

검토: `experiments/2026-11-22-v15-review/review.md`(52c8acd). 메인 세션은 F8을 줄에서 다시 봤다(`bots/v13/linedef.py:165-166`, `homestate.py:174`, `:496-497`). 아래가 판정이고, 이 절이 앞 절과 부딪히면 이 절이 이긴다.

- **F1 받음: 규칙을 "스위치마다 주인 모듈 하나"로 고친다.** 주인만 그 스위치를 읽는다. 다른 모듈은 주인이 내놓는 물음 함수나, 선언한 통신 칸으로만 닿는다. 린트는 "주인 밖에서 params의 그 키를 읽음"을 잡는다.
- **F2 받음.** 줄 답과 결투를 한 모듈 `dec_line`으로 합친다. 서로 부르는 것을 없애려는 것이다. `world_home`은 결정을 부르지 않고 사건만 낸다(observe/update는 사실만 쓴다). `_pay_ok`와 `holders`는 `world_` 쪽의 물음 함수로 옮긴다.
- **F4 받음.** 같음 시험은 두 봇 모두 `cpu.soft_us`를 0으로 한 번, 10^9로 한 번 고정해서 한다. 그러면 시간 가지가 결정적이 된다. 기계 부하와 같음은 떼어 본다.
- **F8 받음.** 결투는 세 걸음으로 나눈다: `in_vision`(off / v10 / clocked), `out_vision`(off / clocked), `guard`(on/off). 진단의 "duel2 끔"은 `in_vision=v10, guard=on, 시야 안 판 내내 끝 없음`이었다. 위약 판정은 그 상태와 duel2를 견준 것이다(`docs/decisions.md` 17:3x를 이것으로 고침).
- **F10·F11 받음(순서를 바꿈).** 사용자 목표(Alex 꼴의 전체 체계)는 그대로 두고, 옮기는 차례를 "곧 바꿀 결정부터"로 한다.
  0. 난수 가설 시험(v14 그대로, 약 1시간): 1–3라운드 갈림이 정말 난수 씨 때문인가.
  1. `params.py`(줄마다 무엇·왜·근거·상태)와 `as_cfg`. 행동은 같다.
  2. 결정 기록: 로컬은 stdout, 서버는 indicator 점(R-REP-01이 서버에서 반박됨, `docs/decisions.md` 17:4x).
  3. 곧 바꿀 결정부터 모듈로 옮긴다: `dec_line`(결투 세 걸음) → 광석 쥐기·배정 → 사격 관문. 하나마다 같음 시험.
  4. 남은 것은 차례로 옮긴다. 목표는 2026-11-27까지 전체를 옮기는 것(동결 전 마지막 주는 고르기만 함).
  5. 난수 씨 고정(0의 결과에 따라), 그 뒤 결투 정리, 팔 A/C.
- **F3 받음.** 옮김 대본의 빈 곳(바깥 `b.method()` 72곳, 늦게 만드는 필드 15개, `hasattr` 두 곳)은 짓는 쪽의 점검표로 넘긴다. 시간 어림은 늘린다.
- **F5·F12 받음.** CPU 판정은 "같은 코드의 흔들림(907 µs)보다 넓은 문턱"으로 한다. 새 방법의 예산은 시간이 아니라 일의 수로 센다.
- **F7·F9·F13·F14·F15·F17·F18 받음(작은 것).** 함수 덮음을 재서 판 수를 정한다. 엔진 목록 차례는 대조 하나로 본다. upload_lint에 R-CPU-02 검사를 더한다. 기록 상한은 유닛마다 센다. 모듈 상수를 표에 더한다. 시험 실행기에서 inari를 막는다. 헝가리안은 배정 순서에 기대는 두 규칙을 먼저 풀어야 끼울 수 있다(설계의 끼움 자리 예시에서 뺀다).
