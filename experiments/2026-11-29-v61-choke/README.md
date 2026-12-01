# v61 지도별 짓기 실험 (andoya, sognefjord, aland, tjorn, hallands, lofoten)

설명과 판정은 `docs/build-v61-choke-2026-11-29.md`. 여기는 명령과 표.

- 올림 폴더: `python3 -I experiments/2026-11-29-v37/mkup.py SCRATCH/up --src bots/v15`(새 v60, v60log, v60nlog, rusht), `python3 -I experiments/2026-11-29-v37/mkup.py SCRATCH/base a70af8b`(옛 v60, `b60`으로 복사).
- 시도 판: `mk.sh NAME 'MAPCFG dict'`가 `up/v60log` 사본의 `main.py`를 그 MAPCFG로 바꾼다(tA, tB, cA, c1, c3, hC, hD, tj3).
- 판 돌리기: `run.sh JOBFILE OUTDIR`(줄마다 `A B 지도 씨앗`, 동시 3판, 실패만 `EXIT`). 최종 63판은 `j6`(SCRATCH = 스크래치 폴더).
- 표: `python3 -I tab.py DIR`(승패, Ti, r50–r500 연결 Ti 하베스터; 상위 7 연구의 `extract.analyze`) → `tab_final.txt`(j6), `tab_tries_g2.txt`(tA/tB: ferry·unspike 끔·raid.eco_keep), `tab_tries_g3.txt`(cA 첫 choke·hC·hD).
- 원인 재기: `spend.py REP SEAT [W] [RMAX]`(창마다 재고·수입·지은 것·잃은 것) → `spend_hallands_A_base.txt`; `cuts.py BOT REP...`(v51 `cutan.py`를 15개 지도에) → `cuts_base.txt`; `marks.py PATTERN REP...`(debug.mark 줄 셈, 켜짐 확인).
- 결과(63판): 실패 명령 0, 시간 초과 턴 0, V3 errors 0, over10 0.
- 시도에서 뺀 것: `unspike.on False`(hallands·lofoten·aland, 정전·붕괴 그대로), `raid.eco_keep 100`(hallands A r275 코어 잃음), 첫 `choke.mines`(빌더 1, aland A의 초반 줄을 늦춤; 양쪽 자리 칸 구분이 적 코어 추측에 기대어 tjorn에서 틀림 → 자리마다 칸 목록으로 고침), tjorn `choke.mines`(A자리 Ti 0).
