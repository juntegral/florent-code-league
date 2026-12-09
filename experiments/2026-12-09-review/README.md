# 2026-12-09 독립 검토의 Florent 셈

사용자 요청("우리 구조 중에서 좀 구시대적이거나 좀 별로일수 있는거 있어? 독립적으로 한번 봐바")으로 띄운 독립 검토자(치우침, 판정 통계)가 쓴 스크립트다. 판단 트리 `SCAFFOLD-NOTES.md` 13절이 이 결과를 쓴다. 게임과 무관한 모의 실험은 판단 트리 `harness/review-2026-12-09/`에 있다.

| 파일 | 무엇 | 명령(레포 뿌리에서) | 메인 세션이 다시 돌림 |
|---|---|---|---|
| `seed_sens_all.py` → `.out` | 같은 지도·자리에서 seed만 바꾼 판이 갈리는 비율 | `python3 -I -B experiments/2026-12-09-review/seed_sens_all.py experiments` | 예, 검토자 출력과 같음 |
| `diff_icc.py` → `.out` | 짝 차이의 지도 안 상관(ICC)과 설계 효과 | `python3 -I -B experiments/2026-12-09-review/diff_icc.py experiments` | 예, 같음 |
| `empty_base_rate.py` → `.out` | 공개 지도 15장에서 코어 r²≤32 안 지을 수 있는 칸 중 빈 땅의 비율 | `python3 -I experiments/2026-12-09-review/empty_base_rate.py tools/mapgen maps` | 예 |
| `seed_sens.py`, `scan_florent.py`, `opp_kinds.py`, `gate_calc.py`, `empty_base_rate_cheb6.py` | 위의 앞 단계와 곁가지 | 각 파일 머리 | 아니오(근거로 쓰지 않음) |
