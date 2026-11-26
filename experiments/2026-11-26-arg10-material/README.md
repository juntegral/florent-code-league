# arg10 서버 판 재료 (1단계 기계 일, 판정 없음)

만든 날 2026-11-26. 근거 계획: `docs/selection-argument-10.md` §14(P1), §16+§17(P5). §17이 §16을, §14가 §5–§12를 이긴다. 아래는 세고 읽은 것과 규칙이 정한 코드뿐이고 적중·빗나감·넣음은 적지 않았다. 판단은 메인 세션이 한다. 서버에 올리거나 티켓을 보내지 않았고 `bots/`는 건드리지 않았다. 리플레이와 로컬 판은 모두 레포 밖 스크래치(`$FLORENT_SCRATCH`의 `replays/`, 이 폴더의 작업 폴더 `arg10mat/`)에 있다. 따로 둔 판 0(두 팀 id로 `Holdout.why`), 금지 맵(채점용 다섯, 판정용 lofoten·samso·inari)은 `common26.load26`의 assert와 `dl26.py`에서 막았고 나타나지 않았다. `ops/cache/match_info*`는 출력하지 않았다(씨 `mapSeed`만 프로그램 안에서 읽음). 표는 `summary.md`.

표본: 창 v26(`ops/challenges.jsonl`의 `our_version_at_send` 26, `expect_path` 논증 10, dissect 5장) = 상대 다섯(Cookie SE, EMPEROR Tung, Erebus, Pantheon, Torsko) x 맵 일곱 = 35판(34는 이미 스크래치에 있었고 1은 `dl26.py`로 받음, `dl26_log.txt`).

## 확인한 것

- 올린 폴더를 다시 만듦: `python3 -I experiments/2026-11-26-build-pkg1b/mkup.py $S/up 4a1bff0` (`mkup_log.txt`). **pkg1 해시 e10631aac0434cf3**(요청한 값과 같음), off e6dd0cf592d12408, pkg1log cac41b67fa9df5f6, nop1log f6e263cff87ca01e, nop5log 959052e7926844ad. 로그 복사본(pkg1log, nop1log, nop5log)은 pkg1과 `main.py`만 다르다(`diff -rq -x __pycache__`, `folders_log.txt`). 해시는 모든 실행 뒤에 다시 셌고 같다.
- **같음**: 올린 폴더 pkg1을 서버 판의 상대 기록 인형, 서버 자리와 mapSeed, `--tle 10`으로 다시 둠. **35/35 서버 판과 첫 갈림 null**, 재실행이 필요한 판 0(`run26_log.txt`, `runs/*.json`의 `identity_pkg1`). 결과(승자·승리 조건·라운드)도 35/35 같다. pkg1log는 서버와도 pkg1과도 첫 갈림 null 35/35. V3ERR 0. 유닛 턴 최대 3986 µs(로컬 기계).
- 이번 실행에서 `EXIT n` 0건(`run26_log.txt`, `relay26_log.txt`, `p5_26_log.txt`).

## 무엇을 돌렸나 (명령은 각 `*_log.txt`)

| 일 | 명령 | 결과 |
|---|---|---|
| 판 확인·받기 | `python3 -I experiments/2026-11-26-arg10-material/dl26.py` | `dl26_log.txt` |
| 올린 폴더 | `python3 -I experiments/2026-11-26-build-pkg1b/mkup.py $S/up 4a1bff0` | `mkup_log.txt`, `folders_log.txt` |
| 같음, 반사실 기록 판, 두 쌍의 react 판 | `python3 -I .../run26.py --jobs 4` | `runs/<판>.json`, `run26_log.txt` |
| P1 셈 | `python3 -I .../count26.py > count26_log.txt` | `count26.json` |
| P1 첫 act, 모든 act, 반사실 | `python3 -I .../relay26.py --jobs 4` | `relay26.json`, `relay26_log.txt` |
| P5 | `python3 -I .../p5_26.py --jobs 4` | `p5_26.json`, `p5_26_log.txt` |
| 지렛대 | `python3 -I .../lever26.py > lever26_log.txt` | `lever26.json` |
| 표 | `python3 -I .../summarize26.py > summary.md` | `summary.md` |

`common26.py`는 공통(판 목록, 따로 둔 판·금지 맵 검사). 이전 묶음 도구(`relay10`의 `Truth`·`parse`·`walk_path`·`reaction`·`removal_info`, `rdiv10.raw_first_div`, `branch`, `scene`, `graphfeat`)는 고치지 않고 불러 썼다. 게임을 두는 프로세스는 최대 4개(`--jobs 4`, 한 번에 하나씩 `fcode run`).

## 반사실 만드는 법 (`run26.py`)

판마다 기록 인형(서버 판 상대의 행동)으로 네 폴더를 둔다: pkg1(올린 폴더), pkg1log(켜진 쪽 = 서버 판), nop1log(P1을 끈 판 = P5만), nop5log(P5를 끈 판 = P1만). 각각 서버 판과 필드 단위 첫 갈림 r_div(마스크 없음, `rdiv10.raw_first_div`)를 잰다. 쌍 NOP1(P1 끔)과 NOP5(P5 끔) 각각 FROM = min(두 r_div) - 1부터 두 팔 모두 react 인형으로 다시 둔다(`PUPPET_REACT_FROM`). 팔(pkg1log)의 r_div는 35판 모두 null이라 FROM은 반사실의 r_div - 1이다. 한쪽도 서버 판을 떠나지 않으면(부품이 판을 바꾸지 않음) 그 판은 "같은 판"이고 반사실 칸은 비어 있다.

## 방법과 해석 (규칙이 정하지 않아 내가 읽은 곳; 모두 메인 세션이 뒤집을 수 있다)

공통
1. **두 시점.** P1·P5의 장면 사실은 (서버 시점) arm = 서버 판 + 그 기록 판의 로그와 (같은 인형 시점) arm = pkg1log의 react 판 + 그 로그, 둘 다 같은 반사실 react 판과 견줘 냈다. 요청의 "둘 다 같은 인형 앞"은 둘째다. 35판 모두 두 시점의 act 목록(r0, 코드, r_c, 유지)과 P5 시행 사실이 같았다(`summary.md` 2.5, 3.2). 표는 서버 시점이다.
2. **스냅숏.** 스냅숏 r = r턴 뒤 상태, 빌더의 r턴은 스냅숏 r-1에 대한 행동(이전 묶음과 같음).

P1
3. **첫 act** = 판 안에서 가장 이른 R3S `act` 줄(같은 라운드면 줄 순서, `first_act_ties`에 같은 라운드 act를 적음).
4. **창.** W는 act가 턴을 쓴 라운드만 센다(§14.2 4). r_c를 찾는 창은 r0 .. r0 + W + 그 act가 멈춘 라운드(`DL commit relay end`의 `paused`)다. 창 밖 r0+40 안에 다른 것이 이은 라운드는 `r_c_late40`로 따로 적었다(적중 칸에 쓰지 않음). r0-1에 이미 이어져 있었으면 r_c를 두지 않는다.
5. **국소 적중 사실**: 팔 r_c..r_c+4 이어짐(유지), 반사실 r_c+4에 같은 H가 산 채 끊김(`hit_cf_cut`), 죽음(`hit_cf_dead`, 규칙이 정하지 않아 따로), 이어짐(`not_distinguishable_cf_conn`), 반사실 판이 r_c+4 전에 끝남(`cf_ends_early`).
6. **까닭 코드**(`relay26.py` 머리말). §14.2의 항목을 이렇게 읽었다.
   - 2(경주에서 진 other-dir): act 끝 까닭 `race_lost`이고 act 라운드(r0..끝)에 묶음 칸에 우리 컨베이어가 새로 태어났으면 `race_lost_explained`, 없으면 `race_lost_no_new_belt`(설명되지 않음). 누가 놓았는지(바탕 또는 다른 빌더)는 가르지 않았다. 이번 표본에 `race_lost` 끝은 0.
   - 3(같은 H 동시 act): 같은 H에 다른 유닛의 act가 산 채로 새 act가 시작되면 `second_act_on_owned_H`. 0.
   - 4(W, 멈춤): 끝 까닭 `late`는 설명되지 않음으로 둔다(멈춤을 뺀 W를 넘음; DL의 used와 W를 표에 적음).
   - 5(deliv): `deliv` 끝 라운드에 참값에서 H가 이어져 있으면 `deliv_connected`(설명), 아니면 `deliv_misfire`. `count26.py`는 graphfeat 흐름 그래프 도달로 r, r-1..r+1을 따로 센다.
   - 나머지 코드(`spike_new`, `outside_missing`, `occupied_*`, `h_dead_truth*`, `done_not_connected`, `concurrent_start_collision`, `stay_fail_*`, `already_connected_at_start(...)`)의 정의는 이전 묶음(`experiments/2026-11-26-arg9b-material/README.md` 방법 4–6)과 같다.
7. **국소 반사실 치우침(§14.2 6)**: act마다 "H가 r0-1에 끊겼고 반사실(P1 끔)이 r0..r0+40에 H를 산 채 이었다"를 셌다(모든 act, 첫 act 따로).
8. **비용**: 쓴 Ti(R3S stop의 spent) + act 라운드 x 2.5(빌더 일 지연) 대 배달 = 지평 안 r_c부터 연속으로 이어진 라운드 x 2.5. 지평 = min(반사실이 H를 다시 이음, H 죽음, 반사실 r_div + 40, 판 끝). 유지가 선 act만 낸다.
9. **상대의 답**: 반사실 r_div + 1 .. + 40 장면(H, 옛 줄 칸, 묶음 칸)의 새 적 가시(같은 줄 = 체비쇼프 1, 다른 곳 = H에서 6 안), 적 빌더가 H에서 5 안에 선 라운드 수. 첫 act만 냈다.

P5
10. **시행** = 판마다 첫 skip(`DL commit claim ghost skip` 가운데 가장 이른 라운드, 같은 라운드가 여럿이면 첫 줄; `ties_same_round`). 창 [s, s+40]. 에피소드 = 같은 (광석, 일꾼)의 연속 라운드.
11. **풀린 일꾼 길**: w1이 [s, s+40]에서 처음 받은 다른 광석 e2(`V3CLOG give`, 코어 줄의 r). 팔 사실 = e2의 H가 r_g-1에 안 이어져 있고, 창 안 r_c에 이어지고 r_c..r_c+4 유지(r_c+4는 창 밖일 수 있음). "이미 이어져 있었음"도 따로 적었다(`arm_conn_even_if_before`). 반사실의 "w1 유령 묶임" = P5를 끈 판의 코어가 [s-1, s+40]에 e1을 w1에게 주고 창 안에 w1에게 다른 광석을 주지 않음. 맞바꿈(§17.3) = 반사실이 e2의 H를 창 안 어느 라운드에 (누구든) 산 채 이음(s-1에 이어져 있었으면 "already_connected_before_s"로 따로).
12. **광석 길**: [s, s+40]에 e1을 w1이 아닌 일꾼 w2가 처음 받은 give. 팔 r_c = 창 안 처음 이어진 라운드(s-1에 이어져 있지 않았을 때만)로 r_c..r_c+4 유지. 반사실 = r_c+4에 같은 H가 산 채 끊김. 맞바꿈 = 반사실이 창 안에 같은 H를 이음.
13. **끝 갈래(§17.5)**: 그 일꾼의 그 광석 `DL task_drop`: `finish_done:claim_only` = claim_only; `finish_done:delivered`이고 placed=0 = direct(낡은 기억으로 닫음); `finish_blocked:plan_far` = plan_far; placed=1이고 r_drop+4 참값에서 H가 산 채 끊김 = placed_not_connected; 그 밖은 `other:<why>`, 창 안(풀린 일꾼 길은 s+80까지) 끝이 없으면 open. "claim_only, direct"를 이렇게 읽은 것은 이 로그 복사본에 계획 결과(DIAG)가 없어서다(`reopen-diag`는 DIAG 줄로 가름).
14. **해로움 칸(§17.4)**: w2가 창 안(r_g..s+40)에 그 광석을 claim_only, direct, plan_far, placed_not_connected로 닫음 + 반사실이 [s, s+190]에 같은 H를 산 채 이음 = 후보. "구분 안 됨" = 후보이고 반사실 판의 상대 행동이 [s, s+190] 안 어느 라운드든 서버 판의 상대 행동과 다름(라운드마다 모든 유닛의 행동을 유닛 id 없이 정렬해 비교, `opp_div`). 갈림이 반사실의 이음보다 늦은지는 `opp_diff_not_after_cf_connection`으로 따로 적었다.
15. **비용**: 받은 일의 지음(그 유닛 id의 `builder_build`와 같은 라운드·같은 칸에 놓인 컨베이어·분배기·하베스터)의 기준 Ti(3, 6, 20; **비용 배율 미적용**)와 개수, 일 라운드(받은 라운드부터 `task_drop`, 끝이 없으면 창 끝 s+40까지) x 2.5. 일꾼 번호 -> 유닛 id는 `task_drop`/mark 줄로 이었다. 배달 칸은 만들지 않았다(적중이 0이라 비교할 배달이 없음).
16. **(가)(나)(다)**: `count_p5.py`(build-pkg1b)와 같은 규칙이다. (가)는 코어 마크 줄과 그 일꾼 빌더의 `finish_done|finish_blocked` task_drop(`finished`)로 잰다. 빌더 쪽 줄이 없으면 "미확인"(이번 0).

지렛대
17. connected_ti = graphfeat `flow_features`의 이어진 Ti 하베스터(r100, r150 스냅숏). 짝 = 같은 상대, 같은 맵, **같은 자리**의 v20 holdn 창 판. 자리가 다른 짝(Cookie SE, EMPEROR Tung, Erebus, Torsko는 v26 자리 A/B 반대)은 표에 "자리 다름"으로 두고 짝지어 세지 않았다. 같은 자리 짝은 Pantheon 일곱뿐이다. r100/r150에 판이 이미 끝난 판은 "-".

## 한계, 잴 수 없었던 것

- 판마다 한 판뿐이다(상대 x 맵). 같은 자리 v20 짝은 Pantheon만이다.
- 반사실은 react 인형이라 서버 판의 상대와 다를 수 있다(두 팔이 같은 인형 앞이라는 점만 보장). 인형이 서버 상대와 갈라진 라운드는 해로움 칸에서만 가렸다.
- P1 적중 후보의 H 재연결이 그 act의 몫인지(다른 빌더, 같은 줄을 나눠 쓰는 다른 H의 act)는 가르지 않았다. `reconnected_stays`는 팔의 사실(참값 이어짐 유지)이다.
- 풀린 일꾼 길은 "w1이 받은 일이 그 광석 e2를 이은 것"의 몫(다른 일꾼이 이었을 수 있음)을 맞바꿈 검사(반사실이 창 안에 e2를 이음)로만 가렸다.
- 하베스터 이어짐의 참값은 `scene.chain_connected`(P1, P5 판정)와 graphfeat 흐름 그래프(deliv 끝, 지렛대)를 썼다. 둘의 규칙 차이는 따지지 않았다(graphfeat의 이어짐 규칙 일부는 탐침이 없다고 이전 기록에 있음).
- 비용 Ti는 기준값(배율 미적용)이다. P1의 쓴 Ti는 R3S의 값(배율 적용)이다. 두 비용을 같은 잣대로 합치지 않았다.
- `delivered`(봇의 배달 판정)가 참값과 어긋난 갈래는 `deliv_misfire`로만 센다(이번 1건: Torsko heimaey).
- 로컬 기계의 시간은 서버와 다르다(35/35 같음이라 분기 후보는 없음).
