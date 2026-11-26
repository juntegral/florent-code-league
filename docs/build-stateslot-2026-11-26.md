# 빌더 상태 칸·한 곳의 해제·task_drop 줄 짓기 2026-11-26

근거: `docs/reference-alex-structure.md` §1.3, §5(P2, P3), §6.1 "빠진 것", §6.4, §11; `docs/reference-alex-bc26.md` §2.2, §5 1번("상태 = 약속": 유닛이 상태 칸을 쥐고, 상태가 바뀔 때만 목적지·일을 비우고, 해제는 결정 바로 뒤 한 곳에서 끝 조건과 함께). `docs/decisions.md`의 2026-11-25 16:4x, 2026-11-26 00:0x(r150 고립 하베스터 우리 8% 대 상위 10팀 1%; 가설 "빌더가 하베스터를 놓은 뒤 줄을 끝내지 않고 일을 떠남"). 이 짓기는 **행동을 바꾸지 않고** 왜 떠나는지 보이게만 한다. 판정(적중·빗나감·넣음)은 하지 않는다. 서버 행동(올림, 활성, 티켓) 없음. 코드 커밋 fc9572e. 확인 기록: `experiments/2026-11-26-build-stateslot/`.

## 1. 바꾼 것

### 1.1 상태 칸 (`bots/v15/builder.py`)
- `Builder.state`, `Builder.state_since`(마지막으로 바뀐 라운드). `Builder.set_state`가 쓰고, 보통 턴은 `commit_step`의 첫 줄에서 쓴다. **결정은 아무도 읽지 않는다**(grep: `self.state`를 읽는 곳은 `set_state`와 `task_drop_dl`의 로그뿐).
- 어휘(`builder.STATES`, 턴의 갈래에서 그대로 뽑음):

| 상태 | 그 턴을 가져간 갈래 |
|---|---|
| script | 관측한 짓기 순서를 그 라운드에 둠(`sched_turn` True, 일찍 돌아감) |
| cull | 줄이기 자폭(일찍 돌아감) |
| squad | 공격조의 턴(`Squad.turn` True) |
| hold | line.hold(`dec_line.builder_respond`, 붙든 빌더) |
| defend | `defend.defend` |
| home_clear | `spikes.home_clear` |
| emergency | 코어 치료(`Builder.emergency`) |
| ld | 집 경보 답(`dec_line.builder_respond`) |
| pulse / tiebreak | `Builder.pulse` / `Builder.tiebreak` |
| site | line.relay 자리(`dec_line.relay_site` True) |
| task | 일을 골라 `do_task` |
| explore | `Builder.explore` True |
| raid / forward / sweep | `spikes.raid` / `spikes.forward` / `Builder.sweep` |
| guard | 할 것 없음, 경제 맵 아님(`Builder.guard`) |
| idle | 할 것 없음, 경제 맵 |

- 공격조인데 `Squad.turn`이 False면 갈래가 아래로 흘러 emergency나 else 갈래가 턴을 가져간다(원래 코드 그대로). 상태는 실제로 가져간 갈래다. 그래서 상태는 relay용 갈래 이름 `br`과 다를 수 있다(`br`은 그대로 "squad"로 남고 `relay_eval`이 그것을 받는다). `br`은 건드리지 않았다.
- 예외가 난 턴은 `commit_step`에 닿지 않으므로 상태가 앞 턴 것으로 남는다.

### 1.2 한 곳의 해제 (`Builder.commit_step(ct, r, br, st)`)
원래 차례 그대로 한 함수에 모았다. 부르는 자리는 원래 relay 두 줄이 있던 곳(`heal_adjacent` 뒤, `send_report` 앞).

| 해제 | 처리 | 까닭 |
|---|---|---|
| 상태 칸 쓰기 | commit_step 첫 줄 | 새것 |
| raid.dry 멈춤(일이나 경보가 오면 습격 끝) | **옮김**: 원래는 결정 사슬 바로 뒤, 지금은 `step_off_blocked`·`random_step`·`heal_adjacent` 뒤 | 그 셋은 `task`, `ld`, `raid_t`, `raid_g`를 읽지도 쓰지도 않는다(grep: `raid_t`/`raid_g`는 builder 생성자·`read_comms`·이 블록과 `spikes.py`에만 있음). 그래서 조건과 결과가 같다. raid.dry는 v20에서 꺼져 있어(`raider`가 늘 False) v20에서는 이 블록이 돌지 않는다. 켠 팔에서는 V3LOG 한 줄 안의 사건 순서("raid stop"과 "state idle_n")만 바뀔 수 있다(로그만) |
| `dec_line.relay_interrupt` | 옮김(자리 같음) | 차례·조건 같음 |
| `dec_line.relay_eval` | 옮김(자리 같음) | 차례·조건 같음 |
| `dec_line.hold_drop(... "hold squad")` | **그 자리에 둠**(결정 전) | 공격조의 턴 **전에** 풀려야 하고, 그 R_THREAT_UNHOLD 보고가 그 턴이 큐에 넣는 것보다 앞에 서야 한다(보고는 `send_report`에서 sent가 같으면 큐 앞 것부터 나감). 뒤로 옮기면 큐 순서가 바뀔 수 있다. 같음이 깔끔함보다 앞선다 |

결정 안의 다른 해제(`dec_line.release`, `builder_observe`, 일 끝 `finish`)는 결정이 낳는 것이라 옮기지 않았다.

### 1.3 task_drop 줄 (debug.log일 때만)
- `Builder.task_drop_dl(t, why)`: 일(광석 O의 claim, `self.task`)이 끝나거나 떨어질 때 stderr에 한 줄. 부르는 쪽이 모두 `self.logon`(= `debug.log`)을 먼저 본다. 끈 판에서는 아무것도 돌지 않는다.
  `DL task_drop <why> r<라운드> b<번호>@<태어난 라운드> u<id> <x>,<y> st=<상태>@<since> h=<0|1> conn=<0|1|-> placed=<0|1> jobs=<n|-> left=<n|-> co=<0|1> rp=<replans> sq=<0|1> bd=<판 상태:배정|->`
  - h: 내 지도에서 O에 우리 하베스터가 섬. conn: 그 줄이 코어에 닿음(`delivered_on(O, connected_peek(r))`; `connected_peek`은 라운드 캐시를 채우지 않으므로 같은 턴 뒤의 `connected` 결과를 바꾸지 않는다). placed: 이 일이 그 하베스터를 지었음. left: 아직 안 된 컨베이어·하베스터 일 수(내 지도). bd: 이번 라운드에 읽은 판에서 O의 항목. st: **마지막으로 끝난 턴의 상태**(칸은 턴 끝에 쓰므로).
- 고른 것: run_dlog의 `dl()`(debug.mark)을 쓰지 않았다. v20은 MARK가 켜져 올라가므로, `dl()`을 쓰면 올린 봇의 stdout, 표시 점, 유닛별 상한 셈이 바뀐다. 그래서 같은 꼴("DL ...")의 줄을 debug.log일 때 stderr로만 찍는다. 모든 일 끝을 찍고(조건 "h=1이고 conn=0"은 세는 쪽에서 거름) 그 상위 집합을 재료로 둔다.
- 길(why):

| why | 자리 |
|---|---|
| finish_done:delivered / finish_done:claim_only | `do_task`: 일이 비었고 하베스터가 배달함 / 먼 광석 claim만 |
| finish_blocked:enemy_bld / env / other_bld | `do_task` 첫 검사 셋 |
| finish_blocked:replan_<첫 낱말> | `replan`이 포기(replans 상한 초과); 낱말은 마지막 replan 까닭(nopath, tile, nostand, buildfail, emptyjobs) |
| finish_blocked:plan_far | `dec_claim.plan`: 길 없음 또는 길이 상한 초과, claim만도 아님 |
| avoid_close | `dec_claim.avoid_close`(chain.avoid) |
| pick_nonum | `pick_task`: 번호 모름 |
| pick_script_next / pick_script_none | 경제 대본: 다음 광석이 일을 바꿈 / 남은 광석 없음 |
| pick_board_other / pick_board_gone | 판의 다른 내 claim이 일을 바꿈 / 판이 더는 O를 내게 주지 않음 |
| squad_join | 일을 쥔 채 공격조에 든 첫 턴(일은 지워지지 않지만 턴은 공격조가 가져감). 같은 일이 뒤에 정식으로 떨어지면 그 줄은 sq=1 |
| exception | `reset_soft`(잡은 예외 뒤 일 버림) |

  지시에 없던 셋(pick_script_next, pick_board_other, exception)은 "모든 길"을 채우려고 더했다. 죽음은 범위 밖.

### 1.4 판 항목
- `bots/v15/entries.py`: `TASKLOG = {"debug.log": True}`, `TASKLOG20 = BASE20 + TASKLOG`(진단 전용). `bots/v15/main_ship3d_tasklog20.py` = TASKLOG20 + MARK(올리지 않음). BASE20, v20 항목은 그대로.
- `finish(t, typ, why="")`: 뒤에 붙인 `why`는 로그만 읽는다.

## 2. 점검 (명령과 출력은 `experiments/2026-11-26-build-stateslot/`, `EXIT n` 0건)

| 점검 | 결과 |
|---|---|
| 끈 같음: v20 나무(e24130f, id_v20) 대 이 짓기(fc9572e, id_base20 = BASE20+MARK), 48짝 격자(`identity.txt`) | **48/48 같음**, 나쁜 실행 0, 시간 끊김 0 |
| 서버 판 35(v20 holdn 창, 기록 인형, 서버 자리·mapSeed, `--tle 10`), 올림 꼴 base(`runss_log.txt`) | **35/35** 서버와 같음 |
| 같은 35판, 로그 켠 tasklog 폴더 | **35/35** 서버와 같음, tasklog 대 base 35/35 같음(로그가 행동을 안 바꿈), V3ERR 0 |
| params_lint(owners 8) | 위반 0 (`params_lint.txt`) |
| shadow_lint | 0건 (`shadow_lint.txt`) |
| upload_lint(올림 꼴 base, 해시 fbfbd9b0f36722df, 27파일) | 0 problem(s) (`upload_lint.txt`, `mkup.txt`) |
| CPU, 격자(우리 유닛 턴 163,877, 같은 판; `cpu_grid.txt`) | p50 106 → 108, **p99 488 → 489**, p99.9 906 → 867, 최대 4,148 → 2,534 µs; 판별 p99 차(cand − ref) 중앙 +2(−204…+84) |
| CPU, 서버 판 35(base, `--tle 10`, 4개 병렬) | 판별 p99 최대 811 µs, 최대 3,035 µs, 시간 끊김 0 |

- 격자는 앞 짓기(`experiments/2026-11-25-presend10/run.sh`)대로 `--tle 0`과 `cpu.soft_us` 10^9로 돌렸다: 같음 시험은 기계 시간에 걸린 갈래가 없어야 한다. 10 ms 한도는 `--tle 10`인 서버 판 다시 두기에서 본다. ref 격자도 이번에 새로 돌렸다(옛 리플레이를 다시 쓰지 않음).
- `loop/tests`, `tools/replay/test_*.py`는 돌리지 않았다(이번 바꿈은 `bots/v15`뿐).

## 3. task_drop 세기 (재료, 판단 없음; `tdcount.md`)

35판 모두 tasklog 판이 서버 판과 같으므로 숫자는 서버 판의 일이다. 줄 610(경제 대본 맵 oresund 5판은 0).

| 길 | 줄 | h=1 | h=1, conn=0(내 지도) | 그중 claim만 | 상대 수(conn=0) |
|---|---|---|---|---|---|
| finish_blocked:plan_far | 265 | 30 | 29 | 0 | 5 |
| finish_done:delivered | 142 | 142 | 0 | 0 | 0 |
| finish_blocked:enemy_bld | 113 | 0 | 0 | 0 | 0 |
| finish_done:claim_only | 46 | 46 | 44 | 44 | 5 |
| pick_board_gone | 25 | 2 | 2 | 0 | 2 |
| squad_join | 12 | 0 | 0 | 0 | 0 |
| finish_blocked:other_bld | 4 | 0 | 0 | 0 | 0 |
| finish_blocked:replan_nopath | 3 | 0 | 0 | 0 | 0 |
| 합 | 610 | 220 | 75 | 44 | 5 |

- 상태별 conn=0(75): task 54, explore 10, ld 3, guard 2, defend 2, sweep 2, emergency 2(st는 앞 턴 상태).
- conn=0 가운데 이 일이 하베스터를 지은 것(placed=1): plan_far 14/29, claim_only 37/44, pick_board_gone 1/2. plan_far의 replans: 0회 12, 1회 10, 2회 4, 3회 3. plan_far는 모두 일 목록 없음(left "-": 다시 세운 계획이 길을 못 찾고 끝남), claim_only는 모두 남은 일 0, pick_board_gone 둘은 남은 일 11, 6.
- 그 하베스터의 뒤(리플레이 흐름 그래프, `graphfeat.flow_graph`; 판 차례 r±1의 우리 하베스터와 맞춤):

| 길 | n | 떨어질 때 실제로는 이어짐 | 뒤에 이어짐 | 이어지지 않고 죽음 | 끝까지 안 이어짐 | 맞춤 없음 | r150(그 전 떨어짐): 안 이어짐 / 이어짐 / 없음 |
|---|---|---|---|---|---|---|---|
| plan_far | 29 | 0 | 1 | 21 | 4 | 3 | 2 / 0 / 7 |
| claim_only | 44 | 0 | 0 | 17 | 25 | 2 | 20 / 0 / 5 |
| pick_board_gone | 2 | 0 | 0 | 0 | 0 | 2 | 0 / 0 / 0 |
| 합 | 75 | 0 | 1 | 38 | 29 | 7 | 22 / 0 / 12 |

  - "맞춤 없음" 7: 리플레이에서는 그 칸의 우리 하베스터가 떨어지기 전에 이미 없어졌다(마지막으로 선 차례 80–386; 내 지도가 늦음). 뒤에 이어진 하나는 떨어진 뒤 174라운드.
  - 내 지도의 "안 이어짐"이 실제와 어긋난 것(떨어질 때 실제로 이어짐)은 0.
- 줄마다의 표(판, 상대, 맵, 라운드, 광석, 길, 상태, placed, 남은 일, 판 상태, 뒤)는 `tdcount.md` 끝.

## 4. 고른 것과 한계
1. 상태는 턴 끝(commit_step)에 쓴다. 그래서 task_drop 줄의 st는 앞 턴 상태다(그 턴의 갈래는 길 이름이 알려 줌: finish_*·avoid_close는 task 갈래, pick_*는 else 갈래의 일 고르기).
2. hold_drop은 결정 앞에 둠(1.2). raid 멈춤은 뒤로 옮김(v20에서 돌지 않음, 켠 팔에서 V3LOG 사건 순서만 다를 수 있음).
3. task_drop은 `dl()`이 아니라 debug.log일 때의 stderr 줄(1.3). 서버 리플레이에는 남지 않는다(stderr). 로컬 다시 두기로만 읽는다.
4. 모든 일 끝을 찍고 거름은 세는 쪽에서(지시는 "안 이어진 하베스터가 설 때" 한 줄; 상위 집합을 남김).
5. squad_join은 일이 지워지지 않는데도 떨어짐으로 찍는다(턴을 공격조가 가져감). 뒤의 정식 떨어짐은 sq=1로 표시해 겹침을 셀 수 있게 함. 이번 35판에서 squad_join 12줄은 모두 h=0.
6. 지시에 없는 길 셋을 더함(1.3).
7. 격자는 `--tle 0`(2절 까닭), 서버 판은 `--tle 10`, 서버 판은 4판 병렬(우리 게임 과정 넷).
8. 뒤 추적은 판 차례 r±1에서 칸의 하베스터를 맞춘다(봇 라운드와 판 차례가 같다고 가정하지 않음). "이어짐"은 graphfeat의 흐름 그래프(규칙 근거는 그 파일 머리말, 일부 unprobed). 고립의 정의(lever count의 "놓였으나 이어진 적 없음")와 같은 잣대인지는 맞춰 보지 않았다(미확인).
9. 35판은 한 창(v20 holdn)의 상대 다섯이다. 따로 둔 판·판정 맵·봉인 맵은 실행기가 거른다(`common9.load9`의 assert와 `Holdout.why` 두 팀 id).
