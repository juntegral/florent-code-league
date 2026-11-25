"""Re-lay diagnosis, step 3: the first failing condition of each pair (out/pairs.jsonl from collect.py), tables.
  python3 -I experiments/2026-11-25-relay-diag/classify.py > tables.md
Conditions, in the order the code needs them (file:line = the uploaded v15 base folder up15/ship3d, the code that played
the games; bots/v15 is a working copy that moves):
  (a) dec_line.rebuild: A1 a builder holds b.ld on a dead tile (dec_line.py:149-159 take; reached from builder_respond
      dec_line.py:590-594 only with ld["was"]).
  (b) dec_line.reopen_check (dec_line.py:494-512, called from builder_observe dec_line.py:226-228):
      B1 a builder sees a conveyor/splitter of mine vanish this turn (b.lost_now, builder.py:1258; mapmem.py:270-274)
      B2 H is in that builder's b.ld_deliv (dec_line.py:498-499; added by world_home.track_delivered world_home.py:423-429)
      B3 Builder.delivered(H) is false in that builder's memory (dec_line.py:505)
      B4 H is closed on the board as that builder read it (dec_line.py:509, b.board_closed builder.py:228-232)
      B5 the core receives R_REOPEN while the ore is ST_CLOSED (core_unit.py:362-367)
      B6 the reopened ore is claimed by a builder that takes the task (dec_claim.pick_task dec_claim.py:980-1006;
         skipped when the ore is in that builder's b.finished, dec_claim.py:998-999)
  then the state at d (spike gone) and after."""
import json, os, sys
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
ST = {1: "open", 2: "claimed", 3: "closed", None: "absent"}


def stage(f):
    rc = f["rc"]
    ev = [e for r, n, e in rc]
    if f["lost_seen_n"] == 0:
        return "B1 nobody saw a conveyor of mine vanish"
    if not rc:
        if f["nodl"] and all(True for _ in f["nodl"]):
            return "B2 H not in ld_deliv of any builder that saw a loss"
        return "B2 H not in ld_deliv of any builder that saw a loss"
    if not any(e.endswith("d=0") for e in ev):
        return "B3 builder memory still shows H delivering (d=1)"
    if "queued" not in ev:
        return "B4 H not closed on the board when the cut was seen (closed=0)"
    recv = [x for x in f["core_ev"] if x[1] == "reopen_recv"]
    if not recv:
        return "B5 R_REOPEN queued, not received by the core"
    if not any("st=3" in x[2] for x in recv):
        return "B5 R_REOPEN received while the ore was not closed (st=%s)" % ",".join(sorted(set(x[2].split("st=")[1] for x in recv)))
    return "B5 passed: ore reopened"


def at_d(f):
    s = f["ore_at_d"]
    st = ST[s[0]] if s else "absent"
    if s and s[0] == 2:
        n = str(s[1])
        sk = f["skip"].get(n)
        tk = f["task"].get(n)
        if sk and sk[0] <= f["d"] <= sk[1] + 1:
            return "claimed, claimant skips (b.finished)"
        if tk and tk[0] <= f["d"] <= tk[1] + 1:
            return "claimed, claimant works the task"
        return "claimed, claimant other"
    if s and not s[2]:
        st += " (off board)"
    return st


def post(f):
    """after d (d..end): did the ore get a working task, a reopen, a skip."""
    d, e = f["d"], f["end"]
    reopen_after = any(x[1] == "reopen_recv" and d <= x[0] <= e for x in f["core_ev"])
    queued_after = any(ev == "queued" and d <= r <= e for r, n, ev in f["rc"])
    work_after = any(v[1] >= d for v in f["task"].values())
    skip_after = any(v[1] >= d for v in f["skip"].values())
    return {"reopen_queued_after_d": queued_after, "reopen_recv_after_d": reopen_after,
            "task_worked_after_d": work_after, "skip_after_d": skip_after}


def main():
    P = [json.loads(l) for l in open(os.path.join(HERE, "out", "pairs.jsonl"))]
    out = []
    print("# 표 (classify.py 출력, %d쌍)\n" % len(P))
    print("$ python3 -I experiments/2026-11-25-relay-diag/classify.py > experiments/2026-11-25-relay-diag/tables.md\n")
    # A
    a = Counter()
    for f in P:
        took = [x for x in f["ld_dead"] if "ld take" in x[2]]
        reb = [x for x in f["ld_dead"] if "ld rebuild" in x[2]]
        held_at_k = [x for x in took if x[0] <= f["k"]]
        a["A1 b.ld on a dead tile when it died: yes" if held_at_k else "A1 b.ld on a dead tile when it died: no"] += 1
        if took:
            a["  (b.ld taken on a dead tile at some round in the window)"] += 1
        if reb:
            a["  (ld rebuild on a dead tile)"] += 1
    print("## 1. (a) rebuild 길\n\n| 조건 | 쌍 |\n|---|---|")
    for k_, v in sorted(a.items()):
        print("| %s | %d |" % (k_, v))
    rel = Counter()
    for f in P:
        for r, n, e in f["ld_dead"]:
            if "ld release" in e:
                rel[e.split(") ", 1)[1] if ") " in e else e] += 1
    print("\n(a)에서 죽은 칸을 잡았다가 놓은 이유(사건 수): %s\n" % dict(rel))
    # B stages
    c = Counter()
    for f in P:
        f["stage"] = stage(f)
        f["at_d"] = at_d(f)
        f.update(post(f))
        c[f["stage"]] += 1
    print("## 2. (b) reopen_check 길: 첫 실패 조건 (창 k−1 … min(d+60, H 죽기 전))\n\n| 첫 실패 | 쌍 |\n|---|---|")
    for k_, v in sorted(c.items()):
        print("| %s | %d |" % (k_, v))
    # cross: stage x state at d
    print("\n## 3. 가시가 사라진 순간(d)의 광석 H 상태 × (b) 단계\n")
    sd = Counter((f["stage"], f["at_d"]) for f in P)
    cols = sorted(set(x[1] for x in sd))
    print("| (b) 단계 | " + " | ".join(cols) + " |")
    print("|---|" + "---|" * len(cols))
    for s in sorted(set(x[0] for x in sd)):
        print("| %s | " % s + " | ".join(str(sd.get((s, c_), 0)) for c_ in cols) + " |")
    # after d
    print("\n## 4. d 뒤(…min(d+60, H 죽기 전))\n\n| 항목 | 쌍 |\n|---|---|")
    for k_ in ("reopen_queued_after_d", "reopen_recv_after_d", "task_worked_after_d", "skip_after_d"):
        print("| %s | %d |" % (k_, sum(1 for f in P if f[k_])))
    print("| 다시 이어짐(cut_b rec, d 뒤) | %d |" % sum(1 for f in P if f["rec"] is not None))
    print("| 옛 줄 칸에 컨베이어(cut_b, d 뒤) | %d |" % sum(1 for f in P if f["first_conv_on_old_path"] is not None))
    # reoccupation
    print("\n## 5. 상대가 자리를 다시 잡음 (d … 창 끝, 죽은 칸이나 H의 체비쇼프 1에 새 적 가시, 또는 죽은 칸 위 적 건물)\n")
    ro = Counter((f["reocc"][1] if f["reocc"] else "none") for f in P)
    print("| 첫 재점유 | 쌍 |\n|---|---|")
    for k_, v in sorted(ro.items()):
        print("| %s | %d |" % (k_, v))
    ro5 = sum(1 for f in P if f["reocc"] and f["reocc"][1] == "spike" and f["reocc"][0] <= f["d"] + 5)
    print("\n새 가시가 d+5 안에 선 쌍: %d" % ro5)
    # near builders
    nb = Counter()
    for f in P:
        for k_, v in f["near_br"].items():
            nb[k_] += v
    print("\n## 6. d 뒤 끊긴 자리(죽은 칸 체비쇼프 2) 안 우리 빌더의 턴 쓰임 (빌더-라운드)\n\n| 가지(Builder.turn) | 빌더-라운드 |\n|---|---|")
    for k_, v in nb.most_common():
        print("| %s | %d |" % (k_, v))
    print("\n가지 이름: task = 보드에서 받은 광석 일(pick_task → do_task), ld = 줄 알림 응답(builder_respond), explore = 일 없음 → 탐색, "
          "idle/guard/sweep/forward = 탐색도 없음, defend = 포탑 처리, emergency = 코어 고침, pulse = 펄스 줄.")
    # per opponent
    print("\n## 7. 상대별 (b) 첫 실패\n")
    po = Counter((f["team"], f["stage"][:2]) for f in P)
    teams = sorted(set(f["team"] for f in P))
    sts = sorted(set(f["stage"][:2] for f in P))
    print("| 상대 | 쌍 | " + " | ".join(sts) + " |")
    print("|---|---|" + "---|" * len(sts))
    for t in teams:
        print("| %s | %d | " % (t, sum(1 for f in P if f["team"] == t)) + " | ".join(str(po.get((t, s), 0)) for s in sts) + " |")
    json.dump([{k_: f[k_] for k_ in ("gid", "hxy", "k", "d", "stage", "at_d", "reocc", "reopen_queued_after_d",
                                     "task_worked_after_d", "skip_after_d", "rec")} for f in P],
              open(os.path.join(HERE, "out", "classified.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
