# v15 3단계 나머지(dec_claim, dec_strike)와 결정적인 씨

지시: `docs/architecture-v15.md` 12절 3항·5항(12절이 앞 절보다 앞선다), 앞 단계 `experiments/2026-11-22-v15-step3/README.md`·`remaining.txt`. 차례는 dec_claim → dec_strike → 결정적인 씨(행동이 바뀜)다. `bots/v14`와 그 앞 봇은 고치지 않았다(`v14_same_*.txt`). 봉인 맵과 판정 맵은 쓰지 않았다(`rungames15.py`가 거절한다). 한 번에 두 판까지만 돌렸다.

## 커밋

| 단계 | 커밋 | 내용 |
|---|---|---|
| dec_claim | `999a209` | 코드. 같음 결과는 `2552323` |
| dec_strike | `f1c9237` | 코드(`strike.py`를 `dec_strike.py`로 옮긴 git mv는 자동 WIP 스냅숏 `218af77`에 먼저 들어갔다). 같음 결과는 `2552323` |
| 결정적인 씨 | `bd744a9` | **자동 WIP 스냅숏 커밋이다.** 이 커밋의 `bots/v15` 바뀜은 씨 단계뿐이다(같음 자료 파일도 함께 들어갔다). 시험 결과는 이 README의 커밋이다. 밀어 올린 기록은 다시 쓰지 않았다 |

`git diff f1c9237 bd744a9 -- bots/v15`가 씨 단계의 바뀜 전부다. 시험한 봇은 커밋한 봇과 같다(`tree_*.txt`: 커밋을 `git archive`로 풀어 판을 돌린 사본과 파일마다 대조했다).

## 1. dec_claim (`bots/v15/dec_claim.py`)

- 옮긴 것. 코어 쪽: `key`, `key0`, `volt_allowed`, `contest_pick`, `av_close`, `av_gone`, `av_exempt_check`, `ore_ok`, `assign`, `first_open`. 그리고 `process_reports`의 chain.avoid 가지(`core_report`)와 R_DONE·R_BLOCKED의 contest·avoid 부분(`core_done`), `write_all`의 contest 비트(`core_ctrl_bits`)와 면제 비트(`core_exempt_bits`), `add_ore`의 `seen`(`core_ore_added`), `posture_class`의 `ore.order` DL 줄(`core_order_mark`)을 옮겼다. 빌더 쪽: `plan`, `pick_task`, `avoid_active`, `avoid_close`, `enemy_conv_beside`를 옮겼다. 그리고 `read_comms`의 contest·면제·`av_fin` 부분(`builder_read`), `send_report`의 상태 비트(`report_status`), `finish`의 `co_fin`(`builder_finished`), `turn`의 reach 켜기와 "가시 사라짐" 보고(`builder_pre_sense`, `builder_spikes_gone`)를 옮겼다.
- chain.duel_pay를 dec_claim에 두었다(이번 지시. 3단계는 dec_line에 남겼다). dec_line은 물음 함수 `dec_claim.duel_pay_wait`와 `duel_pay_on`으로 닿는다. 이 때문에 dec_가 dec_를 가져오게 됐다(9절 위험 8과 부딪힌다). 12절 F1이 "주인이 내놓는 물음 함수로만 닿는다"고 하고 12절이 앞 절을 이기므로 그대로 두었다. dec_line → dec_claim·dec_strike, dec_claim → dec_strike, turret → dec_strike 순이고 고리는 없다.
- params: `_g("dec_claim")` 무리 하나로 합쳤다. claim.first, claim.contest, chain.avoid, chain.duel_pay, volt.first, volt.harvesters, volt.max_chain, econ.assign_timeout, econ.build_order, econ.max_chain, econ.max_chain_far, econ.far_ore, econ.claim_only_min_ti, rng.ties(plan만 읽는다)와 새 키 claim.assign이다. dec_ore_order, dec_ore_assign, dec_ore_contest, dec_chain_plan 무리는 없앴다. 남의 결정에 속한 키는 `world_board`(econ.voltium, econ.claim_enemy_side, 읽히지 않는 셋)와 `world_econ`(econ.line_cap)으로 옮겼다.
- **배정의 방법 자리**: params `claim.assign` = `greedy`, `dec_claim.METHODS`, `@method("<이름>")`. `assign`은 판 정리(시간 넘긴 쥐기, 빈 일꾼, 열린 광석을 판 순서로)만 하고, 짝 짓기는 묶인 방법이 한다(`assign_greedy` = v14 규칙: 이웃 광석 기다림, salvo.reserve 누적 예산, 마지막 광석이 가장 가까운 일꾼). 주는 일은 공통 함수 `give`로 한다. 보로노이 나누기나 경매는 `(c, ct, r, free, opens, claimed)`를 받는 함수 하나를 더하면 된다. 배정 차례(F18)는 v14 그대로다(같음 시험).

## 2. dec_strike (`bots/v15/dec_strike.py`)

- `strike.py` 전부(코어 쪽 StrikeCtl, funded, gate_ti, pay_ok)와 `squad.py` 전부(빌더 쪽 Squad, cheb_block, spike_near)를 한 모듈에 두었다. `squad.py`는 지웠고, `defend.py`는 D8을 params에서 받는다.
- 주인 규칙: strike.*, gate.*, salvo.* 키는 모두 dec_strike만 읽는다. dec_squad 무리와 strike.hold_fire를 dec_strike 무리에 넣었다. 다른 모듈은 물음 함수로 닿는다.
  - `depart_stock_ok`: raid_step, spend_ok, duel_pay_wait가 묻는다.
  - `salvo_need_ti`: spike.forward가 묻는다.
  - `spend_ok`: world_econ에서 옮겼다. dec_line과 defend가 묻는다.
  - `claim_reserve_on`, `pay_ok`: dec_claim이 묻는다.
  - `reads_eharv`: gate.ahead일 때 하트비트가 적 수확기 수를 싣는다(선언한 통신 칸).
  - `holds_fire`: turret이 묻는다.
  - StrikeCtl의 `home_keep`, `spawn_held`, `keeps_reporters`, `wants_hp_hist`: 코어가 묻는다. HomeState는 gate.reserve2를 읽지 않고, 코어가 `keep_reporters=`로 넘긴다.
- **출발 문턱의 방법 자리**: params `strike.depart` = `threshold`, `dec_strike.DEPART`, `@depart("<이름>")`. 받는 것은 `(cfg, ct, stock, core)`이다. 빌더가 물을 때는 core가 None이다. 식 방법은 그때도 답해야 한다.

## 같음 시험 (1·2단계)

v15 판만 새로 돌렸다. v14 쪽은 1–2단계 판이다(`bots/v14`, 상대, 맵이 그 뒤 바뀌지 않았다: `v14_same_*.txt`). 두 봇 모두 `cpu.soft_us`를 0과 10^9로 고정하고 `--tle 0`으로 돌렸다. 격자는 진입점 셋(SHIP3, 팔 A, 팔 C) × 상대 넷 × 맵 열 × 두 자리 × soft 둘 = 480짝이다. 여기에 이번에 만든 스위치 혼합 진입점 X(SHIP3 + chain.avoid + chain.duel_pay + gate.clock + gate.recall + salvo.first4 + salvo.reserve + raid.dry + raid.keep + claim.first + claim.contest + home.replace, soft 0) 80짝을 더했다. X의 v14 판은 새로 돌렸다. X는 SHIP3와 두 팔이 끈 가지를 돈다. avoid 닫기·우회, contest, duel_pay 기다림, raid, clock, rsv_spawn_held, rsv_ore_held, first4를 실제로 돌았는지는 `xr_stats.txt`에서 확인했다(X + REPORT, 8판).

| 확인 | 결과 | 파일 |
|---|---|---|
| dec_claim 뒤 | **560짝 중 559 같음**(base/A/C 480/480, X 79/80). 실패 0, 시간 끊김 0. SW = DL 399/400, 점 400/400 | `identity_claim.txt` |
| dec_strike 뒤 | **560짝 중 557 같음**(soft 10^9는 240/240, soft 0은 A·C·base에서 하나씩 다름, X 80/80). SW = DL 400/400 | `identity_strike.txt` |
| 다른 4짝 | 넷 다 soft 0 판이고, 빌더 걸음 하나에서 갈렸다(17, 305, 459, 614라운드). **다시 돌리면 재현되지 않는다.** dec_claim의 X 짝은 같은 사본으로 두 번, strike 사본으로 세 번 다시 돌렸고 모두 v14와 같았다. 첫 격자의 strike X 판도 같았다(`rerun_x.txt`). strike의 3짝은 두 번씩 다시 돌렸고 6판 모두 같았다(`rerun_s0.txt`, 덤으로 돌린 12판도 같음). 원인은 미확인이다. 가설은 soft 0의 `elapsed > 0`이 턴 첫머리에서 0을 읽는 것이다. 3단계 nd2 짝과 같은 꼴이고, soft 10^9 판에서는 한 번도 나지 않았다 | `rerun_*.txt` |
| params | v14 `merged`와 같다: 진입점 15/15, 기본값, 상수 20, 옛 결투 16조합, X. 새 방법 키 넷은 기준값일 때 빼고 견준다 | `params_eq45_seed.txt` |
| 주인 규칙 | `--owners dec_claim,dec_strike,dec_line,world_home` **0건**(세 트리 모두) | `params_lint_{claim,strike,seed}.txt` |
| upload_lint, R-CPU-02 grep, `class Player` | 0건, 0줄, 모든 진입점에 있음 | `upload_lint_*.txt`, `rcpu02_grep_*.txt`, `player_*.txt` |

## 3. 결정적인 씨 (행동이 바뀜)

- params `rng.seed`(id / spawn)와 `rng.yield`(id / tile)를 두었다. 상태는 switch, 기본값은 id(= SHIP3)다. 새 묶음은 `entries.SHIP3D = {"rng.seed": "spawn", "rng.yield": "tile"}`이고, 진입점은 `main_ship3d.py`와 `c_report_ship3d.py`다.
  - spawn: `s = (((W*64 + H)*64 + x0)*64 + y0)*2048 + r0`, `Random(s ^ 0x9E3779B9)`(6절). hash()는 쓰지 않는다.
  - tile: 걷기 양보에서 칸 번호 `y*W+x`가 큰 쪽이 기다린다(v15 `builder.py` go_inner. v14 `builder.py:476`의 `bot < ct.get_id()`).
  - 코어의 쓰지 않는 rng와 `import random`은 지웠다(6절 (나)). SHIP3는 그대로 v14와 같다(`ship3_after_seed.txt` 8/8).
- 결정 기록 줄 둘을 더했다. `params.DL_COLOURS`에 `("line.duel", "guard")` 색을 더했다.
  - 코어가 시야 안 결투 표적을 처음 이름 붙일 때 `DL line.duel in_vision.clocked … alert`.
  - guard 걸음이 빌더의 수를 바꿀 때 `DL line.duel guard … keep`.
  - 까닭은 아래 (c)다. 빌더 줄만으로는 스위치가 처음 켜진 때를 표시하지 못했다. 이 뒤로는 A·C·X 판의 DL 줄이 v14의 SW 줄보다 많다. v14와 견주는 기록 비교는 이 둘을 빼고 해야 한다.

| 시험 | 결과 | 파일 |
|---|---|---|
| (a) 씨 무관: early_sentinel 상대, senja·fano·dovre·hallands, match seed 1·2·3(+1 반복) | 대조 SHIP3는 seed끼리 **8/8짝이 1–9라운드에 갈린다**. SHIP3D(soft 10^9와 기본 soft)는 **8짝 중 5짝이 판 끝까지 같다**(fano, hallands, dovre 1↔3). 3짝이 갈렸다(senja 1↔2 50라운드, senja 1↔3 34라운드, dovre 1↔2 103라운드). 이 판들은 1000라운드까지 가지 않고 116–268라운드에 우리가 적 코어를 부숴 끝난다. 그래서 "1000라운드 같음"은 판 끝까지 같음으로 읽었다 | `seed_test.txt`, `seed_results.json` |
| 남은 3짝의 원인 | 우리 쪽 첫 다른 수는 **코어의 convert 한 번**이다. 그 앞 라운드에 우리 건물·유닛(id 뺌)이 같고 상대의 수도 같은데, **수집된 Voltium이 10(한 더미) 다르다**(senja 1↔3: 33라운드 80 대 70). 그래서 우리 코드가 id를 읽어서 생긴 갈림이 아니다. match seed가 엔진의 자원 흐름을 바꾼다(엔진 안의 기제는 미확인. 가설: 건물 id 차례로 더미를 옮김). **지시의 "모든 seed에서 행동이 같아야 함"은 이 3짝에서 서지 않았다.** 우리 쪽에서 더 고칠 곳은 찾지 못했다 | `seed_engine.txt` |
| (b) PYTHONHASHSEED 0과 1 | 8/8 같음 | `seed_test.txt` |
| (c) 켠 판과 끈 판: SHIP3D+MARK 대 SHIP3D+DUEL_CLEAN_OFF+MARK, soft 10^9, 4상대 × 10맵 × 두 자리 | **80/80 OK, 샘 0.** 58짝은 판과 결과가 같다. 22짝은 첫 갈림이 켠 판의 첫 DL 줄 라운드와 같은 라운드(21짝)이거나 한 라운드 뒤(1짝)다. 첫 줄은 21짝이 코어의 `alert`, 1짝이 `guard keep`이었다. 맞추기: 팔 A 대 SHIP3에서 첫 갈림 행은 첫 DL 라운드와 24/24짝 같았다(calib 0) | `switch_div.txt`, `calib_armA.txt` |
| (c) 빌더 줄만 쳤다면 | 22짝 모두 첫 갈림이 첫 빌더 duel 줄보다 앞선다. 코어의 alert가 저장소를 먼저 바꾼다 | `switch_builder_only.txt` |
| 안전(`--tle 10`): c_report_ship3d, c_report_base, c_report(팔 A), c_report_armC × {v4d, spike_raider} × {senja, dovre, tjorn} × 두 자리 | 48판: 실패 0, 트레이스백 0, 잡힌 예외 0, 시간 끊김 0. **유닛 턴 최대 2,912 µs**(c_report_base, 자리 B, v4d, dovre). SHIP3D 최대 1,534 µs | `safety_seed.txt` |

## 남은 것

- 두 모듈 이상이 읽는 키는 28개에서 19개로 줄었다. cpu.soft_us, debug.*, econ.voltium, posture.split, defense.heal, defense.heal_radius, c3.narrow, c3.age(빌더와 dec_claim), defense.spike_cost, spike.home_clear, raid.dry, eco.v4_script_only, 상수 D8, HEAL_HP, HIT_DMG, FLOW_WINDOW, LINEK이다. 뒤 단계(dec_posture, dec_raid, run 층, world_rules)에서 푼다.
- volt_retry, raid_step, spawn, target_builders는 아직 core_unit에 있다. 이들은 dec_claim·dec_strike의 상태(av_closed, strike.squad)와 물음 함수를 읽는다.
- 남은 seed 의존(엔진 자원 흐름)은 우리 코드로 없애지 못한다. 서버 짝 비교는 "갈림 = 같은 라운드의 Voltium 수집 차이"를 따로 걸러야 한다(추론).
- 서버 리플레이가 DL 점을 담는지는 여전히 미확인이다.
- soft 0 판이 가끔 재현되지 않는 것(4/1120짝)은 원인 미확인이다. 6단계(작업량 예산)가 근본 처리다.

## 명령

- `mkbots45.py DEST [--seed-step]` → `mkbots_{claim,strike,seed}.txt`
- `run_identity45.sh`(S, STAGE, X=1, X_VERS) → `id_{claim,strike}_*.jsonl`, `identity_*_run.log`
- `identity15.py` → `identity_{claim,strike}.txt`
- `rerun_x.sh`·`rerun_x_cmp.py`, `rerun_s0.sh`·`rerun_s0_cmp.py` → `rerun_*.txt`
- `xr_stats.sh` → `xr_stats.txt`
- `params_eq45.py` → `params_eq45_seed.txt`
- `checks45.sh`(S, STAGE, REV, OWNERS) → `params_lint_*`, `upload_lint_*`, `rcpu02_grep_*`, `player_*`, `v14_same_*`, `tree_*`
- `run_seed45.py` → `seed_test.txt`, `seed_results.json`. `seed_engine.py` → `seed_engine.txt`. `ship3_after_seed.py` → `ship3_after_seed.txt`
- `run_switch45.sh` → `switch_{DA,Doff}.jsonl`, `switch_run.log`. `switch_div45.py` → `switch_div.txt`, `calib_armA.txt`. `switch_builder_only.py` → `switch_builder_only.txt`
- `run_safety45.sh` → `safety_seed.jsonl`, `safety_seed_run.log`. `safety_sum.py` → `safety_seed.txt`
- 리플레이는 레포 밖(스크래치 `florent/v15s45/`)에 있다. 실패한 명령은 `EXIT n`을 찍는다. 이 폴더의 출력에 EXIT 줄은 없다.
