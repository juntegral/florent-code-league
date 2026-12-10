# 들여온 것

`harness/core/`는 `juntegral/judgment-node-tree`의 `harness/core/`에서 복사했다. 커밋: 990a695. 바탕은 `7601f68`이고, 그 뒤 둘째 점수 `m`(여유)을 더한 수정이 들어 있다(바뀐 파일: `backend.py`, `race.py`, `record.py`, `run_race.py`, `backends/command.py`). 명세는 그 레포의 `harness/core_spec.md`(10절)다. 뺀 것: `backends/h1.py`(그 레포의 게임·엔진용), `tests/`, `smoke/`, `results/`. 여기서 고치지 않는다. 고칠 일이 생기면 원본을 고치고 다시 들여온다.

`harness/eval/`(판정 명령 `eval BASE HEAD`의 핵심)는 `juntegral/judgment-node-tree`의 `harness/eval/`에서 복사했다. 커밋: 67efe09. 복사한 것: `__init__.py`, `adapter.py`, `cache.py`, `gsprt.py`, `judge.py`, `runner.py`, `tree.py`, `DESIGN.md`. 뺀 것: `tests/`, `oc_sim.py`, `results/`. 여기서 고치지 않는다(이 파일들의 바이트는 판정기의 도구 키에 들어간다). Florent 어댑터는 `tools/eval/florent.py`, 진입점은 `tools/eval/eval.py`, 인수 시험은 `experiments/2026-12-10-judge/`.
