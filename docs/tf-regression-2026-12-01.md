# TF 뒤집힘 확인 2026-12-01

`ops/regressions.md`는 `ops/flips.py`가 만드는 파일이라 여기에 따로 쓴다. 읽기·세기만 했고 봇 코드는 바꾸지 않았다. 리플레이는 `fcode match replay`로 받아 `tools/replay/decode.py --entities`로 풀었다(커밋 안 함).

## 결론 (3줄)

1. **TF는 새 판을 올렸다: 예(간접 증거).** `match_info`의 `teamAVersion/teamBVersion`은 TF 쪽이 413판 전부 `null`이라 판 번호는 모른다. 대신 같은 자리·같은 지도의 옛 승 판과 새 패 판에서 **우리 궤적은 라운드마다 같고 TF 궤적만 다르다**(varanger r71, inari r10, oresund r8부터).
2. **TF가 다르게 하는 것:** 열기 때 컨베이어/하베스터를 1라운드 일찍 놓아 Ti 수확이 1틱(10 Ti) 앞선다. varanger·inari·oresund는 양쪽이 같은 경제 경주라 r1000 Ti가 64,440 대 64,430처럼 10 차이로 갈린다. 예전 승은 동점 뒤 `harvesters`/`coinflip` 판정(운)이었다. dovre·hallands는 패의 원인이 판 번호가 아니라 **자리 B**다.
3. **우리 쪽 한 가지 변경(가설):** varanger·inari·oresund의 r0–12 열기를 TF와 같이 1라운드 당겨 동점 이상(+10 Ti)을 만든다(지도별 `race_sched`). dovre·hallands는 자리 B 열기를 따로 본다(아래).

## 표 (같은 TF 상대, W는 v58/v59, L은 v61; Ti = r1000 `titanium_collected` 우리/TF)

| 지도 | 판 | 자리 | 끝 | Ti 우리/TF | 우리 동작 | TF 동작 |
|---|---|---|---|---|---|---|
| varanger | W `1774a12f` g6 (v58) | B | 동점 → `harvesters` 승 | 64,430/64,430 | 아래 동일 | 같은 열기 |
| varanger | L `6ae784ed` g6 (v61) | A | r1000 Ti 패 | 64,430/64,440 | **v59 A 승 판 `3e648d10` g1과 r0–1000 같음** | r100부터 +10 (r72 컨베이어 1칸 먼저) |
| inari | W `3e648d10` g4 (v59) / `a2098d16` g5 (v58 B) | A / B | 동점 → `coinflip` 승 | 75,270/75,270 | 같음 | 같은 열기 |
| inari | L `8b8d9e2a` g2 (v61) | B | r1000 Ti 패 | 75,270/75,280 | **v58 B 승 판과 r0–1000 같음** | r10에 건물 18개(옛 17), 하베스터 r12 |
| oresund | W `3e648d10` g6 (v59) / `a2098d16` g7 (v58 B) | A / B | 동점 → `coinflip` 승 | 25,330/25,330 | 같음 | 같은 열기 |
| oresund | L `1fb5195b` g2 (v61) | B | r1000 Ti 패 | 25,330/25,340 | r28부터 달라짐(TF가 r8부터 달라 따라 움직임) | 컨베이어 r8/r10/r12 → r9/r11, +10 |
| dovre | W `373100f4` g2 (v58) | A | r1000 Ti 승 | 9,340/1,500 | 하베스터 62·지뢰 15·가시 20 | 하베스터 8(경제 안 함), 가시 18 |
| dovre | L `1fb5195b` g4 (v61) | B | r1000 Ti 패 | 3,800/2,290 | 하베스터 9, 빌더 31, 가시 18 | 지뢰 17·가시 29, r200 건물 60 |
| hallands | W `373100f4` g3 (v58) | A | r217 TF 코어 파괴 승 | 1,840/560 | r200 하베스터 8, 센티넬 2 | r200 코어 hp 360 |
| hallands | L `5fa0e69a` g3 (v61) | B | r263 우리 코어 파괴 패 | 540/1,320 | r200 하베스터 2, 가시 12 | r200 하베스터 6, 건물 91, 센티넬 3 |

### 자리 대비 (ver 55–59 / ver 60–61, 대 TF, 승/판)

| 지도 | 자리 A | 자리 B |
|---|---|---|
| varanger | 2/2 → 0/2 | 5/5 → 0/1 |
| inari | 1/3 → 0/1 | 1/2 → 0/1 |
| oresund | 3/3 → 0/2 | 1/2 → 0/2 |
| dovre | 3/3 → **2/2** | 0/1 → 0/3 |
| hallands | 3/3 → **2/2** | 0/1 → 1/4 |

- 질문의 "v55–v59는 이겼다"는 반만 맞다: v55는 inari·oresund·dovre·hallands를 졌고, v60은 dovre·hallands를 자리 A에서 이겼다. 뒤집힌 것은 **varanger·inari·oresund(경주 지도) 전부**와 **dovre·hallands의 자리 B**다. dovre·hallands는 v58–v61 승이 전부 자리 A, 패가 거의 자리 B라서 판 번호보다 자리가 설명한다(자리 B 승은 hallands v61 `1fb5195b` g5 한 판).
- 경주 지도의 뒤집힘 시각은 좁히지 못했다: varanger 마지막 승(v59) 11-30 11:01Z, 첫 패(v60) 11:21Z. 이 사이에 TF 업로드가 있었을 가능성이 가장 높지만 inari의 v59 coinflip 패(10:39Z)가 있어 확정은 아니다(미확인).

## 우리 v60/v61 변경은 켜졌나 — 아니오

- v60(`v79-senja-tf`): `mapcfg.py:228`의 `antilau.tiles`는 senja 좌표 하나(21,9)/(21,16)만 있고 `antilau.py`는 자리가 목록에 없으면 `False`로 끈다.
- v61(`v80-tjorn-a`): `race_sched_v80.py`의 `SCHEDS_V80`은 열쇠가 `tjorn` 하나(코어 (3,13)).
- 실측 확인: varanger·inari의 v58/v59 승 판과 v61 패 판에서 우리 `titanium_collected·buildings·units·titanium`이 모든 라운드에서 같다(`first divergence = None`). oresund만 r28에 갈리는데 TF가 r8부터 달라서 우리 반응이 따라간 것이다.

## 한계

- 리플레이 각 지도 W·L 한 판씩(+자리 맞춘 대조 3판)만 봤다. TF 열기 차이는 `lifetimes`의 born 라운드 다중집합 비교라 TF의 정확한 규칙은 모른다.
- 경주 3지도의 +10 Ti가 열기 1라운드에서 오는지는 inari·oresund에서만 보였고 varanger는 r72 컨베이어 1칸이다(경로 순서).
