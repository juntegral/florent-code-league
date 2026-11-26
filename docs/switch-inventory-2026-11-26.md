# 스위치 장부 (v15 정리용 재료), 2026-11-26

이 문서는 `bots/v15`의 스위치 정리(`CLAUDE.md` "스위치 정리": 서버에서 통과한 것은 기본 동작으로, 빗나간 것은 빼고, 판정이 안 난 것만 스위치로 둠) 판정 표를 만들 재료다. **사실만 모은다. 칸마다 무엇을 할지는 메인 세션이 정한다.** 코드는 건드리지 않았고, 대전·리플레이는 돌리지 않았다. 근거는 `파일:줄`이고, 줄 번호는 이 문서를 쓴 시점(HEAD 23b59c5)의 것이다.

## 0. 먼저 알아 둘 것

- **v20이 올라간 입구 파일은 `main_ship3d_holdn.py`다**(= `entries.SHIP3D` + `HOLDN` + `MARK`). `ops/our_versions.json`의 "20", `docs/verdict-arg9.md:90`(해시 e70c7c4e0b7d9ec2, HEAD e24130f), `experiments/2026-11-25-arg9-send/upload.md`의 표(holdn = e70c7c4e0b7d9ec2, mark = 4594b530eda167e0)가 그렇게 적는다. `main_ship3d_mark.py`는 v15와 v19(바탕 창)로 올라갔다. 일 지시문의 "v20 = BASE20 + MARK, 폴더는 main_ship3d_mark.py"는 맞지 않는다. 지금 HEAD의 `main_ship3d_base20.py`(`BASE20` + `MARK`)는 v20과 **같은 설정**이지만 같은 바이트가 아니다: `docs/build-b1e3fix-2026-11-25.md:13`이 열 파일(dec_line.py, builder.py, mapmem.py, params.py 등)이 다르다고 적는다(e24130f 뒤의 R3 짓기 등). 새 기준판은 그래서 "v20 설정"이지 "v20 코드"가 아니다.
- **v20이 SHIP3(= params.py의 기본값)와 다른 값**은 넷이다: `rng.seed` = "spawn", `rng.yield` = "tile", `line.hold` = "chain", `debug.mark` = True(`entries.py:SHIP3D`, `HOLDN`, `MARK`, `BASE20`). 아래 표의 "params.py 값"은 SHIP3 값이고, "v20 값"은 이 넷을 반영한다. 그 밖의 스위치는 v20에서 params.py 값 그대로다.
- 서버 판 번호: 12 = SHIP3(v13 코드), 13 = 팔 A(`bots/v14`), 14 = 팔 C(`bots/v14`, main.py = main_armC.py), 15·19 = mark, 16 = hold, 17 = ring(옛), 18 = risk, 20 = holdn, 21 = ring(고침, 같은 파일 이름), 22 = fold, 23 = ring20, 24 = fold20, 25 = relay20(`ops/our_versions.json`).
- `chain.path`(값 "bfs", RISK가 "risk"로 켬)와 `strike.depart`(값 "threshold", FOLD가 "fold"로 켬)는 params.py에서 상태가 `default`라 아래 35에 들지 않지만, 판정 문서는 둘 다 "스위치로 둠"이라 적는다(5절).

## 1. 스위치 35개 (`_p(..., SWITCH)`)

열: 이름 / params.py 줄 / 소유 묶음 / params.py 값 / v20 값 / 주석의 상태 줄(인용) / 판정 문서와 판정 말(쓰인 그대로) / 읽는 모듈(`tools/params_lint.py` 출력, `모듈:줄`) / v20에서 죽은 코드 줄 수(추정).

죽은 코드 줄 수는 함수 크기 합(AST로 센 줄)이고, "분기"로 적은 것은 한 함수 안의 `if` 갈래라 정확히 세지 않았다. "추정"이지 측정이 아니다. v20 값이 params.py 값과 같은 스위치는 "params.py 값이 아닌 쪽"이 죽은 쪽이다.

### 1. `rng.seed`

- params.py:114, 묶음 `run`, 값 `"id"`, v20 값 `"spawn"`
- 주석 상태 줄: 상태: switch (id in SHIP3, spawn in SHIP3D; the seeding step's tests: experiments/2026-11-25-v15-step45).
- 판정: 판정 없음. "씨는 따로 판정하지 않았다"(docs/verdict-arg9.md:91), "판정 없이 들어간 바뀜: SHIP3D의 결정적 씨"(docs/decisions.md:1287). 서버에 올라간 판: v15·v19(바탕 창)부터 모두 spawn
- 읽는 모듈: builder:50
- v20에서 죽은 코드(추정): id 값 분기 2줄(builder.py:50)

### 2. `rng.yield`

- params.py:120, 묶음 `run`, 값 `"id"`, v20 값 `"tile"`
- 주석 상태 줄: 상태: switch (id in SHIP3, tile in SHIP3D).
- 판정: 판정 없음. 같은 문장(docs/verdict-arg9.md:91, docs/decisions.md:1287)
- 읽는 모듈: builder:56
- v20에서 죽은 코드(추정): id 값 분기 2줄(builder.py:56)

### 3. `home.replace`

- params.py:225, 묶음 `dec_spawn`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "뺌. 값 규칙이 salvo.reserve의 규칙에 기대고, 결과를 가를 판이 없었다"(docs/decisions.md:753, 로컬 "판정 불가"). 서버에 올린 기록을 찾지 못함(v11 올림에서 뺌, docs/decisions.md:743)
- 읽는 모듈: core_unit:567,638,857,873
- v20에서 죽은 코드(추정): core_unit.py 분기 4곳(:567,:638,:857,:873), 줄 수 미측정

### 4. `open.launcher`

- params.py:231, 묶음 `dec_spawn`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off; not built further).
- 판정: 판정 문서 없음. 어떤 모듈도 읽지 않는다(params.py:231 주석 "NOT READ"; tools/params_lint.py 읽는 모듈 "-"). 서버 시험 기록을 찾지 못함(만든 적 없음)
- 읽는 모듈: -
- v20에서 죽은 코드(추정): 0줄(읽는 곳 없음)

### 5. `open.home_spikes`

- params.py:236, 묶음 `dec_spawn`, 값 `0`, v20 값 같음
- 주석 상태 줄: 상태: switch (off, 0).
- 판정: 판정 문서 없음. 읽는 곳 없음(params.py:236). 서버 시험 기록을 찾지 못함
- 읽는 모듈: -
- v20에서 죽은 코드(추정): 0줄

### 6. `claim.first`

- params.py:295, 묶음 `dec_claim`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off in SHIP3, on in arms A, C).
- 판정: 판정 없음. 팔 A(서버 판 13)로 1위 팀 해부 티켓에만 나갔고 0–5로 졌다: "결과(재료이지 판정이 아님, 논증 7 §14)"(docs/decisions.md:1080). 로컬 팔 A의 진 판 22는 "1단계 재료"(docs/decisions.md:1021)
- 읽는 모듈: dec_claim:73
- v20에서 죽은 코드(추정): 방법 분기(claim_first 일 순서), 줄 수 미측정

### 7. `claim.contest`

- params.py:301, 묶음 `dec_claim`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off in SHIP3, on in arms A, C).
- 판정: 판정 없음. 위와 같음(팔 A, docs/decisions.md:1080)
- 읽는 모듈: dec_claim:74
- v20에서 죽은 코드(추정): contest_pick 86 + core_contest_step 4 = 90

### 8. `chain.avoid`

- params.py:307, 묶음 `dec_claim`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off; withdrawn: a candidate to remove at the next switch cleanup).
- 판정: "거둔다"(withdrawn): 반증 0이나 spike_raider 앞에서 경제 정지(docs/decisions.md:898, 로컬). 서버에 올린 기록을 찾지 못함("withdrawn at upload", params.py:307). 논증 9가 "꺼진 스위치"로 인용(docs/selection-argument-9.md:252)
- 읽는 모듈: dec_claim:75
- v20에서 죽은 코드(추정): avoid_active 8 + avoid_close 28 = 36 (+ chain.duel_pay 아래)

### 9. `chain.duel_pay`

- params.py:312, 묶음 `dec_claim`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off; withdrawn).
- 판정: chain.avoid와 함께 거둠(params.py:312 주석; docs/decisions.md:898)
- 읽는 모듈: dec_claim:76
- v20에서 죽은 코드(추정): duel_pay_on 3 + duel_pay_wait 9 + dec_line._duel_pay 11 = 23

### 10. `chain.ring`

- params.py:327, 묶음 `dec_claim`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off in SHIP3D; entries.RING, main_ship3d_ring.py).
- 판정: 논증 8: "잘못 켜짐(고침)"(docs/verdict-arg8.md:18; docs/decisions.md:1186). 논증 9: 표 "넣음, 기본값으로 켠다"(docs/verdict-arg9.md:14)였으나 독립 검토 W1이 "B1: 잘못 켜짐(고침). 넣지 않는다"로 고침(docs/verdict-arg9.md:77, :81; docs/decisions.md:1283). arg9b RING20: "넣지 않음(바탕 부족, 상대 1)"(docs/verdict-arg9b.md:10; docs/decisions.md:1343). 서버: v17(옛 ring), v21, v23(RING20)
- 읽는 모듈: dec_claim:77
- v20에서 죽은 코드(추정): ring_step 96 + ring_pick 40 + ring_early 47 + ring_stand_ok 19 + ring_cuts 28 + core_ring_bits 8 + ring_claim_left 9 + ring_task_init 11 + ring_seen 6 + ring_wait 6 + ring_dropped 4 + ring_out 3 + world_threat.ring8 10 = 287

### 11. `volt.first`

- params.py:342, 묶음 `dec_claim`, 값 `True`, v20 값 같음
- 주석 상태 줄: 상태: switch (on in SHIP3, off in arm C).
- 판정: 판정 없음(SHIP3 기본으로 계속 켜짐). 끈 값은 팔 C(서버 판 14, 0–3)에만 쓰였고 "재료이지 판정이 아님"(docs/decisions.md:1080). params.py:342 "가설"
- 읽는 모듈: dec_claim:79
- v20에서 죽은 코드(추정): 티타늄 먼저 정렬 분기, 줄 수 미측정(값 True라 v20 값과 같음; 죽은 쪽은 False 분기)

### 12. `posture.split`

- params.py:444, 묶음 `dec_posture`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off in SHIP3 and arm A, on in arm C).
- 판정: 판정 없음. 팔 C(서버 판 14)에만 켜짐(docs/decisions.md:1080 재료). 로컬 "senja 가까움/멂" 판정은 docs/decisions.md:1020(규칙을 그대로 둠)
- 읽는 모듈: builder:150; core_unit:100
- v20에서 죽은 코드(추정): posture_class 21 + posture_on 6 = 27

### 13. `line.duel.in_vision`

- params.py:495, 묶음 `dec_line`, 값 `"clocked"`, v20 값 `"clocked" (같음)`
- 주석 상태 줄: 상태: switch (clocked in SHIP3; the v14 argument decides off / v10 / clocked).
- 판정: duel3: 로컬 "올린다"(docs/decisions.md:899), SHIP3(bots/v13)가 서버 판 12로 올라감(docs/decisions.md:904, ops/our_versions.json "12"). duel2: 서버 "SHIP 기본값으로"(docs/decisions.md:872). 위약 대조: duel2 "맞게 켜짐, 효과는 음으로 기움(가설)", duel3 "빼지 않는다"(docs/decisions.md:1048-1049); 그 "끔" 팔은 duel이 꺼진 팔이 아니었다고 정정(docs/decisions.md:1074-1076): "시야 안 결투를 아예 안 함"은 잰 적 없음
- 읽는 모듈: dec_line:80
- v20에서 죽은 코드(추정): off / v10 분기. duel() 118 + duel3_sense 41 안의 일부, 줄 수 미측정(추정 ≤ 60)

### 14. `line.duel.guard`

- params.py:506, 묶음 `dec_line`, 값 `True`, v20 값 `True (같음)`
- 주석 상태 줄: 상태: switch (on in SHIP3; never judged apart).
- 판정: "never judged apart"(params.py:506). 독립 판정 문서 없음. 로컬 80판 깨끗한 끔 팔은 73판 같음(docs/decisions.md:1096)
- 읽는 모듈: dec_line:82
- v20에서 죽은 코드(추정): guard=False 분기 소수 줄(미측정)

### 15. `ring.hold`

- params.py:509, 묶음 `dec_line`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "발동 조건을 고칠 때까지 올리지 않는다"(docs/decisions.md:676, v10 로컬). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_line:83
- v20에서 죽은 코드(추정): dec_line.ring 48 (ring.hold와 hold2 공유)

### 16. `ring.hold2`

- params.py:513, 묶음 `dec_line`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "얹는 것으로 둔다(이번에는 올리지 않음)"(docs/decisions.md:860). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_line:84
- v20에서 죽은 코드(추정): ring.hold와 같은 ring 48 안

### 17. `ring.corners`

- params.py:517, 묶음 `dec_line`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "얹는 것(미룬 조건 그대로)"(docs/decisions.md:901). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_line:85
- v20에서 죽은 코드(추정): corner 16 + _is_corner 5 + corner_spots 38 = 59

### 18. `line.hold`

- params.py:538, 묶음 `dec_line`, 값 `False`, v20 값 `"chain" (v20이 켠 값)`
- 주석 상태 줄: 상태: switch (off in SHIP3D; entries.HOLD, main_ship3d_hold.py).
- 판정: 논증 8 C1(True): "잘못 켜짐(고침)"(docs/verdict-arg8.md:17; docs/decisions.md:1185). 논증 9 C1n("chain"): "넣음: 국소 적중 2, 상대 둘, 잘못 켜짐 0"(docs/verdict-arg9.md:13; docs/decisions.md:1282). 해로움 짝: "해롭지 않음(보지 못함)", 꼬리 확률 0.25(docs/verdict-arg9.md:111-112; docs/decisions.md:1324-1327). 서버: v16(True), v20(chain)
- 읽는 모듈: dec_line:90,91
- v20에서 죽은 코드(추정): True 값(비 chain) 분기 소수 줄(_line_clear 16 중 일부). "chain" 길은 v20에서 살아 있음

### 19. `line.relay`

- params.py:566, 묶음 `dec_line`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (False in SHIP3D; "shadow" in entries.RELAY_SHADOW, main_ship3d_r3shadow.py; True in entries.RELAY, main_ship3d_relay.py).
- 판정: arg9b RELAY20: "넣지 않음. 붙듦을 고친다"(첫 act 적중 2–3, 설명되지 않은 빗나감 7)(docs/verdict-arg9b.md:9; docs/decisions.md:1342). shadow 값은 진단 전용(docs/build-r3shadow-2026-11-25.md). 서버: v25
- 읽는 모듈: dec_line:92
- v20에서 죽은 코드(추정): relay_eval 104 + relay_paths 31 + relay_site 25 + relay_note 20 + _r3_end 16 + core_relay_tick 16 + core_reopen_hold 18 + _r3_release 15 + _hold_window 14 + _r3log 12 + _r3_holds 9 + _r3_drop 7 + relay_interrupt 4 = 291 (상한; _hold_window 등이 hold와 공유인지 미확인)

### 20. `gate.reserve`

- params.py:637, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off; refuted: a candidate to remove).
- 판정: "반증 조건이 섰다 … 사전 등록대로 거둔다"(docs/decisions.md:699; "refuted on the server" params.py:637). gate.reserve2가 고친 꼴로 대신함(docs/decisions.md:750, :776 "적중")
- 읽는 모듈: dec_strike:215,364
- v20에서 죽은 코드(추정): dec_strike 분기(:215,:364-400), 줄 수 미측정(~20)

### 21. `gate.flow`

- params.py:640, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "판정 불가로 보류"(docs/decisions.md:677); 논증 3 후보 e "버림"(docs/selection-argument-3.md:144). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_strike:331
- v20에서 죽은 코드(추정): dec_strike.py:331 분기 ~8줄

### 22. `gate.recall`

- params.py:648, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "얹는 것으로 둔다(이번에는 올리지 않음)"(docs/decisions.md:860). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_strike:303
- v20에서 죽은 코드(추정): dec_strike 분기 ~25줄(:303-327, :433-448)

### 23. `gate.clock`

- params.py:653, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "장면 없음 … 얹는 것으로 둔다(이번에는 안 올림)"(docs/decisions.md:900). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_strike:237,341
- v20에서 죽은 코드(추정): core_unit.clock_rho 8 + dec_strike 분기(:237,:341-350,:377,:398) ~25

### 24. `gate.ahead`

- params.py:658, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off in SHIP3 and arm A, on in arm C).
- 판정: 판정 없음. 팔 C(서버 판 14)의 일부, "재료이지 판정이 아님"(docs/decisions.md:1080; 켜짐 표시를 달기로 함 docs/decisions.md:1022)
- 읽는 모듈: dec_strike:99,111,309
- v20에서 죽은 코드(추정): core_unit.econ_ahead 8 + dec_strike 분기 ~15(:309-322) + 심장박동 꼴 일부

### 25. `salvo.first4`

- params.py:662, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "뺌. 이득이 주로 이기는 판에 있다(검토 O2)"(docs/decisions.md:752, 로컬). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_strike:449,461,466
- v20에서 죽은 코드(추정): dec_strike 분기 ~12줄(:449-475)

### 26. `salvo.reserve`

- params.py:666, 묶음 `dec_strike`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "뺌. 이유를 이루지 못하고 비용만 있다"(docs/decisions.md:751, 로컬 "행동 장면이 … 나오지 않았다"). 서버 시험 기록을 찾지 못함
- 읽는 모듈: dec_strike:139,224
- v20에서 죽은 코드(추정): claim_reserve_on 4 + dec_strike 값 규칙(:137-190) ~55 (상한)

### 27. `turret.verify`

- params.py:734, 묶음 `dec_turret_answer`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off; withdrawn).
- 판정: "빗나감(구현) … 그래서 거둔다"(docs/decisions.md:857, 로컬; heimaey B 경제 붕괴). 서버 시험 기록을 찾지 못함("withdrawn", params.py:734)
- 읽는 모듈: defend:275
- v20에서 죽은 코드(추정): answer.py 53(상수는 params가 쓰므로 일부만 죽음) + defend.py:275 분기

### 28. `defense.sentinel_first`

- params.py:749, 묶음 `defend`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off in SHIP3D; entries.SENTINEL, main_ship3d_sentinel.py).
- 판정: "보류"(docs/decisions.md:1169); "스위치로 둠"을 이어 감(docs/decisions.md:1232). 서버 시험 기록을 찾지 못함(main_ship3d_sentinel는 ops/our_versions.json에 없음)
- 읽는 모듈: defend:285
- v20에서 죽은 코드(추정): defend.core_sentinel 13 + beside_clock_out 5 + 분기 (world_threat.line_reach 미측정) ≥ 20

### 29. `c3.narrow`

- params.py:771, 묶음 `act_move`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: 판정 문서 없음. "off since v4d"(params.py:771 주석; docs/selection-argument-2.md:36은 소환 갈래의 서술). 서버에서 켠 기록을 찾지 못함
- 읽는 모듈: builder:1318; core_unit:603
- v20에서 죽은 코드(추정): builder.narrow 8 + core_unit.py:603 분기

### 30. `mines.lay_home`

- params.py:799, 묶음 `act_build`, 값 `0`, v20 값 같음
- 주석 상태 줄: 상태: switch (off, 0).
- 판정: 판정 문서 없음. 읽는 곳 없음(params.py:799 "NOT READ")
- 읽는 모듈: -
- v20에서 죽은 코드(추정): 0줄

### 31. `mines.lay_lane`

- params.py:804, 묶음 `act_build`, 값 `0`, v20 값 같음
- 주석 상태 줄: 상태: switch (off, 0).
- 판정: 판정 문서 없음. 읽는 곳 없음(params.py:804)
- 읽는 모듈: -
- v20에서 죽은 코드(추정): 0줄

### 32. `spike.home_clear`

- params.py:814, 묶음 `dec_spike_home`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "가시 축을 승리 수단으로 쓰는 것을 멈춘다"(docs/decisions.md:263-274), v5b 서버 판정 "실패"(docs/decisions.md:250); 논증 4가 다시 켜지 않기로 "버림"(docs/selection-argument-4.md:150, selection-argument-5.md:137)
- 읽는 모듈: spikes:82; turret:44
- v20에서 죽은 코드(추정): spikes.home_clear 87 (+ turret.py:44 분기)

### 33. `spike.forward`

- params.py:836, 묶음 `dec_spike_forward`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: 위와 같음(docs/decisions.md:250, :263-274); "미룸"(docs/selection-argument-5.md:184), 논증 6 "버림"(docs/selection-argument-6.md:117)
- 읽는 모듈: spikes:171
- v20에서 죽은 코드(추정): spikes.forward 71

### 34. `raid.dry`

- params.py:859, 묶음 `dec_raid`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "올리지 않는다"(docs/decisions.md:902, 로컬 층 3 문턱 미달). 서버 시험 기록을 찾지 못함
- 읽는 모듈: builder:142; core_unit:93,289
- v20에서 죽은 코드(추정): spikes.raid 107 + _raid_find 27 + raid_rule 6 + core_unit.raid_step 55 = 195 (raid.dry와 raid.keep 공유)

### 35. `raid.keep`

- params.py:862, 묶음 `dec_raid`, 값 `False`, v20 값 같음
- 주석 상태 줄: 상태: switch (off).
- 판정: "올리지 않는다"(docs/decisions.md:902). 서버 시험 기록을 찾지 못함
- 읽는 모듈: spikes:309,398
- v20에서 죽은 코드(추정): spikes.py:309,:398 분기(위 raid 안)

### 판정 말 집계 (쓰인 말 그대로의 분류, 메인 세션이 다시 정할 것)

| 갈래 | 수 | 스위치 |
|---|---|---|
| 넣음/올림이라고 쓰인 것 | 2 | `line.hold`(C1n 넣음, docs/verdict-arg9.md:13), `line.duel.in_vision`(duel3 올린다 docs/decisions.md:899; duel2 SHIP 기본값 :872) |
| v20이 켜고 있으나 판정 문서 없음 | 4 | `rng.seed`, `rng.yield`(docs/verdict-arg9.md:91), `line.duel.guard`(params.py:506 "never judged apart"), `volt.first`(SHIP3 기본, 끈 쪽만 팔 C 재료) |
| 거둠·뺌·빗나감(withdrawn/refuted/miss) | 7 | `chain.avoid`, `chain.duel_pay`, `turret.verify`, `gate.reserve`, `salvo.reserve`, `salvo.first4`, `home.replace`(마지막은 "판정 불가"이고 뺌) |
| 고쳐도 넣지 않음 | 2 | `chain.ring`(잘못 켜짐(고침) → 넣지 않음, 바탕 부족), `line.relay`(붙듦 빗나감 7) |
| 보류·얹는 것·올리지 않음(서버 시험 기록을 찾지 못함) | 10 | `ring.hold`, `ring.hold2`, `ring.corners`, `gate.flow`, `gate.recall`, `gate.clock`, `raid.dry`, `raid.keep`, `defense.sentinel_first`, `c3.narrow` |
| 팔 A/C 해부 티켓에만 나감, "재료이지 판정이 아님" | 4 | `claim.first`, `claim.contest`, `posture.split`, `gate.ahead` |
| 가시 축 멈춤(v5b 서버 "실패") | 2 | `spike.home_clear`, `spike.forward` |
| 읽는 모듈 없음, 판정 문서 없음 | 4 | `open.launcher`, `open.home_spikes`, `mines.lay_home`, `mines.lay_lane` |
| 합계 | 35 | |

"서버에서 적중이라고 쓰인" 스위치는 이 35 가운데 `line.hold`(C1n)뿐이고, 그 판정도 "해로움을 보지 못함"이지 이득의 증거가 아니라고 문서가 못 박는다(docs/verdict-arg9.md:112). 서버에서 "맞게 켜짐"이라고 쓰인 `gate.reserve2`·`spawn.safe`·`turret.hold`는 상태가 `default`라 35에 들지 않는다(docs/decisions.md:776, :872).

## 2. 읽는 모듈과 죽은 코드

1절의 "읽는 모듈" 줄이 `tools/params_lint.py bots/v15`의 출력이다(재현: `python3 -I tools/params_lint.py bots/v15`, 읽기 전용). 덧붙일 것:

- 그 도구는 `cfg[...]`를 읽는 자리(대개 `dec_*`의 설정을 풀어 `p.<필드>`로 두는 줄)만 센다. 그 필드를 쓰는 곳은 같은 모듈 안에 흩어져 있어, 모듈별 사용 줄은 위 "죽은 코드" 칸의 함수 이름이 알려 준다.
- 소유 묶음 `dec_spawn`, `dec_posture`, `dec_raid`, `dec_turret_answer`, `act_move`, `act_build`, `dec_spike_home`, `dec_spike_forward`는 **파일 이름이 아니라 params.py의 묶음 이름**이다. 실제 읽는 파일은 `core_unit.py`, `builder.py`, `spikes.py`, `defend.py`, `turret.py`다(1절의 "읽는 모듈").
- 읽는 모듈이 없는 스위치: `open.launcher`, `open.home_spikes`, `mines.lay_home`, `mines.lay_lane`(params_lint가 "-"로 적고 params.py 주석도 "NOT READ").
- 죽은 코드의 큰 덩어리(v20 값 기준): `line.relay` 약 291줄, `chain.ring` 약 287줄, `raid.*` 약 195줄, `ring.hold/hold2/corners` 약 107줄, `spike.home_clear` 87줄 + `spike.forward` 71줄, `claim.contest` 90줄, `chain.path = risk` 82줄(`dec_claim.path_risk` 29 + `nav.chain_risk` 53), `strike.depart = fold` 약 56줄(`fold_step` 41 + `fold_heartbeat` 15, 분기 제외). 합은 대략 1,300줄 안팎이고, 겹침(`ring` 48줄이 hold/hold2 공유 등)과 분기 미측정이 있어 상한에 가깝다.

## 3. 입구·진단 파일 (`bots/v15`)

입구·진단 파일은 34개다: `main*.py` 19, `c_*.py` 12, `diag_placebo.py` 1, `ref_*.py` 2. `answer.py`와 `run_dlog.py`는 입구가 아니라 실행 중에 불리는 모듈이다(`answer.py`는 `dec_line`, `defend`, `turret`이 `import answer`로 부르고 params.py가 그 상수를 가져다 쓰며, `run_dlog.py`는 결정 기록 `dl()`을 7개 모듈이 import한다). `docs/decisions.md:1278`의 "진입·진단 파일 30"과 다르다(5절).

"참조"는 `grep -rE`로 `ops/ loop/ tools/ experiments/ docs/ rules/ harness/`를 훑은 결과다(`main.py`는 흔한 이름이라 `bots/v15/main.py`로만 찾았다). **살아 있는 스크립트**는 `ops/`·`loop/`·`tools/`의 코드·설정 파일이고, **실험 스크립트**는 `experiments/` 아래 `.py`·`.sh`(옛 기록은 그 날의 일을 되풀이하는 것이지 지금 도는 것이 아니다)다. 올림 칸은 `ops/our_versions.json`의 번호(번호 15 이상이 `bots/v15`; 13·14는 `bots/v14`).

| 파일 | 읽는 입구 | 살아 있는 스크립트의 참조 | 실험 스크립트(날짜 범위, 폴더 수) | docs 수 | 올림(번호) |
|---|---|---|---|---|---|
| `c_log.py` | ARMA, LOG, MARK | loop/tests/test_loop3.py:243(시험 도구가 만든 가짜 폴더) | `2026-11-21 ~ 2026-11-26, 8` | 3 | 올린 적 없음 |
| `c_log_armC.py` | ARMC, LOG, MARK | 없음 | `2026-11-22 ~ 2026-11-22, 2` | 0 | 올린 적 없음 |
| `c_log_base.py` | SHIP, LOG | 없음 | `2026-11-21 ~ 2026-11-22, 4` | 1 | 올린 적 없음 |
| `c_log_duel_off.py` | SHIP + DUEL_CLEAN_OFF + LOG | 없음 | `2026-11-22 ~ 2026-11-22, 1` | 0 | 올린 적 없음 |
| `c_log_first.py` | SHIP + FIRSTONLY + LOG | 없음 | `2026-11-22 ~ 2026-11-22, 1` | 0 | 올린 적 없음 |
| `c_log_noduel2.py` | SHIP + NODUEL2 + LOG | 없음 | `2026-11-22 ~ 2026-11-25, 3` | 2 | 올린 적 없음 |
| `c_report.py` | ARMA, REPORT, MARK | loop/selfplay_filter.py(docstring); loop/referee.py:338-349, loop/backends.py:95-96(폴더의 c_report.py를 이름으로 고름); loop/tests/test_loop3.py:243, test_target.py:173-186 | `2026-11-19 ~ 2026-11-26, 27` | 6 | 올린 적 없음 |
| `c_report_armA.py` | ARMA, REPORT, MARK | 없음 | `2026-11-22 ~ 2026-11-22, 2` | 0 | 올린 적 없음 |
| `c_report_armC.py` | ARMC, REPORT, MARK | 없음 | `2026-11-22 ~ 2026-11-25, 5` | 0 | 올린 적 없음 |
| `c_report_base.py` | SHIP, REPORT | 없음 | `2026-11-21 ~ 2026-11-25, 8` | 1 | 올린 적 없음 |
| `c_report_first.py` | SHIP + FIRSTONLY + REPORT | 없음 | `2026-11-22 ~ 2026-11-22, 1` | 0 | 올린 적 없음 |
| `c_report_ship3d.py` | SHIP3D + REPORT | 없음 | `2026-11-25 ~ 2026-11-25, 1` | 0 | 올린 적 없음 |
| `diag_placebo.py` | 환경변수 PLACEBO_BASE 입구를 불러 재시딩(진단) | loop/selfplay_filter.py:151(경로를 굳혀 씀), :23 | `2026-11-25 ~ 2026-11-26, 9` | 3 | 올린 적 없음 |
| `main.py` | ARMA + MARK | loop/referee.py:334-349, loop/backends.py:95(플랫폼이 읽는 main.py와 c_report.py가 같게 움직이는지 비교; 폴더 이름은 일반적) | - | 0 | 올린 적 없음 |
| `main_armA.py` | ARMA + MARK | 없음 | `2026-11-22 ~ 2026-11-22, 1` | 0 | 올린 적 없음 |
| `main_armC.py` | ARMC + MARK | 없음 | `2026-11-22 ~ deep-reads, 3` | 1 | 올린 적 없음 |
| `main_base.py` | SHIP (MARK 없음) | loop/selfplay_filter.py:7(사용 예 --base main_base.py) | `2026-11-21 ~ 2026-11-22, 4` | 5 | 올린 적 없음 |
| `main_ship3d.py` | SHIP3D | loop/selfplay_filter.py:7(사용 예 --cand main_ship3d.py), :84-86 | - | 0 | 올린 적 없음 |
| `main_ship3d_base20.py` | BASE20 + MARK = v20 설정 | 없음 | `2026-11-25 ~ 2026-11-26, 3` | 0 | 올린 적 없음 |
| `main_ship3d_fold.py` | SHIP3D + FOLD + MARK | 없음 | `2026-11-25 ~ 2026-11-25, 1` | 1 | 22 |
| `main_ship3d_fold20.py` | FOLD20 + MARK | 없음 | `2026-11-25 ~ 2026-11-25, 2` | 0 | 24 |
| `main_ship3d_hold.py` | SHIP3D + HOLD + MARK | 없음 | - | 1 | 16 |
| `main_ship3d_holdn.py` | SHIP3D + HOLDN + MARK = v20 | 없음 | - | 2 | 20 |
| `main_ship3d_mark.py` | SHIP3D + MARK = v15/v19 | 없음 | `2026-11-25 ~ 2026-11-25, 5` | 1 | 15 |
| `main_ship3d_r3shadow.py` | SHIP3D + RELAY_SHADOW + MARK | 없음 | - | 1 | 올린 적 없음 |
| `main_ship3d_relay.py` | SHIP3D + RELAY + MARK | 없음 | - | 1 | 올린 적 없음 |
| `main_ship3d_relay20.py` | RELAY20 + MARK | 없음 | `2026-11-25 ~ 2026-11-25, 2` | 0 | 25 |
| `main_ship3d_ring.py` | SHIP3D + RING + MARK | 없음 | - | 2 | 17/21 |
| `main_ship3d_ring20.py` | RING20 + MARK | 없음 | `2026-11-25 ~ 2026-11-25, 2` | 0 | 23 |
| `main_ship3d_risk.py` | SHIP3D + RISK + MARK | 없음 | `2026-11-25 ~ 2026-11-25, 1` | 1 | 18 |
| `main_ship3d_sentinel.py` | SHIP3D + SENTINEL + MARK | 없음 | `2026-11-25 ~ 2026-11-25, 1` | 0 | 올린 적 없음 |
| `main_ship3d_tasklog20.py` | TASKLOG20 + MARK(진단) | 없음 | `2026-11-26 ~ 2026-11-26, 1` | 1 | 올린 적 없음 |
| `ref_A.py` | ARMA(MARK 없음) | 없음 | `2026-11-22 ~ 2026-11-25, 5` | 1 | 올린 적 없음 |
| `ref_C.py` | ARMC(MARK 없음) | 없음 | `2026-11-22 ~ 2026-11-25, 5` | 1 | 올린 적 없음 |

읽는 법과 사실:
- 번호 15 이상으로 올라간 입구는 9개 파일, 11개 번호(15–25)다: `main_ship3d_mark`(15, 19), `main_ship3d_hold`(16), `main_ship3d_ring`(17, 21), `main_ship3d_risk`(18), `main_ship3d_holdn`(20), `main_ship3d_fold`(22), `main_ship3d_ring20`(23), `main_ship3d_fold20`(24), `main_ship3d_relay20`(25). 같은 파일 이름이 다른 코드로 두 번 올라간 것이 있다: `main_ship3d_mark`(v15 대 v19, HEAD e24130f 바탕 창)와 `main_ship3d_ring`(v17 옛 코드 대 v21 고친 코드, 14772d1+). **파일 이름만으로는 올라간 바이트를 가리지 못한다**(`ops/our_versions.json`의 번호 설명과 `experiments/2026-11-25-arg9-send/upload.md`의 해시가 가린다).
- 올린 적 없고 살아 있는 스크립트도 참조하지 않는 것: `main_ship3d_r3shadow`, `main_ship3d_relay`, `main_ship3d_sentinel`, `main_ship3d_tasklog20`, `main_ship3d_base20`(마지막은 `experiments/2026-11-25-build-b1e3fix/mkup.py:19`, `2026-11-26-build-stateslot/mkup.py:20`, `2026-11-25-presend10/mkup10.py:19`가 "바탕" 폴더의 입구로 쓴다), 옛 팔·기준 입구들(`main.py`, `main_armA`, `main_armC`, `main_base`, `c_log_*`, `c_report_*`, `ref_A`, `ref_C`).
- 올림 폴더를 만드는 `mkup*.py`는 **이름 접두어로** 뺀다: `diag_placebo.py`, `c_diag_*`, `ref_*`, `c_log*`, `c_report*`, `main_*`는 올림 폴더에서 빠지고, `main.py`는 고른 입구의 복사다(`experiments/2026-11-26-build-stateslot/mkup.py:19`). 그래서 입구 파일을 지우거나 이름을 바꿔도 올림 폴더는 달라지지 않는다. 다만 접두어 규칙이라, 새 입구 파일을 `main_*`/`c_*`/`ref_*` 밖의 이름으로 두면 올림 폴더에 섞여 들어간다.
- `bots/v15/main.py`는 `ARMA + MARK`(v14의 팔 A 올림 입구라고 주석에 적힘)이고, `bots/v15`에서는 한 번도 올라가지 않았다(서버 판 13·14는 `bots/v14`다). 따라서 `bots/v15/main.py`는 지금 올림 입구가 아니다.
- `ref_A.py`, `ref_C.py`, `c_*_armA/armC/base/first`는 `docs/architecture-v15.md:341`의 "같음 시험의 기준"(v14와 v15 동작이 같은지 비교)으로 만든 것이고, 그 시험을 한 폴더(`experiments/2026-11-22-*`)의 스크립트 말고는 부르는 곳이 없다.

## 4. 미정 상수 (`undecided`) 75개

일 지시와 `docs/decisions.md:1278`은 76이라고 적지만 `_p`/`_c`를 AST로 센 값은 **75**다(`_p` 71 + `_c` 4: `DL_CAP_METHOD`, `DL_CAP_UNIT`, `DL_CAP_IND`, `PRIO`). "76"은 `grep -c "UNDECIDED)"`가 `params.py:25`의 `STATUSES = (DEFAULT, SWITCH, UNDECIDED)`를 함께 센 값이다(재현: `grep -c "UNDECIDED)" bots/v15/params.py` → 76). 분석은 없다. 이름, 소유 묶음, 값, params.py 줄만 적는다.

| # | 이름 | 소유 | 값 | params.py 줄 |
|---|---|---|---|---|
| 1 | `cpu.soft_us` | run | `5000` | 106 |
| 2 | `DL_CAP_METHOD` | run | `25` | 149 |
| 3 | `DL_CAP_UNIT` | run | `100` | 153 |
| 4 | `DL_CAP_IND` | run | `100` | 157 |
| 5 | `bots.n_open` | dec_spawn | `4` | 191 |
| 6 | `bots.n_max` | dec_spawn | `6` | 195 |
| 7 | `bots.respawn` | dec_spawn | `True` | 198 |
| 8 | `bots.spawn_gap` | dec_spawn | `1` | 202 |
| 9 | `bots.reserve_ti` | dec_spawn | `10` | 205 |
| 10 | `bots.eco_n_max` | dec_spawn | `5` | 209 |
| 11 | `bots.eco_more_from` | dec_spawn | `12` | 212 |
| 12 | `bots.eco_n_open` | dec_spawn | `4` | 216 |
| 13 | `bots.cull_idle` | dec_pulse | `True` | 246 |
| 14 | `bots.idle_rounds` | dec_pulse | `6` | 250 |
| 15 | `eco_mode.pulse` | dec_pulse | `True` | 254 |
| 16 | `eco_mode.pulsers` | dec_pulse | `1` | 257 |
| 17 | `eco_mode.keep_ti` | dec_pulse | `0` | 260 |
| 18 | `eco_mode.start_slack` | dec_pulse | `-100` | 263 |
| 19 | `late.pulse_from` | dec_pulse | `700` | 266 |
| 20 | `late.pulse_keep_ti` | dec_pulse | `150` | 269 |
| 21 | `late.pulsers` | dec_pulse | `2` | 272 |
| 22 | `late.tiebreak_harvesters_at` | dec_tiebreak | `990` | 282 |
| 23 | `volt.harvesters` | dec_claim | `2` | 346 |
| 24 | `econ.assign_timeout` | dec_claim | `150` | 349 |
| 25 | `econ.build_order` | dec_claim | `"out"` | 353 |
| 26 | `econ.max_chain` | dec_claim | `40` | 357 |
| 27 | `econ.max_chain_far` | dec_claim | `12` | 360 |
| 28 | `volt.max_chain` | dec_claim | `60` | 364 |
| 29 | `econ.far_ore` | dec_claim | `"claim_only"` | 367 |
| 30 | `econ.claim_only_min_ti` | dec_claim | `300` | 370 |
| 31 | `rng.ties` | dec_claim | `True` | 374 |
| 32 | `econ.voltium` | world_board | `"harvest"` | 393 |
| 33 | `econ.claim_enemy_side` | world_board | `True` | 397 |
| 34 | `econ.ti_harvesters_early` | world_board | `3` | 402 |
| 35 | `econ.ti_harvesters_max` | world_board | `8` | 407 |
| 36 | `econ.expand_after_strike` | world_board | `True` | 412 |
| 37 | `posture.near_d` | dec_posture | `20` | 449 |
| 38 | `explore.grid` | dec_explore | `4` | 458 |
| 39 | `strike.squad` | dec_strike | `3` | 580 |
| 40 | `strike.guns` | dec_strike | `6` | 584 |
| 41 | `strike.depart_volt` | dec_strike | `60` | 588 |
| 42 | `strike.fire_volt` | dec_strike | `140` | 612 |
| 43 | `strike.fire_ti` | dec_strike | `420` | 615 |
| 44 | `strike.reinforce` | dec_strike | `True` | 618 |
| 45 | `strike.arrive_wait` | dec_strike | `60` | 621 |
| 46 | `strike.hold_max` | dec_strike | `8` | 624 |
| 47 | `strike.retry_gap` | dec_strike | `40` | 627 |
| 48 | `strike.home_keep` | dec_strike | `2` | 630 |
| 49 | `strike.reburst_shots` | dec_strike | `15` | 633 |
| 50 | `strike.rally_dist` | dec_strike | `7` | 682 |
| 51 | `defense.threat_r2` | dec_turret_answer | `18` | 706 |
| 52 | `defense.alarm_r2` | dec_turret_answer | `50` | 709 |
| 53 | `defense.alarm_hold` | dec_turret_answer | `20` | 712 |
| 54 | `defense.anti_turret` | dec_turret_answer | `"gunner"` | 716 |
| 55 | `defense.turret_r2` | dec_turret_answer | `50` | 719 |
| 56 | `defense.ammo_reserve` | dec_turret_answer | `24` | 722 |
| 57 | `defense.max_gunners` | dec_turret_answer | `2` | 725 |
| 58 | `defense.retire_gunner` | dec_turret_answer | `True` | 730 |
| 59 | `defense.heal_radius` | dec_core_heal | `8` | 761 |
| 60 | `c3.age` | act_move | `60` | 774 |
| 61 | `defense.spike_cost` | act_move | `8` | 778 |
| 62 | `defense.turret_line_cost` | act_move | `4` | 781 |
| 63 | `spike.home_r` | dec_spike_home | `4` | 817 |
| 64 | `spike.reach` | dec_spike_home | `12` | 820 |
| 65 | `spike.reserve` | dec_spike_home | `20` | 823 |
| 66 | `spike.guard_rounds` | dec_spike_home | `40` | 826 |
| 67 | `spike.forward_min` | dec_spike_forward | `2` | 839 |
| 68 | `spike.forward_per_builder` | dec_spike_forward | `3` | 842 |
| 69 | `spike.forward_gap` | dec_spike_forward | `10` | 845 |
| 70 | `spike.forward_nums` | dec_spike_forward | `2` | 848 |
| 71 | `sweep.on` | dec_sweep | `True` | 871 |
| 72 | `sweep.min_ti` | dec_sweep | `60` | 874 |
| 73 | `eco.generic_keep_ti` | book | `20` | 908 |
| 74 | `eco.generic_start_slack` | book | `0` | 911 |
| 75 | `PRIO` | world_rules | `{EntityType.CORE: 0, EntityType.SENTINEL: 1, EntityType.GUNNER: 1, EntityType.SPIKE: 2,...` | 991 |

## 5. 서로 맞지 않아 보이는 사실

1. **v20 입구 파일 이름.** 일 지시와 이 작업의 설명은 v20 폴더가 `main_ship3d_mark.py`로 만들어졌다고 한다. 기록은 `main_ship3d_holdn.py`다(`ops/our_versions.json` "20", `docs/verdict-arg9.md:90`, `experiments/2026-11-25-arg9-send/upload.md`의 표). mark는 v15와 v19다. 새 기준판의 "같음"을 어느 쪽에 대는지 정해야 한다. 현재 HEAD의 `main_ship3d_base20.py`는 v20과 같은 설정이지만 열 파일이 다른 코드다(`docs/build-b1e3fix-2026-11-25.md:13`).
2. **`chain.ring`의 판정 표가 한 문서 안에서 둘로 읽힌다.** `docs/verdict-arg9.md:14`("B1 넣음 … 기본값으로 켠다"), `:17`("다음 판은 SHIP3D + C1n + B1"), `:70`은 넣는다고 쓰고, 같은 문서 `:77`과 W1(`:81`)은 독립 검토가 "B1은 넣지 않음(다름)"으로 고쳤다고 쓴다. `docs/decisions.md:1283`과 v20(`entries.py`에 ring 없음)은 뒤쪽을 따른다. 표의 첫 줄이 고쳐지지 않았다.
3. **`chain.path`와 `strike.depart`는 상태 `default`인데 판정은 "스위치로 둠".** params.py:337 `chain.path`(상태: "default (bfs; risk is a switch until judged)"), params.py:609 `strike.depart`. 판정: A2 "스위치로 둠, 더 필요"(`docs/verdict-arg8.md:19`), E3 FOLD20 "스위치로 둠"(`docs/verdict-arg9b.md:11`, `docs/decisions.md:1344`). 스위치 수 35는 이 둘을 빼고 센 것이고, 정리 대상에 넣으면 37이다. `strike.depart`는 `fold` 길에 `gate.ahead`와 얽힌 `hb_ti`/`reads_eharv` 분기가 있다(`dec_strike.py:97-114`).
4. **판정이 "거둔다/뺌/반증"인데 코드와 상태는 그대로 `switch`.** `chain.avoid`(params.py:307 주석이 "a candidate to remove at the next switch cleanup"), `chain.duel_pay`, `turret.verify`(`docs/decisions.md:857`), `gate.reserve`(params.py:637 "refuted: a candidate to remove"), `salvo.reserve`, `salvo.first4`, `home.replace`(`docs/decisions.md:751-753`). 모두 서버에 올린 기록을 찾지 못했고(로컬 판정), "서버에서 빗나감"인 것은 없다. `gate.reserve`만 "refuted on the server"라고 주석에 쓰였지만 근거 `docs/decisions.md:699`는 v10 서버 판정 1회째 표의 "반증 조건이 섰다(엄격하게 읽어 한 번)"이다.
5. **읽는 모듈이 없는 스위치 4개가 `switch`로 올라 있다.** `open.launcher`, `open.home_spikes`, `mines.lay_home`, `mines.lay_lane`(`tools/params_lint.py` "-", params.py 주석 "NOT READ"). 값을 바꿔도 아무것도 달라지지 않으며, 대응하는 판정 문서도 없다(옛 설계 `docs/strategy-v2.md`의 의도만 있음).
6. **판정 없이 v20에 들어간 스위치 값.** `rng.seed` = "spawn", `rng.yield` = "tile"(`docs/verdict-arg9.md:91`: "씨는 따로 판정하지 않았다"; 해로움 짝 v20 대 v19는 둘 다 SHIP3D라 씨를 재지 못한다). `line.duel.in_vision` = "clocked", `line.duel.guard` = True도 판정이 이어지지 않았다: `docs/decisions.md:1076`은 "v14 논증은 이 셋을 놓고 고른다"고 했으나, `in_vision`·`guard`를 다룬 논증·판정 문서는 없다(`grep in_vision docs/*.md`에 판정 문장이 없음). "시야 안 결투를 아예 안 함" 팔은 서버에서 잰 적이 없다(`docs/decisions.md:1074`).
7. **수치의 어긋남: 일 지시와 `docs/decisions.md:1278`의 "미정 상수 76, 진입·진단 파일 30".** 실측은 미정 상수 75(4절), 입구·진단 파일 34(3절; `answer.py`·`run_dlog.py`까지 세어도 36). 스위치 35는 맞다.
8. **옛 이름이 가리키는 파일의 뜻이 바뀌었다.** `params.py:327`의 `chain.ring`, `:538`의 `line.hold` 주석은 `entries.RING`/`main_ship3d_ring.py`, `entries.HOLD`/`main_ship3d_hold.py`를 "off in SHIP3D"로 가리키지만, 고친 판은 `RING20`/`main_ship3d_ring20.py`이다. `main_ship3d.py`와 `main_ship3d_holdn.py`의 docstring은 "Not an upload entry until judged"라고 쓰는데, `main_ship3d_holdn.py`는 v20(활성)이다(`ops/our_versions.json` "20"; `docs/decisions.md:1279`). `bots/v15/main.py`의 주석은 "v14 upload entry (arm A)"인데 `bots/v15`의 main.py는 올린 적 없다.
9. **판정 문서가 가리키는 이름이 코드에서 다르게 쓰인다.** 판정은 "E3"·"B1"·"C1n"·"R3"·"A2"·"A4" 같은 가설 이름으로 쓰이고, 코드는 `strike.depart=fold`·`chain.ring`·`line.hold="chain"`·`line.relay`·`chain.path=risk`·`defense.sentinel_first`다(`entries.py:17-25`가 대응표). `gate.reserve2`, `spawn.safe`, `turret.hold`, `line.heal`, `line.rebuild`, `home.sense`는 서버 판정에서 쓰였으나 상태가 `default`라 이 장부 밖이다. 또 `docs/decisions.md:699`의 "gate.reserve"와 `:750`의 "gate.reserve2"가 서로 다른 키이므로 장부에서 헷갈리지 않게 볼 것.
10. **`ops/our_versions.json`의 설명이 입구 이름과 코드 둘 다를 담지 못한다.** "13": "bots/v14"(입구 미기재; 판 13을 팔 A로 읽는 것은 `docs/decisions.md:1080` "A(13)"), "14": "bots/v14 (main.py = main_armC.py)". 15 이상만 `bots/v15` 입구를 적는다. 이 파일의 `"active": null`은 "20 … ACTIVE from 2026-11-25 11:57 UTC"와 따로 적혀 있다(활성은 `ops/state.json`의 `expected_active`).

## 6. 재현

- 스위치 목록과 소유 묶음, 값, 줄: `params.py`의 `_g(...)`와 `_p(...)`를 AST로 읽음(`fcode`를 가져오지 않음).
- 읽는 모듈: `python3 -I tools/params_lint.py bots/v15`.
- 미정 상수: `status == UNDECIDED`인 `_p`·`_c` 호출(75).
- 입구 참조: `grep -rE "\\bNAME(\\.py)?\\b" ops loop tools experiments docs rules harness`(`ops/cache`, `*.jsonl`, 그림 제외). `main.py`는 `bots/v15/main\\.py`로만 찾음.
