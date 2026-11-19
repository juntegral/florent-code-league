# 한 반복의 계약 (제안자용)

설계 전부는 `docs/loop-v0.md`. 여기에는 계약만 있다. 반복마다 새 컨텍스트로 시작하고 상태는 모두 파일이다.

**읽을 것(이 순서, 이것만):** `loop/STATUS.md`(멈춤 여부) → `loop/state.json`(챔피언, 반복 번호 `iteration`) → `loop/queue.md`(열린 축 맨 위) → `loop/ledger.jsonl`의 마지막 5줄 → `loop/reports/latest.md`(지난 반복의 패배 표) → 챔피언 봇 코드. 멈춤(`STATUS.md`의 "멈춤")이면 아무것도 만들지 말고 그 이유를 사람에게 알린다.

**만들 것:** 번호 `N = iteration + 1`. 후보 **하나**: `bots/cand_NNN/`(챔피언 폴더의 사본에서 고침, NNN은 세 자리 0 채움) 또는 챔피언의 설정 진입 파일 하나(`--candidate PATH`로 알림). 한 반복에 바꾸는 것은 하나이고, 기본 꺼진 스위치 뒤에 둔다. `loop/proposals/NNN.md`에 적는다: 어느 축인지, 무엇을 왜 바꿨는지, 기대하는 결과(어느 맵 종류에서 얼마나), 패배 표의 어느 줄을 겨냥하는지. 근거 없는 문장은 "추론"이라고 쓴다.

**고칠 수 있는 경로:** `bots/`, `loop/proposals/`, `loop/queue.md`. 그 밖의 파일(심판, 하네스, 맵, 은행, 원장, 상태, 선언)을 바꾸면 반복은 무효가 된다. 연속 무효 3번이면 루프가 멈춘다.

**부를 명령(루트에서):**
- `python3 -I loop/run_iteration.py --propose-done N [--axis AXIS] [--candidate PATH]` : 선언 → 심판 → 원장 → 교체 → `STATUS.md`.
- 결과는 `STATUS.md`, `loop/ledger.jsonl`의 마지막 줄, `loop/reports/latest.md`에서 읽는다.
- 대전을 직접 돌려 후보를 시험하는 것은 자유이나, 그 결과는 통과의 근거가 아니다. 심판의 줄만 근거다.

**하지 말 것:** 채점용 맵 다섯(이름도 포함)을 어느 파일에도 쓰거나 열기·실행하지 않는다(`harness/pool_split.json`의 `score`). 심판·하네스·맵 은행·선언·원장을 읽는 것 말고는 건드리지 않는다. 래더 결과로 챔피언을 바꾸지 않는다. `fcode submit`·로그인·커밋의 대리 실행을 하지 않는다(사람이 맡긴 범위만). 모델 이름을 산출물에 쓰지 않는다. 판정을 스스로 선언하지 않는다("이겼다"는 가설일 뿐이다).
