# v15 1–2단계: params.py와 결정 기록 (행동은 v14와 같음)

지시: `docs/architecture-v15.md` 12절의 1·2단계(12절이 앞 절보다 앞선다), 검토 `experiments/2026-11-22-v15-review/review.md`의 F4, F7, F13, F14, F15, F17. 코드는 모듈로 옮기지 않았다(3단계의 일). `bots/v14`, `bots/v13`은 읽기만 했다.

## 지은 것

- `bots/v15` = `bots/v14`의 사본 위에 다음을 바꿨다.
  - `params.py`: config.py의 128개 설정(28절)과 검토 F15의 모듈 상수 20개, 결정 기록의 상한 셋과 색 표(모두 24 상수). 줄마다 무엇·왜·출처·상태(default/switch/undecided)를 단다. 묶음은 12절 F1의 주인 모듈 규칙을 따른 `_g(<주인>)`이다. 기본값은 SHIP3의 값이다. `as_cfg(*sets)`는 v14 `config.merged(plus(...))`와 같은 중첩 사전을 낸다.
  - `entries.py`, `posture.py`: 평평한 이름의 작은 묶음(`ARMA = {"claim.first": True, "claim.contest": True}` 등). 진입점 15개는 `make_player(as_cfg(...))`를 부른다. `config.py`와 `mark.py`는 지웠다.
  - 모듈 상수(answer, homestate, linedef, spikes, squad, strike, turret)는 `from params import ...`로 받는다. 글자 말고는 바뀐 것이 없다.
  - `run_dlog.py`(mark.py를 바꿈): `DL <결정> <방법> r<라운드> <유닛> u<id> <x>,<y> <고른 것>`을 stdout에 한 줄, 같은 칸에 `ct.draw_indicator_dot`을 하나 찍는다. 색은 `params.DL_COLOURS`에서 (결정, 방법)마다 하나다. 상한은 유닛 id마다 센다(F14): (결정, 방법)마다 25줄, 유닛마다 100줄, 점·선 100개. 예외는 삼킨다. `debug.mark`는 올림용 진입점에서 켜고, 기준 진입점(main_base, c_report_base, c_log_base, ref_A, ref_C)에서 끈다.
  - SW → DL: claim.first → `chain.plan claim_first`, posture → `posture split`, volt.first → `ore.order ti_first`, claim.contest → `ore.contest contest`, line.duel2 → `line.duel in_vision.clocked`, line.duel3 → `line.duel out_vision.clocked`, gate.ahead → `strike gate.ahead`, turret.hold → `turret.fire hold`.
  - 사본에 따라 들어온 `c_diag_cpu.py`, `c_diag_seed.py`(v14의 난수 진단 `experiments/2026-11-22-rng-test`용)는 v15에서 뺐다.
- 도구.
  - `tools/params_lint.py`: params 키마다 그 키를 읽는 모듈(줄 번호)을 적는다. 지금은 보고만 한다.
  - `tools/replay/decode.py`의 `overlays()`: 리플레이의 indicator 점·선과 stdout을 상한 없이 읽는다. `decode()`는 바꾸지 않았다.
  - `tools/replay/dl_decode.py`: 점과 DL 줄을 읽어 맞댄다. 색 표는 params.py를 ast로 읽는다.
  - `tools/upload_lint.py`: R-CPU-02 검사를 더했다(`finally`, 맨 `except`, `except BaseException`; 튜플 안과 `builtins.BaseException`도 잡음).
  - `schema.md` 10/11 줄을 고쳤다.

## 결과

| 확인 | 결과 | 파일 |
|---|---|---|
| `as_cfg` = v14 `merged`, 진입점 15개 | 15/15 같음(값과 키 차례), 기본값 = SHIP3(128키), 모듈 상수 20/20 같음 | `params_eq.txt` |
| 같음 시험(F4): soft_us 0과 10^9, 세 진입점(SHIP3 바탕, 팔 A, 팔 C) × 상대 넷(v4d, spike_raider, siege_drain, early_sentinel) × 맵 열(전투 6, oresund, bank b10, b48, b233) × 두 자리 | **480짝 모두 같음**(fidelity 첫 갈림 없음, CLI 결과 같음). 실패한 실행 0, 시간 끊김 0 | `identity.txt` |
| 결정 기록(팔 A, C의 320짝) | v14 SW 줄 = v15 DL 줄(턴, 유닛 id, 칸, 고른 것)이 320/320, DL 줄 1,753개 모두 점이 있음(capped 0) | `identity.txt` |
| 점이 로컬 리플레이에 남나 | 남는다. 점의 id = 그린 유닛, 칸·색·턴이 DL 줄과 같다 | `identity.txt`, `dl_decode.py` |
| 서버 리플레이가 점을 담나 | **미확인**(서버 판을 돌리지 않았다) | — |
| oresund가 대본 길을 도나(F7) | 돈다: `check_script` 1번, `sched_spawn` 1,000번, `sched_turn` 998번 | `oresund_probe.txt` |
| 저장한 봇 = 시험한 사본 | 같음(ast). params.py는 주석만 다르다(시험 뒤 "NOT READ" 주석 8곳을 더함) | `ast_same.txt` |
| 안전(`--tle 10`, soft_us 기본값, c_report 셋 × v4d × 맵 7 × 두 자리) | 42판: 실패 0, 시간 끊김 0, 잡힌 예외 0(보고 224개), 유닛 턴 최대 2,440 µs | `safety.txt` |
| upload_lint | bots/v15 0건, bots/v14 0건, R-CPU-02 시험 파일은 네 줄을 정확히 잡음 | `upload_lint*.txt` |
| params_lint | 128 설정 + 24 상수. 두 모듈 이상이 읽는 키 38개(3단계에서 주인 규칙으로 풀 것). **읽는 코드가 없는 키 8개**: open.launcher, open.home_spikes, econ.ti_harvesters_early, econ.ti_harvesters_max, econ.expand_after_strike, defense.retire_gunner, mines.lay_home, mines.lay_lane(v14도 같음, grep으로 확인). params.py에 "NOT READ"로 적었다 | `params_lint.txt`, `params_lint.json` |

## 정한 것과 그 까닭

- 같음 시험은 두 봇 모두 `--tle 0`으로 돌렸다. 검토 F4는 10^9 판의 끊김을 끄라고 했다. 0 판도 끊기면 결정적이지 않다(R-CPU-01). 그래서 둘 다 껐다. 집 규칙인 `--tle 10`은 안전 판(42판)에 썼다.
- soft_us를 덮어쓴 진입점(`id_*.py`)은 레포 밖의 사본에만 둔다(`mkbots.py`). `bots/v14`를 고치지 않고, 진단용 진입점이 올림 폴더에 들어가지 않게 하려는 것이다. 사본과 레포의 같음은 sha256(시험 전)과 ast(시험 뒤)로 확인했다.
- 판정 맵과 봉인 맵은 실행기(`rungames15.py`)가 거절한다. 풀어 주는 환경 변수는 없다(F17).
- 점의 색에는 (결정, 방법)만 싣는다. "고른 것"(예: hold_start와 hold_end)은 점에 없다. 서버에서 그것이 필요하면 다음에 b 칸이나 선으로 싣는다(추론, 고르지 않음).
- params의 이름은 지금 cfg의 `<절>.<키>` 그대로다. 12절 F8의 새 이름(`line.duel.in_vision` 등)은 주석에만 적었다. 이름을 바꾸는 일은 모듈을 옮길 때 한다(3단계).
- 상태 판정: SHIP3에 들어 있고 서버·로컬 판정에서 반증이 없었던 스위치는 default, 판정이 안 났거나 의심이 걸린 것(line.duel2 포함)은 switch다. 근거가 기록되지 않은 상수는 undecided다. econ.max_chain(설계 문서에서는 12)과 volt.max_chain(22)은 지금 값(40, 60)이 된 까닭이 이 레포에서 찾아지지 않았다(미확인).

## 명령

- `checks.sh`: params_eq, params_lint, upload_lint(v15, v14, R-CPU-02 시험 파일). `ast_same.py`.
- `mkbots.py`, `run_identity.sh`(→ `id_v1{4,5}_s{0,9}.jsonl`, `identity_run.log`), `identity15.py`(→ `identity.txt`).
- `run_safety.sh`(→ `safety.jsonl`, `safety_run.log`, `safety.txt`), `oresund_probe.py`(→ `oresund_probe.txt`).
- 리플레이는 레포 밖(스크래치 `florent/v15s12/`)에 있다.
