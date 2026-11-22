# v15 3단계: 결정을 모듈로 옮김 (dec_line만 끝냄)

지시: `docs/architecture-v15.md` 12절 3항(12절이 앞 절보다 앞선다), 검토 `experiments/2026-11-22-v15-review/review.md`의 F1, F2, F3, F8, F18. 차례는 `dec_line` → `dec_claim`(광석 쥐기·배정) → `dec_strike`(사격 관문·일제 사격)이다. 이번에는 **`dec_line` 하나만 옮기고 확인했다.** 나머지 둘은 하지 않았다(아래 "남은 것"에 까닭). `bots/v14`와 그 앞 봇은 고치지 않았다(`upload_lint_v14.txt`, `ast_same_line.txt`).

## 지은 것 (dec_line)

- `bots/v15/linedef.py` → `dec_line.py`, `homestate.py` → `world_home.py`(git mv). 새 파일 `world_econ.py`.
- **`dec_line.py`**: 줄 답과 결투를 한 모듈에 둔다(F2). 빌더 쪽(`builder_observe`, `builder_respond`, take, release, heal·rebuild·ring·corner·duel)과 코어 쪽(`CoreLine`, `core_turn`: v14 `HomeState.update`의 duel2 장부, `remote_report`의 거절 장부, `corner_spots`, ring 방아쇠와 ring2 장부, 빈 입구 칸, `make_alerts`)을 함께 둔다. `bind(cfg)`가 유닛이 태어날 때 한 번 이 모듈의 설정을 읽는다. line.*, ring.*, chain.duel_pay를 읽는 모듈은 이것 하나다.
- **결투의 세 걸음(F8)**: params 키 `line.duel.in_vision`(off / v10 / clocked), `line.duel.out_vision`(off / clocked), `line.duel.guard`(True / False). v14의 `line.duel`, `line.duel2`, `line.duel3`는 설정이 아니게 됐다. 묶음은 옛 이름을 그대로 쓸 수 있고, `params.as_cfg`가 그것을 v14 코드의 규칙대로 세 키로 옮긴다(`params.ALIAS`, `duel_from_v14`):
  - in_vision = clocked(duel2일 때), 아니면 v10(duel, duel3, ring.corners 가운데 하나라도 켜졌을 때), 아니면 off
  - out_vision = clocked(duel3일 때), 아니면 off
  - guard = duel2 또는 duel3
  - 그래서 SHIP3 = (clocked, clocked, 켬), 진단의 "duel2 끔"(`entries.NODUEL2`) = (v10, clocked, 켬). 네 옛 스위치의 16가지 조합 모두에서 v14 사전과 같다(`params_eq3.txt`, 규칙은 이 시험 안에 따로 적었다).
- **진단 전용 "깨끗한 끔"**: `entries.DUEL_CLEAN_OFF` = in_vision off, guard 끔, out_vision clocked. 진입점 `c_log_duel_off.py`(기록 켬, 기본값 아님). in_vision off이면 코어는 시야 안 가시에 duel 알림을 내지 않고(`make_alerts`), 빌더는 시야 안 표적의 결투를 거절한다(`duel()` 머리, v14 설정으로는 닿지 않는 가지). 옛 혼합 상태의 진입점 `c_log_noduel2.py`(옛 이름 그대로)도 두었다.
- **`world_home.py`는 사실과 사건만 쓴다(F2).** HomeState.update는 판을 읽고 사실(mine_at, enemy_at, espikes_all, lost, hits, remote, cls, `entr_lost`)만 남긴다. 결정이 읽는 보고(R_THREAT_DUEL3, R_THREAT_REFUSE)는 `HomeState.events`에 도착 차례대로 쌓고, `dec_line.core_turn`이 같은 라운드에 맨 먼저 그 차례대로 읽는다. 그 사이에 이 장부를 읽는 코드는 없으므로 v14와 같은 상태가 된다(그리고 같음 시험이 그것을 확인했다). 빌더 쪽 사실은 물음 함수(`home_alert`, `core_vision`, `deliv_tiles`, `track_delivered`, `hp_drops`)다. `dec_line`의 출력(alerts, asg, alerted, pairs, carry, g_need)은 HomeState 기록에 싣고, 사격 관문·생성·저장소가 그것을 읽는다.
- **물음 함수(F2)**: `holders` → `world_home.holders(hs, core)`(부르는 곳: strike.py, core_unit.raid_step). `_pay_ok` → `world_econ.spend_ok(b, ct, cost)`(부르는 곳: dec_line, defend.defend_v). `need_ti`도 `world_econ`으로 옮겼다(`strike.need_ti`는 다시 내보내는 이름으로 남김).
- `strike.py`는 `homestate.switches`를 거치지 않고 gate.flow, gate.reserve를 직접 읽는다(값은 같다). `switches()`는 없앴다.
- 결정 기록 줄: 바꾸지 않았다. 결투 가시와 시계 멈춤은 v14처럼 `line.duel in_vision.clocked` / `out_vision.clocked`로 남는다. **알려진 잘못 이름**: v14 mark가 그랬듯 in_vision = v10의 결투 가시와 ring.corners 결투도 `in_vision.clocked`로 찍힌다. "같은 사건에 같은 줄"을 지키려고 그대로 두었고, 결투 정리(12절 5항) 때 고친다.
- 도구: `tools/params_lint.py`에 주인 규칙 검사(`--owners MOD,...`: 그 모듈이 주인인 설정을 다른 모듈이 읽으면 exit 1)와 전체 보고("settings read outside their owner module")를 더했다.

## 결과

| 확인 | 결과 | 파일 |
|---|---|---|
| 같음 시험(F4): bots/v15 대 bots/v14, soft_us 0과 10^9(두 봇 모두), `--tle 0`, 세 진입점(SHIP3, 팔 A, 팔 C) × 상대 넷 × 맵 열 × 두 자리 | **480짝 모두 같음**(fidelity 첫 갈림 없음, CLI 결과 같음). 실패한 실행 0, 시간 끊김 0 | `identity_line.txt` |
| 결정 기록(팔 A, C의 320짝) | v14 SW 줄 = v15 DL 줄 320/320, DL 줄 1,753개 모두 점이 있음(1–2단계와 같은 수) | `identity_line.txt` |
| 옛 "duel2 끔" 혼합 상태(v14 `plus(SHIP, {"line": {"duel2": False}}, MARK)` 대 v15 `as_cfg(SHIP, NODUEL2, MARK)`), soft_us 0과 10^9 × 같은 격자 | **160짝 가운데 159짝 같음**, DL 줄 160/160 같음(95줄, 모두 점). 다른 1짝(s0, 자리 B, spike_raider, b10, 193라운드에 갈림)은 **다시 재현되지 않았다**: 같은 명령으로 v14와 v15를 두 번씩 더 돌린 네 판이 모두 첫 v14 판과 라운드마다 같다(`nd2_rerun.txt`). 그래서 v15 첫 판 하나가 흔들린 것이다. 원인은 미확인이다(가설: soft_us 0의 문턱 `elapsed > 0`이 턴 첫머리에 0을 읽으면 갈린다. 재지 않았다) | `identity_nd2.txt` |
| 깨끗한 끔(진단, s0만, 짝 없음) 대 v15 SHIP3 | 80판 가운데 73판은 SHIP3 판과 라운드마다 같고 결과도 같다. 7판이 갈렸다(첫 갈림 54, 56, 90, 93, 992, 993, 995라운드, 승자는 7판 모두 같음). off 판에 DL 줄은 없다(시야 밖 결투 가시도 이 격자에서는 0). 시야 안 첫 duel 알림 라운드와의 대조는 하지 않았다(SHIP3 판에 기록이 꺼져 있음) | `off_div.txt` |
| 안전(`--tle 10`, soft_us 기본값): c_report_base, c_report(팔 A), c_report_armC, c_log_noduel2, c_log_duel_off × {v4d, spike_raider} × {senja, dovre, tjorn} × 두 자리 | 60판: 실패 0, 트레이스백 0, 잡힌 예외 0, 시간 끊김 0. **유닛 턴 최대 3,785 µs**(c_report_armC, 자리 A, spike_raider, senja). 1–2단계의 2,440 µs와는 상대·맵이 달라 견줄 수 없다. 이 판들은 같음 해석 스크립트가 같은 기계에서 돌던 동안에 돌았다 | `safety_line.txt` |
| params 같음(`as_cfg` = v14 `merged`를 v15 꼴로 옮긴 것) | 진입점 15/15 같음(값·차례), 기본값 = SHIP3, 모듈 상수 20/20(새 모듈 이름으로), 옛 결투 스위치 16조합 + v13 진단 파일 같음 | `params_eq3.txt` |
| 주인 규칙(`--owners dec_line,world_home`) | **0건**: line.heal, line.rebuild, line.duel.{in_vision,out_vision,guard}, ring.{hold,hold2,corners}, chain.duel_pay는 dec_line만, home.sense는 world_home만 읽는다 | `params_lint_line.txt` |
| 저장한 봇 = 시험한 사본 | 같음(ast, 글자도 같음). v14 쪽: 레포 bots/v14 42개 파일이 1–2단계 판을 돌린 사본과 바이트까지 같음 | `ast_same_line.txt`, `v14_copy_check.txt` |
| upload_lint | bots/v15 0건, bots/v14 0건. `finally`·맨 `except`·`except BaseException` grep 0줄 | `upload_lint*.txt`, `rcpu02_grep.txt` |

### 두 모듈 이상이 읽는 키 (2단계 38개 → 28개)

- 빠진 것 11개: home.sense, line.heal, line.rebuild, line.duel, line.duel2, line.duel3(셋은 키가 없어짐; 새 세 키는 dec_line만 읽음), ring.hold, ring.hold2, ring.corners, gate.flow(strike만 남음), CORE_VIS_R2(world_home만).
- 새로 든 것 1개: LINEK(world_home의 hp_drops와 dec_line). 규칙 상수라 주인 규칙의 대상이 아니다.
- 남은 28개와 어느 단계에서 풀리나:
  - **dec_claim(하지 않음)**: claim.contest, chain.avoid(builder, core_unit), econ.voltium, posture.split, raid.dry 가운데 앞의 둘. posture.split, econ.voltium, raid.dry는 각자의 모듈(dec_posture, dec_ore_order, dec_raid) 단계.
  - **dec_strike(하지 않음)**: gate.ahead, gate.clock, gate.reserve, gate.reserve2(strike, world_home), strike.depart_volt(core_unit, **dec_line**, strike, world_econ), strike.guns(spikes, squad, strike, world_econ), strike.home_keep, strike.rally_dist, strike.hold_fire.
  - 그 뒤 단계: cpu.soft_us, debug.report, debug.log, debug.defx(run 층: 모든 모듈이 묻는 진단 키라 주인 규칙의 꼴부터 정해야 함), c3.narrow, defense.heal, defense.heal_radius, defense.spike_cost, eco.v4_script_only, spike.home_clear, 그리고 규칙 상수 FLOW_WINDOW, HEAL_HP, HIT_DMG, LINEK(world_rules로 옮길 때).
- **dec_line이 남의 키를 읽는 곳 하나**: `_duel_pay`가 strike.depart_volt를 읽는다(`dec_line.py` `_duel_pay`). world_econ.spend_ok도 strike.depart_volt와 strike.guns를 읽는다. 둘 다 dec_strike 단계에서 "출발 재고"를 dec_strike가 내놓는 사실로 바꿀 때 푼다.

## 정한 것과 그 까닭

- **chain.duel_pay는 dec_line에 남겼다.** 지시는 chain.*를 dec_claim에 준다. 그런데 이 키는 결투 가시의 값 치르기 규칙 하나만 바꾸고 v14에서도 linedef만 읽었다(`params_lint.txt` 2단계). dec_claim에 두면 dec_line이 dec_claim에게 물어야 하는데, dec_는 dec_를 가져오지 않는다(9절 위험 8). 그래서 params의 무리는 1–2단계대로 dec_line이다. 이름을 `line.duel.pay`로 바꾸는 일은 결투 정리 때 한다(추론, 고르지 않음).
- **v14 이름을 남기는 꼴**: 묶음의 키 이름만 받는 별칭이다. 옛 이름은 params의 설정이 아니고 as_cfg가 세 새 키로 옮긴다. 별칭의 규칙은 v14 코드의 줄을 따라 적었고(params.py ALIAS 위 주석), `params_eq3.py`는 그 규칙을 params에서 가져오지 않고 따로 적어 16조합을 맞댄다.
- **in_vision = off인데 시야 안 표적이 빌더에게 오면** 거절한다("duel off"). v14 설정 어느 것도 이 가지에 닿지 않는다(in_vision off는 네 옛 스위치가 다 꺼졌을 때뿐이고, 그때는 respond가 결투 전에 "duel off"로 거절한다).
- **같음 시험의 v14 쪽은 1–2단계의 판을 다시 썼다.** bots/v14는 그 뒤 바뀌지 않았고(git log), 1–2단계 사본과 글자가 같다(`ast_same_line.txt`; 사본의 v14 파일 sha256 = 레포). 상대 봇과 맵도 바뀌지 않았다. v15 판만 새로 돌렸다.
- **dec_claim과 dec_strike를 하지 않은 까닭**: 지시의 갈래("모듈이 예상보다 훨씬 크면 dec_line만 제대로 끝내고 나머지는 하지 않았다고 보고")를 따랐다. 크기는 아래 "남은 것"에 센 대로다.

## 남은 것

- **dec_claim(하지 않음).** claim.first, claim.contest, chain.avoid, volt.first와 `core_unit.assign`을 한 주인에게 모으려면 다음을 같이 옮겨야 한다(검토 F1 표: claim.contest가 닿는 모듈 10곳, 줄은 `remaining.txt`와 F1 표).
  - 빌더: `read_comms`(contest_k, avoid_exempt), `finish`(co_fin), `avoid_active`, `avoid_close`, `plan`(claim_first 방법, avoid, contest 걸음; 140줄), `pick_task`(contest, avoid).
  - 코어: `key`/`key0`(volt.first, contest), `contest_pick`, `add_ore`(contest), `process_reports`의 contest·avoid 가지, `av_close`/`av_gone`/`av_exempt_check`, `ore_ok`, `assign`, `first_open`, `write_all`의 contest·avoid 비트, `posture_class`(volt.first를 읽음: dec_posture가 dec_claim의 키를 읽는 자리).
  - params 무리도 바꿔야 한다: 지금 claim.first·chain.avoid는 dec_chain_plan, claim.contest는 dec_ore_contest, volt.first는 dec_ore_order 무리다(설계 3.3·4.3 표). 지시의 dec_claim 하나로 합칠지는 이 단계의 첫 판정이다.
  - F18: `assign`의 바깥 반복 차례(앞 배정에 기대는 이웃 기다림, claim.contest 면제와 잠금, salvo.reserve의 누적 예산)를 그대로 둔다. salvo.reserve는 `spawn`(core_unit)에서도 읽혀 dec_strike와 겹친다.
- **dec_strike(하지 않음).** strike.py 전부, squad.py의 결정, gate.*, salvo.*, posture의 gate.ahead. strike.* 키는 strike 밖에서 spikes, squad, core_unit, world_econ, dec_line이 읽는다(`remaining.txt`). world_econ.spend_ok와 dec_line._duel_pay의 strike.depart_volt·guns는 이 단계에서 dec_strike가 내놓는 사실로 바꾼다.
- 서버 리플레이가 점을 담는지는 여전히 미확인이다.

## 명령

- `mkbots3.py`(→ `mkbots_line.txt`): 사본과 같음 시험 진입점(base, A, C, nd2, off × s0, s9).
- `run_identity3.sh`(S, STAGE=line, NODUEL2=1; → `id_line_*.jsonl`, `identity_line_run.log`), `identity15.py`(1–2단계의 것 그대로 → `identity_line.txt`, `identity_nd2.txt`), `off_div.py`(→ `off_div.txt`).
- `rerun_nd2_div.sh`(→ `nd2_rerun.jsonl`, `nd2_rerun_run.log`), `nd2_rerun_cmp.py`(→ `nd2_rerun.txt`): 다른 nd2 1짝의 재현 시험.
- `run_safety3.sh`(→ `safety_line.jsonl`, `safety_line_run.log`), `safety_sum.py`(→ `safety_line.txt`).
- `checks3.sh`: params_eq3, params_lint(주인 규칙), upload_lint(v15, v14), R-CPU-02 grep, ast_same, remaining.
- 리플레이는 레포 밖(스크래치 `florent/v15s3/`)에 있다. `rungames15.py`는 봉인 맵과 판정 맵을 거절한다(1–2단계의 것 그대로).
