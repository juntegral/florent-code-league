# A2 `chain.path = risk`: 줄 찾기에 가시 사거리 무게 (가설 2026-11-25 A2, 순위 5, 주인 `dec_claim`)

## 커밋

코드는 자동 WIP 스냅숏 `d4779e1`에 있다(README_c1 "커밋"). 시험한 나무는 `$S/a2`(`stage.py … a2`: fb56418 + C1 + B1 + A4 + A2)다.

## 지은 것

- **방법 자리 하나를 새로 냈다.** params `chain.path`(default `bfs`)와 `dec_claim.PATHS`, `@path_method`다. `bfs`는 있던 `nav.chain_bfs` 호출 그대로이고, 고친 것이 없다. 새 방법은 `risk`(switch)다. 묶음은 `entries.RISK`, 입구는 `main_ship3d_risk.py`.
  - 방법 자리를 내면서 `plan`에서 바뀐 것은 길이 한도 `lim`의 셈을 길 찾기 앞으로 옮긴 것뿐이다. 그 셈은 상태를 바꾸지 않고 생성기도 쓰지 않는다. 같음은 48/48로 확인했다.
- `path_risk`의 순서.
  1. 먼저 bfs 길을 찾는다. 생성기를 같은 만큼 써서, 바탕과 같은 뽑기를 남긴다.
  2. 그 길이 아는 적 가시의 사거리(world_threat `spike_reach`, R-SPK-01)를 지나면 `nav.chain_risk`로 다시 찾는다. 새 함수이고, Dijkstra로 (비용, 모르는 칸 수)를 줄인다. 칸 값은 1이고, 사거리 칸은 1 + `lim`이다.
  3. 새 길이 `lim` 안이고 사거리 칸이 더 적으면 그 길을 쓴다. 아니면 bfs 길을 지금처럼 짓는다(가설 A2: "돌아갈 길이 너무 길면 지금처럼").
- 무게 `lim`은 맞춘 수가 아니다. 그 계획 자신의 길이 예산이다. 그래서 예산 안의 우회는 사거리 칸 하나보다 늘 낫다. 사거리 칸의 컨베이어는 타격 두 번에 죽는다(R-SPK-01, 컨베이어 HP는 엔진 값).
- 결정 기록: 우회를 고를 때 `DL chain.plan risk … detour`, 점 색은 (201, 120, 77)이다.

## 시험

| 시험 | 결과 | 파일 |
|---|---|---|
| 끔 = 바탕(48짝) | **48/48 같음** | `identity_a2.txt` |
| 켬: `id_risk`, 상대 spike_harvester·spike_raider·spike_mine × 맵 여덟 × 두 자리, `--tle 10` | 48판 가운데 **28판에서 켜짐**(DL 202줄, 모두 detour). 갈림은 48/48 OK, 샘 0. 켜졌는데 끝까지 같은 판이 3개다(우회 길이 결국 지어지지 않았거나 같은 칸이 됨). b10 대 spike_raider 자리 A는 69줄이다. 같은 광석을 거듭 다시 계획한 것이다(줄이 거듭 끊김) | `on_a2.txt` |
| 장면(fano, spike_mine, 자리 A): LOG를 켠 같은 판(LOG는 출력만 바꾼다. 상태가 켬 판과 라운드마다 같음을 확인함) | 빌더 1의 광석 (8,1) 계획: r23 "len 5 → 5, reach 5 → 0", r81 "7 → 7, 2 → 0", r135 "4 → 25, 3 → 0", r153·r155 "4 → 5, 3 → 0". 같은 길이로 사거리 칸을 0으로 줄인 우회가 대부분이다. r135의 25칸 우회는 `lim`(40) 안이라서 골랐다 | `scene_a2_fano.txt` |
| 그림 | `frames/a2_fano_on.png`, `frames/a2_fano_base.png`(r23, 36, 60). 첫 갈림은 r36이다(첫 DL r23). 그림에서 눈으로 보이는 차이는 r36의 빌더 자리와 (6,5) 컨베이어, r60의 다른 줄 배치다. **우회한 줄이 다시 끊기는 횟수가 줄었는지는 그림 셋으로 가리지 못했다(미확인).** 가설 A2의 버릴 결과("같은 칸 다시 끊김이 줄지 않으면")를 세는 일은 남았다 | 같음 |
| 안전(켬 48판) | 실패 0, 잡힌 예외 0, 시간 끊김 0, **최대 3,955 µs**(b10 대 spike_mine 자리 A; Dijkstra가 거듭 돈 탓인지는 추론) | `on_a2.txt` |
| 주인 규칙 `--owners world_threat,dec_line,dec_claim,defend`, upload_lint(diag_placebo를 뺀 사본), R-CPU-02, `class Player`, v14 이전 | 0건, 0건, 0줄, 있음, 바뀜 없음 | `a2_*.txt` |

## 명령

`stage.py $S/st_a2 a2` → `mkbots.py $S/a2 --src $S/st_a2/bots/v15 off=SHIP3D risk=SHIP3D+RISK+MARK+REPORT` → `run.sh`(NAME=id_a2 GRID=id; NAME=on_a2 GRID=on OPP=…spike_harvester,…spike_raider,…spike_mine TLE=10) → `identity.py`, `on_report.py … --dl chain.plan/risk` → LOG 판: `mkbots.py $S/a2log --src $S/st_a2/bots/v15 risklog=SHIP3D+RISK+MARK+REPORT+LOG`, `fcode run … spike_mine fano --seed 1 --tle 10` → `render.py` → `checks.sh`(STAGE=a2).
