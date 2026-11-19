# 한 반복의 계약 (제안자용)

설계 전부는 `docs/loop-v0.md`. 여기에는 계약만 있다. 반복마다 새 컨텍스트로 시작하고 상태는 모두 파일이다.

**읽을 것(이 순서, 이것만):** `loop/STATUS.md`(멈춤 여부) → `loop/state.json`(챔피언, 반복 번호 `iteration`) → `loop/queue.md`(열린 축 맨 위) → `loop/ledger.jsonl`의 마지막 5줄 → `loop/reports/latest.md`(지난 반복의 패배 표) → 챔피언 봇 코드. 멈춤(`STATUS.md`의 "멈춤")이면 아무것도 만들지 말고 그 이유를 사람에게 알린다.

**반복 번호.** `N = iteration + 1`. 번호는 판정이 나면(통과·기각·판정 불가) 오른다. 무효(보호 점검 실패, 끈 스위치 점검 실패)는 올리지 않는다: 같은 N을 다시 쓰고, 선언 파일은 `NNN-2.json`처럼 덧붙는다(제안서는 그대로 `loop/proposals/NNN.md`).

**만들 것:** 후보 **하나**. 폴더 `bots/cand_NNN/`(NNN은 N을 세 자리로, 챔피언 폴더의 사본에서 고침) 또는 진입 파일 하나(예: `bots/cand_NNN/main_off.py`처럼 폴더 안의 다른 진입 파일). 폴더는 안에 `main.py`(제출용)가 있어야 하고 `python3 -I loop/run_iteration.py`가 그 폴더를 후보로 받는다. 폴더가 `bots/cand_NNN/`이 아니거나 진입 파일 하나면 `--candidate PATH`로 알린다. 한 반복에 바꾸는 것은 하나이고, 기본 꺼진 스위치 뒤에 둔다. `loop/proposals/NNN.md`에 적는다: 어느 축인지, 무엇을 왜 바꿨는지, 기대하는 결과(어느 맵 종류에서 얼마나), 패배 표의 어느 줄을 겨냥하는지. 근거 없는 문장은 "추론"이라고 쓴다.

**업로드 검사.** 후보의 `main.py`는 `python3 -I tools/upload_lint.py <후보>`를 통과해야 한다(글자 그대로의 최상위 `class Player`, `exec`·`eval`·`compile`(`re.compile` 제외)·`marshal`·`importlib`·`__import__`·`builtins`·`types.CodeType` 없음, 네이티브 확장자 없음, 파일·크기 한도). `Player = make_player(...)` 꼴은 로컬 엔진은 받지만 서버가 거절한다: `class Player(_Base):` 꼴로 쓴다(`bots/v1/main.py`). 심판의 건강 점검이 먼저 이것을 돌리고 실패면 게임 없이 기각한다. 진입 파일 하나는 그 파일을 `main.py`로 친 가상의 폴더로 본다(형제 파일을 import하지 못한다).

**점수가 둘이다.** d = 승패(쌍마다 −1..1), m = 여유(−0.5..0.5, 모은 티타늄의 몫. 코어가 깨지거나 항복한 판은 이긴 쪽 1, 진 쪽 0). 닮은 봇끼리는 d가 0에 몰리므로 고르기는 m으로, 새 맵 확인은 m이 2 SE를 넘고 d의 맵 단위 평균이 0 이상일 때, 풀 확인은 d(m은 참고), 건틀릿은 d로 본다. 표에는 둘 다 있다.

**끈 스위치(선택):** 후보가 기본 꺼진 스위치 뒤에 있으면 `loop/proposals/NNN.md`에 `off_candidate: <bots/ 아래 경로>` 한 줄로 스위치를 끈 설정(봇 폴더 또는 진입 파일, 예: `bots/cand_NNN/main_off.py`)을 알린다. 심판이 그것과 챔피언이 같은 판에서 같은 결과(승자, 모은 티타늄)를 내는지 보고, 다르면 반복은 무효다. 줄이 없으면 점검은 건너뛰고 원장에 "끈 스위치 점검 없음"이 남는다.

**표적 상대(선택):** `loop/proposals/NNN.md`에 `target: <상대 풀의 봇 경로>` 한 줄을 쓰면(격차 장부의 상대 X를 겨냥할 때) 고르기·새 맵·풀 확인을 "챔피언과의 대결"이 아니라 같은 맵·seed에서 (후보 대 표적) − (챔피언 대 표적)의 차이(Δm, Δd)로 가르고, 후보 대 챔피언의 d가 −2 SE 아래면 기각한다(`champion_guard`). 표적이 `loop/opponents.json`에 없으면 반복은 무효다. `bots/_probe/` 아래 표적은 원장에 `local_target: true`가 남는다. 줄이 없으면 지금 규칙(후보 대 챔피언).

**고칠 수 있는 경로:** `bots/`, `loop/proposals/`, `loop/queue.md`. 그 밖의 파일(심판, 하네스, 맵, 은행, 원장, 상태, 선언, `tools/`)을 바꾸면 반복은 무효가 된다. 연속 무효 3번이면 루프가 멈춘다.

**부를 명령(루트에서):**
- `python3 -I loop/run_iteration.py --propose-done N --workers 4 [--axis AXIS] [--candidate PATH]` : 선언 → 심판 → 원장 → 교체 → `STATUS.md`. 심판은 3분쯤 걸리니 **백그라운드로 돌리고 끝날 때까지 기다린다**(`--workers`는 4까지).
- 결과는 `STATUS.md`, `loop/ledger.jsonl`의 마지막 줄, `loop/reports/latest.md`에서 읽는다.
- 직접 시험해도 되는 맵: 개발용 `maps/dev/`와 풀의 고르는 용 다섯(`harness/pool_split.json`의 `split.select`). 은행의 새 맵(`maps/bank/`의 fresh)과 풀 확인용은 쓰지 않는다(심판의 확인에 남겨 둔다). 직접 돌린 결과는 통과의 근거가 아니다. 심판의 줄만 근거다. 실제 대전은 동시에 4 프로세스까지.

**하지 말 것:** 채점용 맵 다섯(이름도 포함)을 어느 파일에도 쓰거나 열기·실행하지 않는다(`harness/pool_split.json`의 `split.score`). 심판·하네스·맵 은행·선언·원장을 읽는 것 말고는 건드리지 않는다. 래더 결과로 챔피언을 바꾸지 않는다. `fcode submit`·로그인·커밋의 대리 실행을 하지 않는다(사람이 맡긴 범위만). 모델 이름을 산출물에 쓰지 않는다. 판정을 스스로 선언하지 않는다("이겼다"는 가설일 뿐이다).
