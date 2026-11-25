# ladder_top 선택 (실행 전에 커밋)

사실만 적는다. 규칙: 최신 래더 표 `loop/ladder/20261125T002204Z-ladder.json`의 상위 15팀을 상대로 한 우리 래더 판. 우리 서버 버전은 5(bots/v4d), 9(bots/v10), 11(bots/v12)만(v13=서버 12, v11=서버 10이 만든 기록은 제외; `ops/results.jsonl`의 `our_version`). 디코딩 전에 제외: 봉인 맵(sognefjord aland andoya gotland varanger), 판정 맵(lofoten samso inari), `tools/replay/holdout.py`의 `Holdout.why`(경기 id, 맵, 상대 팀 id)가 거른 판. 이미 디스크에 있는 리플레이만 쓰고 새로 받지 않는다.

후보 풀: 154판(위 조건을 모두 통과, 리플레이가 디스크에 있음; 제외 집계 {'held': 38}). 그중 결정적 정렬(crc32(match_id+n)) 뒤 상대당 상한 8·맵당 상한 10의 차례 채움으로 60판 선택. 꼭두각시는 상대 쪽, react 모드(`PUPPET_REACT_FROM=0`), 기록된 자리·seed.

상대별: Merch Trader(순위 1) 5, EMPEROR Tung(순위 2) 4, TF(순위 3) 6, Erebus(순위 4) 6, Pantheon(순위 5) 8, The Flotte Experience(순위 6) 8, Cookie SE(순위 7) 4, O(1)(순위 8) 3, Coreflood(순위 9) 3, AlphaDuck(순위 10) 1, Torsko(순위 13) 6, kladde chatte tville (och oss)(순위 15) 6

맵별: dovre 9, fano 10, hallands 9, heimaey 8, oresund 10, senja 5, tjorn 9

우리 버전별: {5: 42, 9: 7, 11: 11}

| match_id | game | map | 상대 순위 | 우리 서버 버전 | 우리 자리 |
|---|---|---|---|---|---|
| 26c4c8f4-c341-4d98-a62e-633cc5e6e70d | 2 | fano | 5 | 9 | B |
| 26c4c8f4-c341-4d98-a62e-633cc5e6e70d | 6 | heimaey | 5 | 9 | B |
| 6b844c9d-23e7-4bd6-bb30-331a43d269cc | 3 | dovre | 5 | 5 | B |
| 97632a10-c7da-47e4-8a0d-b8d74079c565 | 3 | dovre | 5 | 5 | A |
| 97632a10-c7da-47e4-8a0d-b8d74079c565 | 7 | oresund | 5 | 5 | A |
| 9d947f1d-92cc-45e1-a767-3233cd5659a7 | 2 | fano | 5 | 5 | A |
| 9d947f1d-92cc-45e1-a767-3233cd5659a7 | 6 | heimaey | 5 | 5 | A |
| e6f7041b-f7ba-49cd-a9d2-ba3e17335638 | 2 | fano | 5 | 11 | B |
| 290091af-7bd3-4b50-9c81-5592adf584a9 | 1 | hallands | 3 | 5 | B |
| 290091af-7bd3-4b50-9c81-5592adf584a9 | 7 | fano | 3 | 5 | B |
| d91e432a-2d6e-40ac-a5fc-6097d135a645 | 2 | heimaey | 3 | 5 | A |
| d91e432a-2d6e-40ac-a5fc-6097d135a645 | 3 | dovre | 3 | 5 | A |
| d91e432a-2d6e-40ac-a5fc-6097d135a645 | 6 | oresund | 3 | 5 | A |
| d91e432a-2d6e-40ac-a5fc-6097d135a645 | 7 | tjorn | 3 | 5 | A |
| d632c36f-1381-4dfe-87b0-b3ea4964e772 | 6 | oresund | 10 | 5 | B |
| 0510fcc6-916f-452f-b3b3-9515235879eb | 4 | fano | 1 | 5 | B |
| 0510fcc6-916f-452f-b3b3-9515235879eb | 6 | oresund | 1 | 5 | B |
| 0510fcc6-916f-452f-b3b3-9515235879eb | 7 | hallands | 1 | 5 | B |
| dd908795-de16-42ec-93fe-b946f86715fd | 5 | dovre | 1 | 9 | A |
| dd908795-de16-42ec-93fe-b946f86715fd | 6 | heimaey | 1 | 9 | A |
| 65bf530f-3ae4-4e31-a6bf-765fcb9c66f1 | 2 | senja | 8 | 5 | A |
| 65bf530f-3ae4-4e31-a6bf-765fcb9c66f1 | 3 | dovre | 8 | 5 | A |
| 65bf530f-3ae4-4e31-a6bf-765fcb9c66f1 | 7 | oresund | 8 | 5 | A |
| 1d889d83-d39b-4630-84c8-ff1426d0e6e6 | 5 | tjorn | 6 | 11 | A |
| 416dc61d-ba70-4291-8529-c2ff97b78000 | 1 | dovre | 6 | 5 | A |
| 6f6b7407-f233-4e2b-9349-335a62d9cee8 | 4 | hallands | 6 | 5 | A |
| 7de0163e-f55b-4d20-80a4-bc6ed5fa9f30 | 2 | fano | 6 | 5 | A |
| 7de0163e-f55b-4d20-80a4-bc6ed5fa9f30 | 6 | heimaey | 6 | 5 | A |
| 82ae578a-7e08-4f90-a7d8-859569898723 | 4 | hallands | 6 | 5 | B |
| f0ee82b7-106d-40bb-8eff-ec0aa0b92d16 | 1 | senja | 6 | 9 | B |
| f0ee82b7-106d-40bb-8eff-ec0aa0b92d16 | 5 | tjorn | 6 | 9 | B |
| 5b3a9386-3d33-4559-8997-fdf9d32ef5da | 1 | senja | 2 | 5 | A |
| 5b3a9386-3d33-4559-8997-fdf9d32ef5da | 2 | tjorn | 2 | 5 | A |
| 5b3a9386-3d33-4559-8997-fdf9d32ef5da | 6 | heimaey | 2 | 5 | A |
| 5b3a9386-3d33-4559-8997-fdf9d32ef5da | 7 | hallands | 2 | 5 | A |
| 145bab54-33b8-4a84-bcc1-027f19aabaf8 | 1 | hallands | 4 | 5 | A |
| 145bab54-33b8-4a84-bcc1-027f19aabaf8 | 2 | oresund | 4 | 5 | A |
| 145bab54-33b8-4a84-bcc1-027f19aabaf8 | 3 | dovre | 4 | 5 | A |
| 145bab54-33b8-4a84-bcc1-027f19aabaf8 | 4 | tjorn | 4 | 5 | A |
| 145bab54-33b8-4a84-bcc1-027f19aabaf8 | 5 | fano | 4 | 5 | A |
| 145bab54-33b8-4a84-bcc1-027f19aabaf8 | 6 | heimaey | 4 | 5 | A |
| 11265c5a-57cc-4256-ad04-2dd5dacb8ba8 | 3 | hallands | 13 | 5 | B |
| 11265c5a-57cc-4256-ad04-2dd5dacb8ba8 | 6 | dovre | 13 | 5 | B |
| 470d29e2-2954-4b75-9241-424ca61262c9 | 2 | oresund | 13 | 11 | B |
| 470d29e2-2954-4b75-9241-424ca61262c9 | 4 | fano | 13 | 11 | B |
| 8753b9ca-2e55-4a94-9d38-08c0e0ca95d6 | 1 | oresund | 13 | 5 | A |
| 8753b9ca-2e55-4a94-9d38-08c0e0ca95d6 | 3 | tjorn | 13 | 5 | A |
| 6b8dde0e-a951-4c50-b5b1-b1e58cdd3184 | 1 | fano | 15 | 9 | B |
| 94ac324a-7b90-468f-89b9-ca80d78f0e38 | 1 | senja | 15 | 11 | B |
| 94ac324a-7b90-468f-89b9-ca80d78f0e38 | 6 | hallands | 15 | 11 | B |
| 94ac324a-7b90-468f-89b9-ca80d78f0e38 | 7 | tjorn | 15 | 11 | B |
| bb55ce13-4f3c-428e-8ac6-141eb5ab3f6c | 2 | fano | 15 | 5 | A |
| bb55ce13-4f3c-428e-8ac6-141eb5ab3f6c | 3 | senja | 15 | 5 | A |
| 53807e40-134f-41a3-896e-c9306c46fc6d | 1 | hallands | 7 | 11 | A |
| 53807e40-134f-41a3-896e-c9306c46fc6d | 3 | oresund | 7 | 11 | A |
| 53807e40-134f-41a3-896e-c9306c46fc6d | 4 | tjorn | 7 | 11 | A |
| 53807e40-134f-41a3-896e-c9306c46fc6d | 7 | heimaey | 7 | 11 | A |
| e8ee59f0-378e-483d-beaf-0edbf734202c | 2 | tjorn | 9 | 5 | A |
| e8ee59f0-378e-483d-beaf-0edbf734202c | 3 | dovre | 9 | 5 | A |
| e8ee59f0-378e-483d-beaf-0edbf734202c | 7 | oresund | 9 | 5 | A |
