# 보내기 전 고침 짓기 (v20 바탕 팔 셋: RING20, FOLD20, RELAY20) 2026-11-25

근거: `docs/selection-argument-9.md` §16, §16.1(검토 "지금은 보내지 않음", 필수 7). 서버에 올리거나 보낸 것은 없다(`fcode submit`, 활성, `ops/challenge.py` 안 씀). `ops/`는 건드리지 않았다. 따로 둔 판과 금지 맵 여덟은 실행기(`common9.load9`, assert)가 거른다. 리플레이는 스크래치다. 확인 기록: `experiments/2026-11-25-presend10/`. 판정(적중·빗나감·넣음)은 이 문서가 하지 않는다. 스위치는 모두 꺼진 채가 기본이고 BASE20 행동은 바뀌지 않았다. 코드 커밋 3d8719f.

## 1. 고친 것

### B1 (RING20): 소유자 비트가 첫 claim과 함께 끝난다
- 문제: 소유자의 첫 티타늄 claim이 소유자가 일을 만들기 전에 시간 끝으로 열림으로 돌아가도(`dec_claim.assign`) 비트가 남아, 늦게 만든 일이 그 계획으로 읽혔다.
- 고침(`dec_claim.ring_claim_left`, 호출은 `assign`의 시간 끝 갈래와 `CoreUnit.release`): 코어가 첫 claim의 광석(`c.ring_xy`)을 기억하고, 그 광석이 소유자의 CLAIMED를 떠나는 순간(시간 끝, 소유자 해제, 분대 합류) `ring_owner`를 지운다. 코어는 소유자가 일을 만들었는지 못 보지만 **지워도 해가 없다**: 빌더는 비트를 읽는 순간 `b.ring_ore`와 `t["ring_first"]`를 한 번 정하므로(`ring_task_init`), 이미 만든 일은 비트가 꺼져도 그대로고, 그 뒤에 만든 일은 그 계획이 아니다. 그 판은 그 뒤 고리가 없다(소유자는 다시 지정하지 않음, `ring_named` 유지). 지움은 `stats.ring_owner_cleared`로 센다.

### R3 붙듦 상한과 코어가 쥐는 reopen (RELAY20)
- 문제: 붙든 reopen이 tspike·hspike·busy·end에서 영영 안 풀렸고(103번 붙들고 이음 없음), 붙든 빌더가 죽으면 reopen이 사라졌다.
- 상한(`dec_line._hold_window`, `relay_eval`): 붙들 때 W = 걸음 + k + 8(§14.7 6)을 셈하고 그 라운드 안에 R3가 움직이지 않으면(`h not in r3_used`) 이유 `cap`으로 보낸다. 걸음을 못 셀 때(칸 곁에 설 자리가 없거나 길 없음)는 R3가 움직일 수 없으므로 **붙들지 않는다**. `end`(판 끝까지 짓기가 값을 못 함)는 영구한 조건이라 바로 보낸다. tspike·hspike는 일부러 바로 풀지 않고 W에 맡긴다: F1 묶음은 칸 곁에 가시가 선 채 잃은 것이라 붙드는 순간 대개 tspike가 서 있고, 바로 풀면 붙듦이 없는 것과 같다.
- 빌더가 죽을 때: **코어가 보게 했다**(코어가 아는 것이 늘어 "죽을 때 보냄"이 코어의 일이 됨). 붙들 때 빌더가 R_REOPEN을 보내되 보고의 stamp에 붙듦 표시(비트 8)와 W를 싣는다(`R3_HOLD_FLAG`). 코어(`core_reopen_hold`)는 그 광석을 닫힌 채 두고, 보낸 빌더가 일꾼 목록에서 사라지거나 받은 뒤 W + 4라운드가 지나면 스스로 연다(`core_relay_tick`, 죽음이면 곧바로). 같은 광석의 보통 R_REOPEN(빌더가 풀 때)이나 R_DONE이 오면 붙듦이 끝나고, H가 다시 배달하면 빌더가 붙듦 취소(stamp W = 0)를 두 번 보낸다. 대안(코어가 못 보니 아예 안 붙듦)은 R3가 움직일 틈을 없애 팔의 뜻을 버리므로 쓰지 않았다. 코어가 쥐는 값의 단위 점검: `corehold_test.py`(만료 보냄, 죽음 보냄, 취소, 보통 reopen이 끝냄).
- 이 팔에서만 모든 R_REOPEN의 stamp가 `r & 255`다(비트 8이 붙듦 표시라서). 그래서 비트 8이 선 라운드에 보낸 reopen은 바탕과 저장 칸이 다르다(아래 3절).

### E3 (FOLD20): 대기 비트 겹침
`core_unit.ti_installed`: 대기(`w["pend"]`)는 그 일꾼이 지금 claim한 광석이 이미 `ti_done`에 있으면 세지 않는다(R_REOPEN이 `ti_done`을 남기고 광석이 다시 claim되어 새 빌더가 pend를 싣는 경우). 비트가 선 판에서의 효과는 따로 세지 않았다(미확인); 끈 같음은 BASE20 격자로 본다.

### 가리는 이름 린트
`tools/shadow_lint.py`: 모듈 수준 import 이름을 함수 안 지역(대입, 매개변수, for·with·except 대상, 함수 안 import)이 가리는 곳을 찾는다. 시험: 이전에 있던 `dl = b.ld_deliv`(ef2094c의 부모, f7c1d30)를 1건 찾는다. `bots/v15` 전체 **0건**(`shadow_lint.txt`), 고칠 것 없음.

## 2. 점검 (명령과 출력은 `experiments/2026-11-25-presend10/`)

| 점검 | 결과 |
|---|---|
| 끈 같음, v20 나무(e24130f) 대 BASE20 격자 48짝(`identity.txt`) | **48/48 같음**, 나쁜 실행 0, 시간 끊김 0 |
| 서버 판 35(v20 holdn 창)을 올림 꼴 base로 다시 두기(`armcheck.txt`) | **35/35** 서버와 같음(REPORT 폴더도 35/35) |
| REPORT 변형 4개(base, ring, fold, relay 각 35판, `runb10_*.log`) | 잡힌 예외(V3ERR 줄, V3 stats errors) **0/0/0/0** |
| 플레인과 REPORT의 첫 갈림이 같은 판 | 각 팔 35/35(REPORT는 행동을 안 바꿈) |
| params_lint(owners 8) | 위반 0 |
| upload_lint(up10 base, ring, fold, relay) | 모두 0 problem(s) |
| shadow_lint | 0건 |
| `loop/tests`, `tools/replay/test_*.py` 여섯 | 모두 OK(`tests.txt`) |
| CPU 최대(우리 쪽 유닛 턴, 로컬 부하가 섞임) | 올림 꼴 35판: base 4,620, relay 2,924, ring 3,156, fold 5,069; 가장 큰 판을 혼자 두 번: 1,029/1,039, 1,830/1,648, 1,147/922, 1,676/2,404(`cpu_rerun.txt`). 격자(`--tle 0`): base20 5,240, ring20 2,483, fold20 4,807, relay20 7,015(혼자 다시 5,095/3,035: `cpu_grid_rerun.txt`). 모두 10,000 아래, 시간 끊김 0 |

올림 꼴 폴더 해시(HEAD 3d8719f, 방법은 `experiments/2026-11-25-arg9-send/upload.md`, `mkup.txt`): base **553310e9a00fc7b0**, ring **3f43e78d24ead277**, fold **3e43a95c50a9e7b7**, relay **669b307420e1fc76**(각 27파일; REPORT 폴더는 진단용이라 올리지 않음).

## 3. RELAY20 서버 35판 (`relay35.md`, 기록 인형, 서버 자리·mapSeed)

- 갈림: R3가 아무것도 안 바꾼 판 17 가운데 서버와 같은 판 14. 갈린 셋(Pantheon dovre r999, Torsko tjorn r410, Erebus dovre r280)은 모두 reopen의 stamp 비트 8(위 `r & 255`)이 서는 라운드의 **저장 칸만** 다른 것으로 읽는다(추론: 세 라운드 모두 `r & 256`이 선다). R3가 바꾼 판 18: 첫 변화(첫 act 또는 붙듦) 라운드 중앙 53(19–224), 갈림이 첫 변화보다 앞선 판 0, 갈림−첫 변화 중앙 1.
- 켜짐: act 15(9판, (판, H) 12, 상대 4), 붙듦 52(17판, (판, H) 30, 상대 5), 판 끝까지 안 풀린 붙듦 0. 움직인 판 18/35(상대 5 모두). 상대별 act/붙듦: Cookie 4/18, EMPEROR 6/8, Erebus 0/12, Pantheon 2/6, Torsko 3/8.
- 붙듦 W 중앙 15(10–44), k 중앙 2. 붙든 라운드 중앙 5(1–26).
- 풀린 까닭(52): hgone 18(보냄 16, 버림 2), deliv 10(취소), occ 9, cap 11(보냄 7, 버림 4: 광석이 이미 닫혀 있지 않아 보낼 것이 없음), nof1 3, alldone 1. tspike·hspike·busy는 상한(cap)으로만 풀렸다. 코어가 스스로 연 것(죽음, 만료) 0(`r3_core_sent_*` 없음), 코어가 쥔 붙듦 52, 취소 5.
- act 15의 끝: done 8, interrupted 6, ti 1. W 안에 H가 이어짐 7/15, 4라운드 유지 6.
- **짓는 순간의 참값 불일치: 짓기 21번 가운데 H 죽음 0, 칸 곁 산 가시 0, H 곁 산 가시 0, 점유 0.**
- 붙듦만 있는 판 9, 그 붙듦 19. 해로움 후보(H 삶, 끊김, 바탕은 40라운드 안에 이어짐, 팔은 끊긴 채)는 **0**. 모든 붙듦 52에서도 0. 바탕이 이은 하나(Erebus fano (14,7) r66)는 팔도 r66에 같이 이었다.
- 같은 광석을 두 빌더가 붙든 경우가 있다(Erebus senja r37, Torsko fano r53): 코어는 마지막 보낸 이를 기억하고 먼저 오는 보통 reopen이 끝낸다.

## 4. RING20 판가름 몫 (`ringdec.txt`)

dovre 판의 H1(첫 티타늄 하베스터, 29,25 또는 5,1)과 적 옴(적 빌더 체비쇼프 2 또는 가시 3, H1 태어난 뒤), H1 잃음(서버 판 참값). 새 창의 자리는 모르므로 ring 창(v21)의 자리를 가정한 값을 따로 둔다(가정, 미확인).

| 창 | 상대 | 자리 | H1 잃음 | 원인 | 적 옴 | ring 창 자리 |
|---|---|---|---|---|---|---|
| v20 holdn | Cookie SE | B | r257 | 가시 | r241 | A |
| v20 holdn | EMPEROR | B | r70 | 가시 | r41 | B |
| v20 holdn | Erebus | B | r54 | 가시 | r44 | B |
| v20 holdn | Pantheon | B | 안 잃음 | - | r42 | A |
| v20 holdn | Torsko | A | r85 | 가시 | r57 | B |
| v19 | Cookie SE | B | r134 | 가시 | r122 | A |
| v19 | EMPEROR | B | r70 | 가시 | r41 | B |
| v19 | Erebus | B | r54 | 가시 | r44 | B |
| v19 | Pantheon | B | 안 잃음 | - | r42 | A |
| v19 | Torsko | B | r100 | 가시 | r69 | B |

- 같은 자리 비교로 RING20 적중을 가릴 수 있는 상대 수의 **상한**(바탕 판이 적 옴과 가시로 H1 잃음을 보이고 ring 창과 같은 자리): v20 바탕 2(EMPEROR, Erebus), v19 바탕 3(EMPEROR, Erebus, Torsko), 두 창 합쳐 3. 자리를 따지지 않으면 4(Cookie, EMPEROR, Erebus, Torsko). Pantheon은 바탕 H1이 안 죽어 어느 쪽이든 가릴 수 없다(적 옴은 r42).
- RING20 재현(올림 꼴 ring, 서버 자리·mapSeed): dovre 5판 모두 **r1**에 고리 켜짐, 다른 맵 켜짐 0(`armcheck.txt`). 서버의 ring 창 판(v21)과의 갈림은 r0–r1 저장 칸(소유자 비트)이고, 비교 바탕이 아니라 옛 팔이다.

## 5. 저장 칸: 각 스위치가 쓰는 정확한 비트 (§16의 r_div 규칙용)

| 팔 | 슬롯과 비트 | 내용 | 바탕은 읽나 |
|---|---|---|---|
| RING20 | `S_NEWNUM`(3) 비트 26–29 | 26 유효, 27–29 소유자 번호. 코어가 첫 티타늄 claim을 주는 라운드(r0–r1)에 서고, 그 claim이 CLAIMED를 떠나거나 소유자가 죽으면 0(코어의 세 쓰기 자리: `core_unit.write_all`, `spawn`, `sched_spawn`) | 아니오 |
| FOLD20 | `S_REP`(12, 13) 하트비트 sender 비트 5(HB_EXT), 비트 4(HB_PEND), stamp 비트 6–8(적 티타늄 하베스터 수); 적 티타늄 하베스터를 아는 빌더가 있을 때만(없으면 바탕과 비트 단위로 같음) | 보내는 이의 앎 | 아니오 |
| FOLD20 | `S_BOARD`(4–10)의 항목 순서: 접기가 시작된 뒤 티타늄 먼저(`dec_claim.key0`, `folded`); 판 위의 claim은 그 순서를 따라 달라진다 | 접은 동안의 순서 | (읽음: 순서가 행동을 정함) |
| RELAY20 | `S_REP`(12, 13)의 모든 R_REOPEN stamp: `r & 255`(바탕은 `r & 511`): 비트 8이 선 라운드에서만 값이 다름 | 시각 | 아니오(코어가 무시) |
| RELAY20 | 붙듦 보고: R_REOPEN, stamp = 256 \| W(W ≤ 255), 취소는 256(두 번); 붙듦 동안 `S_BOARD`의 그 광석 상태 비트가 CLOSED로 남음(reopen이 없어서, 행동 효과) | 붙듦 | 코어가 읽음(팔 안에서만) |

§16의 r_div(개체·팀 값의 첫 갈림만 세고 저장 칸만의 갈림은 안 셈)에서 **무시할 저장 칸**: RING20은 `S_NEWNUM` 26–29, FOLD20은 `S_REP` sender 4–5와 stamp 6–8, RELAY20은 `S_REP`의 R_REOPEN stamp(비트 8과 r의 상위 비트). **무시하면 안 되는 것**: FOLD20 접기 시작 뒤 `S_BOARD` 순서(행동의 원인이라 개체 갈림이 따라온다), RELAY20 붙듦 동안 CLOSED로 남은 `S_BOARD` 상태(행동 효과, 이것이 R3 붙듦의 갈림 시작이다: 갈림은 붙듦 라운드의 첫 변화로 센다).

## 6. 남는 것·위험 (확인하지 못한 것은 미확인)

- 붙들던 빌더가 죽는 경우는 서버 35판에 없어(코어 스스로 연 것 0) 단위 점검(`corehold_test.py`)으로만 봤다.
- 붙듦 보고가 한 번 보내져 보고 슬롯에서 덮이면 코어는 붙듦을 모르고, 그때는 빌더가 풀 때 보내는 보통 reopen으로 이전과 같다(단, 코어가 쥐지 못한 채 빌더가 죽으면 reopen이 사라지는 옛 위험이 이 드문 경우에 남음). 이 덮임이 35판에서 일어났는지는 세지 않았다(붙듦 52, 코어가 쥔 52: 같음).
- act와 붙듦의 `cap` 버림 4건(광석이 이미 열려 있었음)의 원인은 가르지 않았다.
- ring·fold 서버 판 재현은 옛 팔(v21, v22)과 갈린다(r0–r1 소유자 비트, r64 하트비트 stamp). 비교 바탕이 아니라 옛 팔이므로 이 갈림은 의미가 없다. fold의 접기 시작·잘못 켜짐 세기와 E3 pend 효과는 이 짓기에서 다시 세지 않았다.
- 독립 검토 전이다.
