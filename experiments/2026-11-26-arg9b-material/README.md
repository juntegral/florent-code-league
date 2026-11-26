# arg9b 서버 판 재료 (1단계 기계 일, 판정 없음)

만든 날 2026-11-26. 근거 계획: `docs/selection-argument-9.md` §16, §16.2, §16.3(§16.3이 §16.2를, §16.2가 §16을 이긴다). 아래는 세고 읽은 것과 규칙이 정한 분류 칸뿐이고 적중·빗나감·넣음은 적지 않았다. 판단은 메인 세션이 한다. 서버에 올리거나 티켓을 보내지 않았고 `bots/`는 건드리지 않았다. 리플레이와 로컬 판은 모두 레포 밖 스크래치(`$FLORENT_SCRATCH`의 `replays/`, `arg9bmat/`)에 있다. 따로 둔 판 0(두 팀 id로 `Holdout.why`), 금지 맵(채점용 다섯, 판정용 lofoten·samso·inari)은 필터에서 assert로 막았고 나타나지 않았다. `ops/cache/match_info*`는 출력하지 않았다(씨 `mapSeed`만 프로그램 안에서 읽음).

표본: 창 23(RING20) 5장, 24(FOLD20) 5장, 25(RELAY20) 5장, 모두 dissect 티켓(`ops/challenges.jsonl`, `our_version_at_send` 23/24/25, t >= 2026-11-25T13)으로 상대 다섯(Cookie SE, EMPEROR Tung, Erebus, Pantheon, Torsko) × 맵 일곱 = 105판. 비교 바탕 판: 지난 묶음의 v20 holdn 창 35판(`experiments/2026-11-25-arg9-material/`), 같은 자리끼리만.

## 확인한 것

- 올린 폴더(`up10/`, 스크래치) 해시를 다시 셈: base 553310e9a00fc7b0, ring 3f43e78d24ead277, fold 3e43a95c50a9e7b7, relay 669b307420e1fc76. §16.2와 같다(`mklogcopies10_log.txt`).
- **같음**: 올린 폴더를 서버 판의 상대 기록 인형, 같은 자리와 mapSeed, `--tle 10`으로 다시 둠. 105/105 서버 판과 첫 갈림 null(`run10_log.txt`, `runs/*.json`의 `plain_fidelity`). 진단 복사본(ring_log: debug.log, fold_log: debug.log + FOLDDBG, relay_report: REPORT)도 105/105 같음. 판 결과(승자·승리 조건·라운드) 다른 판 0. 그래서 다시 돌리기가 필요한 판이 없었다. 유닛 턴 최대 µs(로컬): ring 2855, fold 3423, relay 2802.

## 무엇을 돌렸나 (명령은 각 `*_log.txt`, 실패한 명령은 `EXIT n`; 이번 실행에서 `EXIT n` 0건)

| 일 | 명령 | 결과 |
|---|---|---|
| 진단 복사본 | `python3 -I experiments/2026-11-26-arg9b-material/mklogcopies10.py` | `mklogcopies10_log.txt` |
| 105판 확인(이미 스크래치에 있음) | `python3 -I .../dl10.py` | `dl10_log.txt` (이미 105, 새로 받음 0, 따로 둔 판 0, 금지 맵 0) |
| 같음, DL 줄, 진단 stderr | `python3 -I .../run10.py --jobs 4` | `runs/<판>.json`, `run10_log.txt` |
| 반사실 바탕(필드 단위 r_div, react) | `python3 -I .../cf10.py --jobs 4` (`rdiv10.py`가 마스크) | `cf/<판>.json`, `cf10_log.txt` |
| RELAY20 | `python3 -I .../relay10.py --jobs 4` | `relay10.json`, `relay10_log.txt` |
| RING20 | `python3 -I .../ring10.py` | `ring10.json`, `ring10_log.txt` |
| FOLD20 | `python3 -I .../fold10.py` | `fold10.json`, `fold10_log.txt` |
| 경기 사이 짝(같은 자리만) | `python3 -I .../pairs10.py` | `pairs10.json`, `pairs10.md`, `pairs10_log.txt` |
| 표 | `python3 -I .../summarize10.py > summary.md` | `summary.md`, `summarize10_log.txt` |

`common10.py`는 공통(판 목록, 따로 둔 판·금지 맵 검사). 이전 묶음 도구(`m9.py` b1_analyze/e3_analyze/track, `lib`, `scene`, `pairdiff.compare`)는 고치지 않고 불러 썼다.

## 방법과 해석 (규칙이 정하지 않아 내가 읽은 곳; 모두 메인 세션이 뒤집을 수 있다)

1. **r_div**: 서버 팔 판과 BASE20 기록 인형 판의 첫 갈림이다. 개체, 팀 값, 저장 칸 가운데 하나라도 다른 첫 라운드이고, §16.2의 필드 목록만 무시한다(`rdiv10.py`). RING20 S_NEWNUM 비트 26–29. FOLD20 S_REP(슬롯 12, 13)의 하트비트 보고(typ 0, 13)에서 보내는 이 비트 4–5(낱말 비트 20–21)와 스탬프 비트 6–8(낱말 비트 28–30). RELAY20 S_REP의 R_REOPEN 보고(typ 14)의 스탬프 필드 전체(낱말 비트 22–30). 두 낱말의 typ가 같고 그 팔의 목록에 있을 때만 마스크하고, typ가 다르면 그대로 비교한다. 마스크 없는 첫 갈림(`r_div_raw`)을 곁에 적었다. r_div가 없으면(필드 단위로 같은 판) 팔 판 자체가 반사실이다.
2. **첫 act(F4)**: 판 안에서 가장 이른 R3S `act` 줄이다. 같은 라운드에 시작한 act가 여럿이면 R3S 줄 순서로 첫 것을 쓰고 나머지는 `first_act_ties`에 적었다(첫 act 10판 가운데 같은 H를 두 빌더가 같은 라운드에 시작한 판 3).
3. **r_c**: act 시작 라운드 r0부터 W(= 걸음 + k + 8, R3S 줄의 W) 안에서 처음 H가 이어진 스냅숏이다. r0−1에 이미 이어져 있었으면 r_c를 두지 않고(`conn_before_r0m1`) 끝난 까닭으로 가른다. 유지 = r_c..r_c+4 다섯 스냅숏 모두 이어짐. 반사실 판정 = r_c+4에 같은 H가 산 채 끊김(`hit_cf_cut`). 반사실 H가 r_c+4에 죽어 있으면 따로 `hit_cf_dead`(해석 필요), 이어져 있으면 `not_distinguishable_cf_conn`.
4. **act의 까닭 분류**(§16.3 3): 끝난 까닭(R3S stop why)과 참값으로 가른다. 코드 이름은 `relay10.py` 머리말. 이름이 목록에 없는 것은 `unlisted:<why>`로 설명되지 않음. 목록에 있어도 조건이 참값으로 서지 않으면 설명되지 않음(예: `spike`인데 새 가시가 없음 → `spike_old_or_none`; `h-dead`인데 H가 act 중 참값으로 안 죽음 → `h_dead_truth_alive`; `occupied`인데 남은 칸의 점유자가 적이 아님 → `occupied_other`; r0−1에 이미 이어져 있었는데 끝난 까닭이 interrupted 등 열거된 설명이 아니면 `already_connected_at_start(...)`). "구분 안 됨: 반사실도 그 라운드에 이어져 있음"은 그 라운드를 r_c+4(적중 판정 라운드)로 읽고, 설명되지 않은 목록의 까닭이 있으면 그쪽을 우선하는 보수적인 읽기를 쓴다(`cf_conn_at_stop`은 사실 칸으로만 남김).
5. **새 가시**(§16.3 3 `spike_new`, `stay_fail_explained`): act 시작 라운드 r0 이후(r0 포함) 태어난 적 가시가 묶음 칸·지은 칸·H의 체비쇼프 1에 있음. "이었으나 4라운드를 못 버팀"은 r_c..r_c+4 사이에 그 줄 칸이나 H가 죽었고 원인이 적 빌더 공격이거나(적 가시 사격이면서 새 가시가 있음)일 때만 설명됨.
6. **묶음 밖 빠진 칸**: 묶음을 다 놓은(why done) 뒤 끝난 라운드의 스냅숏에서, act 직전 마지막으로 이어졌던 스냅숏(r0−2부터 거꾸로)의 옛 길(한 최단 길, `walk_path`) 칸 가운데 우리 컨베이어가 아닌 칸이 하나라도 있으면 `outside_missing`. 옛 길을 못 찾으면 `done_not_connected`(설명되지 않음). `done_not_connected`이면서 같은 H에 겹친 다른 act가 있으면 `concurrent_start_collision`.
7. **짓는 순간 잘못 켜짐**: 모든 act의 모든 build 줄(첫 act만이 아님)에 대해 스냅숏 r−1 참값(H 죽음, 칸·H 체비쇼프 1의 산 적 가시, 칸의 비빌더 건물). 스냅숏 r에서만 새로 생긴 가시는 따로 센다(`spike_new_at_r`).
8. **붙드는 순간**: 스냅숏 r−1에 H가 없으면 H 죽음. 그 빌더(R3S `p`, 라운드 시작 위치)의 r² 20 시야에 H 칸이 있으면 잘못 켜짐(`misfire_in_vision`), 없으면 앎 갈래(`knowledge_branch_out_of_vision`). 시야는 이 위치 하나로만 읽었다(그 뒤 걸음, 코어 시야, 다른 빌더의 시야는 안 봄).
9. **붙듦 빗나감**(§16.3 4): 붙듦마다 반사실이 (r_h, r_h+40]에서 처음 H를 다시 이은 r_b를 찾고, 팔이 r_b+4에 이어져 있지 않으면(문자 그대로, H가 죽은 것 포함) 센다. H가 산 채 끊긴 경우를 따로 센다. "반사실이 붙든 라운드에 reopen을 보냈다"는 저장 칸(S_REP) 낱말에서 H 좌표의 R_REOPEN 낱말이 r_h..r_h+3에 있는지로만 볼 수 있다(칸에 옛 낱말이 남아 있을 수 있음: 약한 표지, `base_reopen_word_for_H_r_to_r3`). 판 단위가 아니라 붙듦 줄 단위로 세고 (판, H) 단위 수도 적었다.
10. **비용**(§16.3 5): 지평 = min(반사실이 H를 다시 이음, H 죽음, r_div + 40, 판 끝). 배달 = 지평 안 r_c부터 연속으로 이어진 라운드 × 2.5(합 값도 적음). 비용 = 쓴 Ti(R3S stop spent) + 그 빌더의 act 라운드(R3S stop rounds) × 2.5. "그 빌더의 일 지연"을 act가 그 빌더를 붙잡은 라운드로 읽었다(위 끝일 수 있음).
11. **FOLD20 시작 잘못 켜짐** = 시작 스냅숏의 참값 내 ≥ 적(`misfire_start`), **기간** = 접힌 동안 참값 내 ≥ 적인 라운드가 4(FLOW_WINDOW)를 넘게 이어짐(`misfire_duration`; 이전 묶음 정의 그대로). 엄격하게 "앞섬"(내 > 적)으로 읽은 값도 따로 적었다. 낡은 적 셈 갈래 = 봇의 적 셈(FOLDDBG)이 참값보다 큼(`dead_enemy_harvester_kept`).
12. **RING20 비교 바탕**: v20 holdn 창의 같은 자리 dovre 판을 쓰고, 없으면 v19 창. 자리가 다른 판은 광석 칸과 진영이 다르므로 재지 않았다.
13. **상대의 답**: r_div 뒤 40라운드(RING20은 끝까지도) 장면(H 또는 고리 광석) 근처 사실이다. 같은 줄 = 새 적 가시가 H나 옛 줄 칸(고리는 광석 둘레 8칸)의 체비쇼프 1, 다른 곳 = 그 밖에 H에서 체비쇼프 6 안, 적 빌더 = H에서 체비쇼프 5 안에 선 라운드 수. 반사실 쪽(cf)은 상대가 react 인형이라 팔 쪽과 다를 수 있다. FOLD20은 공간 장면이 없어서 재지 않았다.

## 한계, 잴 수 없었던 것

- 같은 자리 비교 판이 거의 없다. 창 자리가 상대마다 정해지는데 RING20(창 23)은 35판이 모두 자리 A이고 v20 holdn 창은 Torsko만 자리 A, v19 창은 모두 B. 그래서 §13′ 3 적중 비교는 Torsko dovre 하나뿐이다. RELAY20은 Erebus(자리 B)만 같은 자리, FOLD20은 Cookie, EMPEROR, Torsko가 같은 자리(`pairs10.md`). 반사실 바탕(판 안)은 자리와 무관하게 모든 판에 있다.
- 로컬 판은 서버 CPU 예산과 다르다. 이번에는 105/105 같았다(분기 후보 없음).
- 붙듦 빗나감의 "반사실이 reopen을 보냈나"는 저장 칸 낱말로만 본 약한 표지다. 그 칸에 옛 낱말이 남을 수 있다.
- 붙드는 순간 시야는 빌더 위치 하나로 읽었다. 짓는 순간 적 가시의 빌더 앎(시야 밖 가시)은 보지 않았다(참값만).
- 적중 후보의 H 재연결이 그 act의 몫인지(다른 빌더의 act나 같은 줄을 나눠 쓰는 다른 H의 act)는 가르지 못했다. 사실 칸(지은 칸, 같은 H의 동시 act, 겹친 다른 act)만 적었다. 첫 act가 interrupted인데 H가 이어진 판 1(Torsko heimaey, 지은 칸 1).
- 반사실 H의 죽음을 "끊김"으로 셀지는 규칙이 정하지 않아 `hit_cf_dead`로 따로 두었다(이번 표본 0).
- FOLD20의 공격 실패 후보 등 이전 묶음의 해석 칸은 만들지 않았다(요청 밖). 장벽 그림(frames)도 만들지 않았다.
- `summary.md`의 분류 열은 기계가 규칙 목록으로 붙인 표시다. 넣음·적중·빗나감 판정이 아니다.
