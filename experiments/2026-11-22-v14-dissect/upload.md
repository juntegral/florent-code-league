# v14 해부 팔 올림과 1위 팀 해부 티켓 (2026-11-22 16:0x–16:2x UTC)

- 예상: `docs/selection-argument-7.md` 14절과 14.1(커밋 76ca424, 판을 보기 전).
- 올림
  - `.venv/bin/fcode submission upload bots/v14 --name v14A --json` → `{"id": "926dc6f0-e42e-4923-9a09-19758b6132dd", "version": 13}` (팔 A = SHIP3 + claim.first + claim.contest, 표시 켬)
  - 팔 C: `bots/v14/*.py`를 스크래치 폴더에 복사하고 `main.py`를 `main_armC.py`로 바꿔 올림 → `{"id": "ac25c60d-b8f1-45da-ad01-3a7fc87baf2d", "version": 14}` (SHIP3 + tidef2, 표시 켬). 두 폴더 모두 `tools/upload_lint.py` 0건.
  - **배운 것: 올리면 그 판이 곧바로 활성이 된다**(올린 뒤 `submission list`에서 v14C가 Active). 몇 초 동안 v14C가 활성이었다.
- 티켓(`ops/challenge.py dissect`, 상대 EMPEROR Tung, 맵 heimaey·tjorn·senja·dovre·hallands, C는 앞 셋)
  - B(서버 판 12, 활성 그대로): 9b439a18-02e8-438c-9299-839da5ee45cb. 상대 판은 이 경기의 판으로 A, C를 고정(`--match`).
  - A(활성 13): 679ade93-9aee-4d56-848c-3614052cab04
  - C(활성 14): 72c9999d-1ed1-4d28-a410-9cab1bd91384
  - 경기의 우리 판은 보낼 때 정해진다(`fcode match info`의 teamBVersion: B 12, A 13). 그래서 보낸 뒤 바로 활성을 바꿔도 된다.
- 끝: `fcode submission activate 12` → "Version 12 is now the active submission." `ops/state.json` expected_active = 12. selfcheck active OK.
