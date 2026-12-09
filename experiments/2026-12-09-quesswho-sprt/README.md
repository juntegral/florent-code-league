# quesswho의 GSPRT를 우리 쪽에서 다시 돌림 (2026-12-09)

`sm.py`는 `subscribe-to-fish/tools/sprtmath.py`를 그대로 복사한 것(차이 없음, `diff` 확인), `sim.py`는 독립 판 가정(짝 설계의 최악)으로 효과별 통과율과 평균 판 수를 잰다. 독립 검토(`docs/reference-quesswho/synthesis.md` R2)가 쓴 수치의 근거다. 다시 돌리기: 이 폴더에서 `python3 -I -B -c "import sys; sys.path.insert(0,'.'); exec(open('sim.py').read())"`.
