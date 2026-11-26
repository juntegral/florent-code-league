# build-stateslot (2026-11-26): 빌더 상태 칸, 한 곳의 해제, task_drop 줄

설계와 결과: `docs/build-stateslot-2026-11-26.md`. 서버 행동 없음(올림·활성·티켓 없음). 리플레이와 stderr는 스크래치(`$S` = 스크래치의 `ss/`). 실패한 명령은 `EXIT n`을 찍는다(이번 0건).

| 일 | 명령 | 출력 |
|---|---|---|
| 격자 나무(ref = e24130f v20, cand = fc9572e) | `mkbots.py` 두 번 | `mkbots.txt` |
| 격자 48짝(끈 같음) | `S=$S bash run.sh idref idcand` + `identity.py` | `run_*.log`, `rows_*.jsonl`, `identity.txt` |
| 격자 CPU | `python3 -I cpu_grid.py` | `cpu_grid.txt` |
| 올림 꼴 폴더(base, tasklog) | `python3 -I mkup.py $S/up fc9572e` | `mkup.txt` |
| 서버 판 35 다시 두기(base, tasklog) | `UPSS=$S/up python3 -I runss.py --jobs 4` | `runss_log.txt`, `runs/<판>.json` |
| task_drop 세기 | `python3 -I tdcount.py > tdcount.md` | `tdcount.md`, `tdcount_fates.json` |
| 린트 | params_lint(owners 8), shadow_lint, upload_lint | `params_lint.txt`, `shadow_lint.txt`, `upload_lint.txt` |
