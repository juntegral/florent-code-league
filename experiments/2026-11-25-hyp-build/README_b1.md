# B1+E4 `chain.ring`: 첫 하베스터의 8칸 덮기 (가설 2026-11-25 B1, E4, 순위 2, 주인 `dec_claim`)

## 커밋

- 코드는 자동 WIP 스냅숏 `d4779e1`에 이미 들어갔다(README_c1 "커밋"). 그 뒤 고친 것은 `ring_step` 설명 한 줄뿐이다. 이 항목의 커밋에는 시험 결과, `stage.py`, 그 설명 고침이 들어간다.
- 시험한 나무는 `$S/b1`이다. `stage.py $S/st_b1 b1`로 만들었다. 작업 나무에서 A4·A2·E3을 정확히 되돌린 것이다(fb56418 + C1 + B1).

## 지은 것

- params `chain.ring`(switch, SHIP3D에서 꺼짐), `entries.RING`, 입구 `main_ship3d_ring.py`.
- `dec_claim.ring_step`: 줄 계획의 걸음 `ring`. 계획의 일 목록(줄 → 하베스터) 뒤에 `("b", 칸)` 일을 붙인다. 그래서 그 빌더는 다음 광석으로 넘어가기 전에 고리를 덮는다. `builder.do_task`에 장벽 일 `b`를 더했다.
- **첫 하베스터만**(E4): 보드의 첫 티타늄 광석이다. 보드 순서는 바뀌므로(claimed → open → closed, `core_unit.write_all`) 빌더가 처음 계획할 때 한 번 읽고 그대로 둔다.
- 값없이 덮인 칸: 벽, void, 건물이 선 칸, 이 줄의 컨베이어(R-BLD-04, R-BLD-06). 열어 두는 칸: 광석 칸(R-BLD-01, 장벽이 광석을 막음), 찾은 지뢰, 내 코어의 고리 12칸(R-SPAWN-01).
- **고리가 값하는가를 가르는 규칙.**
  1. 열린 빈 칸 k개를 모두 덮거나 하나도 덮지 않는다. 빈 칸이 하나라도 남으면 가시 자리가 남기 때문이다.
  2. `k × 장벽 값 ≤ 하베스터 값`. 값은 엔진의 현재 값이고, 둘 다 같은 비용 배율을 따른다(R-SCALE-01). 가시가 하베스터를 한 번 죽이지 못하게 막으면, 그것만으로 적어도 다시 짓는 값을 갚는다.
  3. 이미 적 가시가 곁에 서 있으면 고리를 덮지 않는다(world_threat). 그 자리는 이미 빼앗겼고, 그때의 답은 C1이다.
  4. 고리가 다 선 뒤에도 장벽 칸 둘레의 걸을 수 있는 칸은 이어져 있어야 한다(`ring_cuts`, 3 × 3 국소 시험).
  5. 칸마다 서서 지을 자리가 있어야 한다. 그 자리는 고리 밖이거나, 고리 밖으로 나가는 출구가 있는 칸이다(`ring_stand_ok`). 빌더가 자기가 지은 고리에 갇히지 않게 하려는 것이다. 처음 시험한 판(커밋하지 않음)에서 dovre (5,0)에 빌더가 갇혔고, 그래서 이 규칙을 더했다.
  - 이 규칙이 값을 매기지 않는 것: 빌더 턴(장벽 k번과 그 사이의 걸음, R-ACT-01), 장벽마다 오르는 배율 +1%(`docs/florent-docs.md:1704`). 3단계 논증의 물음으로 남긴다.
- 결정 기록: 계획에 고리를 붙일 때 `DL chain.plan ring … barrier`, 점 색은 (201, 80, 77)이다.

## 시험

| 시험 | 결과 | 파일 |
|---|---|---|
| 끔 = 바탕(48짝, soft 10^9, `--tle 0`) | **48/48 같음** | `identity_b1.txt` |
| 켬: `id_ring`, 상대 spike_harvester·spike_raider·spike_mine × 맵 여덟 × 두 자리, `--tle 10` | 48판 가운데 **18판에서 켜짐**(DL 20줄). 켜진 판에서 첫 갈림은 모두 첫 DL 뒤다. 갈림 47/48 OK, 샘 1(아래) | `on_b1.txt` |
| 샘 1의 원인 | heimaey 자리 B 대 spike_raider. 그 판에서는 스위치가 켜지지 않았다(DL 0). 같은 판에서 **상대(자리 A)의 턴이 한 번 시간 끊김**(10,818 µs)이 났고, 이 판에서 우리 쪽도 10,679 µs가 한 번 나왔다. 기계 부하 탓이다(load average 3.2, 다른 에이전트의 판). 두 판(켬과 바탕, 두 자리)을 다시 돌리니 **시간 끊김 0, 최대 970 µs, 자리 B는 끝까지 같음, 자리 A는 첫 갈림 38 ≥ 첫 DL 35** | `rows_rerun_b1.jsonl`, `on_b1_rerun.txt`, `run_rerun_b1.log` |
| 장면(dovre, spike_harvester, 자리 A) | r1에 계획에 고리를 붙인다. 하베스터 (5,1)이 r5에 서고, 장벽이 (5,0) r7, (4,0) r10, (6,1) r24, (5,2) r34에 선다. (4,1)은 줄 컨베이어, (6,0)·(4,2)·(6,2)는 벽 또는 코어 고리다. **바탕에서는 r70에 적 가시가 (6,1)에 서고 하베스터가 r79에 사라진다(+9).** 켬에서는 r84–85에 적 빌더가 (4,2)·(4,1)까지 오지만 곁에 가시를 세울 칸이 없고, 하베스터는 r120(시험 창의 끝)에도 30/30이다 | `scene_b1_dovre.txt`, `frames/b1_dovre_on.png`, `frames/b1_dovre_base.png`(r10, 34, 72, 86) |
| 장면 판정 | 의도한 장면에서 켜졌다(첫 티타늄 하베스터, 가시보다 먼저 덮음). 고리를 마치는 데 하베스터 뒤 29라운드가 걸렸다(장벽 넷). 이것이 E1과 맞서는 비용의 장면이다 | 같음 |
| 안전(켬 48판) | 실패 0, 잡힌 예외 0. 시간 끊김 2는 위의 부하 판이다(하나는 상대 쪽). 유닛 턴 최대 10,679 µs(같은 판), 다시 돌린 판은 970 µs. 그 밖의 46판은 최대 6,725 µs(dovre, 부하 중)다(`rows_on_b1.jsonl`) | `on_b1.txt` |
| 주인 규칙 `--owners world_threat,dec_line,dec_claim`, upload_lint(diag_placebo를 뺀 사본), R-CPU-02, `class Player`, v14 이전 | 0건, 0건, 0줄, 있음, 바뀜 없음 | `b1_*.txt` |

## 남은 것

- 켜진 18판 가운데 상당수는 맵이 정한다. 같은 맵·같은 자리에서는 상대가 달라도 같은 첫 광석이 고리를 받는다(b10, dovre, senja). 계획 때의 3 × 3 시험과 "모두 아니면 없음" 때문에 tjorn·fano·hallands에서는 대개 고리를 덮지 않았다(`ring_skip`).
- 가설 문서 B1 5번의 답(거리 2 가시가 고리를 깎음, R-SPK-04)은 이 판들에서 세지 않았다.

## 명령

`stage.py $S/st_b1 b1` → `mkbots.py $S/b1 --src $S/st_b1/bots/v15 off=SHIP3D ring=SHIP3D+RING+MARK+REPORT` → `run.sh`(NAME=id_b1 GRID=id; NAME=on_b1 GRID=on OPP=…spike_harvester,…spike_raider,…spike_mine TLE=10) → `identity.py`, `on_report.py … --dl chain.plan/ring` → `tile_track.py`, `render.py` → `checks.sh`(STAGE=b1). 다시 돌림: `rungames15.py rows_rerun_b1.jsonl --grid $S/b1/v15/id_ring.py,$S/base/v15/id_bmark.py bots/_probe/spike_raider.py heimaey 1 --swap --tle 10`.
