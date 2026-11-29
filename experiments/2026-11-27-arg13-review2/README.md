# 논증 13 §12–§13 2회차 검토의 스크립트와 출력

- `fix13.py`, `k2band.py`: `experiments/2026-11-27-arg13-fix/`의 것을 고치지 않고 복사(상대 경로가 형제 폴더를 가리키므로 이 폴더에서 돌림). 출력 `fix13_log_rerun.txt`, `k2band_log_rerun.txt`는 원본 로그와 첫 줄(명령 줄)만 다르고 같다. `fix13_rows.jsonl.gz`도 바이트까지 같았다(확인 뒤 지움).
  - `FLORENT_SCRATCH=<scratch>/florent PKG3SRV=<scratch>/arg13fix/baselog python3 -I fix13.py > fix13_log_rerun.txt`, `python3 -I k2band.py > k2band_log_rerun.txt`
- `tickets.py` -> `tickets_log.txt`: 12.1 규칙 1에 드는 `ops/challenges.jsonl`의 줄(읽기만). match_info는 열지 않음.
- `binom.py` -> `binom_log.txt`: 띠 꼬리와 n6의 상대별 바탕 몫.
