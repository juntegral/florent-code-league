#!/usr/bin/env python3
"""salvo.reserve's behaviour scene as amended (docs/selection-argument-2.md 13: "준비됨과 PLACE 사이에 need_ti가 오르지
않는다"): per seat of the first candidate (bots/v11/c_report.py) and of the base (c_report_base.py) on the same games, the
need_ti rise (plan.py scale model) from "ready" (GO, stock >= 140, arrived >= 1) and from "funded" (first round with
stock >= 140 before FIRE, any phase: when salvo.reserve starts) to PLACE (or the end), and which entity kinds of ours grew
in that window (scale weights: builder / gunner / sentinel 0.20, spike / launcher 0.10, harvester 0.05, others 0.01).
  python3 -I rise_detail.py a_grid.jsonl > rise_detail.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import localplan  # noqa: E402

ENTS = ("bots/v11/c_report.py", "bots/v11/c_report_base.py")


def med(v):
    v = sorted(v)
    return None if not v else v[len(v) // 2]


def main():
    res = {e: [] for e in ENTS}
    for l in open(sys.argv[1]):
        row = json.loads(l)
        for us, ent in (("A", row["a"]), ("B", row["b"])):
            if ent not in ENTS:
                continue
            rows = localplan.plan_rows(row["replay_path"], us)
            ph = [x["phase"] or 0 for x in rows]
            n = len(rows)
            pl = next((r for r in range(n) if ph[r] >= 2), None)
            end = pl if pl is not None else n - 1
            fu = next((r for r in range(end + 1) if rows[r]["stock"] >= 140), None)
            rd = next((r for r in range(end + 1) if ph[r] == 1 and rows[r]["stock"] >= 140 and rows[r]["arrived"] >= 1), None)
            o = {"map": row["map"], "opp": row["b"] if us == "A" else row["a"], "seat": us}
            for name, t in (("ready", rd), ("funded", fu)):
                if t is None:
                    continue
                k0, k1 = rows[t]["kinds"], rows[end]["kinds"]
                o[name] = {"len": end - t, "rise": round(rows[end]["need_ti"] - rows[t]["need_ti"], 1),
                           "grew": {k: k1.get(k, 0) - k0.get(k, 0) for k in set(k0) | set(k1) if k1.get(k, 0) > k0.get(k, 0)}}
            res[ent].append(o)
    for e in ENTS:
        print("==== %s" % e)
        for name in ("ready", "funded"):
            S = [o[name] for o in res[e] if name in o]
            grew = {}
            for s in S:
                for k, v in s["grew"].items():
                    grew[k] = grew.get(k, 0) + v
            print("  from %s: seats %d; need_ti rise > 0 in %d, median %s, mean %.1f; window median %s; kinds grown (sum): %s" % (
                name, len(S), sum(1 for s in S if s["rise"] > 0), med([s["rise"] for s in S]),
                sum(s["rise"] for s in S) / max(1, len(S)), med([s["len"] for s in S]), sorted(grew.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
