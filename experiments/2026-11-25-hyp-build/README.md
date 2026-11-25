# 이번 주 가설 짓기 (2026-11-25): 상위 여섯을 SHIP3D 위의 스위치로

지시: `docs/hypotheses-2026-11-25.md`의 순위 표 상위 여섯(D3, C1, B1+E4, A4+C5, A2, E3+A3)을 `bots/v15`에 짓는다. 바탕은 결정적 입구 SHIP3D다. 스위치는 SHIP3D에서 모두 꺼져 있고, 저마다 입구가 있다(`main_ship3d_<이름>.py`). 판정(3단계 논증과 서버)은 이 폴더가 하지 않는다. 승률은 보지 않았다.

| 항목 | 스위치(입구) | 끔 = SHIP3D | 켬: 켜진 판 | 장면 | 최대 유닛 턴 | README |
|---|---|---|---|---|---|---|
| D3 | `world_threat`(행동 없음; `debug.threat_check`) | 48/48 | 지도 대조 39,846 턴, 어긋남 0 | — | 2,356 µs | `README_d3.md` |
| C1 | `line.hold`(hold) | 48/48 | 30/48, 샘 0 | fano: 바탕은 +9에 하베스터를 잃고, 켬은 가시가 사라질 때까지 지킴 | 2,050 µs | `README_c1.md` |
| B1+E4 | `chain.ring`(ring) | 48/48 | 18/48, 샘 1(상대 시간 끊김, 다시 돌리면 깨끗함) | dovre: r34에 고리가 다 섬. 바탕은 r70 가시, r79 하베스터 잃음 | 970 µs(다시 돌림), 부하 판 10,679 µs | `README_b1.md` |
| A4+C5 | `defense.sentinel_first`(sentinel) | 48/48 | 11/32, 샘 0(기록 줄은 바뀐 수의 상한) | hallands: 줄 밖 가시를 3라운드 일찍 지음(바탕도 줄 밖) | 1,908 µs | `README_a4.md` |
| A2 | `chain.path = risk`(risk) | 48/48 | 28/48, 샘 0 | fano: 같은 길이로 사거리 칸 5 → 0 | 3,955 µs | `README_a2.md` |
| E3+A3 | `strike.depart = fold`(fold) | 48/48(모든 스위치가 든 나무) | 26/48. 저장소를 빼면 샘 0. **약한 상대 early_sentinel 7/16에서 잘못 켜짐** | heimaey: 결정타가 r535로 늦어짐(바탕 r491). 그러나 모은 티타늄도 적음 | 2,677 µs | `README_e3.md` |

- 커밋: D3 `fb56418`. C1부터 E3까지의 코드는 자동 WIP 스냅숏 `d4779e1`에 한꺼번에 들어갔다(이미 밀어 올라가 있어서 다시 쓰지 않았다). 항목마다 시험한 나무는 `stage.py`가 정확한 되돌림으로 만든다(C1은 `c1b_src`). 결과 커밋은 C1 `db8381a`, B1 `4848c27`, A4 `48c95f6`, A2 `0f3d4de`, E3 `f4676bd`다. 두 번째 자동 스냅숏 `4eaf438`에는 E3 고침과 첫 E3 판이 먼저 들어갔다. 마지막 커밋의 `bots/v15`는 E3 시험 나무와 파일마다 같다.
- 끔 시험은 바탕(a4dc908 SHIP3D)과 견준다. soft_us 10^9, `--tle 0`, 상대 넷(v4d, spike_raider, early_sentinel, siege_drain), 맵 여섯, 두 자리다. 켬 시험의 바탕 쌍둥이는 `rows_on_bmark*.jsonl`(바탕 나무 SHIP3D + MARK, soft 10^9, `--tle 10`)다.
- 안전, 모든 켬 판과 바탕 쌍둥이(340판): 실패 0, 트레이스백 0, 잡힌 예외 0. 시간 끊김 2는 기계 부하 중의 heimaey 두 판이다(하나는 상대 쪽, `README_b1.md`). 파일은 `safety_all.txt`.
- upload_lint는 이 짓기의 파일 0건이다. 나무 전체는 2건인데 둘 다 다른 에이전트의 `bots/v15/diag_placebo.py`(a4dc908, importlib)다.
- 새 위협 봇은 `bots/_probe/spike_harvester.py`다(하베스터 곁 가시, `README_c1.md`).
- 봉인 맵과 판정 맵은 쓰지 않았다(실행기가 거절한다). 한 번에 두 판까지 돌렸다. 리플레이는 레포 밖에 둔다.
