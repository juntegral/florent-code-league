"""Re-lay diagnosis, step 3: the first failing condition of each cut-but-alive pair (out/pairs.jsonl from collect.py).
  python3 -I experiments/2026-11-25-relay-diag/classify.py > experiments/2026-11-25-relay-diag/tables.md
file:line = the uploaded v15 base folder (up15/ship3d, the code that played these games; bots/v15 is a working copy
that moves). The conditions, in the order the code needs them:
  (a) dec_line.rebuild (dec_line.py:632-668, reached from builder_respond dec_line.py:593-595 only with b.ld on the tile)
      A1 a builder holds b.ld on the dead tile when it dies (dec_line.take dec_line.py:149; the core names no heal alert for
         a spike-touched tile dec_line.py:1048, self_sense skips it dec_line.py:288)
  (b) dec_line.reopen_check (dec_line.py:494-512, every builder turn when line.rebuild, dec_line.py:226-228)
      B1 a builder sees a conveyor/splitter of mine vanish this turn (b.lost_now builder.py:1258, mapmem.py:270-274)
      B2 H is in that builder's b.ld_deliv (dec_line.py:498-499, filled by world_home.track_delivered world_home.py:423-429)
      B3 Builder.delivered(H) false in that builder's memory (dec_line.py:506)
      B4 H closed on the board as that builder read it (dec_line.py:509; builder.py:215-232; the core puts closed ores last
         and cuts the board at 14 entries, core_unit.py:687-691)
      B5 the core receives R_REOPEN while the ore is ST_CLOSED (core_unit.py:362-367)
  then the claim: a free worker (dec_claim.py:418-432; one claimed ore within Manhattan 2 holds it, dec_claim.py:473) and a
  claimant that takes it (dec_claim.pick_task skips an ore in b.finished, dec_claim.py:998; b.finished.add builder.py:682;
  a skipped claim keeps the worker busy until econ.assign_timeout 150, dec_claim.py:421)."""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ST = {1: "open", 2: "claimed", 3: "closed"}


def state_at(hist, r):
    s = None
    for t, st, a, onb in hist:
        if t <= r:
            s = (st, a, onb)
        else:
            break
    return s


def bstage(f, upto):
    """first failing condition of (b), from the events of rounds k-1 .. upto."""
    rc = [x for x in f["rc"] if x[0] <= upto]
    ev = [e for r, n, e in rc]
    if not any(x[0] <= upto for x in f["lost_seen"]):
        return "B1"
    if not rc:
        return "B2"
    if not any(e.endswith("d=0") for e in ev):
        return "B3"
    if "queued" not in ev:
        r0 = min(r for r, n, e in rc if "closed=0" in e)
        s = state_at(f["ore_hist"], r0)
        if s is None:
            return "B4 (ore unknown to the core)"
        if s[0] == 3 and not s[2]:
            return "B4 closed but off the board"
        if s[0] == 3:
            return "B4 closed on the board after the builder read it (lag)"
        return "B4 ore was %s, not closed" % ST[s[0]]
    recv = [x for x in f["core_ev"] if x[1] == "reopen_recv" and x[0] <= upto + 1]
    if not recv:
        return "B5 queued, not yet received"
    if not any("st=3" in x[2] for x in recv):
        return "B5 received while not closed"
    return "reopened"


def label(f):
    d = f["d"]
    s = state_at(f["ore_hist"], d)
    st = bstage(f, d)
    if s is None or s[0] == 3:
        if st == "reopened":
            fin = [x for x in f["finish"] if x[0] <= d]
            return "(b) passed, ore closed again before d" + (" (finish typ=%d)" % fin[-1][2] if fin else "")
        return "(b) " + st
    if s[0] == 1:
        w = f["open_why_after_d"]
        top = max(w, key=w.get) if w else "?"
        return "open at d; not given: " + top
    n = s[1]
    post = f["post_status"]
    if post.get("claimed: claimant skips", 0) and n is not None:
        sk = f["skip"].get(str(n))
        if sk and sk[0] <= d + 1 <= sk[1] + 1:
            return "claimed at d; claimant skips it (b.finished)"
    br = None
    for k_ in post:
        pass
    tk = f["task"].get(str(n))
    if tk and tk[0] <= d <= tk[1]:
        return "claimed at d; claimant on the task"
    return "claimed at d; claimant on another branch"


def main():
    P = [json.loads(l) for l in open(os.path.join(HERE, "out", "pairs.jsonl"))]
    print("# 표 (classify.py 출력, %d쌍, 41판)\n" % len(P))
    print("명령: `python3 -I experiments/2026-11-25-relay-diag/classify.py > experiments/2026-11-25-relay-diag/tables.md`\n")
    for f in P:
        f["label"] = label(f)
        f["bstage_end"] = bstage(f, f["end"])
        f["respike5"] = bool(f["reocc"] and f["reocc"][1] == "spike" and f["reocc"][0] <= f["d"] + 5)
        f["respike"] = bool(f["reocc"] and f["reocc"][1] == "spike")
    # table 1: first failing condition at d
    print("## 1. 가시가 사라진 순간 d의 첫 실패 조건 (쌍 단위)\n")
    print("열: 쌍 수, 서로 다른 장면(base1·base5가 같은 상대·맵에서 똑같이 둔 판이 있어 같은 (상대, 맵, H, k, d)는 하나로 셈), 그중 새 적 가시가 d+5 안에 죽은 칸이나 H의 체비쇼프 1에 선 쌍(재점유, 결함 아님), 창 안(d…min(d+60, H 죽기 전)) 새 가시가 선 쌍, "
          "그 뒤 다시 이어진 쌍(cut_b rec).\n")
    print("| 첫 실패 조건 | n | 서로 다른 장면 | 재점유 d+5 | 재점유 창 안 | 나중에 다시 이어짐 |")
    print("|---|---|---|---|---|---|")
    uniq = lambda sub: len(set((f["team"], f["map"], tuple(f["hxy"]), f["k"], f["d"]) for f in sub))
    c = Counter(f["label"] for f in P)
    for k_, v in sorted(c.items(), key=lambda kv: -kv[1]):
        sub = [f for f in P if f["label"] == k_]
        print("| %s | %d | %d | %d | %d | %d |" % (k_, v, uniq(sub), sum(f["respike5"] for f in sub), sum(f["respike"] for f in sub),
                                            sum(1 for f in sub if f["rec"] is not None)))
    print("| 합 | %d | %d | %d | %d | %d |" % (len(P), uniq(P), sum(f["respike5"] for f in P), sum(f["respike"] for f in P),
                                         sum(1 for f in P if f["rec"] is not None)))
    # table 2: (a)
    print("\n## 2. (a) rebuild 길\n")
    a1 = sum(1 for f in P if any("ld take" in x[2] and x[0] <= f["k"] for x in f["ld_dead"]))
    took = sum(1 for f in P if any("ld take" in x[2] for x in f["ld_dead"]))
    reb = sum(1 for f in P if any("ld rebuild" in x[2] for x in f["ld_dead"]))
    rel = Counter()
    for f in P:
        for r, n, e in f["ld_dead"]:
            if "ld release" in e:
                rel[e.split(") ", 1)[1] if ") " in e else e] += 1
    print("| 항목 | 쌍 |\n|---|---|")
    print("| A1 죽을 때 그 칸에 b.ld를 쥔 빌더가 있음 | %d |" % a1)
    print("| 창 안 어느 때든 죽은 칸에 b.ld (줄 알림·듀얼 알림 포함) | %d |" % took)
    print("| ld rebuild가 죽은 칸에 놓음 | %d |" % reb)
    print("\n죽은 칸 b.ld를 놓은 이유(사건 수): %s\n" % dict(rel))
    # table 3: (b) first failing over the whole window
    print("## 3. (b) reopen_check 길의 첫 실패, 창 끝까지(k−1 … min(d+60, H 죽기 전))\n")
    print("| (b) 첫 실패 | 쌍 |\n|---|---|")
    for k_, v in sorted(Counter(f["bstage_end"] for f in P).items()):
        print("| %s | %d |" % (k_, v))
    # table 4: rounds after d by status of ore H
    print("\n## 4. d 뒤 라운드(…min(d+60, H 죽기 전))의 광석 H 상태 (쌍-라운드 합)\n")
    tot = Counter()
    for f in P:
        for k_, v in f["post_status"].items():
            tot[k_] += v
    print("| 상태 | 쌍-라운드 |\n|---|---|")
    for k_, v in tot.most_common():
        print("| %s | %d |" % (k_, v))
    w = Counter()
    for f in P:
        for k_, v in f["open_why_after_d"].items():
            w[k_] += v
    print("\n열림인 라운드의 배정 안 된 이유(dec_claim.assign 로그): %s\n" % dict(w.most_common()))
    bb = Counter()
    for f in P:
        for k_, v in f["busy_br_after_d"].items():
            bb[k_] += v
    print("'빈 일꾼 없음' 라운드의 바쁜 일꾼(클레임 쥔 일꾼)의 턴 쓰임(빌더-라운드): %s\n" % dict(bb.most_common()))
    print("(/own = 그 턴에 그 빌더의 b.task가 있음, +skip = 그 턴에 PT skip finished)\n")
    # table 5: near builders after d
    nb = Counter()
    for f in P:
        for k_, v in f["near_br"].items():
            nb[k_] += v
    print("## 5. d 뒤 끊긴 자리(죽은 칸 체비쇼프 2) 안 우리 빌더의 턴 쓰임 (빌더-라운드)\n\n| Builder.turn 가지 | 빌더-라운드 |\n|---|---|")
    for k_, v in nb.most_common():
        print("| %s | %d |" % (k_, v))
    # table 6: per opponent
    print("\n## 6. 상대·맵별 쌍 수와 첫 실패(약칭)\n")
    short = lambda s: s.split(";")[0].split(" (")[0][:28]
    labs = sorted(set(short(f["label"]) for f in P))
    print("| 상대 | 쌍 | 판 | " + " | ".join(labs) + " |")
    print("|---|---|---|" + "---|" * len(labs))
    for t in sorted(set(f["team"] for f in P)):
        sub = [f for f in P if f["team"] == t]
        cc = Counter(short(f["label"]) for f in sub)
        print("| %s | %d | %d | " % (t, len(sub), len(set(f["gid"] for f in sub))) + " | ".join(str(cc.get(l, 0)) for l in labs) + " |")
    print("\n맵: %s" % dict(Counter(f["map"] for f in P)))
    json.dump([{k_: f[k_] for k_ in ("gid", "team", "map", "hxy", "spike", "k", "d", "end", "label", "bstage_end", "reocc",
                                     "rec", "post_status", "finish", "skip", "task")} for f in P],
              open(os.path.join(HERE, "out", "classified.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
