# 방법: 트리거 나무 (트리거 에이전트만 받음)

`method/trig/triggers.md`는 경험에서 "이상한데?"를 일으키는 **트리거 줄** 표다. 이 7판을 보기 전에 쓰였다. **표와 탐지기는 고치지 않는다.**
줄 하나 = 기대 하나("이 조건이면 이 양이 이만큼이어야 한다"). 어긋나면(경보) "왜?"를 묻는다. 두 쪽(우리·상대) 모두 잰다.

순서:
1. `method/trig/triggers.md`를 읽는다.
2. 탐지기를 자리별로 돌린다(탐지기는 `--us`를 판 전체에 한 값으로 받는다):
   - `python3 -I method/trig/detect.py --us B replays/13186980*.replay26 replays/dbd5a2ec*.replay26 --out out/alarms_B.json`
   - `python3 -I method/trig/detect.py --us A replays/8eecc810*.replay26 --out out/alarms_A.json`
   - 두 JSON 목록을 이어 `out/alarms.json`을 만든다.
3. `python3 -I method/trig/summarize.py out/alarms.json > out/summary.md`, `python3 -I method/trig/rank.py out/alarms.json us > out/ranked_us.txt`, `... them > out/ranked_them.txt`.
4. 순위 위쪽 경보 창을 `tools/replay/textgrid.py`로 읽고(필요하면 근거를 세는 스크립트를 `out/`에 짠다), 우리 코드에서 원인을 찾는다. 거짓 경보도 몇 개 확인한다.
5. 카드를 쓴다. 카드의 "출처 메모"에는 띄운 줄 이름을 적는다. 경보를 읽다 곁에서 찾은 것은 "곁에서 찾음"으로 적는다.
6. `out/rows.md`에 줄 품질을 적는다: 울린 횟수, 한 번도 안 울린 줄과 그 까닭(조건이 안 섰나, 잴 것이 못 보나), 기대가 틀린 줄(이긴 쪽에서 울림), 시끄러운 줄, 쓸모 있던 줄.
