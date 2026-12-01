# v38 안전 점검 (2026-11-29)

V38 = V35T + `defense.sen_face` + `ring.cover_early`(v37 짓기의 두 스위치). 명령: `fcode run <A> <B> maps/<맵>.map26 --seed 1 --tle 10 --json`, 올림 폴더는 `experiments/2026-11-29-v37/mkup.py OUT --src bots/v15`.

| 판 | 이긴 쪽 | 끝 | A 모은 Ti | B 모은 Ti |
|---|---|---|---|---|
| v38 대 v35t dovre | A(v38) | r1000 Ti | 4150 | 3980 |
| v35t 대 v38 dovre | B(v38) | r1000 Ti | 3290 | 5310 |
| v38 대 v35t fano | B(v35t) | r319 코어 | 600 | 1840 |
| v35t 대 v38 fano | B(v38) | r273 코어 | 370 | 2010 |
| v38 대 v35t hallands | B(v35t) | r1000 Ti | 1070 | 7150 |
| v35t 대 v38 hallands | B(v38) | r1000 Ti | 1070 | 7150 |

v38 4승 2패. 예외 0, 시간 초과 0(stderr는 진행 줄뿐). hallands는 두 방향이 같은 수 — 자리가 정함. dovre는 자리 A가 이긴 유일한 판.
