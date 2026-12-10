# mit27 → juntegral/mitbc27-scaffold

이 폴더의 내용(MIT Battlecode 2027 준비: `PLAN.md`, `Rng`·`BcMeter`와 시험, BC2026 공구)은 2026-12-10에 비공개 레포
**`juntegral/mitbc27-scaffold`** 커밋 `27d5db4`로 옮겼다(옮기기 전 마지막 상태는 이 레포 `71cb3fb`의 `mit27/`).

- `PLAN.md` → 그 레포 루트 `PLAN.md`(골격/연구 나눔 표시). 2.3–2.8은 `research/<주제>/README.md`(연구 가설, 기본값 아님).
- `src/m27/{Rng,BcMeter}.java`, `test/m27/`, `fixtures/m27burn/`, `tools/check_parts.sh`, `results/check_parts.jsonl` → `scaffold/bot/common/`.
- `tools/{setup,snapshot,match}.sh`, `tools/scan_log.py`, `SCAFFOLD.lock` → `scaffold/tools/bc/`.
- 공식 BC2026 scaffold 클론은 커밋하지 않는다. 다시 받는 법: 그 레포 `scaffold/tools/bc/README.md`.

MIT 준비 실험은 이제 그 레포에서만 한다.
