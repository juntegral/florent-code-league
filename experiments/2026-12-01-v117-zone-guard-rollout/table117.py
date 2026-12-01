"""Section-4 table of docs/build-v117-zone-guard-rollout-2026-12-01.md: one row per (cell, opponent group), ARM v BASE.
  python3 -I table117.py ARM BASE RES.jsonl [RES.jsonl ...]
Opponent groups: each puppet slug, RUSHT, CUTT, mirror, SPIKER; seeds 1-6 and 7-12 apart. Runs that died are left out."""
import json
import sys
from collections import defaultdict


def fired(o):
    return (o.get("zg_spike", 0) + o.get("zg_mine", 0) + o.get("zg_go", 0) + o.get("zg_hold", 0)) > 0


def main():
    arm, base = sys.argv[1], sys.argv[2]
    A, B = {}, {}
    for f in sys.argv[3:]:
        for line in open(f):
            o = json.loads(line)
            if o["us"] not in (arm, base) or o.get("fail"):
                continue
            k = (o["opp"], o["map"], o["seat"], int(o["seed"]))
            (A if o["us"] == arm else B)[k] = o
    rows = defaultdict(lambda: defaultdict(int))
    for k, a in A.items():
        b = B.get(k)
        if b is None:
            continue
        opp = k[0].split("~")[-1].replace("pup:", "")
        grp = "1–6" if k[3] <= 6 else "7–12"
        if k[0].startswith("pup:"):
            grp = "인형"
        r = rows[(k[1], k[2], opp, grp)]
        r["n"] += 1
        r["bw"] += bool(b["us_w"])
        r["aw"] += bool(a["us_w"])
        r["lw"] += bool(a["us_w"]) and not b["us_w"]
        r["wl"] += bool(b["us_w"]) and not a["us_w"]
        r["f"] += fired(a)
        for x in ("zg_spike", "zg_mine", "zg_go", "zg_hold", "zg_line", "zg_kills"):
            r[x] += a.get(x, 0) or 0
        r["hb"] += b.get("e_harm", 0) or 0
        r["ha"] += a.get("e_harm", 0) or 0
        r["vb"] += b.get("harv_lost", 0) or 0
        r["va"] += a.get("harv_lost", 0) or 0
        r["err"] += bool(a.get("tle") or a.get("tb") or a.get("pup_err") or b.get("tle") or b.get("tb") or b.get("pup_err"))
    print("| 칸 | 상대 | 씨앗 | 판 | 전 W → 후 W | L→W / W→L | 켜진 판 | 가시/지뢰/go/hold/줄 거절 | 곁에서 죽은 적 | 적 해로운 짓기 전→후 | 잃은 하베스터 전→후 | 예외·TLE |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    order = {"rusht": 1, "cutt": 2, "mirror": 3, "spiker": 4}
    for (m, s, opp, grp), r in sorted(rows.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][3] != "인형", order.get(kv[0][2], 0), kv[0][2], kv[0][3])):
        print("| %s %s | %s | %s | %d | %d → %d | %d / %s | %d | %d/%d/%d/%d/%d | %d | %d→%d | %d→%d | %d |" % (
            m, s, opp, grp, r["n"], r["bw"], r["aw"], r["lw"], ("**%d**" % r["wl"]) if r["wl"] else "0", r["f"],
            r["zg_spike"], r["zg_mine"], r["zg_go"], r["zg_hold"], r["zg_line"], r["zg_kills"], r["hb"], r["ha"], r["vb"],
            r["va"], r["err"]))


if __name__ == "__main__":
    main()
