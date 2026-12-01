# v84 짓기: 정석 나무(joseki tree) — tjorn 자리 A (2026-12-01)

올리지 않음. 활성 입구 그대로(`main_v75.py`). 최종 폴더 = `mkup.py --src bots/v15`의 v75, hash `6a688e961afa9922`(53 파일). 시험한 폴더 v84b(`afed915301521488`)와는 `race_tree.py`의 docstring 한 줄만 다르다(`diff -r`). 결과 파일은 `experiments/2026-12-01-v84-tree/`에 있다(`res1` = v84와 기준, `res2` = 자리 B·다른 지도, `res3` = v84b, `pup_*.md` = 인형 표). 기준 = HEAD `623caf9`의 v75, hash `440a6f011efc5c5d`(활성 v63과 같은 hash).

## 결과 한 줄

**동작 변화 1개(tjorn 자리 A만): `race.tree` — v80 순서(Clankers 자리 A 정석 r0–70)에 갈래 셋(mid-spike, lane-spike, corner-spike)을 붙였다. 우리 순서의 칸 곁(체비쇼프 1)에 적 가시가 보이면, 그것을 본 빌더 가운데 가장 가까운 빌더가 그 가시 곁에 우리 가시를 세우고, 가시가 닿지 않는 칸에 서서 고쳐 주며(맞가시, duel) 버틴다. 적 가시가 없어지면 순서로 돌아간다.** 갈래가 켜지지 않으면 v80과 같다. CUTT·거울은 승자·라운드·Ti까지 같고, 자리 B와 다른 세 지도도 같다. 인형 판은 17/20승에서 19/20승이 되었다. 가시를 놓는 인형을 상대로 r200 Ti가 올랐다(Coreflood61 0 → 170, Clankers61 160 → 290/360, Coreflood57 0 → 660, O(1) 0 → 130/410).

## 1. 나무의 꼴 (`bots/v15/race_tree.py`, 자리 데이터 `seat["tree"]`)

자리 순서 dict(`race_sched` SCHEDS의 한 자리)에 `"tree"` 목록을 더하고, 자리 설정 `"race": {"tree": True}`로 켠다. 스위치는 `params.py` `race.tree`(기본 False)이고, 자리별 값은 `race_sched.rp`로 읽는다. 갈래 하나의 꼴은 다음과 같다.

| 필드 | 뜻 |
|---|---|
| `name` | 표시 이름. 켜지면 `race-branch <name> r<round> b<k> spike=x,y i=../..`를 남긴다 |
| `by` | 이 라운드까지만 켜질 수 있음 |
| `spike` / `gunner` | 관측 조건: 내 반쪽의 적 가시(또는 거너)가 `near`의 한 칸에서 체비쇼프 `d` 안에 보임. `near == "next"`이면 내 순서의 다음 `k` 칸(이동·짓기 칸) |
| `do` | `"duel"`: 맞가시(아래). `"ops"`: 이 빌더의 남은 순서를 `ops[k]`로 바꿈(같은 op 꼴, 절대 라운드, 늦게 돎) |
| `src` | 답을 가져온 서버 판 |

- **맞가시(duel)**: 적 가시 E의 8 이웃 가운데 우리 가시 칸 G를 고른다. 조건은 빈 칸(광석·벽이 아님)이고, 자리 순서의 짓기 칸이 아니며, 서 있을 칸(G의 직교 이웃)이 알려진 모든 적 가시에 닿지 않는 것이다. 이미 우리 가시가 있는 칸, 곁의 적 가시가 적은 칸, 순서의 이동 칸이 아닌 칸, 가까운 칸 순으로 앞에 둔다. 서 있을 칸까지는 가시에 닿는 칸을 피해 BFS로 걷는다. G에 가시를 짓고, 체력이 4 이상 깎이면 고친다(+4 HP, 1 Ti).
- **끝**: E가 없어짐(`gone`), 갈래가 켜진 지 45라운드 또는 우리 가시를 지은 지 20라운드(`clock`), 22라운드 안에 못 지음(`wait`), 자리·설 칸·길이 없음(`nospot`), 우리 가시를 두 번 잃음(`lost`). 표시는 `race-duel b<k> r<round> build|end <why>`이다.
- **되돌아가기**: 순서가 기대하는 칸(현재 인덱스 앞의 마지막 이동 칸)으로 걸어가 순서를 늦게 잇는다(`race-duel ... back`). 14라운드 동안 가까워지지 않으면 `race-drop ... branch`로 adopt에 넘긴다. 맞가시는 cap(r70) 뒤에도 끝날 때까지 가고, cap 뒤에 끝나면 바로 adopt로 넘어간다.
- **갈래 밖**: 어느 갈래에도 맞지 않는 벗어남(거너, 이동 칸의 적 유닛, 순서가 끝난 뒤의 가시)은 그대로 둔다. STUCK 25 건너뛰기와 `race-drop` → `race.adopt`이다.
- **여럿이 한 가시에 몰리지 않게**: 그 가시에 더 가까운 아군 빌더가 보이면 갈래를 켜지 않는다(unspike `_nearest_friend_closer`와 같은 규칙). 한 가시에는 한 번만 붙는다.

## 2. tjorn A의 갈래와 근거 (`bots/v15/race_sched_v84.py`)

서버 tjorn 판 30판(v55–v61, 자리 A 16, 자리 B 14)의 리플레이를 `tools/replay/decode.py --entities`로 풀어 셌다(스크립트: 스크래치 `j/srv.py`. 리플레이는 커밋하지 않음). 우리 자리 A 순서를 끊은 가시는 세 무리다.

| 갈래 | `near` 칸 | 끊은 서버 가시(우리 자리 A) | by |
|---|---|---|---|
| `mid-spike` | 가운데 줄 (5..8,14), (8,15), (8,16) | Coreflood `7cbefafc` (6,15) r14·(7,15) r16, v57 `e02c68b0` (6,15) r17·(7,15) r21; Merch `eeacdb3d` (7,15) r20·(6,13) r24·(7,14) r42; Fable `ca6e028a` (7,15) r10 | 50 |
| `lane-spike` | 위 구석에서 코어로 들어오는 두 길: x=0 (0,2..10)·(1,10)(1,11)(2,11)(3,11)(3,12), x=4 (4,7..12) | Coreflood `7cbefafc` (4,11) r30·(0,11) r33·(1,8) r56; Merch `eeacdb3d` (4,11) r29; Merch v58 `70fe43ff` (0,11) r39·(2,11) r62 | 70 |
| `corner-spike` | 위 구석 Ti 6칸과 그 줄 (1,0..2)(2,2)(3,2)(4,0..2) | Clankers `520111ec` (4,1) r61·(1,1) r63(우리 (0,1) 하베스터 r72, 빌더 r64·65 죽음) | 70 |

- 지도(`tools/mapgen` 판): 코어 (3,13)에서 위 구석으로 가는 길은 x=0/1(10행)과 x=4(10행) 두 곳뿐이다. Coreflood의 (0,11)·(4,11)은 이 둘을 r33까지 모두 막았고, (4,11)의 닿는 칸에 우리 코어 입구 (3,12)가 든다.
- **답의 출처(모방)**: 같은 순서(Clankers 자리 A)를 서버 v61에서 우리가 썼을 때, 상대 자리 B는 우리 가운데 가시 곁에 자기 가시를 세웠다.
  - Coreflood `7cbefafc` g1: (12,15) r22를 우리 (11,16) r13 곁에, (13,16) r36을 우리 (12,17) r16 곁에 세움 → 우리 가시가 r35·r49에 죽음.
  - Clankers `520111ec` g7: (13,16) r23을 우리 (12,17) 곁에 세움 → r36에 죽음.
  - 빌더 공격(2 Ti, 2 피해)은 30판 r150 전에 판마다 공격 대상이 0–3칸으로 드물다. 그것으로 가시가 없어졌는지는 대상별로 확인하지 않았다(미확인). 그래서 빌더 공격은 답으로 쓰지 않았다.
- 맞가시 대신 "가운데를 건너뛰고 위 구석으로"(Clankers v61 B는 가운데가 가시에 막힌 판에서 위 구석 (21,0)을 r17에 잡고 r200 Ti 1,800)는 데이터가 있다. 하지만 v81의 건너뛰기(`race.reroute`)가 CUTT 2/2를 0/2로 만들었으므로 이번에는 넣지 않았다. `"ops"` 갈래 꼴만 지어 두었다(tjorn 데이터에는 없음).
- 거너 갈래는 넣지 않았다. CUTT의 거너 (8,16) r24 앞에서 v80처럼 기다리는 것이 CUTT 2/2 승의 조건이기 때문이다(v81 기록).

## 3. 켜졌나 (표시, 씨앗 1 판)

| 판 | 켜진 갈래 → 결과 |
|---|---|
| 인형 coreflood61 | mid-spike (7,15) b1 r20 → 지음 (7,16) r24 → gone r38; lane-spike (4,11) b3 r30 → 지음 (4,10) r40 → gone r54; (6,15)·(1,8)은 nospot |
| 인형 coreflood(v57) | mid-spike (7,15) b1·b2 r22 → 지음 r25·r26 → 둘 다 gone r32 → 순서로 돌아감 r35·r36 |
| 인형 clankers61 | corner-spike (4,1) b2 r61 → 지음 (3,0) r62 → nospot r65(back-fail → adopt); (1,1) nospot |
| 인형 clankers(v58) | mid-spike (9,16) b2 r31 → clock r52(그 가시는 안 죽음); lane-spike (1,5) nospot |
| 인형 o1 | mid-spike (7,16) b2 r18·b1 r27 → 지음 r19·r29 → gone r31 |
| 인형 fable | mid-spike (7,15) b2 r15 → 지음 (6,15) r20 → gone r34 |
| 인형 tf | corner-spike (4,3) r66–68 b1·b2 → 지음 r72·r80 → gone r82 |
| RUSHT | mid-spike (7,15) b1 r22 → 지음 r28 → gone r42 |
| CUTT, 거울, 인형 merch61·merch·pantheon | 켜지지 않음(조건 밖) |

- 가시를 지은 맞가시 10번 가운데 9번은 적 가시가 없어졌고(`gone`), 1번은 `clock`이었다. `nospot`은 대개 적 가시 둘이 붙어 있어서 설 칸이 모두 닿는 칸인 경우다.
- 첫 짓기(v84)에서 맞가시 자리를 (3,12)에 골라 코어로 들어가는 줄을 막은 판이 있었다(Coreflood61 b3). 그래서 자리 순서의 짓기 칸을 자리에서 빼고, 지은 뒤 20라운드 시계를 더해 v84b로 고쳤다(clankers v58 s2의 새 패 W→L가 W로 돌아옴).

## 4. 전/후 (tjorn 우리 자리 A, 씨앗 1 / 2; r200 Ti는 우리/그들)

| 상대 | v75 = 활성(v80 순서) | v84b(나무) |
|---|---|---|
| 인형 coreflood61 | W r786 · W r809; r200 Ti 0/10 · 0/0 | **W r440 · W r440; r200 Ti 170/0 · 170/0** |
| 인형 clankers61 | W r475 · W r765; r200 Ti 160 · 160 | **W r428 · W r1000; r200 Ti 290 · 360** |
| 인형 merch61 | W r170 · W r170; r200 1,320 | 같음(안 켜짐) |
| 인형 coreflood(v57) | W r933 · W r934; r200 0 · 0 | **W r458 · W r458; r200 660 · 660** |
| 인형 clankers(v58) | **L** 290/3,470 · W r846; r200 0 · 0 | **W r914 · W r545**; r200 0 · 0 |
| 인형 o1 | **L** 0/2,120 · W; r200 0 · 0 | **W 2,130/40 · W 7,160/40**; r200 130 · 410 |
| 인형 fable | W r256 · W r257; r200 410 · 410 | W r360 · W r211; r200 430 · 780 |
| 인형 tf | W r344 · W r347; r200 1,010 · 1,010 | W r1000 8,190/1,650 · 같음; r200 **810** · 810 |
| 인형 pantheon | L 60/6,630 · W r892 | 같음(안 켜짐) |
| 인형 merch(v58) | W r288 · W r288 | 같음(안 켜짐) |
| CUTT | W 4,460/2,390 · W 2,740/2,390 | 같음(승자·라운드·Ti) |
| RUSHT | L r526 0 · L r993 0 | L r905 0 · L r905 0 |
| V75 거울(상대 자리 B) | L r921 8,440 · W r881 8,410 | 같음 |
| **인형 합계** | **17/20** | **19/20** |

- 자리 B(tjorn 대 RUSHT·CUTT·v75, 씨앗 1)와 aland·senja·fano 대 RUSHT 두 자리(씨앗 1)의 9쌍은 v84(첫 짓기)와 v75가 승자·라운드·Ti까지 같다. 나무는 tjorn 자리 A의 자리 데이터에만 있으므로 v84b도 그 밖의 코드 길이 같다(`seat.get("tree")`가 비면 `Tree`를 만들지 않음).
- 예외·시간 초과: 이 짓기의 판 모두(v84 12+18+20, v84b 6+20, 기준 6+9+20) Traceback 0, V3 errors 0, tled 0, 인형 오류 0. `tools/upload_lint.py` 0 문제, `tools/params_lint.py` 위반 0(`race.tree` 읽는 곳 race_sched).
- **위험(숨기지 않음)**: TF 인형 판에서 corner-spike가 r66에 켜져 위 구석 빌더 둘이 맞가시에 붙었다. r200 Ti가 1,010에서 810으로 줄고, r344 코어 킬 대신 r1000 Ti 승이 되었다. 승패는 같다. RUSHT는 여전히 0 Ti로 진다(가운데 맞가시는 이기지만 순서 밖의 러시에 코어를 잃음). 인형은 대본이 끝나면 v75로 놀기 때문에, 서버의 상대가 우리 맞가시에 다시 가시를 놓으면(맞가시 싸움) 비용(가시 20 Ti 이상, 고치기 1 Ti/회)이 더 든다. 이것은 추론이고 시험하지 않았다.

## 5. 바꾼 것

| 파일 | 내용 |
|---|---|
| `bots/v15/race_tree.py` | 새 모듈: `Tree`(관측 기억, 갈래 판정, duel, 되돌아가기) |
| `bots/v15/race_sched.py` | `RaceBuilder`가 자리에 `tree`가 있고 `race.tree`가 켜지면 `Tree`를 만들고, 매 턴 cap·hold 검사 앞에서 `tree.turn`을 부름. `SCHEDS.update(SCHEDS_V84)` |
| `bots/v15/race_sched_v84.py` | tjorn (3,13) = v80 자리 A + `race.tree` + 갈래 셋. (17,13)은 v80/v70 그대로 |
| `bots/v15/params.py` | `race.tree` 스위치(False)와 `race` 묶음 열쇠 |

## 6. 명령 (S = 스크래치 `j/`)

```
python3 -I experiments/2026-12-01-v84-tree/srv.py <서버 리플레이 폴더> $S/cache > $S/srv.txt   # 2절 근거(30판); 레포 뿌리에서
python3 -I experiments/2026-11-29-v37/mkup.py $S/upH HEAD; python3 -I experiments/2026-11-29-v37/mkup.py $S/upN --src bots/v15; cp -r $S/upN/v75 $S/upH/v84b
PAR=4 python3 -I experiments/2026-11-30-v74-enddump/rungames.py $S/upH $S/rg3 $S/jobs3.txt     # tjorn A 대 RUSHT·CUTT·v75 씨앗 1·2
python3 -I experiments/2026-11-30-gauntlet/run.py $S/upH v84b $S/g_v84b --base v75 --maps tjorn --seats A --seeds 1 2 --pupdir $S/pup
  # $S/pup = experiments/2026-11-30-v81-tjorn/puppets/* + experiments/2026-11-30-v80-tjorn/puppets/*_tjorn_A*
python3 -I experiments/2026-11-30-v81-tjorn/ana81.py A REPLAY... [--q]                          # 표시·r100/r200 Ti
python3 -I tools/upload_lint.py $S/upH/v84b; python3 -I tools/params_lint.py
```

## 7. 다음 후보 (추론)

- 다른 경주 지도(같은 Clankers/TF 순서를 쓰는 fano·lofoten·varanger)에 같은 꼴의 갈래 데이터를 붙인다. 코드는 그대로이고 자리 데이터만 바꾸면 된다.
- `nospot`(적 가시 둘이 붙음): 설 칸이 없을 때 적 가시 둘을 함께 치는 자리(n_e 2)에 짓고 둘이서 고치는 답. 근거 판은 아직 찾지 못했다.
