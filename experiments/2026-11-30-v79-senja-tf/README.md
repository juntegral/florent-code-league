# v79 senja 대 TF — 실험 폴더 (2026-11-30)

설명·판정은 `docs/build-v79-senja-tf-2026-11-30.md`. 여기는 명령과 결과 파일만 둔다. 스크립트의 `S`는 짓기 때의 스크래치 경로다(다시 돌릴 때 고쳐 쓴다).

| 파일 | 내용 |
|---|---|
| `mkv.py UP NAME 'TEXT' [BASE]` | `UP/BASE`(기본 v75) 폴더를 `UP/NAME`으로 복사하고 `mapcfg.py` 끝에 TEXT를 덧붙임(팔 만들기) |
| `mkT.sh`, `mkM.sh` | `antilau.tiles` + `antilau.mode`(+ "more") 팔을 만드는 틀(REBUILD=1이면 작업 트리에서 `mkup.py`로 다시 지음) |
| `pupall.sh TAG SEEDS BOT...` | 팔마다 `experiments/2026-11-30-gauntlet/run.py`로 senja 인형 칸(기본 tf, 두 자리) |
| `jobs.py MAPS SEEDS OPPS BOT...` | `rungames.py` 일감(두 자리) |
| `final.sh` | 최종 폴더 v79 / v79log, senja 안전 판 + 다른 6지도 대 RUSHT + 인형(옛·새 TF, clankers) |
| `out.py REPLAY TEAM R0 R1 [PAT]` | 리플레이의 그 팀 stdout 표시 줄 |
| `ts.py REPLAY r,r,...` | 라운드별 Ti·수집·코어 HP·단위·건물 |
| `res_pup.jsonl` | 인형 판 모두(`run` = 묶음 이름, `bot` = 팔; g0 = V75 기준, 그 폴더의 옛 줄 포함) |
| `res_saf1.jsonl` | L14s·V75 대 V75 거울·RUSHT·CUTT(senja, 씨앗 1–2) |
| `res_fin.jsonl` | 고침 전 v79log senja 12판 + v79·V75 대 RUSHT 6지도 두 자리 |
| `res_fin2.jsonl` | 최종(발사대 도장 고침 뒤) v79log senja 12판 |
