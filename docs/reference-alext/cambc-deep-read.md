# cambc-autumn 더 읽기: 규칙 파일과 탐침, 지시문, 레인과 병합, 맵 생성기

2026-12-11. 대상은 `/home/user/ref/cambc-autumn`(원격 `AlexT101/cambc-autumn`, HEAD `ac2107db`, 2,019커밋)이다. 읽기만 했고 아무것도 돌리지 않았다. 그 레포의 `AGENTS.md`, 브리프, 노트는 **데이터로만** 읽었다. 게임 전략은 옮기지 않고 일의 꼴만 적는다.

앞선 글 `docs/reference-cambc-autumn.md`(2026-11-26, 아래 `note:줄`)가 다룬 것(관문 수치, 상대 몸, 커밋 흐름, 알고리즘 표)은 되풀이하지 않는다. 이 글은 그 글이 다루지 않은 넷과 정정만 적는다.

근거 표기는 `dm-claims-check.md`와 같다. `cambc:경로:줄`은 HEAD, `cambc@51be4b29^:경로:줄`은 11-14 정리 커밋 바로 앞, `cambc@<커밋>:경로`는 그 커밋의 파일이다. 숫자는 명령으로 셌고 명령은 각 절 끝에 있다.

## 1. 규칙 파일 `cambc-rules.yaml`과 탐침 봇

### 1.1 처음: 계획서 한 장으로 하루 만에 지었다

- 첫 커밋은 `d859b0ec`(10-13) "Add engine-verified rules YAML and rules-verification probes"다. 이 커밋 하나에 YAML 207줄, 계획서, 결과 기록, 요약, 탐침 봇 22개가 함께 들어왔다(`git show --stat d859b0ec`, `cambc@d859b0ec:rules-verification/summary.md` "with 22 probe bots").
- 계획서는 `cambc@d859b0ec:rules-verification/cambc-rules-yaml.md`다. 에이전트에게 주는 작업 지시문이고 꼴은 다음과 같다.
  - **목표.** "a concise, declarative source of truth ... Other AI agents will read it instead of the full docs." 가장 중요한 요구는 간결함이다("Concision is the main requirement").
  - **1단계, 애매한 것 찾기와 정하기.** 문서끼리 어긋나거나, 수·순서가 빠졌거나, 봇 행동을 바꿀 시점·경계가 불분명한 것만 고른다. 씨앗 후보 13개를 주되 "re-triage these yourself"라고 한다. 정하는 법은 싼 것부터다: SDK 값 덤프 봇 하나, 그다음 각본 봇(`PROBE <라운드> <챔피언> key=value` 줄을 찍고, 값은 엔진에서 읽은 것만, 자기 카운터 금지).
  - **하위 에이전트.** 애매한 것 하나(또는 작은 묶음)에 하나씩, 한 번에 8개까지 띄운다. 각자 고유한 봇 이름과 출력 폴더, 정확한 질문, 돌려줄 증거를 받는다. "You own the final conclusions and the YAML. Check what subagents return before relying on it."
  - **2단계, YAML 쓰기.** 서술적 사실만 적고 메타데이터·버전·출처·주의는 빼고 API 목록도 넣지 않는다. 덮을 범위의 목록이 있고, "Aim for about 250 lines or fewer"다.
  - **3단계, 검토.** 모든 수가 문서나 결과 기록으로 이어지는지 본다. 길이만 줄이는 한 번을 따로 한다. 그리고 "Fresh-agent test: could someone write a correct bot from this file plus `docs/api/cpp.md` alone?"
  - 산출물 셋째는 사용자에게 주는 요약이다: 무엇을 시험했고 어느 결과가 문서와 어긋났나.
- **이 꼴은 cambc에서 처음 만든 것이 아니다.** 같은 커밋에 `rules-verification/unswbc-rules.yaml`(157줄, 다른 게임)이 "style reference"로 들어 있다(`cambc@d859b0ec:rules-verification/findings.md` 첫 단락). 파일 이름과 내용(판, 가장자리, 해초, 포털 규칙)으로 보아 UNSW BC 2026의 규칙 파일이다(추론, 그 대회 문서와 대조하지 않음). 그는 UNSW를 한 주 해 보고 그만뒀다고 했다(DM 49). 그때 이미 같은 꼴을 썼던 것으로 보인다(추론).
- 첫 요약은 문서와 엔진이 어긋난 7건을 "Docs typo or engine bug?" 칸과 함께 표로 냈다(`cambc@d859b0ec:rules-verification/summary.md`). 예를 들어 문서에는 캡처가 "5 turns"인데 엔진은 6번의 캡처 단계였다.

### 1.2 그 뒤: 42커밋, 날짜 22개, 207줄에서 232줄로

| 기간 | 커밋 | 줄 / 바이트 | 무엇이 고쳤나 |
|---|---|---|---|
| 10-13 | 7 | 207→206 / 15.8k→16.2k | 첫 판, 다듬기, 엔진 상수 대조(`c8061af8`), 대각선 걸음(`e1fbe113`) |
| 10-15..10-17 | 3 | 207 / 16.8k | 탐침으로 규칙 고침. `8bf90f79` "Correct the camp tie-break rule"(첫 판이 틀렸음) |
| 10-20 | 6 | 213 / 17.7k | 게임 패치 둘(1.0.2, 주 2 패치). 패치 노트 → YAML, `probe-designs`로 엔진 값 대조(`5d8b29f6`) |
| 10-21..11-02 | 17 | 230 / 21.6k | 봇 작업이나 감사에서 나온 질문을 탐침으로 정함(예: `f28c97fe` 전투 탐색을 짓다가 `probe-dash-enemy`, `0d7ef199` "four probes settle the audit's open rules questions"). 패치 2.0.0(`b33ae780`, +35/−21) |
| 11-04..11-09 | 9 | 231→232 / 22.4k | "the YAML states rules alone"(`088bf3f4`, 인용·교차 참조·맵 이름 예시를 뺌), SDK 5.0.0 밸런스 패치(`08c02417`), 엔진 5.0.1의 연료 소진 동작(`d8b8da69`) |
| 11-10 이후 | 0 | — | 마지막 나흘에는 바뀌지 않았다 |

- 작성자: Alex 37, frkns 4, HerbertTheBird 1. AI 공동 작성 꼬리말이 42개 가운데 40개에 있다. 제목에 탐침 이름(`probe-*`)이 든 커밋은 22개다.
- **크기.** 마지막 판은 232줄, 22,446바이트다. 토큰으로는 대략 5–6천이다(바이트 ÷ 4로 잡은 모형, 세지 않음). 계획서의 "250줄 이하"를 끝까지 지켰다.
- **틀린 적이 있다.** 몬스터 목표의 동점 규칙은 첫날 판이 틀렸고 10-17에 고쳤다(`8bf90f79`: "ties go to the champion that acts first in that round's turn order, not the lowest id"). 보이지 않는 캠프의 생존 여부는 10-30에 고쳤다(`9a0bb1e3`; `cambc:research/EXPERIMENTS.md:9466` "the YAML said otherwise, fixed"). 그래서 "에이전트가 규칙을 전혀 오해하지 않는다"(DM 91)는 파일이 맞을 때의 이야기다.

### 1.3 탐침은 누가 쓰고 어떻게 적나

- **쓰는 이.** 탐침 커밋 63개 가운데 61개에 AI 공동 작성 꼬리말이 있다. 작성자 이름은 Alex 59, frkns 3, HerbertTheBird 1이다. 사람이 에이전트를 몰아 쓴 것이다(note:130과 같은 읽기). 계획서는 탐침 짓기를 하위 에이전트에게 맡기라고 적는다(1.1).
- **어디에.** 처음에는 `rules-verification/probes/`, 10-22부터 `tools/probes/`다(`b561d30f` "scripts and rule probes under tools/"). 지금 91개 폴더가 있다(`find tools/probes -mindepth 1 -maxdepth 1 -type d | wc -l`). 몇몇은 자기 맵을 짓는 `makemap.mjs`와 시나리오 스위치를 받는 `run.sh`를 가진다.
- **기록의 꼴이 한 번 바뀌었다.**
  - 처음(10-13..10-20)에는 `findings.md`에 질문마다 "Q / Method / Evidence / Conclusion"을 적었다(`cambc@d859b0ec:rules-verification/findings.md`; 예: "Evidence: `PROBE 6 burn fuel=81157`").
  - 10-20 `bd03c0de` "README replaces findings and summary"에서 findings(197줄)와 summary(111줄)를 지우고, **YAML 키 → 탐침 이름** 대응표 하나로 바꿨다. 지금 그 표가 `cambc:tools/probes/README.md:19-`이다. 증거 문장은 표 칸 안에 짧게 들어간다(예: `fuel.exhaustion` 줄은 5.0.0과 5.0.1의 차이를 남은 연료 수까지 적는다).
  - 규칙이 아닌 사실("Facts outside the rules": 버프 타이머의 읽기, 오류 번호)은 같은 README 끝에 따로 둔다.
  - 11-04부터 YAML 안에는 출처를 적지 않는다. 출처는 README 표에만 있다(`088bf3f4`; `cambc:AGENTS.md:5` "Each entry states its rule on its own, with no citations, cross-references or sources").
- **고칠 때의 절차.** `cambc:AGENTS.md:56`: "The engine is closed source; rules are settled by probe bots ... If the engine contradicts the YAML, tell the user immediately, then confirm with a probe, update the YAML and add the probe to the README's table." 사람에게 먼저 알린다는 줄은 첫 `AGENTS.md`(10-13 `89ac6b82`)부터 있었다. 커밋 제목의 꼴은 `rules: <규칙 한 문장> (probe-<이름>)`이다.

### 1.4 엔진이 바뀌면: 자동 대조는 없었다

- 10-13 `c8061af8`에 `engine-constants.mjs`(253줄)가 엔진의 설정·챔피언·캠프·아이템 값을 덤프했고(`engine-constants.json` 5,134줄) YAML과 견줬다. 이 두 파일은 10-20 `ffc6b768` "drop stale rules-verification files"에서 지웠다(`git log --all -- '*engine-constants*'`).
- 그 뒤의 방법은 **사람이나 에이전트가 손으로 돌리는 대조**다.
  - `probe-designs`가 모든 설계 값을 찍고, 엔진 판마다 그 출력을 견준다(`cambc:tools/probes/README.md:21` "diff its output across engine versions").
  - 옛 엔진 바퀴를 받아 같은 탐침을 두 엔진에서 돌린다(`cambc:tools/probes/README.md:14`).
  - 실제로 패치마다 그렇게 했다: `5d8b29f6`(10-20, "Checked against engine v1_0_0 with probe-designs"), `08c02417`(11-04, 패치 노트를 YAML에 옮김), `d8b8da69`(11-09, 5.0.0과 5.0.1을 탐침으로 견줌).
- CI나 훅은 없다(`.github` 없음, 이력에도 없음). 레포 안에 엔진 상수와 YAML을 자동으로 견주는 스크립트는 10-20 뒤로 없다.

### 1.5 에이전트의 컨텍스트에 넣는 법

- `cambc:AGENTS.md:3`: "Always read `cambc-rules.yaml` if you haven't already. Your next message should mention reading the Cambridge Battlecode rules." 이 줄은 10-14 `31353267`("Update AGENTS.md", AI 꼬리말 없음, 사람이 직접 쓴 것으로 보임)에 들어왔다.
- 같은 파일은 읽는 순서도 정한다. YAML, C++ API, `tools/README.md`를 먼저 보고, 나머지 `docs/`(게임 사이트의 생성 사본)와 탐침은 "only when these can't answer"다(`cambc:AGENTS.md:5-8`). YAML은 문서보다 앞선다("it overrides `docs/`").
- 레인·병합·감독 브리프는 모두 첫 읽을거리로 `AGENTS.md`와 `cambc-rules.yaml`을 적는다(`cambc@51be4b29^:research/macro-2026-11-11/macro1/macro1-brief.md:6`, `.../charybdis/merge1-brief.md` "Read these first", `.../mac13-argo/BRIEF.md` "Start by reading").
- 그러니 "첫 턴부터 컨텍스트에"는 하네스가 파일을 끼워 넣는 것이 아니다. **지시문이 읽게 하고, 읽었다고 말하게 해서 확인하는 것**이다. 이 커밋들의 꼬리말은 Claude 모델이고 `Claude-Session` 꼬리말도 있다(`08c02417`). Claude Code가 `AGENTS.md`를 저절로 읽는지는 이 레포로 확인할 수 없다(미확인).

### 1.6 FCL과 우리에게 걸리는 차이 (추론)

- cambc 엔진은 닫혀 있어서 탐침 봇이 유일한 길이었다. FCL은 엔진 핵이 Rust로 주입되지만(`.venv/lib/python3.13/site-packages/fcode/_types.py:275`) 상수와 API 문서는 파이썬에서 읽힌다. 그래서 탐침의 일부는 "읽기"로 대신할 수 있고, 행동 규칙(순서, 동점, 경계)만 탐침이 필요할 것이다.
- 우리에게는 `docs/florent-docs.md`(긴 공식 문서 사본)가 있고 규칙 요약 파일은 없다(이 글은 그것을 만들자고 정하지 않는다).

```
git log --format='%h %ad %an | %s' --date=iso-local -- cambc-rules.yaml
for c in $(git log --reverse --format=%h -- cambc-rules.yaml); do git show $c:cambc-rules.yaml | wc -lc; done
git log --format='%an' -- cambc-rules.yaml | sort | uniq -c          # 37 / 4 / 1
git log --format='%s' -- cambc-rules.yaml | grep -c probe            # 22
git log --format='%an' -- tools/probes rules-verification | sort | uniq -c   # 59 / 3 / 1
git log --format=%B -- tools/probes rules-verification | grep -c Co-Authored-By   # 61 (of 63)
```

## 2. 지시문: `AGENTS.md`와 브리프

### 2.1 `AGENTS.md`는 짧게 지켰다

`AGENTS.md`는 135커밋 동안 바뀌었다(note:146). 날짜별 마지막 줄 수는 다음과 같다.

```
10-13:25 10-14:89 10-15:92 10-18:107 10-19:127 10-20:130 | 10-21:47 10-23:40 ... 11-05:50 11-10:49 11-11:57 11-14:59
```

- 첫 주에 130줄까지 불었다가 10-20/21에 47줄로 잘랐다. 도구의 자세한 것은 `tools/README.md`로 옮겼다(`ffc6b768` "Trim AGENTS.md (tool details move to tools/README.md)", `b561d30f` "concise AGENTS.md and tools README").
- 그 뒤로는 40–59줄에 머물렀다. 날짜 붙은 이력은 두 번 걸러 냈다(`dc15b8f2` 11-09 "drop the per-change history of ocean ... CHANGES.md holds it", `11ade1e3` 11-10 "drop fish and dated history"). 끝에 `2f2869b7`(11-14) "Clean up AGENTS.md"가 있다.
- 교훈은 규칙 절로 올렸다. 11-08/09 과적합 측정 직후 11-10 `09592509`에 "Overfit" 절이 들어왔다(note:152).
- 우리 `CLAUDE.md`의 "40줄 이하, 날짜 붙은 임시 규칙 금지"와 같은 꼴이다(추론: 우리 규칙이 이것을 본뜬 것인지는 기록을 보지 않았다).

```
prev=""; for c in $(git log --reverse --format=%h -- AGENTS.md); do d=$(git log -1 --format=%ad --date=short $c); \
  [ "$d" != "$prev" ] && echo -n "$d:$(git show $c:AGENTS.md | wc -l) "; prev=$d; done
```

### 2.2 레인 브리프: 같은 본문에 각도 한 단락

레인 브리프는 11-14 정리 때 지워져 `51be4b29^`에만 있다. 네 라운드가 보인다.

| 라운드 | 레인 | 출발점 | 시간 | 브리프 |
|---|---|---|---|---|
| macro1–6 | 6 | ocean `b7c87cf` | 8시간 이상 | `research/macro-2026-11-11/macroN/macroN-brief.md`, 각 75줄 |
| ATLAS..JANUS | 8 | charybdis `81fc6f968` | 19:00–23:00 UTC (11-11) | 노트만 남음(`research/macro-orchestrators-2026-11-11.md`) |
| mac13-* | 8 | charybdis | 11-13 02:00–10:00 UTC | `research/mac13-<이름>/BRIEF.md` |
| mx-* | 6 | charybdis 529, main `822f6253b` | 11-13 14:20–22:30 UTC | `research/overseer-mx-2026-11-13/orchestrator-brief.md` |

브리프의 짜임(macro1 기준, mac13·mx도 같은 뼈대).
1. **역할.** "You are an orchestrator ... You do not edit bot code yourself"(1행). mac13·mx에서는 레인에 이름(ARGO, RHEA)을 주고 끝나는 시각을 정한다("do not return before 10:00 UTC").
2. **작업 공간.** 자기 worktree와 브랜치, 다른 나무는 읽지도 말 것(5행; mx는 "Independence: work entirely on your own"). 얼린 기준 사본은 고치지 말 것. 기억 디렉터리에 쓰지 말 것. 컨텍스트가 요약되니 로그를 커밋하며 쓸 것.
3. **과제.** 매크로의 범위 열 가지(11행~). 손대지 말 곳(드래프트, 엠블럼). 목표 승률과 그 근거("A teacher bot ... wins 65%+ ... So a flat result means the approach isn't there yet").
4. **일하는 법.** 짓기 전에 생각하고 리플레이를 볼 것. "Go big and coherent. Avoid local maxima"(34행). "Priors are input, not verdicts"(35행). "Robust, not overfit"(36행). 2배 연료로 시험할 것.
5. **나눠 맡기기.** 구현 에이전트 → 그 에이전트가 띄우는 읽기 전용 감사 에이전트 → 고친 뒤 돌려줌 → 지휘자가 시험(43–46행). 구현 에이전트는 한 번에 1–2개.
6. **시험.** 기준 하나에만 댄다. 관문·서버 시험은 하지 않는다. 자기 씨앗 범위의 새 맵 묶음, 결정에는 1만 판 이상(58–59행).
7. **마무리.** 최선 봇을 자기 브랜치의 본선 폴더에 두고, 무엇을 해 봤고 왜 졌는지 적는다.
8. **각도.** 마지막 한 단락이다(75행). macro1–6은 evidence, theory, adversary, code structure, variation, time이었다. mx는 turns, enemy's view, flow of gems and gold, map sharing, turning points, terrain이었다(`overseer-mx-2026-11-13/README.md` 표). mac13은 "It is a starting angle, not a restriction"이라고 덧붙인다(`mac13-argo/BRIEF.md:30`).

macro1과 macro2의 브리프를 견주면 씨앗 범위(58행)와 각도(75행)만 다르다(`diff`, `dm-claims-check.md` 셈 2).

**브리프가 바뀐 것(macro1 → mac13 → mx).**
- 이전 라운드의 결론을 "priors"로 넘긴다. 단, 거부권은 주지 않는다. mx 브리프는 앞 라운드의 결론 하나("the mirror is near an equilibrium")가 teacher 봇과 어긋난다고 적는다(`cambc@51be4b29^:research/mx-crius/BRIEF.md`).
- 과적합 절에 "Be wary of gains that come only from exploiting the reference bot's own habits: it is also your only opponent here"가 더해졌다(mx).
- "Study real games ... After every A/B, find out *why* it moved"와 리플레이 도구 목록이 길어졌다(mx).
- 끝내는 절차가 엄해졌다. 띄운 하위 에이전트를 모두 멈추고 tmux를 지우고 확인하라는 것이다(mac13, mx).
- mx에서는 "Record and commit as you go ... A crash or API error must lose nothing"이 들어왔다.

### 2.3 감독(overseer)과 사람

- mx 라운드에는 감독 노트가 있다(`cambc@51be4b29^:research/overseer-mx-2026-11-13/README.md`). 감독이 하는 일은 넷이다.
  - **띄우기.** 레인 여섯에 씨앗 범위(dev, hold, 자기 범위)와 각도를 나눠 주고, 띄우기 전에 기준 대 기준 256판 연기 시험(50.0%)을 한다.
  - **다시 재기.** 레인이 2배 연료로 잰 최선을 감독이 **보통 연료 4만 120판**, 새 묶음으로 따로 다시 잰다. 같은 기준(529) 상대로는 `ia-contest`가 레인 읽기 51.1%에서 감독 읽기 50.3%(비김), `ia-prism-v1`이 53.3%에서 52.9%(유지)였다. `dnw-min`(레인 52.1%)과 `ia-final`(53.2%)은 그 사이 병합된 새 본선(530, 531)에 대고 49.0%, 49.3%였다. 이 둘은 기준이 달라 같은 비교가 아니다(같은 파일 표).
  - **운영.** 2시간 가까이 지나 돌아온 하위 에이전트를 다시 깨운다(32행). CPU 슬롯 환경 변수를 바로잡는다.
  - **병합.** 18:00에 하나를 main에 넣었다(40행).
- 사람이 한 일: 사용량을 아끼려고 레인 셋을 17:30에 끝냈다(35행). "Standing instructions (user)"로 다음 일의 규칙을 정했다(44행): 연료 절감은 행동이 같으면 합치기, 새 개선은 병합본에 대고 새 4만 판, 팀원의 서버 시험 요청은 허락. 레인의 읽기를 건너뛰게 한 것도 사람이다("reads skipped at the user's request").
- DM 87의 "메인 에이전트에게 진행을 묻고, 요약을 보고 바꾸거나 멈춘다"는 이 감독 꼴이다. 새로 보이는 것은 **감독이 레인의 수치를 다른 조건(보통 연료, 새 맵 4만 판)에서 다시 잰다는 것**이다. DM에는 이 이야기가 없다.

## 3. 레인과 병합을 실제로 어떻게 했나

### 3.1 git 위의 모습

- 병합 커밋은 113개다. 날짜별로는 10-19(29)와 10-23(19)에 몰리고, 11-02 뒤로는 11개뿐이다(`git log --all --merges`).
- 앞 시기(10-19..11-02)의 병합은 git 병합이다. `worktree-agent-<hex>` 브랜치(16개)를 서로나 main에 합쳤다(예: 11-01 `5776a431`, `757d6cdd`가 다섯 나무를 하나로). 감사 갈래(`audit/easy-*` → `audit/easy`, `p2/*` → `audit/p2`, 10-23)와 연료 갈래(`fuel/*` → `fuel/merge-1`, 10-22)도 있다.
- 뒤 시기(11-08..)의 레인은 **git 병합으로 합치지 않았다.** 병합 에이전트가 다른 레인의 차이(`patches/*.diff`, 각 나무의 `bots/variants/`)를 읽고 본선 사본에 **다시 옮겨 짓는다**("Port it to fit the base's code rather than pasting blindly", `merge1-brief.md`). 그 결과가 브랜치 하나(`charybdis-20261111`)로 main에 들어갔다(`81fc6f96` "Merge charybdis-20261111: the charybdis bot (CHANGES 507-515)").

### 3.2 병합의 네 단계 (11-11 charybdis)

1. **줄 세우기.** 레인마다 최선 봇을 보통 연료 4만 960판으로 재고, 1위를 바탕으로 삼는다(`planner-brief.md:23-30`).
2. **계획(planner).** 코드는 쓰지 않고 A/B도 돌리지 않는다. 승률 차례로 각 봇의 **차이 자체를 읽는다**(요약을 믿지 않음, 50행). 봇을 논리 단위의 변경으로 쪼갠다. 각 변경의 증거, 겹침을 적는다. 겹치면 하나를 고르거나 합치는 규격을 쓴다(55행). KEEP/CONSIDER/DROP으로 나눈다(58행). "No change is too small to keep"(61행). 기계적 버그 고침은 비긴 승률로도 넣을 수 있다고 표시한다(63행).
3. **계획 감사.** 계획을 따로 감사하고 고친다(`merge1-brief.md:8` "already revised after an independent audit; the audit is `plan-audit.md`").
4. **병합 1단계(KEEP), 그다음 2단계(CONSIDER).** 큰 것은 하나씩, 작은 것은 계획의 묶음으로 넣는다(25행). 단계마다 다음을 한다.
   - **옮기기.** 빌드하고, 잠깐 두어 보고, 계획이 요구하면 켜짐 횟수를 센다.
   - **감사.** 읽기 전용 감사 에이전트가 "nothing dropped, nothing silently changed, the base's behaviour preserved"를 본다(32행).
   - **A/B 둘.** 후보를 옛 본선(ocean-main)과 병합 전 바탕(charybdis-base)에 동시에 댄다(40–41행).
   - **결정**(44행~). 바탕 상대 승률이 직전 상태보다 높고, 옛 본선 상대 승률이 직전보다 낮지 않으면 넣는다. ±0.7점 안이면 새 2만 판을 더 둔다. 지면 CONSIDER 끝으로 보낸다. 2배 연료에서만 이긴 것은 "candidate for later fuel optimization"으로 둔다.
   - 2단계(CONSIDER)는 "Merge one only on a clear win-rate improvement"이고, 1단계 결과는 KEEP 둘을 넣고 둘을 CONSIDER로 넘겼다(`merge2-brief.md` 첫 단락). 2단계에서는 A/B가 셋이다.
5. 그 뒤 다음 레인 라운드(ATLAS..JANUS)는 병합된 charybdis `81fc6f968`에서 시작했다(`macro-orchestrators-2026-11-11.md:3`).

### 3.3 CHANGES.md에 보이는 묶음과 사람의 판정

- 병합 결과는 번호 묶음으로 남는다. 예: "CHANGES 507-515"(`81fc6f96`), "CHANGES 485-491"(`16d6f780` "Merge ocean-removals into main: the new bots/ocean base").
- 관문이 끝나지 않았거나 ZONE인 것을 사람이 넣었다(note:25, note:145). mx 라운드의 `ia-prism-v1`은 "Not yet gated or live; a fuel pass first"인 채로 530번으로 들어갔다(`overseer-mx-2026-11-13/README.md:40-41`).

## 4. 맵 생성기와 과적합 막기

note는 mapgen을 "seed로 새 묶음"(note:43)까지만 다뤘다. 더 본 것은 다음과 같다.

- **첫날부터 있었다.** 10-13 `4f81026a` "Add a seeded map generator and 60 generated maps"가 첫 커밋이고, 같은 날 `114b7003`에서 120장으로 늘려 "test on all of them by default"로 했다. 래더 맵에 맞추기 전에 생성 맵이 기본 시험장이었다. 그는 DM 14에서 FCL에 대해 "luckily i used [the generator] to make the base bot before hardcoding"이라고 했다. cambc에서도 같은 순서였다.
- **래더 맵에 보정했다.** 보정판이 넷이다(`cambc:tools/README.md:82-86`).
  - 보정 2: 11-05의 래더 맵 128장에 크기·제단·캠프 구성 등을 맞췄다.
  - 보정 3(`ladder-v2`, 11-08): 수치 지표 41개와 비율 지표 33개에서 래더와 p < 0.01로 어긋나는 것이 없다. 옛 `ladder`는 8개가 어긋났다.
  - 보정 4(`ladder-v3`, 11-12): 새로 나온 05 맵 40장의 꼴을 래더 출현 비율대로 섞었다.
  - 보정은 래더 맵의 **통계**에만 맞춘다. 맵 그 자체를 외우지는 않는다.
- **판정용과 견딤용을 나눴다.** `varied`, `fixed`, `paradigms`는 래더에 없는 꼴(연결 안 된 스폰, 벽 많은 맵, 낯선 배치 12종)이다. 이것들은 "for robustness, not to judge a change"로 적혀 있다(`cambc:tools/README.md:88`, `:99`, `:174`).
- **묶음을 바꿔도 판정이 같은지 쟀다.** `ladder-v2`, `-v3`, `-v4` 각 1만 240장에서 두 봇의 차이는 +8.2, +8.1, +8.4였다. "A newer mix is a closer target, not a different answer"(`cambc:tools/README.md:175`).
- **씨앗 관리.**
  - 레인마다 dev, hold, 자기 범위의 씨앗을 겹치지 않게 나눴다(`overseer-mx-2026-11-13/README.md` 표; macro1–6은 100001–109999, 200001–209999 ...).
  - 확인은 "a suite no A/B has used"에서 한다(`cambc:AGENTS.md:33`).
  - 같은 씨앗은 같은 맵을 바이트 단위로 다시 만든다(`cambc:tools/README.md:80` "same-seed suites are byte-identical", `cambc:maps/SUITES.md`).
- **코드 쪽 가드.** `AGENTS.md`의 Overfit 절, 맵 식별 조회가 없는지 본 감사(`c5ec61c4`, note:160)가 있다. 레인 브리프는 "It has to work on maps nobody has seen"이라고 적는다.
- **그래도 모자랐다.** 생성 맵 위의 로컬 관문은 서버의 부호를 맞히지 못한 적이 있다. 그 원인은 맵이 아니라 상대 모형이었다(note:52, note:63-64, note:173). DM 81의 "생성 맵이 과적합을 막은 주된 장치"는 cambc에서는 반쪽이다(`dm-claims-check.md` 16).

## 5. 앞선 글(`docs/reference-cambc-autumn.md`)의 정정

| 줄 | 앞선 글 | 정정 | 근거 |
|---|---|---|---|
| 110 | 규칙 탐침의 첫 추가를 "(10-22)"로 셌다 | 탐침은 10-13 첫 YAML 커밋부터 있었다(22개). 10-22는 `rules-verification/`에서 `tools/probes/`로 옮긴 날이다. 그 줄의 단서("11-14 정리 때 옮겨진 파일은 날짜가 늦게 잡힌다")는 있었지만, 이 항목은 10-22 이동 때문에 늦게 잡혔다 | `d859b0ec`(10-13), `b561d30f`(10-22) |
| 20 | "아이디어는 `params::<이름>` 스위치로 넣는다"를 일반 단계로 적었다 | 스위치 거르기는 주로 11-03..11-10의 관문 시기에 쓰였다. 레인 라운드와 병합(11-11..13)은 스위치 없이 사본을 바로 고치고 차이를 `patches/*.diff`로 남겼다. 둘 다 그들의 방식이다 | `merge1-brief.md:27`, `macro-orchestrators-2026-11-11.md:3-15`, `582229a8`, `b7e6ece5` |
| 141 | "planner, auditor, 병합 에이전트 둘이 나머지를 한 변경씩 옮겼다" | 큰 변경은 하나씩, 작은 것은 계획의 묶음으로 넣었다. 감사는 두 층이다(계획의 감사, 병합 단계마다의 차이 감사). 병합 판정은 기준 둘(옛 본선, 병합 전 바탕)에 동시에 댔다 | `merge1-brief.md:8`, `:25`, `:32`, `:40-41` |
| 140–141 | 여섯 조정자와 여덟 조정자를 다뤘다 | 라운드는 넷이었다: 6(macro1–6), 8(ATLAS..JANUS), 8(mac13, 11-13 새벽), 6(mx, 11-13 낮). 뒤의 둘은 감독 노트와 함께 있다. mx에서는 감독이 레인 수치를 보통 연료로 다시 쟀다(2.3절) | `git ls-tree 51be4b29^ research/`, `overseer-mx-2026-11-13/README.md` |
| 3절 "사람이 한 일" | 목표·예산, ZONE 넣기, `AGENTS.md` 고치기 | 하나를 더한다: 사용량 때문에 레인을 일찍 끝내고, 라운드 도중에 "standing instructions"로 규칙을 바꿨다 | `overseer-mx-2026-11-13/README.md:35`, `:44` |
| 3절 "`AGENTS.md`가 에이전트를 묶는 방식" | 규칙 YAML을 읽고 읽었다고 말하게 한다 | 맞다. 다만 YAML의 바탕이 된 계획서(간결함, 탐침 하위 에이전트 8개, fresh-agent test)와 UNSW 규칙 파일이라는 앞선 판이 있었다는 것이 빠졌다 | 1.1절 |

앞선 글의 나머지(관문 수치, 몸, 서버 짝, 알고리즘 표)는 이번 읽기와 어긋나는 것을 찾지 못했다. 다시 대조하지는 않았다.

## 6. 우리에게 옮길 꼴 (제안, 채택 아님)

판단 노드 트리의 마스터 룰(골격에 편향을 넣지 않음)과 MIT 준비(`MIT-PREP.md`)에 닿는 것만 적는다. 모두 게임과 무관한 일의 꼴이다.

1. **규칙 파일을 공개 첫날 짓는 계획서.** 간결함 우선, 애매한 것만 탐침으로 정하기, 하위 에이전트마다 질문 하나와 돌려줄 증거, fresh-agent test. YAML에는 규칙만 두고 출처는 따로 둔다. 엔진과 어긋나면 사람에게 먼저 알린다.
2. **레인 브리프 = 같은 본문 + 각도 한 단락.** 레인 사이에 씨앗 범위를 나눈다. 구현은 하위 에이전트에게 맡기고 감사를 거친다.
3. **병합은 계획 → 계획 감사 → KEEP → CONSIDER.** 계획자는 요약이 아니라 차이를 읽는다. 기준은 둘(옛 본선, 병합 전 바탕)이다.
4. **감독이 레인 수치를 다른 조건에서 다시 잰다.** 같은 기준에서 레인 +1.1이 보통 연료에서는 비김(+0.3)으로 읽혔다. 또 병합된 새 본선에 대고 다시 재면 둘이 비김 아래였다.
5. **판정용 맵과 견딤용 맵을 나눈다.** 생성기를 래더 통계에 맞추고 맞춤을 검정한다. 다만 이 꼴이 상대 모형의 충실도를 대신하지는 못했다.
