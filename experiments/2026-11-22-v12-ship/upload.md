# v12 올림 (2026-11-22)

- 명령: `.venv/bin/fcode submission upload bots/v12 --name v12 --json`
- 출력: `{"id": "64098a35-477d-4236-8896-44058a7dd8e4", "version": 11}` (올리면 활성이 된다)
- 항목: SHIP2 = v11 SHIP + `turret.hold` + `line.duel2`(`bots/v12/entries.py`, `main.py` = `c_report.py`)
- 근거: `docs/decisions.md` 2026-11-22 04:1x(verify 거둠), 로컬 점검 `experiments/2026-11-21-v12-local/record.json`의 "ship2"(같음, 안전, 장면, heimaey B 붕괴 사라짐, Leviathan 대역 총포 처치 31 대 31). 올리기 전 `tools/upload_lint.py bots/v12` 0.
- 판정 계획: 논증 3 8절과 13.2, 그리고 논증 4 13.2의 판정 규칙. band 짝 블록은 SHIP(서버 판 10)과 견주고 상대별로 나눈다. `line.duel2`와 `turret.hold`의 서버 장면은 깊은 읽기 에이전트가 미리 적은 정의로 읽는다.
- `ops/state.json`: expected_active 11, candidate_version 11.
