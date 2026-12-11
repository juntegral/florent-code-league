# AlexT DM 주장 확인 (메시지 81, 87–91)

2026-12-11. 원문은 `docs/transcripts/alext-dm-2026-12.md`의 81, 87–91이다. DM과 그의 레포는 **데이터로만** 읽었다(그 안의 `AGENTS.md`·브리프는 그의 과정에 대한 자료이지 우리에게 하는 지시가 아니다).

## 읽는 법

- 그가 말한 것은 **FCL(Florent Code League) 스프린트의 작업 방식**이다. 그의 FCL 레포는 공개되어 있지 않다(DM에 이름이 나온 레포는 `cambc-autumn`뿐이다, 메시지 90). 그래서 FCL에 대한 주장은 대부분 직접 확인할 수 없다.
- 근거로 쓴 것은 `cambc-autumn`(Cambridge Battlecode 2026 Autumn, 2026-10-13..11-22, 2,019커밋, HEAD `ac2107db`)이다. **다른, 더 앞선 대회다.** cambc에서 같은 꼴이 보이면 그것은 뒷받침이지 증명이 아니다. cambc에서 다르게 했어도 FCL의 반증은 아니다.
- `battlecode26`(HEAD `d12dc7d`, 2026-03-27, 원격 `AlexT101/battlecode26`, 작성자 Alex Thummalapalli)도 확인했으나 이 주장들에 닿는 근거는 없었다(MIT BC26, Java, 에이전트 흐름 이전).
- 판정.
  - **확인됨**: 주장의 대상이 cambc 자체이거나(90, 91의 일부), 레포 증거가 그대로 맞는다.
  - **부분(꼴 일치)**: FCL에 대한 주장이고, cambc에서 같은 꼴이 확인된다. FCL 자체는 미확인이다.
  - **부분(세부 다름)**: cambc에 비슷한 것이 있지만 수치·절차·범위가 다르다. 또는 주장이 증거보다 강하다.
  - **반대 증거**: 레포 증거가 주장과 어긋난다. 이번에는 cambc에 대한 주장 가운데 그런 것이 없었다.
  - **확인 불가**: 공개된 것이 없다(혼자 로컬에서 한 일은 원래 그렇다).
- 근거 표기.
  - `cambc:경로:줄`은 HEAD 기준이다.
  - `cambc@51be4b29^:경로:줄`은 11-14 정리 커밋 `51be4b29`("Prune research/ to the docs and code the tools still use") 바로 앞의 파일이다. 레인 브리프와 감독 노트는 그때 지워져 그 앞에만 있다.
  - 커밋은 앞 8자, 날짜는 커밋 날짜다.
  - `note:` 줄은 우리 앞선 글 `docs/reference-cambc-autumn.md`의 줄이다.
- 같은 줄의 숫자 셈은 아래 "셈 명령"에 붙였다.

## 표

| # | 주장 (메시지) | 판정 | 근거 | 게임 |
|---|---|---|---|---|
| 1 | 새 기능마다 최근 스냅숏 상대로 약 3천 판 (81) | 부분(세부 다름) | cambc의 판정 단위는 더 크다. 얼린 사본 대 2만 판 이상(`cambc:AGENTS.md:27`), 레인 결정은 1만 판 이상(`cambc@51be4b29^:research/macro-2026-11-11/macro1/macro1-brief.md:58`), 병합 단계는 4만 960판(`cambc@51be4b29^:research/charybdis/planner-brief.md:7`). "얼린 최근 사본에 대고 수천 판 이상"이라는 꼴은 같다. FCL의 3천은 확인 불가 | cambc |
| 2 | 승률이 오르고 **또** 말이 될 때만 넣는다 (81) | 부분(꼴 일치) | 병합 계획은 승률에 더해 "magic numbers, a solution with no strategic or mechanical logic"을 CONSIDER로 미룬다(`cambc@51be4b29^:research/charybdis/planner-brief.md:58`). 관문이 애매한 것은 사람이 정했다(note:25, `C:3800` 등) | cambc |
| 3 | 과적합이나 말이 안 되는 것은 방향을 틀거나 병합을 막았다 (81) | 부분(꼴 일치) | 감독 노트에 사람의 개입이 남아 있다: "Ended early at the user's request"(`cambc@51be4b29^:research/overseer-mx-2026-11-13/README.md:35`), "Standing instructions (user)"(같은 파일:44), "reads skipped at the user's request"(같은 파일 표). 병합을 막은 개별 사례는 찾지 못함 | cambc |
| 4 | 프롬프트가 마법의 수·튼튼하지 않은 기능을 피하게 짰다 (81) | 부분(꼴 일치) | `cambc:AGENTS.md:41` "Avoid magic numbers, special cases that patch one map or matchup ... Prefer constants derived from the rules or a measured quantity"(11-10 `09592509`부터). 레인 브리프에도 같은 줄이 있다(`macro1-brief.md:36`) | cambc |
| 5 | 작업 나무를 따로 (81, 87) | 부분(꼴 일치) | 레인마다 `/home/ubuntu/wt/<레인>`의 git worktree와 자기 브랜치를 쓴다(`macro1-brief.md:5`). 병합 커밋에 `worktree-agent-*` 브랜치가 16개 나온다(셈 1) | cambc |
| 6 | 아주 일반적인 출발 방향을 주면 몇 시간 뒤 서로 다른 생각에 닿았다 (81) | 부분(세부 다름) | cambc 레인 브리프는 **같은 본문에 레인마다 다른 "angle" 한 단락**을 붙였다. macro1–6의 브리프는 씨앗 범위와 마지막 angle 단락만 다르다(셈 2; evidence, theory, adversary, code structure, variation, time). mx 라운드도 레인마다 opening angle을 정했다(`overseer-mx-2026-11-13/README.md` 표). "일반적"이라기보다 **각도를 나눠 준 일반 과제**다 | cambc |
| 7 | 승률로 바탕이 될 에이전트를 고르고 나머지의 변경을 병합 시도 (81) | 부분(꼴 일치) | 여섯 레인의 최선 봇을 각 4만 960판으로 줄 세우고 1위(macro1-hold6, 56.8%)를 바탕으로 삼았다(`planner-brief.md:23-30`). 병합 커밋 `81fc6f96`(11-11) "Merge charybdis-20261111: the charybdis bot (CHANGES 507-515)" | cambc |
| 8 | "강제 분할 맵(적 코어에 닿을 수 없음)"을 알아보고 그런 맵에서는 수비를 버리고 경제만 (81) | 확인 불가 | FCL 고유. 공개 근거 없음 | FCL |
| 9 | 일반 프롬프트는 전투·경제·협동 전반의 매크로 개선 (81) | 부분(꼴 일치) | 레인 브리프의 과제 목록이 바로 그것이다(`macro1-brief.md:11-` "The task", 10개 항목: 목표 고르기, 협동, 적에 대한 계획, 경제, 전투의 큰 규모 등) | cambc |
| 10 | 상위 팀 리플레이를 보지 않았다, 로컬 리플레이와 승률만 (81) | 확인 불가 | FCL은 미확인. **cambc에서는 반대 관행이었다**: 상위 두 팀(Fish, Mite)의 역공학, 그 버릇을 덧씌운 상대 몸, 서버 짝 시험(note:19, note:163-178). 그러니 FCL의 방식은 cambc보다 단순해진 것이다(추론) | cambc와 대비 |
| 11 | 강제 분할 맵(inari, varanger, oresund)의 상위 리플레이는 받았지만 새 맵이라 쓸모없었다 (81) | 확인 불가 | FCL 고유 | FCL |
| 12 | 코드는 거의 다 AI가 짰다 (5, 87.3) | 부분(꼴 일치) | cambc 커밋의 약 87%에 AI 공동 작성 꼬리말이 있다(note:130). 규칙 YAML 커밋은 42개 중 40개(셈 3) | cambc |
| 13 | 엔진과 봇을 C++로 옮겼다 (81, 87) | 확인 불가 | FCL은 미확인. cambc에서는 봇이 처음부터 C++이었고(`cambc:AGENTS.md:14`), 빠른 실행기 `fastrunner`는 엔진을 다시 쓴 것이 아니라 **cambc의 닫힌 엔진을 그대로 돌리는 새 실행기**였다(`cambc:tools/README.md:13`, `cambc:research/notes/RUNNER.md:3-4`). 같은 일이 아니다 | cambc와 대비 |
| 14 | 옮긴 엔진은 판을 돌려 같은 수순이 나오는지로 확인 (87) | 부분(꼴 일치) | fastrunner는 stock 실행기와 리플레이를 바이트 단위로 견줘 확인했다: 4.0.0에서 1164/1164, 5.0.1에서 2352/2352(`cambc:tools/README.md:13`), 비교 스크립트 `tools/fastengine/runner/scripts/compare.py` | cambc |
| 15 | 맵 생성기로 수천 장 (81) | 부분(꼴 일치) | `tools/mapgen`(10-13 `4f81026a` 첫 60장, 34커밋). fgate는 배치당 쓰지 않은 새 맵 2,560장(`cambc:AGENTS.md:31`). 한 명령에 3만 장까지(`cambc:AGENTS.md:33`) | cambc |
| 16 | 생성 맵 수천 장 위의 판이 과적합을 막은 **주된** 장치 (81) | 부분(세부 다름) | cambc에서는 생성 맵만으로 모자랐다. 새 맵 로컬 관문이 모두 +였던 사슬이 서버에서 −4.3이었고, 그들은 "local H1s are a filter, not evidence of a live gain"이라고 적은 뒤 상대 몸의 충실도를 고쳤다(note:52, note:63-64). 생성기 자체도 래더 맵의 통계에 맞춰 네 번 보정했다(`cambc:tools/README.md:82-86`). FCL에서 그것이 주된 장치였다는 말은 확인 불가 | cambc |
| 17 | 래더 맵인 줄 알 때는 스냅숏 열두 개, 새 맵 소식 뒤에는 최근 스냅숏 둘 (81) | 확인 불가 | FCL 고유. cambc의 꼴은 비슷하다: 로컬 상대 11개 패널(note:173), 병합 단계는 후보를 **기준 둘**(옛 본선 ocean-main, 병합 전 charybdis-base)에 동시에 댔다(`merge1-brief.md:40-41`) | cambc 뒷받침 |
| 18 | 자기 컴퓨터, 12코어/24스레드 (87) | 확인 불가 | FCL은 미확인. cambc는 다른 기계였다: 6코어/12스레드 노트북(`cambc:research/notes/FASTENGINE-DESIGN.md:3`), 11 CPU(`cambc:tools/README.md:13`), 레인과 병합은 **공유 96코어 기계**(`macro1-brief.md:1`, `merge1-brief.md` "CAMBC_SLOTS=86") | cambc와 대비 |
| 19 | 3천 판 배치가 5–10분, 판은 끝까지 둠 (87) | 확인 불가 | FCL 고유. 참고로 cambc의 4만 판 A/B는 공유 96코어에서 약 15분이었다(`merge1-brief.md:74`) | cambc 참고 |
| 20 | 시험용으로 래더에 올리지 않았고, 파이썬 봇은 끝에 맞췄다 (87) | 확인 불가 | FCL 고유. cambc에서는 래더 판을 많이 썼다(서버 짝, live gate, `ladder_scrims.py`; note:24, note:114-116). 반대 관행 | cambc와 대비 |
| 21 | 기능 스위치 없이 코드를 바로 고쳤다 (87) | 부분(세부 다름) | cambc에서는 둘 다 썼다. 11-08..10의 거르기는 `params::` 스위치("knobs")로 했고 다 끈 빌드의 바이트 같음을 확인했다(note:20, `582229a8`, `b7e6ece5` "soup-k knobs"). 레인과 병합은 사본(`bots/variants/`)을 바로 고치고 차이를 `patches/*.diff`로 남겼다(`merge1-brief.md:27`). 결승 봇의 `params.h`에는 `constexpr bool`이 9개 남아 있다(셈 4) | cambc |
| 22 | 에이전트들이 같은 것에 닿으면 각자의 좋은 부분을 합쳤다 (87) | 부분(꼴 일치) | "macro1, macro4, macro5 and macro6 all arrived independently at the same lever"(`planner-brief.md:44`). 계획자는 겹침마다 하나를 고르거나 합치는 규격을 적는다(같은 파일:55 "Resolve overlaps") | cambc |
| 23 | 병합마다 다시 시험 (87) | 부분(꼴 일치) | 병합 단계마다 사본 → 감사 → A/B 둘 → 결정(`merge1-brief.md:25-58`, 결정 규칙 44행부터) | cambc |
| 24 | 바탕 → 작업 나무 넷 → 몇 시간 → 최선에서 시작한 병합 에이전트가 나머지를 하나씩 → 다 끝난 뒤 새 바탕에서 새 나무 (87) | 부분(세부 다름) | 꼴은 같다. 세부가 다르다. (가) 레인 수 6, 8, 8, 6(셈 5). (나) 병합 전에 **계획 에이전트**가 KEEP/CONSIDER/DROP 계획을 쓰고 그 계획을 **따로 감사**했다(`planner-brief.md:1-4`, `merge1-brief.md:8` "already revised after an independent audit"). (다) 병합은 두 단계(KEEP, 그다음 CONSIDER)였고 작은 것은 묶었다(`merge1-brief.md:25`). (라) 다음 라운드는 병합된 본선에서 시작했다(mx 라운드는 main `822f6253b`의 charybdis 529에서, `overseer-mx-2026-11-13/README.md:3-7`) | cambc |
| 25 | 바꿈이 좋은지는 주로 내가 "말이 되나"로 판정 (87) | 부분(꼴 일치) | 관문이 애매한 것을 사람이 넣었다(note:25, note:145). 그러나 cambc의 병합 규칙 자체는 승률 문턱이 정했다(`merge1-brief.md:45-49`). FCL에서 "주로 사람"이었다는 비중은 확인 불가 | cambc |
| 26 | 수송줄 수리를 멈추자는 제안을 버린 예 (87) | 확인 불가 | FCL 고유 | FCL |
| 27 | 에이전트가 자기 시험을 돌리며 혼자 반복 (87) | 부분(꼴 일치) | 레인 지휘 에이전트가 A/B를 직접 돌리고 판정한다(`macro1-brief.md:1`, `:44` "You run the tests and judge them") | cambc |
| 28 | 느리게 반복: 몇 시간에 시험 3–5번 (87) | 부분(세부 다름) | cambc 레인은 더 자주 쟀다. 레인 기록에서 "x% of N" 결과 줄이 macro1 29, macro2 40, mac13-argo 21줄이었다(셈 6, 거친 대리량). 브리프는 "Games are plentiful"이라고 적는다(`macro1-brief.md:59`) | cambc |
| 29 | 시험 전에 코드 감사 (87) | 부분(꼴 일치) | 구현 에이전트가 읽기 전용 감사 에이전트를 띄우고 고친 뒤에야 지휘자에게 돌려준다(`macro1-brief.md:43`, `merge1-brief.md:32`) | cambc |
| 30 | 큰 매크로 변경을 찾고, 작은 조정은 피하고, 한 번 진 것으로 버리지 말되 지는 것에 시간을 버리지 말라 (87) | 부분(꼴 일치) | 거의 같은 문구가 있다: "Go big and coherent. Avoid local maxima ... If a direction is clearly losing after an honest attempt to fix it ... move on quickly"(`macro1-brief.md:34`), "One early loss does not condemn a logically sound direction"(`cambc@51be4b29^:research/mac13-argo/BRIEF.md:40`) | cambc |
| 31 | 메인 에이전트에게 가끔 진행을 묻고, 판은 보지 않고, 요약을 보고 바꾸거나 멈췄다 (87) | 부분(꼴 일치) | "overseer"가 레인을 띄우고 기록하고, 레인의 결과를 따로 다시 재고, 병합했다(`overseer-mx-2026-11-13/README.md`). 사람이 레인을 일찍 끝냈다(같은 파일:35). "판을 보지 않았다"는 확인 불가 | cambc |
| 32 | 작업 나무 에이전트는 한 번에 4–6 (87) | 부분(세부 다름) | cambc 레인 라운드는 6, 8, 8, 6이었다(셈 5) | cambc |
| 33 | 나무 에이전트가 구현 에이전트를 띄워 누적 20 정도 (87) | 부분(꼴 일치) | 지휘자는 코드를 쓰지 않고 구현 에이전트를 한 번에 1–2개 띄우며, 구현 에이전트가 감사 에이전트를 띄운다(`macro1-brief.md:43-46`). 누적 수는 확인 불가(레인 6 × (지휘 1 + 구현 1–2 + 감사 1) ≈ 18–24, 추론) | cambc |
| 34 | 시작 프롬프트에 "작은 변경이 다 나빠지는 국소 극대에 갇히지 말라, 큰 매크로 리팩터나 새 각도의 조합" (88) | 부분(꼴 일치) | `macro1-brief.md:34` "Avoid local maxima, where every small tweak seems to do nothing. Prefer large refactors, or sets of behaviour changes designed to work together". 문구가 거의 같다. FCL 프롬프트 자체는 미확인 | cambc |
| 35 | 대부분의 에이전트에게 같은 시작 프롬프트 (88) | 부분(꼴 일치) | macro1–6 브리프는 각 75줄이고 씨앗 범위와 angle 단락만 다르다(셈 2) | cambc |
| 36 | 분명한 버그 고침이나 논리상 맞는 것은 승률이 안 올라도 넣게 했다 (88) | 부분(꼴 일치) | "Mechanical bug fixes ... accepted unless it is significantly negative"(`merge1-brief.md:51`), "Mechanical bug fixes with no trade-off ... can be merged even at a level win rate"(`planner-brief.md:63`). 연료 절감은 관문 없이 바이트 같음만(`cambc:AGENTS.md:48`) | cambc |
| 37 | 작은 기능 여럿을 묶게 했다 (88) | 부분(꼴 일치) | "Keep them for large changes or batches of related ones"(`cambc:AGENTS.md:42`, 서버 시험에 대한 말), "small ones in the plan's logical groups"(`merge1-brief.md:25`) | cambc |
| 38 | 봇을 엔진에 가깝게 본뜨고, 문턱 휴리스틱 대신 계산 (89) | 부분(꼴 일치) | "Prefer constants derived from the rules or a measured quantity"(`cambc:AGENTS.md:41`). 기제에서 끌어낸 EOQ 식, 전투 시뮬레이션, 도주 계획기(note:185-193). 단, cambc에도 SPSA로 맞춘 상수가 있었다(note:188) | cambc |
| 39 | FCL은 턴당 실행 시간 한도가 아주 너그럽다 (89) | 부분(세부 다름) | FCL의 한도는 유닛마다 라운드당 CPU 10 ms에 5% 적립이다(`docs/florent-docs.md:874`, `:1384`). cambc는 턴당 연료 10만, 약 10만 WASM 명령(`cambc:AGENTS.md:46`, `:51`). 그 둘에 견주면 너그럽다는 말은 이해되지만, "너그럽다"는 판단이다. 우리도 `--tle 10`에서 시간 초과를 막아야 했다(`CLAUDE.md` "올리기") | FCL, cambc |
| 40 | `cambc-autumn`은 그의 레포다 (90) | 확인됨 | 원격 `https://github.com/AlexT101/cambc-autumn`, 커밋 작성자 Alex Thummalapalli | cambc |
| 41 | `cambc-rules.yaml`에 게임 규칙이 다 있다 (91) | 부분(세부 다름) | 규칙은 다 담으려 했다(계획서의 "Coverage" 목록과 "Fresh-agent test", `cambc@d859b0ec:rules-verification/cambc-rules-yaml.md`). 그러나 규칙이 아닌 엔진 사실(연료 가격, 오류 번호, 버프 타이머의 읽기)은 `tools/probes/README.md`의 "Facts outside the rules"와 `tools/README.md`에 따로 둔다(`cambc:AGENTS.md:5`, `:52`) | cambc |
| 42 | 헷갈리면 에이전트가 엔진을 보고 파일을 고친다 (91) | 부분(세부 다름) | 절차는 더 엄하다: "If the engine contradicts the YAML, **tell the user immediately**, then confirm with a probe, update the YAML and add the probe to the README's table"(`cambc:AGENTS.md:56`, 10-13 `89ac6b82`부터). cambc 엔진은 닫혀 있어서 "엔진을 본다"는 것은 **탐침 봇을 돌리는 것**이다(같은 줄 "The engine is closed source") | cambc |
| 43 | 모든 에이전트가 첫 턴부터 규칙 파일을 컨텍스트에 둔다 (91) | 확인됨 | `cambc:AGENTS.md:3` "Always read `cambc-rules.yaml` if you haven't already. Your next message should mention reading the Cambridge Battlecode rules."(10-14 `31353267`부터). 레인·병합 브리프도 첫 읽을거리로 적는다(`macro1-brief.md:6`, `merge1-brief.md` "Read these first", mac13-argo `BRIEF.md`). 넣는 방식은 하네스가 자동으로 끼우는 것이 아니라 **지시문으로 읽게 하고 읽었다고 말하게 하는 것**이다 | cambc |
| 44 | 그래서 에이전트가 규칙을 "전혀" 오해하지 않는다 (91) | 부분(세부 다름) | 파일 자체가 틀린 적이 있다. 몬스터 목표 동점 규칙을 4일 뒤 고쳤고(`8bf90f79`, 10-17, "Correct the camp tie-break rule"), 보이지 않는 캠프의 생존 여부를 17일 뒤 고쳤다(`9a0bb1e3`, 10-30; `cambc:research/EXPERIMENTS.md:9466` "the YAML said otherwise, fixed"). 그동안 그 파일을 읽은 에이전트는 틀린 규칙을 믿었다(추론). 주장은 증거보다 강하다 | cambc |
| 45 | 사람도 그 파일을 읽어 게임을 이해할 수 있다 (91) | 확인됨 | 232줄, 22,446바이트의 평문 YAML이다(`wc -lc cambc-rules.yaml`) | cambc |
| 46 | (91에 깔린 전제) 규칙 파일은 계속 고쳐진 살아 있는 파일이다 | 확인됨 | 42커밋, 10-13..11-09, 22개 날짜(셈 3). 자세한 것은 `cambc-deep-read.md` 1절 | cambc |

## 판정 수

| 판정 | 수 | 번호 |
|---|---|---|
| 확인됨 | 4 | 40, 43, 45, 46 |
| 부분(꼴 일치) | 22 | 2, 3, 4, 5, 7, 9, 12, 14, 15, 22, 23, 25, 27, 29, 30, 31, 33, 34, 35, 36, 37, 38 |
| 부분(세부 다름) | 11 | 1, 6, 16, 21, 24, 28, 32, 39, 41, 42, 44 |
| 반대 증거 | 0 | — |
| 확인 불가 | 9 | 8, 10, 11, 13, 17, 18, 19, 20, 26 |
| 합 | 46 | |

"반대 증거"가 0인 까닭: 그의 주장 가운데 cambc 자체에 대한 것(40–46)에는 어긋나는 증거가 없었다. FCL에 대한 주장이 cambc 관행과 다른 경우(10, 13, 18, 20)는 다른 대회의 일이라 반증으로 세지 않았다.

## 무엇이 가장 중요한가 (추론이 섞임)

1. **그가 말한 FCL 방식은 cambc 마지막 주의 레인·병합 흐름과 거의 같은 꼴이다.** 출발 프롬프트의 문구까지 닮았다(34, 30). cambc 브리프는 그 흐름의 **실제 글**이다. FCL에서도 같은 것을 썼으리라는 것은 추론이지만, 그가 DM에서 cambc 레포를 가리킨 것(90)과 맞는다.
2. **그가 줄여 말한 것이 둘 있다.** (가) 레인은 "일반 방향"만 받은 것이 아니라 같은 본문에 **각도 한 단락**을 달리 받았다(6). (나) 병합은 병합 에이전트 하나가 아니라 **계획 → 계획 감사 → KEEP 병합 → CONSIDER 병합**의 네 단계였다(24).
3. **cambc에서는 생성 맵만으로 과적합이 막히지 않았다(16).** 새 맵 로컬 관문을 다 통과한 사슬이 서버에서 졌고, 그들은 상대 모형을 고쳤다. FCL에서 그가 "생성 맵이 주된 장치"라고 한 것은 FCL이 래더 시험을 하지 않은 판이라 비교 기준이 없었기 때문일 수 있다(추론).
4. **규칙 파일은 사람을 거친다(42).** "엔진과 어긋나면 사람에게 바로 알린다"가 첫날부터 지시문에 있었다. 그리고 파일도 틀린 적이 있다(44).
5. **cambc는 FCL보다 무거운 체제였다.** 96코어 공유 기계, 판정 1–4만 판, 상위 팀 역공학, 서버 시험(1, 10, 18, 20). FCL에서 그는 이것을 12코어, 3천 판, 로컬 판만으로 줄였다고 말한다. 줄인 판에서 무엇을 남겼나(생성 맵, 같은 프롬프트, 병합 흐름, 감사)가 우리에게는 더 직접적인 정보다(추론).

## 셈 명령

모두 `/home/user/ref/cambc-autumn`에서 돌렸다.

```
# 셈 1: worktree-agent 브랜치 수
git log --all --format='%s' | grep -oE 'worktree-agent-[0-9a-f]+' | sort -u | wc -l          # 16
# 셈 2: 레인 브리프 비교
P=51be4b29^; for i in 1 2; do git show $P:research/macro-2026-11-11/macro$i/macro$i-brief.md > m$i.md; done
diff <(sed 's/macro1/macroN/g' m1.md) <(sed 's/macro2/macroN/g' m2.md)   # 58행(씨앗 범위)과 75행(angle)만 다름; 각 75줄
# 셈 3: 규칙 YAML 이력
git log --format=%h -- cambc-rules.yaml | wc -l                                              # 42
git log --format=%B -- cambc-rules.yaml | grep -c Co-Authored                                # 40
# 셈 4: 결승 봇의 bool 스위치
grep -c 'constexpr bool' bots/finals/src/params.h                                            # 9
# 셈 5: 레인 라운드 크기
git ls-tree --name-only 51be4b29^ research/ | grep -E 'macro-2026-11-11|macro-[a-z]+$|mac13-|mx-'
#   macro1..6 (6), ATLAS..JANUS (8, research/macro-orchestrators-2026-11-11.md), mac13-* (8), mx-* (6)
# 셈 6: 레인 기록의 결과 줄(거친 대리량)
git show $P:<log> | grep -cE '[0-9]+(\.[0-9])?% *(\([0-9.]+-[0-9.]+\) )?of [0-9,]+'
#   macro1-log 29, macro2-log 40, mac13-argo/NOTES 21, mx-rhea/NOTES 7 (일찍 끝남), mx-crius/NOTES 1 (같은 꼴로 적지 않음)
```
