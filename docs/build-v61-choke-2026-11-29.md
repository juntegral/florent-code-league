# v61 짓기: 구덩이·목·정전 지도의 지도별 덮어쓰기 (2026-11-29)

맡은 지도: andoya, sognefjord(던지기 전쟁), aland(폭 2 목), tjorn(폭 3 목), hallands, lofoten(정전). 바탕은 입구 `V60`(`main_v60.py` = V59 + 지도 알아보기). 지도에만 맞는 변화는 `bots/v15/mapcfg.py`의 `MAPCFG`에만 넣었다. 올리지 않음. 실험 폴더 `experiments/2026-11-29-v61-choke/`(명령·스크립트·표).

## 넣은 것

| 파일 | 내용 |
|---|---|
| `bots/v15/mapcfg.py` | andoya·sognefjord `raid.ferry: 60`; aland `choke.mines`(복도 칸 4개씩, 빌더 3); hallands·lofoten `lam.gate: ("pulse", "raid")`(덮개 지뢰를 λ 문 밖으로). fano의 v57 예시 줄(진단 출력)은 첫 실제 덮어쓰기가 들어와서 지웠다(`docs/build-v57-2026-11-29.md` 6). |
| `bots/v15/choke.py`, `params.py` `choke.mines`·`choke.n`, `builder.py` 가지 "choke" | 새 스위치(기본 꺼짐, MAPCFG로만 켬). 자리마다 코어 좌상단과 칸 목록을 받아, 정해진 번호의 빌더가 r_end까지 그 칸에 지뢰를 놓는다(지뢰 뒤에도 하베스터 값이 남을 때만, 첫 시도 30라운드 뒤 건너뜀). 표시 `DL choke.mines mine / skip`. 내 컨베이어는 내 지뢰 위에 지을 수 있다(R-MIN-09). |
| `bots/v15/lau.py` `ferry_step` | 코어 쪽 이웃 칸에 발사대를 못 지으면 코어에서 멀어지지 않는 옆 칸을 쓴다. 고치기 전에는 andoya에서 ferry가 한 번도 안 켜졌다(A자리 r15, 앞 칸 (7,7) `can_build_launcher` 거짓 → 8라운드 창이 지나감; 디버그 인쇄 판). V60에는 ferry가 꺼져 있어 활성 판의 동작은 같다. |
| `bots/v15/c_log_v60.py`, `c_log_v60n.py`, `mkup.py` ENT | 로컬 셈 사본(V60+MARK+LOG, MAPCFG 있음 / 없음). |

## 지도별 원인과 결과

로컬, `--tle 10`. "새" = 이 짓기의 V60(덮어쓰기 포함), "옛" = 커밋 `a70af8b`의 V60(`mkup.py a70af8b`). 자기대전은 자리가 승패를 정하는 일이 많다(`ops/LOOP.md` 판정 기준). 표: `experiments/2026-11-29-v61-choke/tab_final.txt`.

| 지도 | 원인 (먼저 잰 것) | 새 대 옛 (A자리 / B자리, 씨앗 1·2) | 옛 대 옛 | 대 RUSHT (A / B, 씨앗 1) 새 · 옛 |
|---|---|---|---|---|
| andoya | ferry가 켜지지 않았다(위). 고친 뒤 A자리 r15 지음 → r17 착지. B자리는 여전히 안 켜짐(미확인) | W W / L L, Ti 끝 19,320 / 16,850 | W / L, 19,340 / 16,850 | W W · W W |
| sognefjord | 같은 묶음. ferry A r6, B r6(2번) 착지 | W W / L L, B자리 Ti@200 2,530(옛 2,300), 끝 19,460(옛 18,040) | W / L | W W · W L |
| aland | B자리 붕괴: A의 포위 가시 (27,25) r92, (24,28) r107이 B의 주머니 Ti 둘(r93, r112)을 끊음. 그 가시를 놓은 일꾼은 복도(폭 1 둘, 코어에서 3–6걸음)로 들어옴(`cuts_base.txt`). 그 뒤 B는 413 Ti를 맞가시·반쪽 사슬에 씀 | **W W / W W**(B자리 r480 코어 파괴, r200 연결 5, Ti@200 1,630; 옛 B 0, 570) | W / L | **W W** · L L |
| tjorn | 덮어쓰기 없음. 시험한 `choke.mines`(가운데 폭 2 칸, 빌더 3)는 A자리 경제를 0으로 만듦(대 옛 Ti@200 0, 옛 680; 대 RUSHT 0) → 뺌 | 옛과 같음 | L / W | L W · L W |
| hallands | 정전의 원인: 적의 포위·습격 가시가 내 코어 체비셰프 2–5에 25개(r47–444) 서서 줄을 놓는 족족 끊음(첫 셋 r52·60·68, `cuts_base.txt`). 남은 수입(수동 2.5 Ti/라운드)은 맞가시와 반쪽 사슬로 나감(`spend_hallands_A_base.txt`: r100–r380 하베스터 0, 가시 ~9, 컨베이어 ~42). λ 문이 덮개 지뢰를 모두 건너뜀(옛 판 `ring.cover mine` 0개) | W W / W W(코어 파괴 r663·694 / r473·471) — **정전은 그대로**(r100–r300 연결 0) | L / W(씨앗 2: W / L) | L W · W L |
| lofoten | 같은 꼴(줄이 체비셰프 1–4에서 가시에 끊김, `cuts_base.txt`) | W W / W L, 덮개 지뢰 34·17개(옛 4·5) | L / W(씨앗 2: W / L) | W W · W W(새 B Ti 끝 9,130, 옛 14,220) |

- 다른 지도(fano, dovre, senja, 씨앗 1, 두 자리): 새 대 옛의 결과 json이 옛 대 옛과 같음(덮어쓰기 없는 지도는 그대로).
- 안전: 63판, 실패한 명령 0, 리플레이 시간 초과 턴 0, LOG 사본 V3 줄 1,215개에서 errors 0, over10 0(가장 긴 턴 2.0 ms). `tools/params_lint.py` 위반 0, `tools/upload_lint.py` 0.

## 켜짐 확인 (리플레이 표시, `marks.py`)

- `raid.ferry build/throw/landed`: andoya A 1, sognefjord A 1·B 2. andoya B 0(조건 밖으로 셈, 원인 미확인).
- `choke.mines mine`: aland 자리마다 2개(4개 중; 빌더 3이 r150 전에 둘만 놓음, 나머지는 내 줄이 먼저 섬).
- `ring.cover mine`: hallands A 11(첫 r421, 늦음)·B 8(r45), lofoten 34·25(옛 4·5).

## 판정과 남은 것

- andoya·sognefjord: 로컬 자기대전은 Ti 경주라 ferry의 몫이 안 보인다(andoya 결과 같음). 서버에서 볼 것: 착지 뒤 적 반쪽 가시, 상위 팀 상대 r200 연결. 착지칸 지뢰(적이 던진 일꾼)는 짓지 않았다.
- aland: B자리 붕괴의 원인을 찾았고 막았다(로컬 4/4, 대 RUSHT 2/2). 서버 기대 서명: 상대 포위 가시가 주머니 안에 서는 수 감소, B자리 r200 연결 ≥ 3.
- hallands·lofoten: 원인(코어 곁 가시가 줄을 끊고, 수입이 맞가시로 샘)은 찾았으나 **정전 자체는 고치지 못했다.** 이긴 것은 덮개 지뢰가 적 포위 일꾼을 막아 우리 포위가 먼저 끝냈기 때문이다(추론). 다음 짓기 후보: 연결 0일 때 가시 지출을 하베스터 하나 값까지 묶기(`raid.eco_keep 100`은 hallands A에서 r275 코어를 잃어 뺌, `tab_tries_g2.txt`), 두 갈래 사슬.
- tjorn: 목 지뢰는 빗나감(로컬). 왜 A자리 경제가 0이 되었는지는 미확인.
