# 내준 지도(W→L) 원인 가리기, 2026-11-29

`ops/regressions.md`(`python3 -I ops/flips.py` 새로 돌림, W→L 64)에서 요청한 상위 7팀을 봤다. 7팀 중 `regressions.md`에 줄이 있는 것은 5팀뿐이다(TF, O(1), Clankers, Merch Trader, Erebus). **Pantheon과 Fable Maximus는 그 파일에 줄이 없다**(마지막 두 판이 W→L인 지도가 없음). 그래서 5줄만 가렸다. 아래 표는 그 지도의 v38 이후 판(Erebus는 v31 이후)을 전부 해독한 것이다(`table.json`, `snap.txt`).

## 한 표

| 상대·지도 | 진 판 | 이긴 판(비교) | (a) 상대 새 판 | (b) 우리 스위치 | 판정 | 눈에 띄는 차이 |
|---|---|---|---|---|---|---|
| TF senja | v41 `88a1b8e9` (A석, r179 코어 사망, 센티넬 18발) | v40 `a261419d` (A석, 1000판 승) | 미확인, 있어도 약함 | **있음(추정)**: v41=V48 `econ.lambda` | **(b) 우리 몫** | r60에서 상대 상태는 거의 같다(하베스터 5, 빌더 5, 센티넬 1, 스파이크 1). 우리만 갈렸다: v40 하베스터 6·센티넬 4·스파이크 0 → v41 하베스터 3·센티넬 0·스파이크 3. 연결 Ti r100: 4 → 3, 센티넬은 r100에 1개(v40은 6). |
| Clankers dovre | v41 `dc3fbceb` (A석, 1000판 패) | v40 `2e435d07`·`68bc520e` (B석 승) | 미확인 | 약함: v41 연결 Ti 0 | **(c) 대부분 잡음, (b) 약한 신호** | 같은 v40이 5판 3승 2패, A석은 v40도 패. v41 판은 연결 Ti r100·r200 모두 0(v40은 1~2), 하베스터 4개만 지음(v40 34~65). 상대는 r60~r150 하베스터 4~6, 스파이크 8로 v40 판들과 비슷. |
| Merch Trader tjorn | v40 `d5f2c146` (B석, 1000판 패) | v38 `f8980e0f` (B석 승) | 미확인(둘 사이 88분, 상대는 이 팀이 하루 사이 자주 판을 냄) | 가능: v38→v40 사이 `ring.cover_band 4`, `defense.bank 100`, `heal_free`, `rush_free`, `ring.cover_near` | **(c)** | 연결 Ti r200: 1 대 2, 상대 4 대 0. 상대 하베스터 38 대 17, 스파이크 33 대 20. r60부터 두 판이 갈린다(v38 건슬링어 1, v40 0). 상대가 달라졌는지 우리가 달라졌는지 가를 수 없다. |
| Erebus hallands | v35 `171f621c` (B석, 1000판 패) | v31 `e66a95d3` (A석, r322 승) | 가능: 마지막으로 본 판 270(11-29 09:40), 이후 미확인 | 가능: v31→v35 사이 `raid.pass`·`raid.order=ring`·`defense.rush`·`sentinel_first` | **(c)** | 첫 끊김 r149 → r45(스파이크), 연결 Ti r100·r200 모두 2 → 0, 상대 발사대 2 → 4, 장벽 8 → 14. 자리(A→B)와 판이 둘 다 바뀌어 하나로 못 가른다. |
| O(1) fano | v41 `30f96856` (A석, r194 코어 사망) | v40 `2298bd55`·`78f7e9cd` (B석 승) | 미확인 | 아니오 | **(c): 회귀가 아니라 A석 약점** | A석은 v28·v33·v40·v41 전부 패(v40 `c7834f78`은 r218 사망). B석은 v32·v40 승 3, 패 1. 이긴 판과 진 판의 석이 다르다. A석 판은 첫 끊김 r16~22(스파이크), 하베스터 2개, 지뢰 0, 상대 센티넬·건슬링어 20여 발에 코어 사망. |

## 짧은 설명

1. **(a)는 직접 확인할 수 없다.** 도전(ticket) 판의 `fcode match info`는 상대 판 번호가 비어 있다(`teamAVersion`·`teamBVersion` 중 상대 쪽 null). 판 번호는 사다리 판에서만 나오고 `ops/opponents/*.json`은 11-29 13:03까지만 갱신됐다. 사다리에서 본 마지막 번호: Merch 322(11-29 09:40 무렵), Erebus 270(11-29 09:40), Clankers 42(11-28), O(1) 86(11-29 10:01 무렵, 판 이전). 상대는 하루에도 판을 바꾼다. 다만 TF는 v40 B석 세 판이 r150까지 완전히 같은 상태(같은 하베스터·센티넬·티타늄)라 15:49~16:54에는 판이 바뀌지 않았다는 증거다.
2. **(b)의 표시는 서버 리플레이에 없다.** `marks.py`: 20판 모두 우리 표시 점이 0개(서버에 올린 판은 `debug.mark` 꺼짐). 그래서 "켜졌나"는 행동 차이(`snap.txt`)로만 추정하며 확정이 아니다. 규칙상 적중·빗나감으로 세지 않고 "추정"으로 둔다.
3. **TF senja가 가장 분명하다.** 같은 A석, 같은 상대 초반 상태에서 우리만 r60에 센티넬 0개·스파이크 3개(v40은 센티넬 4·스파이크 0)로 갈렸고, 그 뒤 r179에 센티넬로 코어가 죽었다. v41이 v40에 더한 것은 `econ.lambda`(λ 문, 다시 잇기 먼저, 위협 예비, 볼티움 제때) 하나다. 센티넬 대신 스파이크로 간 이유는 이 문이 센티넬 Ti를 예비로 막았는지 `econ.lambda` 코드(`bots/v15/builder.py:1044`의 `tier` 막음)로 확인해야 한다(미확인).
4. v40의 TF senja 패 3판은 모두 B석이다(A석 승 1판). TF 쪽은 석 차이가 크다. 이긴 판 1개만 보고 "전에 이겼다"고 세는 것은 약하다.

## 우리가 고칠 것, 순서

1. **TF senja (b)**: v41 `econ.lambda`가 초반 센티넬 건설을 막는지 본다. r179 사망은 즉시 판 패배.
2. **Clankers dovre**: v41 연결 Ti 0(r100·r200)이 한 판의 우연인지 `econ.lambda` 하베스터 건설 문 때문인지 판을 더 모아 본다.
3. **O(1) fano A석**: 회귀 아님. 초기 r16~22 스파이크 끊김과 하베스터 2개로 이어지는 A석의 오랜 약점.
4. Merch tjorn, Erebus hallands: 증거 부족, 상대 새 판 여부가 먼저. 다음 정찰 때 사다리 판 번호를 `ops/opponents/`로 갱신한 뒤 다시 본다.

## 만든 명령

```
python3 -I ops/flips.py                                      # regressions.md 갱신
python3 -I experiments/2026-11-29-regressions/analyze.py S    # 홀드아웃 거르기(tools/replay/holdout.py), fcode match replay, decode.py, graphfeat.py --round 100/200 -> S/table.json
python3 -I experiments/2026-11-29-regressions/snap.py S > snap.txt      # r60/r100/r150 유닛 수(decode.py 출력)
python3 -I experiments/2026-11-29-regressions/marks.py S > marks.txt    # 우리 econ.lambda 표시(decode.overlays)
```

`S`는 스크래치 폴더(리플레이는 커밋하지 않음). 해독한 지도는 senja, fano, dovre, tjorn, hallands뿐이며 채점·판정용 지도는 열지 않았다. `analyze.py`는 모든 판을 `Holdout.why`로 먼저 걸렀고 걸린 판은 없었다. 연결 Ti는 `graphfeat.py`의 `flow.connected_ti`, 코어 사망은 `decode.py --entities`의 코어 `died`다.
