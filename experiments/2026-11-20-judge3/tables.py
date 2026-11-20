#!/usr/bin/env python3
"""Tables for report.md from the saved run (branches.jsonl, verdicts.jsonl, rows.jsonl, refused.json) of judge phase 3,
and the phase-2 verdicts for comparison. Writes record.json's numbers to stdout as one JSON line at the end.
  python3 -I experiments/2026-11-20-judge3/tables.py > experiments/2026-11-20-judge3/tables.txt"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import judge  # noqa: E402

PUPPET_LIMIT = 0.10        # prereg.md: (fail + dropped) / recorded actions above this marks a verdict "puppet-limited"


def jl(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def main():
    br = jl(os.path.join(HERE, "branches.jsonl"))
    vs = jl(os.path.join(HERE, "verdicts.jsonl"))
    rows = jl(os.path.join(HERE, "rows.jsonl"))
    refused = json.load(open(os.path.join(HERE, "refused.json")))
    cells = json.load(open(os.path.join(HERE, "cells_chosen.json")))
    old = {(v["cell"], v["alt"]): v for v in jl(os.path.join(ROOT, "experiments", "2026-11-20-judge", "verdicts.jsonl"))}
    rec = {}
    print("== games and baseline reproduction")
    print("refused games %d: %s" % (len(refused), sorted(set(x["refused"] for x in refused))))
    base = [o for o in br if o["alt"] == "none"]
    rep = [o for o in base if o.get("reproduced")]
    print("baseline branches %d, reproduced through R+%d: %d, not reproduced: %d" % (
        len(base), judge.H, len(rep), len(base) - len(rep)))
    for o in base:
        if not o.get("reproduced"):
            print("  not reproduced %s R%d first divergence %s: %s" % (o["gid"], o["R"], o.get("first_divergence"),
                                                                     (o.get("diff") or o.get("error") or "")))
    gids_rep = set(o["gid"] for o in rep)
    print("distinct games with >= 1 reproduced baseline: %d" % len(gids_rep))
    rec["baseline"] = {"branches": len(base), "reproduced": len(rep), "refused_games": len(refused)}
    ok = set((o["gid"], o["R"]) for o in rep)

    print("\n== puppet counts over (R, R+25], summed over the reproduced (game, R) of each alternative")
    print("%-13s %6s %7s %6s %6s %6s %6s %6s %5s  %s" % ("alt", "branch", "script", "fail", "drop", "rate", "repath",
                                                         "retry", "react", "fail by action"))
    pc = {}
    for alt in ("none",) + judge.ALTS:
        xs = [o for o in br if o["alt"] == alt and (o["gid"], o["R"]) in ok and "puppet" in o]
        s = {k: sum(o["puppet"][k] for o in xs) for k in ("script", "fail", "dropped", "repath", "retry", "react", "map")}
        fk = {}
        for o in xs:
            for k, v in o["puppet"]["fail_kinds"].items():
                fk[k] = fk.get(k, 0) + v
        s["fail_kinds"] = fk
        s["branches"] = len(xs)
        s["rate"] = round((s["fail"] + s["dropped"]) / float(s["script"]), 4) if s["script"] else 0.0
        pc[alt] = s
        print("%-13s %6d %7d %6d %6d %6.3f %6d %6d %5d  %s" % (alt, len(xs), s["script"], s["fail"], s["dropped"],
                                                                 s["rate"], s["repath"], s["retry"], s["react"],
                                                                 json.dumps(fk, sort_keys=True)))
    rec["puppet"] = pc
    # spike cell, comparable with the phase-2 audit (experiments/2026-11-20-judge-review/puppet/puppet_audit.out.txt)
    sp = [c for c in cells if c["cell"] == judge.SPIKE_CELL][0]
    spk = set((g, R) for g, R in sp["games"])
    print("\n== spike cell only (phase 2 record puppet: local_guard fail 237/2075 = 11.4%, dropped 144; home_clear 216, "
          "158; none 0, 19)")
    for alt in ("none", "local_guard", "home_clear"):
        xs = [o for o in br if o["alt"] == alt and (o["gid"], o["R"]) in spk and (o["gid"], o["R"]) in ok and "puppet" in o]
        s = {k: sum(o["puppet"][k] for o in xs) for k in ("script", "fail", "dropped", "react", "repath", "retry")}
        print("  %-12s games %d %s" % (alt, len(xs), json.dumps(s, sort_keys=True)))

    # puppet rate per (cell, alt) group
    grp = {}
    cell_of = {}
    for c in cells:
        for g, R in c["games"]:
            cell_of.setdefault((g, R), []).append(c["cell"])
    for o in br:
        if o["alt"] == "none" or "puppet" not in o or (o["gid"], o["R"]) not in ok:
            continue
        for c in cell_of.get((o["gid"], o["R"]), []):
            x = grp.setdefault((c, o["alt"]), [0, 0])
            x[0] += o["puppet"]["fail"] + o["puppet"]["dropped"]
            x[1] += o["puppet"]["script"]

    print("\n== verdicts (cell x alternative)")
    cnt = {}
    for v in vs:
        cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
    print(json.dumps(cnt, sort_keys=True))
    rec["verdicts"] = cnt
    trans = {}
    for v in vs:
        o = old.get((v["cell"], v["alt"]))
        k = "%s -> %s" % (o["verdict"] if o else "-", v["verdict"])
        trans[k] = trans.get(k, 0) + 1
    print("phase 2 -> phase 3: %s" % json.dumps(trans, sort_keys=True))
    rec["transitions"] = trans
    print("pairs per group: min %d, max %d; groups with >= 16 pairs: %d" % (
        min(v["games"] for v in vs), max(v["games"] for v in vs), sum(1 for v in vs if v["games"] >= 16)))
    lim = []
    for v in vs:
        f, s = grp.get((v["cell"], v["alt"]), [0, 0])
        v["puppet_rate"] = round(f / float(s), 3) if s else 0.0
        v["puppet_limited"] = v["puppet_rate"] > PUPPET_LIMIT
        if v["puppet_limited"]:
            lim.append(v)
    print("puppet-limited groups (> %.2f): %d" % (PUPPET_LIMIT, len(lim)))
    print("\n-- decided or flagged groups (not 'no difference'):")
    for v in sorted(vs, key=lambda v: (v["verdict"], v["cell"], v["alt"])):
        if v["verdict"] == "no difference":
            continue
        ms = v["metrics"]
        print("%-14s %-48s %-12s n=%-2d puppet %.3f%s | %s" % (
            v["verdict"], v["cell"][:48], v["alt"], v["games"], v["puppet_rate"], " LIMITED" if v["puppet_limited"]
            else "", " ".join("%s %+.2f[%+.2f,%+.2f]%s%s" % (
                k, ms[k]["mean"], ms[k]["lo90"], ms[k]["hi90"], "*" if ms[k]["p_holm"] < 0.05 else "",
                "~" if ms[k]["equiv"] else "") for k in judge.JUDGED)))
        print("%14s why: %s; next: %s" % ("", v["why"], v.get("next_test", "-")))
    print("\n(per metric: mean [90%% t interval], * Holm p < 0.05, ~ equivalent within the margin)")

    print("\n== per alternative over all its pairs (judged and reported metrics, sign: + better for us)")
    for alt in judge.ALTS:
        rs = [r for r in rows if r["alt"] == alt]
        line = []
        for k, (sg, mg) in judge.JUDGED.items():
            d = [sg * (r["alt_m"][k] - r["base"][k]) for r in rs]
            s = judge.summary(d, mg)
            line.append("%s %+.2f[%+.2f,%+.2f]" % (k, s["mean"], s["lo"], s["hi"]))
        for k, sg in judge.REPORTED.items():
            d = [sg * (r["alt_m"][k] - r["base"][k]) for r in rs]
            s = judge.summary(d)
            line.append("%s %+.2f" % (k, s["mean"]))
        print("%-13s pairs %4d (changed %d): %s" % (alt, len(rs), sum(1 for r in rs if any(
            r["alt_m"][k] != r["base"][k] for k in judge.JUDGED)), "; ".join(line)))
    with open(os.path.join(HERE, "verdicts_flagged.jsonl"), "w") as fh:
        for v in vs:
            fh.write(json.dumps(v, sort_keys=True) + "\n")
    print("\nRECORD " + json.dumps(rec, sort_keys=True))


if __name__ == "__main__":
    main()
