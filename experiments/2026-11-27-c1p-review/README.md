# 논증 12 §15 C1′ 독립 검토의 셈 (2026-11-27, Opus)

검토 문서는 `docs/review-arg12c-2026-11-27.md`다. 재료는 v28 서버 70판의 같은 판 반사실 쌍(`experiments/2026-11-27-arg12-material/`, 스크래치 `arg12mat/`)과 셈 폴더 `experiments/2026-11-27-c1p-count/`의 json이다. 셈 폴더는 고치지 않았다. 해독한 리플레이는 모두 `graphfeat.refuse_holdout`(두 팀 id)과 `lib28.games()`의 holdout을 거친다. 채점 맵·판정 맵은 열지 않았다. 실패한 명령 0건.

| 스크립트 | 명령 | 무엇 |
|---|---|---|
| `mirror_rerun.sh` | `sh experiments/2026-11-27-c1p-review/mirror_rerun.sh > …/mirror_rerun_log.txt` | 셈 여덟을 레포 밖 사본에서 다시 돌려 바이트 대조 |
| `opgain.py` | `FLORENT_SCRATCH=… python3 -I experiments/2026-11-27-c1p-review/opgain.py > …/opgain_log.txt` | 장부 상대 쪽 대 옛 끊긴 흐름, 배율 항 식 대 짓기마다 정확한 값, S의 비용 빗나감(규칙 꼴별) |
| `postdrift.py` | `FLORENT_SCRATCH=… python3 -I …/postdrift.py > …/postdrift_log.txt` | (b + 9, close]의 PUPPET 줄(반사실·팔), E3 밖 첫 줄의 라운드 |
| `harm3.py` | `FLORENT_SCRATCH=… python3 -I …/harm3.py > …/harm3_log.txt` | 해로움 (가)일 때 (나3)이 서는 몫 |
| `nslots.py` | `FLORENT_SCRATCH=… python3 -I …/nslots.py > …/nslots_log.txt` | 반사실에서 빌더 5·6명, 분대가 선 판 |
| `raidlife.py` | `FLORENT_SCRATCH=… python3 -I …/raidlife.py > …/raidlife_log.txt` | v28 원정의 끝 라운드와 까닭 |
| `sd_scale_probe.py` | `fcode run sd_scale_probe.py sd_scale_probe.py rules/probes/maps/dev_open12.map26 --seed 1 --tle 10 --json --mark 0 --replay <tmp>` | 탐침 봇(내지 않음): self_destruct가 +20을 빼나 |

핵심 수(로그 그대로):
- 셈 여덟의 로그와 json 모두 같다(`mirror_rerun_log.txt`).
- 반사실의 (b + 9, close] PUPPET 줄 2227(24/25 원정), 팔 253. E3 밖 첫 줄은 b + 9 뒤 중앙 3라운드(`postdrift_log.txt`).
- 장부 상대 쪽 합 6012 대 옛 끊긴 흐름 2910. 배율 항 정확한 값/식 = 0.73. S 비용 빗나감: 옛 꼴 21/23, 장부 12/23, 장부 + 정확한 배율 10/23, 우리 쪽 −40이면 14/23(`opgain_log.txt`).
- (가) 24판 가운데 (나3) 21(`harm3_log.txt`).
- 빌더 5명 이상 27/59, 6명 5/59, 분대 23/59(`nslots_log.txt`).
- 원정 끝이 close 뒤 25/59, 끝 없음 8(`raidlife_log.txt`).
- self_destruct 뒤 배율 140 → 120(`sd_scale_probe_log.txt`).
