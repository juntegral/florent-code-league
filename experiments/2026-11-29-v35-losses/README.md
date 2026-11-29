# v35 서버 진 판 22 분해 (2026-11-29, 기계 일, 사실만)

표본: `ops/scoreboard_rows.jsonl`의 `ver==35` 63판(승 41 패 22; `ops/scoreboard.py`를 한 번 돌려 갱신). 진 22판은 모두 읽을 수 있는 맵(fano senja hallands dovre tjorn heimaey oresund)이고 따로 둔 판이 아니다(`holdout.py` 거침, 금지 맵 0). 리플레이는 스크래치에만 있다. `python3 -I analyze.py > losses.json`(`../2026-11-29-v32-losses`의 측정 틀을 가져다 씀). 활성 판·봇 변경 없음.

주의: 서버 리플레이에는 `defense.rush` 스위치 표시(`dl` 로그)가 없다. "답이 켜졌나"는 대리량(적 첫 근접 포탑 r 대비 우리 첫 포탑·가시 r)으로만 본다. 켜졌는지는 확정 못 한다.

## 진 판 한 줄씩 (r150 = 이어진 Ti 하베스터 우리/적; 최종 Ti 우리/적)
코어 파괴 13판
- Erebus fano r284: 센티널 6, 적 첫 r129, 코어 피해 r130. 우리 포탑 0(Ti 최종 20), r150 0/3, 첫 끊김 r24 가시. 굶음 + 답 없음.
- Erebus senja r568: 적 포탑 9(거너 4 센티널 4)가 r3부터. 우리 거너 6 + 센티널 1(r20~), 코어 피해 r231. r150 0/5, Ti 80/7520. 답은 있었으나 경제 0으로 버티다 죽음.
- The Flotte senja r98: 적 센티널 8, 첫 r82, 코어 피해 r83. 우리 첫 센티널 r86(2개). Ti 720/810. 답이 코어 피해 뒤에 선 것.
- The Flotte heimaey r152: 센티널 3 r116, 피해 r117. 우리 답 r118(거너 1 센티널 2 가시 2), 적 포탑 2 처치했으나 코어 죽음. r150 4/1, Ti 940/730(경제는 앞).
- AlphaDuck fano r274: 적 9(센티널 7 거너 2) r57, 피해 r58. 우리 포탑 0, 가시 10(r15~), Ti 0/1770. 굶음 + 답 없음.
- AlphaDuck senja r596: 적 25(거너 12 센티널 13) r65. 우리 센티널 3 거너 1(r67)+가시 24가 21 처치, 코어 피해는 r445까지 없음. r150 3/6, Ti 2120/10930. 답은 효과 있었고 경제 격차로 뒤늦게 죽음.
- Coreflood fano r91: 센티널 6 r25, 피해 r26. 우리 답 r26(센티널 2 거너 1), 4 처치, 코어 죽음 r91. Ti 190/190.
- Coreflood heimaey r165: 적 8(센티널 7) r10부터, 피해 r24. 우리 답 r27(거너 3 센티널 1), 6 처치. r150 2/7. 답이 적 첫 포탑보다 17r 늦음.
- jazz 2 fano r275: 센티널 1 r151, 피해 r152. 우리 포탑 0, Ti 40/1300, r150 0/2. 굶음 + 답 없음(센티널 하나에 코어가 죽음).
- jazz 2 senja r538: r150 0/8, Ti 290/11300. 우리 거너 4(r36~) 가시 7. 코어 피해 r187. 굶음.
- 404NameNotFound fano r339: 적 16(센티널 15) r1부터, 피해 r11. 우리 포탑 0, 가시 15, Ti 680/2610. 답 없음.
- 404NameNotFound hallands r555: 적 센티널 18(첫 근접 r173), 코어 피해 r61. 우리 포탑 0, 가시 5, r150 2/6, Ti 1510/11000. 답 없음.
- 404NameNotFound heimaey r465: 적 29(센티널 27) r3부터, 피해 r8. 우리 포탑 0, Ti 0/7850, r150 0/5. 굶음 + 답 없음.

Ti 동점 가름(r1000) 9판 (r500 / r800 / 최종 Ti 우리/적)
- Erebus hallands: r150 0/0, 첫 끊김 r45 가시. 330/230, 1010/2320, 1330/2840. r500엔 앞섰다 뒤집힘.
- AlphaDuck dovre: r150 2/0. 1870/660, 2620/3200, 3890/6020. r500엔 앞섰다 뒤집힘(적 거너 1 r739, 우리 포탑 0).
- AlphaDuck hallands: r150 0/3, 첫 끊김 r48 가시. 0/2420, 0/2420, 0/2460. 굶음.
- AlphaDuck tjorn: r150 0/1, r68 가시. 0/950, 0/960, 0/1470. 굶음.
- AlphaDuck heimaey: r150 0/1, r65 가시. 120/720, 120/720, 120/730. 굶음.
- Coreflood oresund: 8/8. 11360/11360, 19610/19610, 25080/25100. 경제 평형, 잔차 20 차이.
- jazz 2 dovre: r150 0/3, r99 가시. 650/3160, 650/4980, 650/6470. 굶음.
- jazz 2 hallands: r150 1/4, r55 가시. 70/5580, 70/10650, 880/13120. 굶음.
- 404NameNotFound tjorn: r150 0/0. 0/0, 150/110, 540/1890. r800엔 앞섰다 뒤집힘; 적 근접 런처 3 r1부터, 우리 첫 포탑 r800.

## 메커니즘 묶음
| 묶음 | 판 | 판 목록 |
|---|---|---|
| R1 센티널 돌진 + 경제 굶음(Ti 200 이하), 우리 포탑 0 | 4 | Erebus fano, AlphaDuck fano, jazz 2 fano, 404 heimaey |
| R2 센티널 돌진, 포탑 0 (Ti 680-1510 모았는데 답 없음; 가시만) | 2 | 404 fano, 404 hallands |
| R3 답은 섰으나 늦거나(코어 피해 뒤) 모자라 코어 죽음(r91-165) | 4 | Flotte senja, Flotte heimaey, Coreflood fano, Coreflood heimaey |
| R4 답이 한동안 버텼으나 경제 격차(r150 0-3/5-8)로 r538-596 코어 죽음 | 3 | Erebus senja, AlphaDuck senja, jazz 2 senja |
| T1 Ti 굶음 동점 가름(최종 Ti 우리 ≤ 적의 30%, r150 0-1) | 6 | AlphaDuck hallands tjorn heimaey, jazz 2 dovre hallands, 404 tjorn |
| T2 r500엔 앞섰다 r800까지 뒤집힘 | 2 | Erebus hallands, AlphaDuck dovre |
| T3 oresund 평형 잔차 | 1 | Coreflood oresund |

합계 코어 파괴 13(돌진 계열 R1-R4) + 동점 가름 9. 맵별 패: fano 5(그 판의 적 전부 돌진/센티널), senja 4, hallands 4, heimaey 4, dovre 2, tjorn 2, oresund 1. 상대별 패: AlphaDuck 6, jazz 2 4, 404NameNotFound 4, Erebus 3, Coreflood 3, The Flotte 2.

- r150 이어진 Ti 하베스터: 값이 있는 20판 중 우리 0이 12판. 첫 끊김(15판에 기록)은 r23-126(r23-68 사이 12판), 까닭 가시 13, 빌더 1, 코어 파괴 1.

## 책임이 클 `bots/v15/` 영역
- **R1·R2(돌진+무반응, 6판):** `defend.py:262-265`의 eco 게이트와 `rush_targets`(`:394`), `core_reserve`(`:452`) — Ti가 없어서 답 자체가 불가(R1)이거나 Ti가 있어도 포탑이 안 서는 R2는 `defend.py`의 `rush` 열기(`_rush_open :489`)가 안 켜졌을 가능성(서버 리플레이로는 확정 못 함; 404 hallands는 적 센티널 첫 근접이 r173인데 코어 피해는 r61이라 다른 원인으로 맞은 판). R1은 뿌리가 경제(아래).
- **R3(답이 늦음, 4판):** `defend.py` rush 응답 시점(`rush_r2=64`, `params.py:883`; 적 센티널이 코어 8칸 안에서 서면 이미 사거리) — 우리 첫 센티널이 적 첫 센티널보다 1-17r 늦음.
- **경제(R1·R4·T1·T2, 약 15판):** 하베스터 사슬 `dec_line.py:1464` `relink_respond`, `:1575` `rebuild`, 가시 회피 `:1667`, 원정 방어 `core_unit.py`·`spikes.py`. 첫 끊김이 가시 r23-68에서 시작.
- 한계: 서버 리플레이에 `def_*`·`dl` 카운터가 없어 "답 켜짐"은 대리량이다. 상대 편중이 크다(위 상대별 패).
