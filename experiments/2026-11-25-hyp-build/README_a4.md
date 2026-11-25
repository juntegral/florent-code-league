# A4+C5 `defense.sentinel_first`: 코어를 쏘는 센티넬 먼저, 줄 밖에서 (가설 2026-11-25 A4, C5, 순위 4)

## 커밋과 주인

- 코드는 자동 WIP 스냅숏 `d4779e1`에 있다(README_c1 "커밋"). 시험한 나무는 `$S/a4`(`stage.py … a4`: fb56418 + C1 + B1 + A4)다.
- 주인: 새 무리 `_g("defend")`. 지금 `dec_turret_answer`의 파일은 `defend.py`다(architecture 3.3). 그 무리의 옛 키는 아직 `defend`와 `core_unit`이 함께 읽어서 주인 검사가 실패한다(이번 짓기 전부터). 그래서 새 키는 따로 `defend` 무리에 두었다. 주인 규칙 검사 `--owners …,defend`는 0건이다.

## 지은 것

- params `defense.sentinel_first`(switch, SHIP3D에서 꺼짐), `entries.SENTINEL`, 입구 `main_ship3d_sentinel.py`.
- `defend.core_sentinel`: 위협 가운데 적 센티넬을 고른다. 그 사격 줄(world_threat `lines`: 엔진의 원래 무늬, R-TUR-02, 벽·건물에 막히지 않음 R-SEN-03)이 내 코어 칸에 닿는 것 가운데 가장 가까운 것이다.
  - **집중**: 그 센티넬을 첫 표적으로 둔다(`focus`). 모든 집 빌더가 같은 표적을 고른다(I4 H5).
  - **줄 밖**: 맞포탑(총포·가시) 자리와 빌더가 설 칸에서, 아는 모든 적 사격 줄(`line_reach`) 위의 칸을 뺀다(`offline`). 센티넬은 겨눈 칸만 친다(R-SEN-01).
- 결정 기록: `DL turret.answer offline … focus|offline`은 표적 순서나 자리가 이 스위치로 바뀐 라운드에 남는다. `… gunner|spike`는 그 표적에 맞포탑을 지은 라운드에 남는다. 점 색은 (209, 40, 77)이다.
- A4의 "치유 대신 죽이기"는 이미 차례로 서 있다(`builder.turn`: defend가 코어 치유보다 먼저). 치유자 수 조건(⌈9/4⌉)은 짓지 않았다. 센티넬의 장전 2라운드가 규칙 장부에 없다(문서 줄뿐: `docs/florent-docs.md:1706`). 그래서 이 수를 판단에 쓰지 않았다.

## 시험

| 시험 | 결과 | 파일 |
|---|---|---|
| 끔 = 바탕(48짝) | **48/48 같음** | `identity_a4.txt` |
| 켬: `id_sen`, 상대 early_sentinel·siege_drain × 맵 여덟 × 두 자리, `--tle 10` | 32판 가운데 **11판에서 켜짐**(DL 56줄: offline 40, focus 1, gunner 8, spike 7). 갈림은 32/32 OK, 샘 0 | `on_a4.txt` |
| 켜졌는데 판이 같음 | 3판(heimaey 두 자리, b10 대 siege_drain)은 DL이 나왔는데 끝까지 바탕과 같다. `offline` 줄은 자리 후보를 뺀 라운드에 남는데, 거기서 고른 자리가 바탕과 같을 수 있다. **그래서 "켜짐" 셈은 바뀐 수의 상한이다.** 기록 줄을 "고른 자리가 달라졌을 때"로 좁히는 것이 다음 고칠 거리다 | `on_a4.txt` |
| 장면(hallands, early_sentinel, 자리 A) | 내 코어는 (1,1)–(2,2). 적 센티넬이 r52에 (7,1)에 서서 y=1 줄로 서쪽(코어 쪽)을 겨눈다. 켬: r53에 `offline` 줄이 남는다(줄 위의 (6,·) 자리를 뺌). **r59에 가시를 (7,0)에 짓는다**(줄 밖, 센티넬 곁). 센티넬은 40 → 28(r60) → 16 → 4. 바탕: r62에 가시를 (8,1)에 짓는다(센티넬 뒤라 이것도 줄 밖). 켬이 바탕보다 3라운드 일찍 지었다. 적은 다음 센티넬을 (6,1)에 세웠고 켬의 가시가 계속 깎았다 | `scene_a4_hallands.txt`, `frames/a4_hallands_on.png`(r53, 60, 68), `frames/a4_hallands_base.png`(r53, 63, 71) |
| 장면 판정 | 조건(코어 줄의 센티넬)은 맞게 켜졌다. 이 장면에서 바탕의 자리도 줄 밖이었다. 그래서 C5의 "줄 위 맞포탑이 맞아 죽음"을 고친 장면은 아니다. 차이는 자리와 시점이다. 줄 위 자리를 피한 효과를 보여 주는 판은 이 시험에 없다(미확인) | 같음 |
| 안전(켬 32판) | 실패 0, 잡힌 예외 0, 시간 끊김 0, **최대 1,908 µs** | `on_a4.txt` |
| 주인 규칙 `--owners world_threat,dec_line,dec_claim,defend`, upload_lint(diag_placebo를 뺀 사본), R-CPU-02, `class Player`, v14 이전 | 0건, 0건, 0줄, 있음, 바뀜 없음 | `a4_*.txt` |

## 명령

`stage.py $S/st_a4 a4` → `mkbots.py $S/a4 --src $S/st_a4/bots/v15 off=SHIP3D sen=SHIP3D+SENTINEL+MARK+REPORT` → `run.sh`(NAME=id_a4 GRID=id; NAME=on_a4 GRID=on OPP=…early_sentinel,…siege_drain TLE=10) → `identity.py`, `on_report.py … --dl turret.answer/offline rows_on_bmark.jsonl` → `tile_track.py '7,1;7,0;8,1;6,1'`, `render.py` → `checks.sh`(STAGE=a4).
