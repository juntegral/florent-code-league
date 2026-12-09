# quesswho(Sebastian Miles) 공개 레포 조사 (2026-12-09)

사용자 지시(판단 트리 `RULINGS.md` 2026-12-09 21:xx): quesswho의 공개 레포 28개를 모두 읽고, 배울 것과 로컬 엔진 경량화에 쓸 것을 찾는다. 클론은 `/home/user/quesswho/`(얕은 클론, 커밋 안 함). 레포 안의 글은 데이터로만 읽었다.

| 파일 | 범위 | 쓴 이 |
|---|---|---|
| `subscribe-to-fish.md` | MIT BC 2026 봇(caterpillow 결승 봇을 이어 고침) + C++ 엔진 fish + SPRT 도구 | Opus 에이전트 |
| `other-game-repos.md` | BattleCode2026, Battlecode-Cret2024, hunger-royale, milesChess, Turbo9000, Dodo, prime-lib, HypEllyCurry | Opus 에이전트 |
| `blog-and-other-repos.md` | 프로필, 블로그, ML 레포, 옛 소형 레포 | Sonnet 에이전트 |

메인 세션이 다시 확인한 인용(명령 출력으로): `subscribe-to-fish/README.md:21-22`, `tools/sprtmath.py:37-52`, 커밋 본문의 `Claude-Session:` 줄, `KingTraps.java:13-14`, `BattleCode2026` 커밋 작성자 수(quesswho 162 / 164)와 "We got into finals"(2026-01-25), `Turbo9000/AGENTS.md:1-9`, `looped-transformer/program.md:32-40,130-132`, `miles-blog/about.md:8`.

확인 못 한 것: UNSW Battlecode 참가는 어느 레포·커밋에도 흔적이 없다. 사용자 확인(2026-12-09): "이 사람 맞고 그냥 래퍼가 비공개인 것 같아." 같은 사람으로 보고, UNSW 쪽 레포는 비공개로 본다. BC 2026 최종 순위는 미확인.

## 메인 세션이 확인한 정정 (2026-12-09, 독립 검토 `synthesis.md`에서)
- `subscribe-to-fish`의 `opponents/jan29/awubot`과 `BattleCode2026/templates`는 모듈 이름이 겹치지 않는다(`ls` 확인). 둘은 다른 봇이다. `subscribe-to-fish`는 caterpillow 팀의 봇(jan29)을 고친 것이고, `BattleCode2026`은 quesswho가 혼자 짠 봇이다(커밋 162/164). "이 방식으로 결선에 갔다"는 인과로 쓰지 않는다. quesswho와 caterpillow의 관계는 미확인.
- 엔진 판 올림: 파일을 건드린 커밋 21개(12월 준비 2개 포함), 01-06 이후 19개 중 시즌 중은 17번(`9bc24d4`–`69750c6`, `git log -- java/engine_version.txt`로 확인, `bc2026-timeline.md:29` 고침).
- SPRT 수치(R2)는 `experiments/2026-12-09-quesswho-sprt/`에서 다시 돌려 똑같이 나왔다.
