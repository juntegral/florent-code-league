#!/usr/bin/env python3
"""One note per v12 candidate game of ops/deep_queue.jsonl (our_version 11): what the pre-registered scenes of turret.hold
and line.duel2 showed in that game (docs/selection-argument-3.md 7-8 as amended in 13.2), from scenes_v11.jsonl (no
replay is opened here) and the hand reading of the falsifier candidates (inspect_hits.txt, frames/). Writes
experiments/deep-reads/2026-11-22/<match>_<n>.md and prints one line per game: match, game, note path, --result text.

  python3 -I experiments/2026-11-22-v12-server/notes_v12.py > experiments/2026-11-22-v12-server/notes_run.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(ROOT, "experiments", "deep-reads", "2026-11-22")
REL = "experiments/2026-11-22-v12-server/"

# hand reading (inspect_hits.txt and the frames named): not a duel2 placement / not a hold breach
READ = {
    ("1d889d83-d39b-4630-84c8-ff1426d0e6e6_2", 276): "다시 맞가시 후보: 판독 결과 `line.duel2`의 놓기가 아니다. 그 적 가시 (6, 5)는 [r240, r279]에 한 번도 알림 칸으로 실리지 않았다. 두 가시 (5, 5)는 r264에 선 적 센티넬 (6, 6)(우리 코어를 쏨) 옆이고, 놓을 때 그 센티넬 곁에 우리 가시가 없었다: SHIP의 `defend` 길(`frames/fano_again_264-265-273-275-276-289.png`)",
    ("1d889d83-d39b-4630-84c8-ff1426d0e6e6_5", 65): "다시 맞가시 후보: 판독 결과 `line.duel2`의 놓기가 아니다. (5, 16)의 맞가시 알림은 첫 가시가 깨진 r61부터 실리지 않았다(마지막 r60: duel2의 거절 → `duel_done`). r65의 가시 (5, 17)는 우리 코어를 쏘는 적 센티넬 (6, 17) 옆이고, r61–r64에 그 센티넬 곁에 우리 가시가 없었다: `defend` 길(`frames/tjorn_again_47-48-60-61-64-65.png`)",
    ("e6f7041b-f7ba-49cd-a9d2-ba3e17335638_1", 151): "다시 맞가시 후보: 판독 결과 `line.duel2`의 놓기가 아니다. 첫 맞가시 (16, 21)가 서 있는 동안이라 duel2는 놓지 않는다(`bots/v12/linedef.py:480-481`). 둘째 가시 (15, 20)는 r149에 선 적 센티넬 (16, 19) 옆이고 그 곁에 우리 가시가 없었다: `defend` 길. 맞가시 빌더가 `defend`로 옮겨 간 맞물림(재료)(`frames/senja_again_143-144-149-150-151-153.png`)",
}
H1READ = ("셋째 발 후보 2: 판독 결과 위반이 아니다. 두 경우 모두 s와 s+1 라운드에 적 빌더(451656643)가 그 컨베이어 칸에 서 있었다. "
          "칸에 봇이 있으면 발은 봇이 맞고 `turret.hold`는 쓰이지 않는다(`bots/v12/turret.py:59`). 컨베이어의 체력은 그 두 라운드에 줄지 않았고, "
          "봇이 떠난 s+2의 발에서 −7이 났다(`inspect_hits.txt`, `frames/heimaey_h1_85-86-87-88-90-91.png`). 검출기의 봇 빼기가 s+2만 보는 근사의 틈이다")


def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "scenes_v11.jsonl"))]
    siege = [r["gid"] for r in rows if r["v2"]][:6]
    un = [(r["gid"], d["r"]) for r in rows for d in r["d1"] if d["enemy_heals14"] == 0][:6]
    os.makedirs(OUT, exist_ok=True)
    for r in rows:
        mid, n = r["match_id"], r["n"]
        path = os.path.join(OUT, "%s_%s.md" % (mid, n))
        L = []
        L.append("# %s, %s, game %s (unrated, band): %s %s" % (r["opponent"], r["map"], n, "승" if r["won"] else "패", r["win_condition"]))
        L.append("")
        L.append("> 깊은 읽기 대기열의 후보 판(우리 서버 버전 11 = `bots/v12` SHIP2 = v11 SHIP + `turret.hold` + `line.duel2`). "
                 "리플레이만 읽었다(서버에는 봇 기록이 없다). 판정 규칙은 `docs/selection-argument-3.md` 7·8절과 13.2, 묶음 판정은 "
                 "`%sverdict.md`. 이 노트는 미리 적은 장면의 자리만 적는다(첫 이탈·상대의 수 단계는 하지 않았다)." % REL)
        L.append("")
        L.append("- 경기 `%s`, 판 %s, 우리 자리 %s, 끝 라운드 %s, 상대 제출 판 %s, 출처 줄 `%sscenes_v11.jsonl`(gid `%s`)." % (
            mid, n, r["us"], r["rounds"], r["opp_version"], REL, r["gid"]))
        L.append("")
        L.append("## 본 장면")
        L.append("")
        h2 = r["h2"]
        L.append("- **turret.hold** 셋째 발 근사(scene.py h1): 연달은 세 발 %d, 체력이 줄지 않은 셋째 발 %d. 적 포탑에 쏜 발 h=0 %d, h=1 %d, h≥2 %d. 거너 처치 %d." % (
            r["h1_triples"], len(r["h1_viol"]), h2.get("0", h2.get(0, 0)), h2.get("1", h2.get(1, 0)), h2.get("2", h2.get(2, 0)), r["l1"]))
        if r["h1_viol"]:
            L.append("  - %s" % H1READ)
        if r["d1"]:
            L.append("- **line.duel2** 맞가시 꼴(우리 가시 옆에 앞서 선 적 가시) 짝 %d:" % len(r["d1"]))
            for d in r["d1"]:
                L.append("  - r%d 우리 %s ↔ 적 %s: n_e %d, 알림 %s, 우리 치료(13) %d, 적 치료(14) %d, 적 가시 없어짐 %s, 우리 가시 14라운드 섬 %s%s" % (
                    d["r"], tuple(d["ours"]), tuple(d["enemy"]), d["n_e"], "예" if d["alerted"] else "아니오", d["our_heals13"],
                    d["enemy_heals14"], "+%s" % d["gone"] if d["gone"] is not None else "끝까지 섬", "예" if d["ours_stand14"] else "아니오",
                    " (다시)" if d["again"] else ""))
                if (r["gid"], d["r"]) in READ:
                    L.append("    - %s" % READ[(r["gid"], d["r"])])
        else:
            L.append("- **line.duel2**: 맞가시 꼴 짝 0.")
        if r["v2"]:
            L.append("- 코어 포위(적 센티넬이 우리 코어를 쏨): 쏜 센티넬 %d, 코어 %s." % (r["v2"]["shooters"], "버팀" if r["v2"]["core_lived"] else "깨짐"))
        L.append("")
        L.append("## 판정에 드는 줄")
        L.append("")
        inl = []
        if r["gid"] in siege:
            inl.append("V2 첫 여섯 포위 판(재료로만)")
        k = [d["r"] for d in r["d1"] if (r["gid"], d["r"]) in un]
        if k:
            inl.append("D1 결과의 첫 여섯 짝 %s(재료로만)" % k)
        L.append("- " + ("; ".join(inl) if inl else "첫 여섯 묶음에 들지 않는다. 모든 판을 센 수(`%sscenes_v11.txt`)에만 든다." % REL))
        cand = bool(r["h1_viol"]) or any(d["again"] or d["n_e"] >= 2 for d in r["d1"])
        L.append("- 반증 후보: %s." % ("있음, 판독 결과 빗나감 아님(위)" if cand else "없음"))
        open(path, "w").write("\n".join(L) + "\n")
        dl = [d for d in r["d1"] if d["alerted"]]
        if cand:
            res = "예상 맞음: 반증 후보를 리플레이로 읽음, duel2·hold 위반 아님"
        elif dl or r["h1_triples"]:
            res = "예상 맞음: 행동 장면 반증 0 (맞가시 알림 짝 %d, 연달은 세 발 %d)" % (len(dl), r["h1_triples"])
        else:
            res = "못 봄: 두 스위치의 장면 없음"
        print("%s %s experiments/deep-reads/2026-11-22/%s_%s.md\t%s" % (mid, n, mid, n, res))


if __name__ == "__main__":
    main()
