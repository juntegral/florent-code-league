# D3 `world_threat`: 적 포탑이 닿는 곳의 공유 지도 (가설 2026-11-25 D3, 순위 3)

지시: 이번 주 가설 짓기(`docs/hypotheses-2026-11-25.md` 맨 아래 순위 표의 여섯), 바탕 입구 SHIP3D. D3은 행동을 바꾸지 않는다. 판정은 같음 시험뿐이다(가설 문서 D3 4번).

## 지은 것

- `bots/v15/world_threat.py`(새 world 모듈). 유닛의 MapMem마다 하나의 위협 지도 `mem.threat`를 둔다. 비트 가면(Python int, 비트 i = 칸 i)이다.
  - `spike_reach`: 아는 적 가시마다 곁 8칸(R-SPK-01, R-SPK-04). `MapMem.rebuild_reach`·`rebuild_blocked`가 세는 칸과 같고 나이 규칙만 없다(`spikes.enemy_spikes(mem)`와 같은 목록).
  - `line_reach`, `lines[t]`: 방향을 아는 적 센티넬·총포의 사격 칸. 엔진의 `get_attackable_tiles_from`을 쓴다(R-TUR-02, R-SEN-03). `rebuild_danger`가 `turret_line_cost`를 주는 칸과 같다.
  - `spikes`, `sentinels`, `gunners`: 칸 목록.
- 판 번호: `mem.tver`. `mem.eturrets`가 바뀌는 네 자리(`mapmem.py`의 sense와 clear_building, `builder.py` read_comms의 코어 보고 둘)에서 1을 더한다. 모두 `danger_dirty`를 켜는 자리와 같다. `threat()`는 판 번호가 같으면 앞 지도를 돌려준다. 묻는 결정이 없으면 아무것도 셈하지 않는다(스위치가 모두 꺼진 SHIP3D는 일을 더 하지 않는다).
- 진단 키 `debug.threat_check`(params, 주인 `world_threat`, default False). 켜면 빌더 턴마다 지도와 MapMem의 셈을 견주어 어긋난 턴을 센다(`world_threat.check`).
- 읽는 결정은 이 단계에서 없다. 뒤 단계의 C1(`line.hold`), B1+E4(`chain.ring`), A2(`chain.risk`)가 읽는다. 있는 독자(`dec_line`, `spikes.py`, `world_home`)는 옮기지 않았다. 옮김은 행동 같음을 다시 재야 하는 별도 단계다(추론: 이번 지시의 범위 밖).

## 시험

| 시험 | 결과 | 파일 |
|---|---|---|
| 같음: 바탕(a4dc908 SHIP3D) 대 D3 나무 SHIP3D, soft 10^9, `--tle 0`, 상대 넷(v4d, spike_raider, early_sentinel, siege_drain) × 맵 여섯(senja, fano, dovre, hallands, tjorn, heimaey) × 두 자리 | **48짝 중 48 같음** | `identity_d3_off.txt` |
| 같음: 위와 같되 D3 나무에 `debug.threat_check` 켬(지도를 매 턴 셈함) | **48짝 중 48 같음**(지도를 셈해도 판이 같다) | `identity_d3_tchk.txt` |
| 지도 대조: threat_check 입구, 상대 spike_harvester·spike_raider·siege_drain × 맵 여섯, `--tle 10` | 18판, 빌더 턴 39,846번 대조, **어긋남 0**, 실패 0 | `threat_check_d3.txt` |
| 안전 | 144판(바탕 48 포함) 실패 0, 트레이스백 0, 잡힌 예외 0, 시간 끊김 0. 유닛 턴 최대: D3 SHIP3D 2,356 µs, threat_check 1,714 µs. 같은 판인 바탕 쪽이 10,376 µs였다(`--tle 0`, 같은 판이 같게 놀았으니 기계 부하의 흔들림, 다른 에이전트가 판을 같이 돌림) | `safety_d3.txt` |
| 주인 규칙 `--owners world_threat` | 0건 | `d3_params_lint.txt` |
| upload_lint | 이 짓기의 파일 0건. 나무 전체는 2건인데 둘 다 `bots/v15/diag_placebo.py`(다른 에이전트의 a4dc908, importlib)다. 그 파일을 뺀 사본은 0건 | `d3_upload_lint.txt`, `d3_upload_lint_nodiag.txt` |
| R-CPU-02 grep, `class Player`, bots/v14 이전 | 0줄, 모든 입구에 있음, 바뀜 없음 | `d3_rcpu02_grep.txt`, `d3_player.txt`, `d3_old_bots.txt` |

## 명령

- `mkbots.py DEST [--rev REV] NAME=SET+SET...` → 스크래치 사본과 진단 입구(`cpu.soft_us` 10^9 고정)
  - 바탕: `mkbots.py $S/base --rev a4dc908 base=SHIP3D bmark=SHIP3D+MARK+REPORT`
  - D3: `mkbots.py $S/d3 off=SHIP3D 'tchk=SHIP3D+REPORT+{"debug.threat_check": true}'`
- `run.sh`(S, NAME, BOTS, GRID=id|on, TLE) → `rows_<NAME>.jsonl`, `run_<NAME>.log`. 실행기는 `experiments/2026-11-25-v15-step45/rungames15.py`(봉인 맵·판정 맵을 거절, 한 번에 두 판)
  - `NAME=id_base BOTS=$S/base/v15/id_base.py GRID=id`, `NAME=id_d3 BOTS=$S/d3/v15/id_off.py,$S/d3/v15/id_tchk.py GRID=id`
- `identity.py BASE_ROWS CAND_ROWS --base id_base.py --cand id_off.py` → `identity_d3_*.txt`
- `threat_check.py ENTRY OUT OPP,... MAP,...` → `threat_check_d3.txt`
- `checks.sh`(T, STAGE, OWNERS) → `d3_*.txt`
- 리플레이는 레포 밖(스크래치 `hyp/replays_*`). 실패한 명령은 `EXIT n`을 찍는다. 이 단계의 출력에 EXIT 줄은 upload_lint 전체 나무 하나뿐이다(위 표).
