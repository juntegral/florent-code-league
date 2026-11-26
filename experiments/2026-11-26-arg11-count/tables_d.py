#!/usr/bin/env python3
"""arg11 count part d tables from approach_rows.jsonl.gz (approach.py). Counts only.
Usage: python3 -I experiments/2026-11-26-arg11-count/tables_d.py > tables_d.md"""
import gzip
import json
import os
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = 150


def pct(a, b):
    return "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "%d/0" % a


def q(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return "-"
    return "/".join(str(v[min(len(v) - 1, int(p * len(v)))]) for p in (0.25, 0.5, 0.75))


def main():
    S = defaultdict(list)
    for l in gzip.open(os.path.join(HERE, "approach_rows.jsonl.gz"), "rt"):
        r = json.loads(l)
        if r["group"] == "a":
            S["U" if r["is_us"] else "O"].append(r)
            if r["is_us"] and (r["version"] or 0) >= 20:
                S["U20"].append(r)
        if r["group"] == "b":
            S["T"].append(r)
        if r["window"] and r["is_us"]:
            S["W"].append(r)
    print("# arg11 count part d (approach_rows.jsonl.gz; rounds 0-300)\n")
    print("## 1. mines of the defending side (placed <= r150)\n")
    print("| set | sides | mines per side | Chebyshev to own harvester q1/med/q3 | <= 2 of own harvester | to own core q1/med/q3 | triggered (<= r300) per side | victim enemy builder | victim Cheb to own harvester <= 2 | victim had placed spikes before |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for k in ("U", "U20", "W", "T", "O"):
        ss = S[k]
        ms = [m for r in ss for m in r["mines"] if m["born"] <= R1]
        tr = [m for r in ss for m in r["mines"] if m.get("trig") is not None]
        vb = [m for m in tr if m.get("victim_kind") == "builder_bot" and m.get("victim_team") != r["side"]] if ss else []
        vb = [m for r in ss for m in r["mines"] if m.get("trig") is not None and m.get("victim_kind") == "builder_bot" and m.get("victim_team") != r["side"]]
        print("| %s | %d | %.2f | %s | %s | %s | %.2f | %d | %s | %s |" % (
            k, len(ss), len(ms) / max(1, len(ss)), q([m["h_d"] for m in ms]), pct(sum(1 for m in ms if m["h_d"] is not None and m["h_d"] <= 2), len(ms)),
            q([m["core_d"] for m in ms]), len(tr) / max(1, len(ss)), len(vb),
            pct(sum(1 for m in vb if m.get("victim_h_d") is not None and m["victim_h_d"] <= 2), len(vb)),
            pct(sum(1 for m in vb if m.get("victim_spikes_before")), len(vb))))
    print("\n## 2. approach funnel: enemy builder first at Chebyshev <= 2 of a live harvester of the defender (r0 <= r150), outcome in 20 rounds\n")
    print("| set | approaches | per side | spiked | builder died (cause) | harvester died otherwise | left | spiked, by mines near H at r0 = 0 / >= 1 |")
    print("|---|---|---|---|---|---|---|---|")
    for k in ("U", "U20", "W", "T", "O"):
        ap = [a for r in S[k] for a in r["approach"] if a["r0"] <= R1]
        c = Counter(a["out"].split(":")[0] for a in ap)
        dc = Counter(a["out"].split(":")[1] for a in ap if a["out"].startswith("died"))
        m0 = [a for a in ap if a["mines_near_h"] == 0]
        m1 = [a for a in ap if a["mines_near_h"] >= 1]
        print("| %s | %d | %.2f | %s | %s %s | %s | %s | %s / %s |" % (
            k, len(ap), len(ap) / max(1, len(S[k])), pct(c["spiked"], len(ap)), pct(c["died"], len(ap)), dict(dc),
            pct(c["h_died"], len(ap)), pct(c["left"], len(ap)),
            pct(sum(1 for a in m0 if a["out"] == "spiked"), len(m0)), pct(sum(1 for a in m1 if a["out"] == "spiked"), len(m1))))
    print("\nsame, only approaches by builders that had placed >= 1 spike before (a spiker):\n")
    for k in ("U", "T", "O"):
        ap = [a for r in S[k] for a in r["approach"] if a["r0"] <= R1 and a["eb_spikes_before"] > 0]
        c = Counter(a["out"].split(":")[0] for a in ap)
        dc = Counter(a["out"].split(":")[1] for a in ap if a["out"].startswith("died"))
        print("- %s: %d, spiked %s, died %s %s, h_died %s, left %s; time to outcome q1/med/q3 (spiked) %s" % (
            k, len(ap), pct(c["spiked"], len(ap)), pct(c["died"], len(ap)), dict(dc), pct(c["h_died"], len(ap)),
            pct(c["left"], len(ap)), q([a["dt"] for a in ap if a["out"] == "spiked"])))
    print("\n## 3. stand of the placing builder for enemy spikes at Chebyshev 1 of a live harvester (<= r300)\n")
    for k in ("U", "U20", "W", "T"):
        st = [s for r in S[k] for s in r["stands"]]
        c = Counter(s["stand_h_d"] for s in st)
        print("- %s: %d spikes; stand Chebyshev to that harvester: %s" % (k, len(st), {d: pct(n, len(st)) for d, n in sorted(c.items())}))


if __name__ == "__main__":
    main()
