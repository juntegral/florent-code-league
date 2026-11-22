# v15 코드 체계 설계의 독립 검토 (1회차 외부인 시점 + 2회차)

- 대상: `docs/architecture-v15.md`(커밋 9e40660). 대조한 코드: `bots/v14`. `git diff --stat c4ebcca HEAD -- bots/v14`가 비어 있으므로 설계의 줄 번호와 지금 코드의 줄 번호는 같다.
- 검토자는 설계 작성자의 추론을 받지 않았다. 목표, 저장소, 설계 문서만 읽었다. `/home/user/alext101/...`은 열지 않았다. 설계 2절의 Alex 커밋 서술은 설계의 글로만 인용한다.
- 바꾼 것: 이 파일 하나. 설계 문서와 봇 코드는 고치지 않았다.
- 잰 것은 모두 레포 밖 scratch에서 돌렸다. 스크립트와 출력은 부록에 그대로 둔다. 다시 돌릴 때는 부록의 스크립트를 쓴다.

## 요약 (살아남은 것, 중요한 순서)

1. **"스위치 하나 = 모듈 하나"는 이 표로 옮기면 서지 않는다(F1).** claim.contest는 제안된 모듈 10곳에서 읽힌다. posture.split은 8곳, gate.ahead는 5곳, line.duel2/3은 5곳이다. 통신 비트의 쓰기·읽기, 판 상태, 일 고르기가 그 스위치에 걸려 있기 때문이다. 설계가 본보기로 든 Alex의 `finish_heal`도 `fight.cc`와 `bank.cc` 두 곳을 건드린다(설계 2절 75줄). 그래서 `v15_lint`의 "모든 키를 읽는 모듈이 정확히 하나" 규칙은 처음부터 실패한다. 규칙을 "결정 모듈 하나 + 선언된 통신 칸"처럼 고쳐 적어야 한다.
2. **1단계 옮김 표가 층 규칙을 스스로 깬다(F2).** `respond`(dec_line_answer)는 `duel`/`corner`(dec_line_duel)를 부르고, `duel`/`corner`는 `release`/`_drop`(dec_line_answer)을 부른다. 둘이 서로를 부르는 고리다. `observe`·`self_sense`(world_home)는 `take`(dec)를, `HomeState.update`(world_home)는 `make_alerts`(dec)를 부른다. `make_alerts`는 `corner_spots`(다른 dec)를 부른다. `defend_v`는 `linedef._pay_ok`를, `strike.step`과 `raid_step`은 `hs.holders`를 부르는데, 둘 다 다른 dec 모듈의 함수다.
3. **라운드마다 같음을 보는 시험이 CPU 시간 가지에 흔들린다. 그런데 이것은 싸게 없앨 수 있다(F4).** 문턱의 반(2,500 µs)은 v14 자체가 이미 넘는다. 홀로 돌린 판에서 2,760과 2,858 µs가 나왔고, 두 판을 함께 돌린 판에서는 5,187 µs와 시간 끊김(20,806 µs)이 나왔다. 같음 시험은 두 봇 모두 `cpu.soft_us`를 0으로 둔 판과 10⁹로 둔 판으로 돌리면 결정적이 되고, 가지의 두 쪽을 모두 덮는다.
4. **차례(F10).** 결정적인 씨와 시간 가지 없애기(6단계)는 목표 3(따로 재기)의 본체다. 둘 다 옮김과 상관이 없다. 그리고 "1–3라운드 갈림의 원인은 난수"라는 가설은 아직 시험하지 않았다. v14 위에서 한 시간이면 확인할 수 있으니 옮김보다 앞에 둔다.
5. **옮김 스크립트의 명세가 실제 코드의 꼴을 다 담지 못한다(F3).** 다른 파일에서 `b.<메서드>()`를 부르는 곳이 72개, 메서드를 값으로 넘기는 곳이 4개(`key=self.key`)다. HomeState 메서드는 세 모듈로 흩어지는데 그 안의 `self`는 `b`가 아니다. Builder의 칸 15개는 `__init__` 밖에서 `hasattr`/`getattr`로 늦게 생긴다. 이 칸들을 Memory에 미리 두면 `defend.py:416`의 뜻이 바뀐다. 그래서 1단계 6–8시간은 낙관적이다.
6. 그 밖에 살아남은 것: oresund로 대본 길을 시험할 수 있다(F7). 1.3절과 4.4절의 "duel2 끔" 서술이 두 군데에서 틀렸다(F8). CPU 판정 문턱이 같은 코드의 흔들림보다 좁다(F5). 새 방법의 예산 검사가 다시 시간 가지를 만든다(F12). 헝가리안 자리가 갈아 끼울 수 있는 꼴이 아니다(F18). R-CPU-02를 검사하는 도구가 없다(F13). 씨의 id 의존 점검이 다 되지 않았다(F9). DL 한도의 셈이 맞지 않는다(F14). 상수 옮김이 빠졌다(F15). inari를 막는 일이 코드로 강제되지 않는다(F17).
7. **확인만 된 것.** 층을 더한 CPU 값은 무시할 만하다(F6: 잰 값으로 최악의 턴에 약 40 µs 이하). 씨 재료의 유일함도 선다(F9 앞부분).

---

## 1회차 (외부인 시점)

### F1. 스위치 하나가 모듈 하나에 들어가지 않는다 (물음 2)

**확인.** 스위치에서 파생된 값(`contest_on`, `split`/`near`/`posture_on`, `ahead_on`/`econ_ahead`/`hb_eharv`, `duel2`/`duel3`/`d3on`/`duel_alerted`/`duel_done`)을 쓰는 줄을 함수별로 모았다. 그 함수들을 3.3절 표의 목적지 모듈로 옮겨 셌다(부록 A3).

| 스위치 | 닿는 모듈 수 | 모듈 (근거 함수) |
|---|---|---|
| claim.contest | 10 | comms_builder(`read_comms` builder.py:241), comms_core(`process_reports` core_unit.py:484-495, `write_all` :1005), dec_chain_plan(`plan` builder.py:756-767), dec_ore_assign(`assign` core_unit.py:740, :756), dec_ore_contest, dec_ore_order(`key` :153), dec_task(`pick_task` builder.py:914, :936, `finish` :680), run_core(`turn` :1091), run_memory, world_board(`add_ore` :316) |
| posture.split (팔 C 묶음) | 8 | comms_builder(:239), comms_core(:988), dec_chain_plan(:857), dec_ore_contest(:210), dec_posture, dec_task(:936), run_core(:1087), run_memory |
| gate.ahead (팔 C 묶음) | 5 | comms_builder(`send_report` builder.py:289), comms_core(`process_reports` core_unit.py:457), dec_strike(strike.py:121), world_econ(`econ_ahead` :279), run_memory |
| line.duel2/duel3 | 5 | comms_core(`write_all` :1026), dec_line_answer(`make_alerts` homestate.py:496-504), dec_line_duel, world_home(`update` :292, `remote_report` :160/:174, `observe` linedef.py:166/:181), params(`switches`) |
| volt.first | 2 | dec_ore_order(`key0` :160), dec_posture(`posture_class` :186, 표지만) |

- 설계 4.1절의 해법(코어 쪽과 빌더 쪽 함수를 한 모듈에)은 line.duel의 world_home 몫은 풀 수 있다(4.4절이 그렇게 옮긴다). 그러나 통신 비트를 쓰고 읽는 일(comms_*), 판 칸(`seen`, `contest`), 일 고르기(dec_task)는 풀지 못한다. 그 세 자리는 스위치가 켜졌을 때만 다르게 돈다.
- 설계 2절 75줄이 본보기로 든 Alex의 `de94a7f6`(finish_heal)도 행동은 `fight.cc`, 거절은 `bank.cc`에 있다. 본보기부터 두 모듈이다.
- 그래서 `tools/v15_lint.py`의 "모든 키를 읽는 모듈이 정확히 하나다"(5절 264줄)와 "두 모듈이 같은 스위치를 읽으면 실패"(4.1절 183줄)는 v14의 스위치 다섯 가운데 넷에서 실패한다.

**제안.** 규칙을 지킬 수 있는 꼴로 다시 적는다. 예를 들면 다음과 같다.
- 스위치를 소유하는 결정 모듈은 하나다.
- 다른 모듈은 그 결정 모듈이 내보낸 질의(`dec_ore_contest.is_contested(e)`)나 선언된 통신 칸(`comms_layout`에 "이 칸은 claim.contest가 쓴다"고 적힌 칸)으로만 그 스위치에 닿는다.
- lint는 "params 키를 직접 읽는 모듈은 하나"를 본다.

이렇게 해도 바꿈 하나가 고치는 파일은 `params.py`, dec 하나, comms_layout(칸이 필요할 때)이다. 목표 1에 가깝다.

### F2. 옮김 표가 층 규칙(9절 위험 8)을 스스로 깬다 (물음 1, 2)

**확인.** `linedef.py` 안에서 함수끼리 부르는 관계를 AST로 뽑았다. 그것을 표의 목적지에 맞대었다(부록 A4).
- `respond`(A=dec_line_answer)는 `corner`, `_is_corner`, `duel`(D=dec_line_duel)을 부른다. `duel`과 `corner`(D)는 `release`, `_drop`(A)을 부르고, `_duel_pay`(D)는 `_pay_ok`(A)를 부른다. A와 D가 서로를 가져오는 고리다.
- `observe`(world_home)는 `take`(A)와 `duel3_sense`(D)를 부른다. `self_sense`(world_home)는 `take`(A)를 부른다. 이것은 world가 dec를 가져오는 것이다.
- `HomeState.update`(world_home)는 `self.make_alerts`(homestate.py:412, A)를 부른다. `make_alerts`는 `self.corner_spots`(:483, D)를 부른다.
- `defend.defend_v`(dec_turret_answer)는 `linedef._pay_ok`(defend.py:461, :549, A)를 부른다.
- `strike.step`(dec_strike, strike.py:191)과 `CoreUnit.raid_step`(dec_raid, core_unit.py:591)은 `hs.holders`(A)를 부른다.

`v15_lint`가 1단계 결과에 바로 실패하거나, 1단계에서는 lint를 끄게 된다. 어느 쪽이든 설계가 적은 차례(1단계 끝에 lint 0)와 맞지 않는다.

**제안.** 함께 쓰는 마디를 아래 층으로 내린다.
- `take`, `release`, `_drop`, `_pay_ok`, `holders`는 "알림 장부" 모형이므로 `world_home`이나 새 `world_alerts`에 둔다.
- `respond`가 `duel`을 고르는 분기는 사슬(run_)이나 dec_line_answer의 방법 표로 올린다.
- 또는 1단계 표에 "임시 허용 목록"을 적고, 2단계에 0으로 줄인다.

### F3. 옮김 스크립트의 명세가 코드의 꼴을 다 담지 못한다 (물음 1, 7)

3.4절은 바꾸는 꼴을 둘만 적는다: `self.`를 `b.`로, `self.g(...)`를 `<모듈>.g(b, ...)`로. 코드에는 그 밖의 꼴이 있다(부록 A5).
- (가) 다른 파일이 Builder 메서드를 `b.<메서드>(...)`로 부르는 곳이 72개다(defend 21, linedef 22, spikes 14, squad 15). 이것도 고쳐 써야 한다.
- (나) 메서드를 값으로 넘기는 곳이 4개다. `key=self.key`는 core_unit.py:726, :771, :992에 있고, `key=self.key0`는 :235에 있다. 부르는 꼴이 아니라서 3.4절의 규칙에 걸리지 않는다.
- (다) HomeState 메서드는 세 모듈로 간다. `make_alerts`, `_let_go`, `holders`, `pinned`는 dec_line_answer로, `corner_spots`는 dec_line_duel로 간다. 이 메서드들 안의 `self`는 `b`가 아니라 `hs`다. 부르는 쪽(`hs.holders(self)` core_unit.py:591, strike.py:191; `self.hs.pinned(self)` :1105)도 고쳐 써야 한다. StrikeCtl과 Squad를 클래스로 둘지 함수로 풀지도 적혀 있지 않다.
- (라) Builder의 칸 88개는 `__init__`에서 생긴다. 15개는 그 밖에서 늦게 생긴다: `ans`, `def_v`, `def_bad`, `def_jam`, `def_fails`, `def_target`, `def_vfails`, `fw`, `fw_look`, `fw_n`, `fw_next`, `fw_since`, `hc_next`, `pulse_len`, `ct`. 이것들은 `hasattr`/`getattr(b, "...", 기본값)`으로 읽힌다(defend.py:199, :239, :416; spikes.py:88, :111, :173, :181, :185, :230). 3.3절 표는 `__init__`의 칸들을 `run_memory.BuilderMemory`(칸마다 주석)로 옮긴다. 이 15개를 거기에 미리 두면 `hasattr(b, "ans")`가 처음부터 참이 된다. 그러면 defend.py:416-420의 첫 초기화가 건너뛰어지고 행동이 바뀐다.
- (마) `botcore.py:44`는 `hasattr(self.unit, "reset_soft")`로 예외 뒤의 되돌림을 찾는다. `reset_soft`가 모듈 함수가 되면 이 검사는 조용히 거짓이 된다. 예외 없는 판에서는 같아서 같음 시험이 잡지 못한다.

표의 기계 확인("표에 없는 함수가 있으면 멈춘다")은 함수가 어디로 가는지만 본다. 위의 (가)–(마)는 보지 못한다. (마)는 같음 시험도 보지 못한다.

### F4. 라운드마다 같음 시험이 CPU 시간 가지로 흔들린다. 싸게 막을 길이 있다 (물음 4)

**확인.**
- 시간 가지의 자리 여덟 곳은 설계 1.5절의 목록과 같다(`grep -n "get_cpu_time_elapsed() >"` 출력, 부록 A6). 빠진 자리는 없다. 문턱은 5,000 µs가 셋, 2,500 µs가 다섯이다.
- v14 자체가 이미 2,500 µs 문턱에 닿는다.
  - 홀로 돌린 판의 턴 최대가 2,760, 2,529, 2,858, 2,507 µs다(`experiments/2026-11-22-v14-local/cpu_rerun.txt` 2, 6, 22, 26줄).
  - 두 판을 함께 돌린 판에서는 5,187 µs(`experiments/2026-11-22-v14-marks/identity.txt`, c_log seat B spike_raider dovre)와 20,806 µs의 시간 끊김(cpu_rerun.py docstring, "two games at a time")이 나왔다.
  - 턴 최대는 가지를 보는 자리의 지난 시간보다 크거나 같다. 그래서 가지가 실제로 몇 번 갈렸는지는 이것으로 알 수 없다(미확인). 다만 문턱이 v14의 실제 범위 안에 있다는 것은 선다.
- 앞선 v14 같음 시험(`i_identity.txt`, 216판 "SAME")은 결과 JSON만 견주었다. 라운드 단위(`fidelity`)로 같았다는 기록은 없다.

**제안(싸고 결정적).** 같음 시험의 두 봇(v14와 v15) 모두에 `cpu.soft_us`를 덮어쓴다. 키가 이미 있다(config.py:69).
- 값 10⁹: 가지가 결코 서지 않는다. 비싼 길만 돈다.
- 값 0: 가지가 늘 선다. 싼 길만 돈다.

두 값 모두 기계 부하와 상관이 없다. 그러니 `first_divergence`가 None이 아니면 곧 논리의 차이다. 두 값을 함께 쓰면 8개 가지의 두 쪽을 모두 덮는다. 기본값(5,000)으로 돌리는 판은 CPU 판정에만 쓴다.
- 대가: 시험용 진입점이 v14 쪽에도 있어야 한다. `bots/v14`를 고치기 싫으면 scratch 사본을 쓴다.
- 이 덮어쓰기에서 `--tle 10`의 시간 끊김(R-CPU-01)이 남는다. 10⁹ 판은 가지가 없어 턴이 길어질 수 있다(미측정). 그래서 그 판은 `--tle`를 끄고 돌린다. `--tle` 0이 기본이다(`docs/florent-docs.md:611`).

### F5. 1단계 CPU 판정의 문턱이 같은 코드의 흔들림보다 좁다 (물음 5)

**확인.** 같은 봇, 같은 판, 홀로 세 번 돌린 결과다. 턴 최대가 1,853–2,760 µs(폭 907 µs)이고, c_report_base는 1,803–2,429 µs다(cpu_rerun.txt 2-12줄). 두 판을 함께 돌리면 같은 판의 표지 켠 쪽과 켜지 않은 쪽이 1,382 대 758, 5,187 대 1,407로 갈린다(v14-marks/identity.txt).

설계의 판정 "최대 ≤ v14 최대 + 500 µs"(8절 354줄)는 옮김과 무관하게 흔들림만으로 자주 떨어진다(추론, 위 폭에서).

**제안.** CPU 판정은 결정적인 대리량으로 한다. 예: 한 턴에 부른 봇 쪽 Python 함수의 수(`sys.setprofile`로 셈, 부록 A2). v14와 v15의 비를 보고, 벽시계 시간은 평균만 본다. 또는 홀로 N번 되풀이한 중앙값을 견준다.

### F6. 층을 더한 CPU 값 (물음 5): 확인, 설계와 같음

**잰 것(부록 A1, A2; Python 3.13.18, scratch).**
- 호출 한 번의 비용(lambda 포함)은 메서드 `self.g()`가 63.8 ns, 모듈 함수 `mod.g(b)`가 73.5 ns다. 턴마다 `METHODS[P[k]]`를 찾으면 91.5 ns, `bind`로 묶어 둔 함수는 68.0 ns다. 의도 튜플을 더하면 83.9 ns, DL 플래그를 먼저 보면 84.2 ns다.
- 턴 하나에 부르는 봇 쪽 함수의 수: v14 SHIP3 대 spike_raider, dovre, seed 1, 1000라운드 판에서 빌더 턴 평균 93–197, 최대 1,361이다. 코어는 평균 215, 최대 353이다. 포탑은 12다.
- 셈: 모든 호출이 모듈 함수로 바뀌어 10 ns씩 늘면 최악의 턴에 약 14 µs가 는다. 모든 호출이 턴마다 사전을 찾는 꼴(+28 ns)이 되어도 약 38 µs다. 10 ms의 0.4% 아래다. 설계 9절 위험 1의 결론(작다)이 맞다.
- 무거운 반복(`nav.chain_bfs`, `MapMem.nbrs`)은 이미 모듈 함수이거나 그대로 둘 클래스다. 옮김의 영향을 받지 않는다.

### F7. 대본 길은 oresund로 시험할 수 있다. 함수 단위로 덮음도 재야 한다 (물음 4)

**확인.**
- `eco_script_data.PLANS`에는 계획이 둘이다. (44, 24, core (2, 11), pit (19, 6))은 inari 크기이고, (30, 20, core (3, 9), pit (13, 4))는 oresund 크기다. `eco_sched_data.SCHED`의 `name`은 'oresund'다(부록 A7).
- `maps/oresund.map26`이 있다. 이 맵은 봉인 맵(sognefjord, aland, andoya, gotland, varanger)에도 판정 맵(lofoten, samso, inari)에도 들지 않는다.
- 설계 8절 355줄은 "대본 길(oresund, inari에만 맞음)은 위 맵에서 돌지 않는다"고 하고 diff 논증으로 대신한다.

**제안.** G1과 G3에 oresund를 더한다. 그러면 `book_eco_script`, `book_eco_sched`, `check_script`, `sched_spawn`, `sched_turn`, `v4eco`를 실제로 돌린다. inari의 계획은 같은 코드에 데이터만 다르므로 diff 논증으로 남긴다.

**더할 것.** 판의 수보다 덮음이 문제다. 같음 격자에서 v14의 281개 함수 가운데 한 번도 돌지 않은 함수의 목록을 남긴다(부록 A2의 setprofile 꼴에 함수 이름을 모으면 된다). 꺼진 기능(launcher, mines.lay)과 1000라운드 끝 근처의 길(`late.tiebreak_harvesters_at` 990, `late.pulse_from` 700)이 덮였는지가 이 목록으로 보인다. 1,200판이 넉넉한지 모자란지는 이 목록이 정한다. 판 수 자체로는 정할 수 없다.

### F8. 1.3절과 4.4절의 "duel2 끔" 서술이 두 군데에서 틀렸다 (물음 8, 설계 11절 첫 물음)

**확인.** SHIP3에서 duel2만 끈 상태(`bots/v13/c_log_noduel2.py:7`)를 따라갔다. v13과 v14의 해당 줄은 같다(v13 linedef.py:165, homestate.py:292, :496).
- 맞는 것.
  - `hc["duel"]`은 duel3 하나로도 참이다(homestate.py:38).
  - 시야 안 표적에서는 `duel2 = hc["duel2"] or d3 or cn`이 거짓이다(linedef.py:561, :567). 그래서 n_e 제한, 시계, 가시당 한 번이 돌지 않는다.
- 틀린 것 하나: 빌더 쪽이 순수한 v10이 아니다. `observe`의 지킴(guard)은 `(hc["duel2"] or hc["duel3"])`에 걸려 있다(linedef.py:166). 그래서 duel3가 켜진 한, 시야 안 대결에서도 가시를 놓은 빌더는 다른 알림을 받지 않고 그 대결에 남는다. 이것은 duel2의 걸음(5.4 항목 2–3)이다.
- 틀린 것 둘: 코어 쪽 "거절하면 그 판 내내 끝"은 시야 안 표적에 걸리지 않는다. 그 규칙은 `(x, y) in self.duel_alerted`를 요구한다(homestate.py:174). 시야 안 가시가 `duel_alerted`에 드는 것은 `self.duel2`일 때뿐이다(:496-497). duel2를 끄면 `duel_alerted`에는 시야 밖 d3 표적만 든다(:502). 설계 4.4절 표 둘째 줄의 "단 코어 쪽 거절은 시야 안에도 걸림"은 거꾸로다. 1.3절 37줄 "코어 쪽은 duel3의 장부"는 시야 밖에만 맞다.
- 그래서 진단의 "duel2 끈 가지"는 v10 규칙에 duel2의 지킴 걸음을 더한 것이고, 시야 안 표적에 판 내내 끝이 없는 섞인 상태다. 위약 판정을 다시 읽는 v14 논증이 기댈 서술은 이것이다.

**제안.** 1.3절과 4.4절 표를 고친다. `clocked`와 `v10`의 경계에 "지킴(guard)"을 따로 걸음으로 세운다. 그러면 `in_vision=v10`이 v10 그대로인지, v10에 지킴을 더한 것인지를 따로 고를 수 있다.

### F9. 씨: 재료의 유일함과 상대 무관은 선다. 다만 id 의존 점검이 다 되지 않았다 (물음 3)

- **유일함: 선다.** 코어의 `spawn`은 턴에 한 번 불린다. 생성 칸은 한 유닛만 설 수 있다. 그래서 같은 라운드에 둘이 태어나도(대본 길 `sched_spawn`, core_unit.py:1056-1068) (r0, x0, y0)는 다르다. 칸 하나에 유닛 하나라는 것은 추론이다. 장부 id는 찾지 않았다.
- **상대·판 seed와 무관: 필요한 뜻으로는 선다.** 생성 칸은 `can_spawn`(적 유닛이 막음)과 spawn.safe의 `reach`(보이는 적 가시, core_unit.py:841-850; SHIP3에 spawn.safe가 켜져 있음, entries.py SHIP)에 달려 있다. r0도 재고에 달려 있다. 그래서 씨는 상대의 수에 기댄다. 그러나 이 값들은 판의 상태로만 들어온다. 판의 상태는 두 판이 처음 갈리기 전까지 같다. 설계 6절의 논증과 같다. id는 판 seed와 상대의 생성 차례로 바뀐다(R-CORE-08). 그러니 id보다 낫다.
- **빠진 것: id 차례에 기대는 반복.**
  - `HomeState.known`은 id를 키로 하는 사전이고, `prev_ids - seen`은 id 집합이다(homestate.py:90-91, :247-258, :304). 이것들은 엔진 목록의 차례나 int 해시 차례로 돈다. 내가 따라간 쓰임(`lost`의 갱신 :314, :357-360; `mysp`의 any() :293)은 차례에 무관했다. 그러나 설계는 이 목록 자체를 점검하지 않았다.
  - `get_nearby_units`/`get_nearby_buildings`가 어떤 차례로 돌려주는지는 문서와 장부에 없다(미확인). 엔진은 컴파일된 `.so`다.
- **씨 시험 (가)의 빈틈.** 시험은 위협 봇 다섯을 "난수도 id도 쓰지 않음"으로 고른다(8절 358줄). 나는 `grep -nE 'random|get_id'`를 다섯 파일에 돌렸고, 실제로 아무것도 나오지 않았다. 그러나 이 봇들도 `get_nearby_*`의 첫 항목을 쓴다(예: spike_raider.py:86, :175). 엔진 목록이 id 차례면 상대 쪽이 seed로 갈린다(미확인).
  - 설계의 대조(v14가 seed끼리 갈려야 함)는 시험이 갈림을 볼 수 있는지만 본다. 상대가 seed와 무관한지는 보지 않는다.
  - 더할 대조: 위협 봇 대 위협 봇을 seed 1과 2로 돌려 리플레이가 같은지 본다. 같지 않으면 그 상대로는 (가)를 읽을 수 없다.
- **PYTHONHASHSEED (나):** 봇 코드에는 문자열 집합을 반복하는 곳이 있을 수 있다. 그래서 이 시험은 맞다. 다만 F14의 확인대로 유닛마다 따로 돈다면, 프로세스마다 hash 씨가 다르게 정해질 수도 있다(미확인).

### F10. 차례: 씨와 시간 가지가 목표 3의 본체다. 둘 다 옮김과 상관이 없다 (물음 7)

- 목표 3(스위치를 따로 잼)이 기대는 것은 서버 짝이 "켜지기 전까지 같다"는 것이다(`docs/change-process.md:65`). 그것을 깨는 원인 후보는 셋이다.
  - (가) id로 심은 난수(builder.py:25)
  - (나) id로 정하는 양보(builder.py:476)
  - (다) CPU 시간 가지(1.5절)
- 셋 모두 v14에서 몇 줄로 고칠 수 있다. 옮김(1–2단계)이 고치는 것은 셋 가운데 없다.
- "v11/v13 짝이 1–3라운드에 갈린 원인은 난수"는 아직 가설이다(change-process.md:65 "원인은 아직 모른다", 설계 1.4절 "추론"). 이것이 틀리면 3단계는 목표 3을 이루지 못한다. 시험은 싸다.
  - v14 main_base를 seed-무관 상대(F9의 대조를 통과한 것)와 seed 1과 2로 돌린다. 우리 쪽 첫 갈림의 라운드를 본다.
  - 씨만 고친 v14 사본으로 같은 일을 한다.
  - 판 수는 수십이고 벽시계로 한 시간 안이다. 판 하나가 174라운드에 2.3 s였다(부록 A8). 1000라운드 판은 재지 않았다.
- 6단계(작업량 예산)를 3단계 앞이나 같은 때에 둘지는 설계 11절이 이미 묻는다. F4의 자료(문턱이 실제 범위 안)로 보면 서버 짝에서도 갈림의 후보다. 목표 3을 위해서는 3단계와 6단계를 함께 두는 것이 맞다(추론). 서버 기계의 시간 분포는 모른다.

**제안 차례.** (0′) v14에서 가설 시험 → (3′) v14에서 씨와 양보 고침, 그리고 6단계의 작업량 예산 → 서버 짝 하나로 "켜지기 전 같음" 확인 → 옮김(1–2단계)은 그 뒤나 그와 나란히.

### F11. 더 싼 길과 시간 (물음 7)

- 셈한 시간은 다음과 같다. 0단계 2–3 h, 1단계 6–8 h와 판 시간, 2단계 4–5 h, 3단계 1–2 h, 4단계 2 h, 5단계 1 h. 합은 16–21 h의 짓기에 판 시간이 붙는다. 여기에 단계마다 독립 검토가 붙는다(CLAUDE.md "모든 논증에 독립 검토").
- 동결까지 12일 남았다. 속도는 "느리게"(3시간 주기)이고, 에이전트는 둘까지이며 대회 일(v14 판정, 새 후보)과 그 자리를 나눠 쓴다. 그리고 F3 때문에 1단계는 더 길어질 쪽이다(추론).
- 1–2단계는 행동이 같으므로 동결 전 레이팅에 직접 주는 것이 없다. 값은 그 뒤의 바꿈이 싸지는 데 있다.
- **같은 세 목표를 더 싸게 이루는 길(교살 꼴).**
  - (가) `params.py`를 먼저 짓고 `as_cfg()`로 옛 cfg를 만든다. 모든 스위치를 한 곳에서 문서와 함께 정의하므로 목표 1의 "정의"를 이룬다. 행동은 같고, 시험은 사전 같음 하나다.
  - (나) 새 알고리즘(헝가리안, 짧은 싸움 모의, 회수 식)은 처음부터 `dec_*.py` 새 파일로 짓는다. 지금 사슬의 한 자리에서 부른다. 이것이 목표 2다.
  - (다) 손대는 결정만 그때 옮긴다(4단계의 line.duel 가르기가 첫 손님). 이것이 목표 1의 "고칠 때 한 곳"이다.
  - (라) 목표 3은 F10의 v14 고침으로 이룬다.
  - (마) 전체 옮김은 동결 뒤에, 또는 MIT용 scaffold 재료로 한다. scaffold의 무게는 사용자와 정한다는 규칙(CLAUDE.md "목표와 순서")에 걸린다.
- 이 길에서는 1단계의 1,200판 시험 대신, 바꾸는 모듈마다 작은 같음 시험(F4의 0/10⁹ 판)을 한다.

### F12. 새 방법의 예산 검사가 시간 가지를 다시 만든다 (물음 5, 8)

7절의 `run_budget.room(ct, COST_US[name])`은 "지난 시간 + 비용 > soft_us"로 FALLBACK을 고른다(320-323줄). 이것은 1.5절의 시간 가지와 같은 꼴이다. 6단계가 없애려는 흔들림을 새 방법마다 하나씩 더하는 것이다. 목표 3(따로 재기)과 F4의 같음 시험을 둘 다 흔든다. 새 방법의 예산은 처음부터 셀 수 있는 작업량(펼친 칸 수, 후보 수 × 라운드)으로 정하고, 시간은 8 ms 비상 멈춤으로만 둔다. 6단계 꼴이다.

### F13. R-CPU-02를 보는 검사가 없다 (물음 6)

- 장부의 R-CPU-02는 이렇다: 검사기가 `finally`, 맨 `except`, `except BaseException`을 쓰는 모든 .py를 거부한다(engine partly; 서버 올림 검사는 탐침하지 않음).
- `tools/upload_lint.py`는 이 셋을 보지 않는다(`grep -n "finally\|BaseException\|ExceptHandler" tools/upload_lint.py` 출력 없음). 지금 v14에는 그런 구문이 없다(같은 grep을 bots/v14에 돌려도 출력 없음).
- 1단계 통과 조건의 "업로드 검사 0건"은 이것을 덮지 못한다. 스크립트가 코드를 만들고 `run_budget` 같은 새 코드가 들어오므로 `v15_lint`나 `upload_lint`에 이 셋을 더한다. 비용은 몇 줄이다.
- `class Player` 글자 조건은 `upload_lint.py:74-79`(`_has_player`: 모듈 단계의 ClassDef)가 본다. 설계 9절 위험 4와 같다.
- 폴더: 규칙 문서는 두 곳에서 평평한 꼴만 말한다. "Every `.py` file in the folder can be imported from `main.py` by its name"(`docs/florent-docs.md:531`)과 "Auxiliary modules may be imported from other files in the same zip"(:1678)이다. 하위 폴더 패키지는 어디에도 없다. 설계 3.2절의 보수적인 판단(앞붙이)이 맞다. :531이 :1678보다 직접적인 근거이니 함께 적는 것이 낫다.

### F14. 모듈 전역의 전제와 DL 한도의 셈 (물음 6, 8)

- 설계 9절 위험 6: "한 프로세스의 유닛들이 모듈 전역을 함께 쓴다".
- 로컬 확인: scratch 사본의 `main_prof.py`는 모듈 전역 사전 `_C`에 유닛 종류마다 셈을 쌓는다. 1000라운드 판에서 id마다 찍힌 사전에는 종류가 하나씩만 있었다(id 1은 `{'core': …}`뿐, 빌더 id는 `{'builder': …}`뿐, 부록 A2 출력). 유닛들이 전역을 함께 썼다면 한 사전에 core, builder, turret이 섞였을 것이다. 그래서 로컬 엔진에서는 유닛마다 모듈 전역이 따로다. 서버는 미확인이다.
- 결과.
  - (가) 위험 6의 lint(가변 전역 금지)는 서버가 다를 때를 위한 대비로는 여전히 싸고 좋다. 다만 전제는 "로컬은 유닛마다 따로, 서버 미확인"으로 고친다. 장부에 탐침 한 줄을 더할 거리다.
  - (나) 4.2절의 한도 "(결정, 방법)마다 25줄, 프로세스마다 150줄"은 유닛마다의 한도가 된다. 유닛이 10개면 한 판에 1,500줄까지 나온다. 근거로 든 해독기의 한도 `STDOUT_CAP = 200`(`tools/replay/decode.py:187`, "bot_output stdout texts kept as events")은 판 하나에 걸리는 것으로 읽힌다(추론). 그래서 한도의 셈이 맞지 않고, 뒤의 DL 줄이 해독에서 잘릴 수 있다. 지금의 `mark._N`(mark.py:8)도 같은 꼴이다.

### F15. 모듈 단계의 상수가 옮김 표에 없다 (물음 1)

`def`를 기준으로 보면 281개가 모두 표에 있다. 줄 번호와 이름도 모두 맞다(부록 A3; 표에 없는 것은 클래스 껍데기, `make_player` 안의 Player 메서드, "전부"로 옮기는 파일 안의 것뿐). 그러나 모듈 단계 상수는 표에 없다.
- `answer.py:20-26`(MAX_HP, GUN_DMG, SPIKE_DMG, SPIKE_RELOAD, MAX_SPIKES, HEALERS_NO_GUN, D4). 표는 `answer.py:29-42`만 적는다.
- `homestate.py:28-31`(CORE_VIS_R2, STACK, LINE). 표는 `:23-27`을 적는데, 상수는 25–31줄이다.
- `linedef.py:37-38`(LINEK, STORE_LAG), `spikes.py:17`(CHAIN), `squad.py:10`(D8; 위험 8에만 나옴), `strike.py:27-28`(BUILDER_SCALE_TI, HARV_OUT), `turret.py:11`(PRIO), `mark.py:7-8`(CAP, _N).

`v15_move.py`의 멈춤 조건이 함수만 보면 이것들은 조용히 빠진다(이름 오류는 첫 호출 때 예외가 된다). 멈춤 조건에 모듈 단계 대입을 더한다.

### F16. 둘레의 작은 것 (물음 4, 8)

- (가) 같음 격자에 inari를 쓰지 않는다는 결정(8절 332줄)은 맞다. 설계 어디에도 inari를 돌리는 줄은 없다. 그러나 다시 쓸 `rungames.py`(v14 사본)에는 `RG_VERDICT_OK=inari`로 inari를 여는 길이 있다(rungames.py docstring; `record.json` "inari only in the identity grid"). v15 사본에서는 이 길을 지워 코드로 막는다. (F17)
- (나) `bots/v15/MOVE.json`이 올림 폴더 안에 생긴다(3.4절). 해는 없다. 파일 수 한도 500과 금지 이름 검사(.py만 봄)에 걸리지 않는다. (F19)
- (다) 1단계 같음 조건 "V3 보고 줄은 시간 칸을 뺀 stats"는 맞다. 다만 `stats` 안에도 시간 칸이 있다. `hs.stats["max_us"]`(core_unit.py:1099-1103)이다. 빼는 목록에 이 칸을 적는다. (F20)

### F18. 헝가리안 자리는 갈아 끼울 수 있는 꼴이 아니다 (물음 2, 새 알고리즘 자리)

`assign`(core_unit.py:699-765)의 탐욕 고르기는 안쪽 반복(:744-751)뿐이다. 바깥 반복에는 다른 스위치의 규칙이 차례에 기대는 꼴로 섞여 있다.
- 이웃 광석 기다림: 앞서 배정한 `claimed`에 기댄다(:737-739).
- claim.contest의 면제(:739)와 잠금(:756-760).
- salvo.reserve의 누적 예산 `spent`: 광석 차례대로 쌓인다(:740-746).
- 대본의 `owners`(:700-701).

동시 배정(헝가리안)에서는 "차례대로 쌓이는 예산"과 "앞 배정에 기대는 기다림"의 뜻이 정해지지 않는다. 그래서 이 자리는 METHODS에 함수 하나를 더해서 될 일이 아니다. 먼저 "자격 거르기(걸음)"와 "짝짓기(방법)"를 가르고, 동시 배정에서 그 둘을 어떻게 읽을지를 3단계 논증이 정해야 한다. salvo.reserve는 `spawn`(:819)에서도 읽히므로 F1에도 해당한다.

---

## 2회차 (반박의 반박)

| 번호 | 과한가? | 대안에 같은 결함이 있나? | 고치는 비용 대 이득 | 판정 |
|---|---|---|---|---|
| F1 | 아니다. 다섯 스위치 가운데 넷에서 셌다. 다만 run_memory의 칸 초기화는 스위치를 "읽는" 것이 아니라 칸을 만드는 것이라 셈에서 빼도 된다. 빼도 claim.contest 9, posture 7, gate.ahead 4다 | "결정 모듈 + 선언된 통신 칸" 규칙도 claim.contest의 dec_task·world_board 몫은 질의 함수로 돌려야 한다. 질의 하나가 호출 하나를 더하는데, F6의 값으로 무시할 만하다 | 규칙 글 몇 줄과 lint의 고침. 이득은 목표 1의 실제 뜻이 서는 것 | **살림** |
| F2 | 아니다. 모두 실제 호출이다(줄 번호 있음). Python의 순환 import는 함수 안에서 늦게 부르면 돌기는 한다. 그래서 "깨짐"이 아니라 "lint 실패, 그리고 층 뜻의 위반"이다 | 임시 허용 목록도 결국 2단계에서 같은 일을 해야 한다. 아래 층으로 내리는 쪽이 한 번에 끝난다 | 표 몇 줄. 이득은 1단계 끝에 lint 0을 지키는 것 | **살림** |
| F3 | (가)–(다)는 스크립트가 다룰 수 있는 기계적인 일이라 크기의 문제다. (라)는 실제로 행동을 바꾸는 함정이다. 다만 같음 시험이 defend_v 길을 돌면 잡힌다. (마)는 같음 시험이 못 잡는다 | 손 옮김에도 같은 함정이 있다 | 명세에 꼴 다섯을 적는 것. 이득은 1단계 시간 셈이 현실에 가까워지고, (라)·(마)의 조용한 바뀜을 막는 것 | **살림**(F16 (라)의 내용을 여기로 합침) |
| F4 | 가지가 실제로 갈린 턴의 수는 재지 않았다(미확인). 그러나 문턱이 v14의 실제 범위 안에 있는 것은 잰 값이다 | soft_us 0/10⁹ 판은 "기본값에서의 같음"을 직접 보지 않는다. 그러나 기본값 판은 원래 결정적이지 않아 같음을 볼 수 없다 | 진입점 두 줄. 이득은 차이가 나면 곧 논리의 차이로 읽히는 것 | **살림** |
| F5 | 흔들림 폭은 실측이다. 설계도 이 문턱을 "근거 없는 안전값"이라 적었다. 다만 넘으면 "원인을 찾는다"이지 "멈춘다"가 아니니 피해는 시간이다 | 함수 수 대리량은 C 쪽(엔진 호출) 비용을 보지 않는다. 그러나 옮김은 엔진 호출을 바꾸지 않는다 | 작음 | **살림**(가볍게) |
| F6 | 결함이 아니라 확인이다 | — | — | **확인으로 둠**(고칠 것 없음) |
| F7 | 아니다. oresund는 금지 목록 밖이고 계획 둘 가운데 하나다. 덮음 목록은 1,200판의 값을 정하는 유일한 근거다 | oresund 판도 inari 계획 데이터는 덮지 못한다. 설계의 diff 논증을 inari 데이터에만 남기면 된다 | 맵 하나 더함, setprofile 이름 모음 | **살림** |
| F8 | 아니다. 줄을 따라 확인했다. 결과(승률)를 바꾸는 크기인지는 모른다(미확인). 다만 v14 논증이 이 서술에 기대어 위약 판정을 다시 읽는다 | — | 설계 글 두 곳. 이득은 판정의 오독을 다시 만들지 않는 것 | **살림** |
| F9 | 유일함과 상대 무관은 설계가 맞았다. 빈틈은 "점검의 범위"와 "시험 상대의 seed 무관"이다. 엔진 목록 차례는 미확인이라 결론을 바꾸지 않는다. 대조 하나만 더하라는 것이다 | — | 판 수십 | **살림**(대조 하나 더함으로 좁힘) |
| F10 | 가설이 맞을 수도 있다. 그래도 1시간짜리 확인으로 3단계의 값을 미리 안다. 옮김과 나란히 할 수 있어 늦어지지 않는다 | v14에서 씨를 고치면 v14의 행동이 바뀐다. 그것은 서버에 올리기 전에 논증과 관문을 거쳐야 한다. 설계의 3단계도 같으니 비용은 같다 | 작음. 이득은 목표 3이 옮김을 기다리지 않는 것 | **살림** |
| F11 | 사용자가 이 체계를 바랐으니 "하지 말라"는 과하다. 그래서 "교살 꼴로 나눠서, 손대는 것부터"로 좁힌다. 시간 셈은 추론이다 | 교살 꼴은 두 꼴이 한동안 섞인다(옛 cfg와 새 params). `as_cfg`가 그 다리다. 설계 1단계도 `as_cfg`를 쓰니 같은 비용이다 | 계획을 다시 적는 것. 이득은 동결 전 에이전트 시간 | **살림**(권고로) |
| F12 | 아니다. 같은 꼴의 시간 가지다 | 작업량 예산은 문턱 값의 근거가 없다(undecided). 시간 문턱도 근거가 없으니 같다 | 작음 | **살림** |
| F13 | R-CPU-02는 partly이고 서버는 탐침하지 않았다. 그래도 보수적으로 읽는다(CLAUDE.md "엄격") | — | 몇 줄 | **살림** |
| F14 | 로컬 한 판의 관측이다. 서버는 미확인이다. lint 자체를 빼자는 것이 아니다 | — | 한도 셈 고침, 장부 탐침 한 줄 | **살림**(전제 고침과 DL 한도만) |
| F15 | 이름 오류는 같음 시험에서 예외로 바로 드러난다. 그래서 조용한 행동 바뀜은 아니다. 다만 시험 시간을 낭비한다 | — | 스크립트 몇 줄 | **살림**(낮음) |
| F17 (F16 가) | 설계는 글로 막았다. 코드에 열린 길이 남는다 | — | 한 줄 | **살림**(낮음) |
| F19 (F16 나) | 해가 없다 | — | 이득 없음 | **버림** |
| F20 (F16 다) | 설계의 "시간 칸을 뺀"이 이미 이것을 뜻한다고 읽을 수 있다. 목록에 적는 것은 구현 세부다 | — | — | **버림**(구현 세부) |
| F18 | 아니다. 헝가리안은 설계가 이름을 붙인 첫 자리다. 다만 이것은 3단계 논증의 일이라 설계가 "꽂는 자리만 정한다"(7절)고 미뤄 둔 것과 맞다. 그래서 고칠 것은 "자격 거르기와 짝짓기의 가름을 모듈 틀에 적는다" 정도다 | — | 글 몇 줄 | **살림**(좁혀서) |
| 언어(미검증) | MIT Battlecode가 Python 꼴의 코드를 옮겨 쓸 수 있는가는 확인하지 않았다 | — | — | **버림**(확인 못 함, 근거로 쓰지 않음) |

**멈춤.** 3회차에서 결론을 바꿀 반박은 더 나오지 않았다. 남은 것은 lint 허용 목록의 꼴, soft_us 덮어쓰기의 진입점 이름, 덮음 목록의 형식 같은 구현 세부다.

**바뀐 결론(검토자 쪽).** "1단계 통째 옮김 → 시험"이 먼저인 차례를 다음 차례로 바꾸기를 권한다. v14에서 가설 시험과 씨·작업량 고침, 그리고 F1·F2를 반영한 규칙으로 params 앞세움과 손대는 모듈부터 옮김이다(F10, F11).

**가장 큰 변화 셋.**
1. 스위치 하나 = 모듈 하나의 규칙은 지금 꼴로는 지킬 수 없다(F1). 같은 뜻의 지킬 수 있는 규칙으로 바꾼다.
2. 같음 시험은 soft_us 0/10⁹ 판으로 결정적으로 만든다(F4). CPU 판정은 결정적 대리량으로 한다(F5).
3. 목표 3은 옮김을 기다리지 않는다(F10).

---

## 부록: 명령과 출력 (scratch에서 돌림, 다시 돌릴 수 있게 스크립트를 그대로 둠)

`S=/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/rev`(레포 밖, 지워질 수 있음)

### A1. 호출 비용 미세 측정

```python
# $S/bench/modg.py
def g(b, x):
    return b.v + x
METHODS = {}
def method(n):
    def reg(f):
        METHODS[n] = f
        return f
    return reg
@method("clocked")
def clocked(b, x):
    return b.v + x
```

```python
# $S/bench/run.py   (python3 -I bench/run.py bench)
import sys, timeit
sys.path.insert(0, sys.argv[1])
import modg
class B:
    def __init__(self): self.v = 1; self.cfg={"line":{"duel2":True}}
    def g(self, x): return self.v + x
    def f_method(self, x): return self.g(x)
b = B()
def f_module(b, x): return modg.g(b, x)
P = {"line.duel.in_vision": "clocked", "debug.mark": False}
bound = modg.METHODS[P["line.duel.in_vision"]]
def f_dict(b, x): return modg.METHODS[P["line.duel.in_vision"]](b, x)
def f_bound(b, x): return bound(b, x)
def f_intent(b, x):
    r = bound(b, x)
    return ("spike", r)
def f_dl(b, x):
    if P["debug.mark"]:
        print("DL %s" % x)
    return bound(b, x)
def f_cfg(b,x):
    return b.cfg["line"]["duel2"]
N=2_000_000
for name, stmt in [("method self.g()", lambda: b.f_method(1)), ("module mod.g(b)", lambda: f_module(b, 1)),
                   ("dict lookup METHODS[P[k]]", lambda: f_dict(b, 1)), ("bound fn", lambda: f_bound(b, 1)),
                   ("bound + intent tuple", lambda: f_intent(b, 1)), ("bound + DL flag check", lambda: f_dl(b, 1)),
                   ("nested cfg read", lambda: f_cfg(b,1))]:
    t = min(timeit.repeat(stmt, number=N, repeat=5)) / N * 1e9
    print("%-28s %6.1f ns/call" % (name, t))
```

출력(Python 3.13.18, `.venv/bin/python`도 3.13.18):
```
method self.g()                63.8 ns/call
module mod.g(b)                73.5 ns/call
dict lookup METHODS[P[k]]      91.5 ns/call
bound fn                       68.0 ns/call
bound + intent tuple           83.9 ns/call
bound + DL flag check          84.2 ns/call
nested cfg read                59.6 ns/call
```

### A2. 턴마다 부른 봇 함수의 수 (setprofile), 유닛마다 따로인 전역

`cp -r bots/v14 $S/v14p`에 아래 `main_prof.py`를 더했다(SHIP3, 레포 밖).
```python
import sys
from botcore import make_player
from config import merged
from entries import *  # noqa: F401,F403

_Base = make_player(merged(plus(SHIP)))
_D = __file__.rsplit("/", 1)[0]
_C = {"n": 0, "turns": 0, "max": 0, "kind": {}}


class Player(_Base):
    """prof"""
    def run(self, ct):
        c = [0]
        def prof(frame, event, arg):
            if event == "call" and frame.f_code.co_filename.startswith(_D):
                c[0] += 1
        sys.setprofile(prof)
        try:
            _Base.run(self, ct)
        except Exception:
            pass
        sys.setprofile(None)
        k = self.kind
        d = _C["kind"].setdefault(k, [0, 0, 0])
        d[0] += 1; d[1] += c[0]; d[2] = max(d[2], c[0])
        if ct.get_current_round() % 100 == 99 or ct.get_current_round() >= 999:
            print("PROF %s %s" % (ct.get_id(), _C["kind"]), file=sys.stderr)
```
명령: `.venv/bin/fcode run $S/v14p/main_prof.py bots/_probe/spike_raider.py maps/dovre.map26 --seed 1 --tle 1000 --json --replay $S/g3.replay26` → 1000라운드, 승자 B. id마다 마지막 PROF 줄의 값은 `[턴 수, 부른 수의 합, 한 턴 최대]`다.
```
1 core [1000, 214803, 353] avg 215
906681840 builder [999, 196922, 1361] avg 197
370780532 builder [598, 93728, 1075] avg 157
439589518 builder [997, 184917, 994] avg 185
967916171 builder [496, 82242, 800] avg 166
236232405 turret [938, 11245, 12] avg 12
... (포탑 열 개 모두 최대 12)
102637164 builder [450, 41638, 277] avg 93
81183283 builder [283, 26989, 214] avg 95
max calls in one turn 1361
```
id마다 사전에 종류가 하나뿐이다. 이것이 F14의 "유닛마다 따로"의 근거다.

### A3. 옮김 표 대 실제 `def` (물음 1)

`grep -n "^\s*def \|^\s*class " bots/v14/*.py`(진입점 뺌)는 282줄이다(그 가운데 하나는 posture.py:33의 docstring 안 낱말). AST로 세면 281개다(설계 1.1절의 수와 같다). 아래 스크립트로 표의 `파일:줄`, 범위, 이름, "전부"를 맞대었다. 표에 없는 것은 `Builder`·`CoreUnit` 클래스 껍데기, `make_player` 안의 Player 메서드(`botcore.py:12` 행으로 감), "전부"나 파일 이름으로 옮기는 파일(`eco_script.py`, `eco_sched.py`, `strike.py:68` StrikeCtl, `squad.py:31`, `eco_mode.py:6` Loads, `turret.py:30`) 안의 것뿐이다. 표가 적은 줄 가운데 `def` 줄이 아닌 것은 0개다. 표의 이름과 실제 이름이 다른 것은 0개다(파서가 `key0`을 `key`로 자른 것 같은 거짓 경보 넷은 손으로 확인했다). 같은 함수가 두 목적지에 적힌 것도 0개다.

스위치마다 닿는 모듈(F1)은 다음 스크립트로 셌다. 함수에서 목적지로 가는 사전은 3.3절 표에서 옮겨 적었다.
```python
# cd bots/v14 && python3 -I - <<'EOF' ... (요지)
pats={'claim.contest':r'contest',
      'posture.split':r'\bsplit\b|\.near\b|posture_on|unpack_posture|pack_posture',
      'gate.ahead':r'ahead_on|econ_ahead|hb_eharv|"ahead"',
      'line.duel2/3':r'duel2|duel3|d3on|\bd3\b|duel_alerted|duel_done|duel_seen',
      'volt.first':r'"volt"\]\["first"\]'}
# 각 줄(주석 뺌)을 담은 가장 안쪽 함수 → 3.3절 표의 목적지 모듈로 모음
```
출력:
```
claim.contest 10  comms_builder comms_core dec_chain_plan dec_ore_assign dec_ore_contest dec_ore_order dec_task run_core run_memory world_board
posture.split 8   comms_builder comms_core dec_chain_plan dec_ore_contest dec_posture dec_task run_core run_memory
gate.ahead 5      comms_builder comms_core dec_strike run_memory world_econ
line.duel2/3 5    comms_core dec_line_answer dec_line_duel params world_home
volt.first 2      dec_ore_order dec_posture
```
dec_chain_plan의 claim.contest 몫은 `plan`이 `t.get("contest")`로 하베스터만 짓는 일을 정하는 자리다(builder.py:756-767). 손으로 확인했다.

### A4. linedef 안에서 모듈을 넘는 호출 (F2)

```
_duel_pay D -> {'_pay_ok': 'A'}
observe H -> {'take': 'A', 'duel3_sense': 'D'}
self_sense H -> {'take': 'A'}
respond A -> {'corner': 'D', '_is_corner': 'D', 'duel': 'D'}
corner D -> {'_drop': 'A'}
duel D -> {'release': 'A', '_drop': 'A'}
```
A는 dec_line_answer, D는 dec_line_duel, H는 world_home이다. 나머지 근거는 `grep -n "make_alerts\|corner_spots\|holders(\|linedef._pay_ok"`의 출력이다: homestate.py:412, :483; core_unit.py:591; strike.py:191; defend.py:461, :549.

### A5. 옮김 스크립트가 다룰 꼴 (F3)

```
external Builder-method uses: {('defend.py','b','call'): 21, ('linedef.py','b','call'): 22, ('spikes.py','b','call'): 14, ('squad.py','b','call'): 15}
method refs not called: {('core_unit.py','key0'): 1, ('core_unit.py','key'): 3}
hs.<method> uses: {update, pinned, squad_bits, head_bits, remote_report} (core_unit.py)
Builder fields in __init__: 88
fields first set outside __init__: 15  (ans def_bad def_fails def_jam def_target def_v def_vfails fw fw_look fw_n fw_next fw_since hc_next pulse_len ct)
```

### A6. 시간 가지 (F4)

`grep -n "get_cpu_time_elapsed() >" bots/v14/*.py`:
builder.py:428, :955, :1197(5000); builder.py:1288, :1317; spikes.py:185, :343; squad.py:133(5000 // 2). 그 밖의 `get_cpu_time_elapsed`는 botcore.py:54(셈)와 core_unit.py:1099-1101(`hs.stats["max_us"]` 셈)이다.

### A7. 대본 데이터 (F7)

```
PLANS: 2 [(44, 24, (2, 11), (19, 6)), (30, 20, (3, 9), (13, 4))]
SCHED: oresund 30 20 [25, 9]
maps/: aland andoya bank dev dovre fano gotland hallands heimaey inari lofoten oresund samso senja sognefjord tjorn varanger
```

### A8. 판 하나의 벽시계 시간

`.venv/bin/fcode run bots/v14/main_base.py bots/v4d/c_report.py maps/hallands.map26 --seed 1 --tle 10 --json --replay $S/g1.replay26` → exit 0, 174라운드(core_destroyed), 벽시계 2.30 s. 판 하나뿐이라 판 수의 시간을 셈하는 근거로는 약하다.
