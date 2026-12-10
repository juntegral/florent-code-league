"""Rank alarms: row evidence strength first, then damage that followed for the breaking side (Ti margin fall over the
next H rounds + own core HP lost). Alarms of the same row in the same game within 30 rounds are merged (CONV)."""
import json, sys
res = json.load(open(sys.argv[1]))
who = sys.argv[2] if len(sys.argv) > 2 else "us"
al = [a for r in res for a in r["alarms"] if a["who"] == who]
al.sort(key=lambda a: (a["game"], a["row"], a["round"]))
merged = []
for a in al:
    m = merged[-1] if merged else None
    if m and m["game"] == a["game"] and m["row"] == a["row"] and a["round"] - m["last"] <= 30:
        m["n"] += 1; m["last"] = a["round"]; continue
    merged.append(dict(a, n=1, last=a["round"]))
def harm(a):
    return max(0, -a["after"]["ti_margin_change"]) + max(0, -a["after"]["core_hp_change"])
merged.sort(key=lambda a: (-a["stars"], -harm(a)))
for i, a in enumerate(merged):
    print("%3d %s %-14s %s r%d-%d x%d harm %d | %s" % (i + 1, "★" * a["stars"], a["row"], a["game"][:8] + a["game"][-7:], a["round"], a["last"], a["n"], harm(a), a["detail"][:120]))
