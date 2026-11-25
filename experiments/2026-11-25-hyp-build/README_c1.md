# C1 `line.hold`: 가시 곁 하베스터를 고쳐 버티기 (가설 2026-11-25 C1, 순위 1, 주인 `dec_line`)

## 커밋

- C1의 코드와 이 폴더의 C1 결과는 **자동 WIP 스냅숏 커밋 `d4779e1`**에 들어갔다("hypothesis switches build in progress (not yet checked)"). 그 커밋에는 아직 시험하지 않은 B1·A4·A2·E3의 코드도 함께 들어 있다(모두 SHIP3D에서 꺼짐). 이미 밀어 올라가 있어서 기록은 다시 쓰지 않았다(`experiments/2026-11-25-v15-step45/README.md`의 앞선 예와 같다).
- 시험한 나무는 `$S/c1b`다(fb56418 + 이 항목의 파일: builder, comms, dec_line, entries, params, world_home, main_ship3d_hold). 뒤 항목의 시험은 그 항목까지의 나무로 한다(`stage.py`). 마지막 항목(E3)의 같음 시험은 모든 스위치가 들어간 나무로 한다.

## 지은 것

- params `line.hold`(switch, SHIP3D에서 꺼짐), 묶음 `entries.HOLD`, 입구 `bots/v15/main_ship3d_hold.py`(SHIP3D + HOLD + MARK).
- 빌더 쪽 `dec_line.hold_sense`(builder_observe에서, 알림을 들지 않은 빌더만): 내가 보는 내 하베스터 곁 8칸에 아는 적 가시가 있으면(world_threat `spike_reach`, `spikes_beside`) 계산한다.
  - 치유자 수 `hold_need(n_e) = ceil(n_e × SPIKE_DMG / (SPIKE_RELOAD × HEAL_HP))`. 가시 하나면 1(16 ≥ 12), 둘이면 2라서 혼자 가지 않는다. 상수는 params world_rules의 SPIKE_DMG 12, SPIKE_RELOAD 4(R-SPK-01), HEAL_HP 4(R-HEAL-01)다.
  - 시간 안에 닿는지 `hold_in_time(hp, max, m, n_e)`: 가장 나쁜 위상을 가정한다(다음 라운드부터 4라운드마다 친다, R-SPK-01, R-SPK-05). 첫 치유는 m라운드 뒤다(m 걸음 뒤 치유, R-ACT-01). 치유는 라운드마다 +4이고 최대 HP를 넘지 않는다(R-HEAL-02). 같은 라운드에서는 타격을 치유보다 먼저 센다. 첫 치유 뒤 한 장전 주기까지 0 HP가 되지 않으면 통과다. HP는 엔진에서 읽는다(`get_hp`, `get_max_hp`). 하베스터 30이라는 숫자를 옮겨 오지 않았다.
  - m은 서는 칸까지의 걸음 수다. 서는 칸은 하베스터의 가로세로 이웃 가운데 가시 사거리 밖인 칸이다(world_threat). 먼저 맨해튼 하한으로 거르고, 통과하면 `nav.walk_bfs`로 잰다. 서는 칸에 이미 내 빌더가 서 있으면 들지 않는다.
- `dec_line.hold`(builder_respond 맨 앞): 서는 칸에 서서 `hp ≤ max − 4`일 때 치유한다. 가시가 사라지거나 하베스터가 사라지면 놓는다. 다른 빌더가 더 낮은 칸 번호의 서는 칸에 서 있으면 놓는다(id를 쓰지 않음, rng.yield tile과 같은 까닭). 덮였거나 서는 칸·길이 없어서 놓은 하베스터는 한 장전 주기(R-SPK-01) 뒤에 다시 묻는다.
- 코어 쪽: 들 때 `R_THREAT_HOLD`(상태 6), 놓을 때 `R_THREAT_UNHOLD`(7)를 보낸다(`comms.py`). `world_home.remote_report`는 이것을 사건으로만 넘긴다. `CoreLine.holds`가 들고 있는 빌더를 기억한다. `make_alerts`는 그 빌더를 다른 알림에 이름 붙이지 않고(`bad`), 알림을 든 빌더(`hs.alerted`, gate.reserve2)로 센다. 그래서 그 가시의 결투는 다른 빌더에게 간다. 주인을 거치지 않는 칸은 없다(주인 규칙 0건).
- 코어 알림이 다른 칸으로 나를 부르면, 아직 holds를 읽지 못한 라운드에는 들고 있는 것을 지킨다(`DL line.heal harvester_hold … keep`). 거절은 보내지 않는다. 시계가 붙은 결투 알림을 거절하면 그 표적이 판 끝까지 끝나기 때문이다.
- 결정 기록: 들 때 `DL line.heal harvester_hold … heal`, 지킬 때 `… keep`. 점 색은 (208, 40, 77)이다.
- 로컬 장면용 위협 봇 `bots/_probe/spike_harvester.py`를 새로 만들었다(spike_mine의 변형). 공격 빌더가 가시 없는 적 하베스터 곁에 먼저 가시를 둔다. 가설 문서 0절 4항의 장면 꼴이고 다른 팀의 수치는 옮기지 않았다. 있는 위협 봇들(spike_raider, spike_mine, spike_mine_repair)로 시험한 판에서는 가시가 하베스터 곁에 선 것이 heimaey 한 판이었고 그것도 HP 6에서 알아챘다(아래 "처음 시험"). 그래서 장면이 생기도록 이 봇을 더했다.

## 시험

| 시험 | 결과 | 파일 |
|---|---|---|
| 끔 = 바탕: 바탕(a4dc908 SHIP3D) 대 C1 나무 SHIP3D, soft 10^9, `--tle 0`, 상대 넷 × 맵 여섯 × 두 자리 | **48짝 중 48 같음** | `identity_c1.txt` |
| 켬: `id_hold`(SHIP3D + HOLD + MARK + REPORT, soft 10^9, `--tle 10`), 상대 spike_harvester·spike_raider·spike_mine × 맵 여덟(senja, fano, dovre, hallands, tjorn, heimaey, bank b10, b26) × 두 자리 | 48판 가운데 **30판에서 켜짐**. DL 125줄(heal 89, keep 36). 바탕 쌍둥이(같은 상대·맵·자리·seed, 바탕 나무 SHIP3D + MARK)와의 첫 갈림은 **48짝 모두 첫 DL 라운드와 같거나 그 뒤**(샘 0). 켜지지 않은 18판은 끝까지 같다 | `on_c1.txt` |
| 장면(fano, spike_harvester, 자리 A) | 적 가시가 r17에 (7,6)에 서서 하베스터 (6,7)을 친다. 바탕에서는 18 → 6이 되고 **r26에 사라진다(+9)**. 켬에서는 r18부터 빌더가 (6,8)에 선다. (6,8)은 가시에서 체비쇼프 2라 맞지 않는다. 하베스터는 18 → 22 → 26 → 30을 되풀이하며 버티고, 가시가 r30에 (총포 사격으로) 사라질 때까지 산다. 그 뒤 놓았고, r34에 새 가시가 서자 r39에 하베스터가 죽었다(다시 들지 못함: 아래 남은 것) | `scene_c1_fano.txt`, `frames/c1_fano_on.png`, `frames/c1_fano_base.png`(r18, 22, 26, 30) |
| 장면 판정(그림과 DL) | 의도한 장면에서 켜졌다. 조건(가시 곁 하베스터, 가시 하나)과 수(사거리 밖 서는 칸에서 치유)가 맞다. +9 국소 효과(하베스터 생존)는 이 판에서 나왔다. 승패는 판정으로 보지 않는다 | 같음 |
| 안전(켬 48판, `--tle 10`) | 실패 0, 잡힌 예외 0, 시간 끊김 0, **유닛 턴 최대 2,050 µs** | `on_c1.txt` |
| 주인 규칙 `--owners world_threat,dec_line` | 0건 | `c1_params_lint.txt` |
| upload_lint | 이 나무 0건(`diag_placebo.py`를 뺀 사본). 전체 나무의 2건은 a4dc908의 다른 에이전트 파일이다 | `c1_upload_lint*.txt` |
| R-CPU-02 grep, `class Player`, bots/v14 이전 | 0줄, 있음, 바뀜 없음 | `c1_rcpu02_grep.txt`, `c1_player.txt`, `c1_old_bots.txt` |

- 바탕 쌍둥이: `rows_on_bmark.jsonl`(바탕 나무 `id_bmark` 대 spike_raider·spike_mine·early_sentinel·siege_drain, 맵 여덟 × 두 자리, 64판)과 `rows_on_bmark_sh.jsonl`(대 spike_harvester, 16판). 모든 스위치의 첫 갈림을 이것과 견준다.
- 첫 갈림이 첫 DL 라운드와 같은 짝이 많다. 드는 결정과 그 라운드의 걸음이 같은 턴에 나오기 때문이다.

## 남은 것 (판정이 아니라 관찰)

- 놓은 뒤 같은 하베스터에 새 가시가 서면 다시 들지 못한 장면이 있다(fano r34–39). 그 라운드에 다른 일을 들고 있었는지는 확인하지 않았다(미확인).
- 가설 문서 C1 5번(상대의 답)의 장면(가시 둘, 치유자를 치는 가시)은 이 위협 봇들에서 세지 않았다.
- 처음 시험(이 README의 판보다 앞선 판, 커밋하지 않음): 위협 봇 spike_raider·spike_mine·spike_mine_repair × 맵 넷에서는 하베스터 곁 가시가 heimaey 한 판뿐이었다. 그리고 첫 판(코어 보고 없음)에서는 들고 있는 빌더를 코어가 결투에 불러 내는 일이 잦았다. 그래서 `R_THREAT_HOLD`와 `CoreLine.holds`를 더했다. 같은 하베스터를 놓았다 들었다 되풀이한 것(b26 spike_mine, 92줄)은 "서는 칸 위의 친구"로 덮임을 재고 한 장전 주기를 기다리게 해서 줄였다.

## 명령

- 나무: `mkbots.py $S/c1b --src $S/c1b_src/bots/v15 off=SHIP3D hold=SHIP3D+HOLD+MARK+REPORT`(`c1b_src` = 커밋 fb56418 + 이 항목의 파일, 커밋한 나무와 같다)
- `NAME=id_c1 BOTS=$S/c1b/v15/id_off.py GRID=id run.sh` → `rows_id_c1.jsonl`, `identity.py … --cand id_off.py` → `identity_c1.txt`
- `NAME=on_bmark BOTS=$S/base/v15/id_bmark.py GRID=on TLE=10 run.sh`, `NAME=on_bmark_sh … OPP=bots/_probe/spike_harvester.py` → 바탕 쌍둥이
- `NAME=on_c1 BOTS=$S/c1b/v15/id_hold.py GRID=on OPP=…spike_harvester,…spike_raider,…spike_mine TLE=10 run.sh` → `rows_on_c1.jsonl`
- `on_report.py rows_on_c1.jsonl --on id_hold.py --base id_bmark.py --dl line.heal/harvester_hold rows_on_bmark.jsonl rows_on_bmark_sh.jsonl` → `on_c1.txt`
- `tile_track.py`, `rp.py`, `tools/replay/render.py --rounds 18,22,26,30` → 장면 파일과 그림
- `checks.sh`(T=$S/c1b STAGE=c1 OWNERS=world_threat,dec_line) → `c1_*.txt`
