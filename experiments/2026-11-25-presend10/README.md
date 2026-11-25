# presend10 (2026-11-25): 보내기 전 고침 짓기의 확인
설계와 결과: `docs/build-presend10-2026-11-25.md`. 서버 행동 없음. 리플레이는 스크래치(`presend10/`, `up10/`).
| 일 | 명령 | 출력 |
|---|---|---|
| 올림 꼴(+REPORT) 폴더 | `python3 -I $E/mkup10.py $UP10` | `mkup.txt` |
| 격자(끈 같음, CPU) | `S=$S bash $E/run.sh idbase20 idrelay20 idring20 idfold20` (idref는 b1e3fix 것) + `identity.py` | `identity.txt`, `rows_id*.jsonl`, `cpu_grid*.txt` |
| 서버 판 다시 두기(플레인+REPORT) | `UP10=$UP10 python3 -I $E/runb10.py {base,relay,ring,fold} --jobs 3` | `runb10_*.log`, `runs_*/`, `armcheck.txt` |
| RELAY20 세기 | `python3 -I $E/relay35.py > $E/relay35.md` | `relay35.md/json` |
| RING20 판가름 | `python3 -I $E/ringdec.py` | `ringdec.txt` |
| 코어 붙듦·B1 단위 점검 | `python3 -I $E/corehold_test.py` | (OK) |
| 린트, 시험 | params_lint, upload_lint, shadow_lint, unittest | `*_lint.txt`, `tests.txt` |
| CPU 혼자 다시 | `cpu_rerun.py`, `cpu_grid_rerun.py` | `cpu_rerun.txt`, `cpu_grid_rerun.txt` |
