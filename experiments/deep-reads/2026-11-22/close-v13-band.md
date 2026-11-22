# 서버 판 12(v13)의 band 판정 판 70판 닫기 (2026-11-22 18:2x UTC, 운영 주기)

- 무엇: `ops/deep_queue.jsonl`에 `reason=candidate`, `our_version=12`로 열린 70판이다. 맵은 senja, fano, dovre, hallands, tjorn, heimaey, oresund 각 10판이다.
- 판마다 노트는 쓰지 않는다. 까닭은 셋이다.
  - v13의 판정은 이미 났다. 판정 규칙의 결과는 band 짝 비교와 ladder_check에 있다(`docs/decisions.md` 2026-11-22 07:xx와 ladder_check 항목).
  - 스위치가 실제로 무엇을 했는지는 진단이 따로 봤다: 래더 판 101판의 다시 두기, 위약 대조, 그림(`experiments/2026-11-22-switch-diag/`).
  - 바퀴는 여섯 단계로 바뀌었다(`docs/change-process.md`). 지금 판의 판정은 다음 논증의 1단계 재료로 다룬다.
- 그래서 이 70판은 "못 봄: 스위치 진단으로 갈음"으로 닫는다. v14 논증(3단계)에서 이 판들이 필요하면 다시 연다. 특히 같은 고정 상대에 v11·v12 판이 있는 짝이다. 깊게 읽은 판으로 세지 않는다.
