"""Summaries of loss.py output.  python3 -I summ.py [MAP] [SEAT] [-v]"""
import json, os, sys, collections
SCR = os.environ.get("V97_SCR", "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v97")
rows = [json.loads(l) for l in open(SCR + "/loss_all.jsonl")]
a = [x for x in sys.argv[1:] if not x.startswith("-")]
V = "-v" in sys.argv
for m in ("aland", "senja"):
    if a and a[0] != m:
        continue
    for s in "AB":
        if len(a) > 1 and a[1] != s:
            continue
        rs = [r for r in rows if r["map"] == m and r["seat"] == s]
        c = collections.defaultdict(lambda: [0, 0])
        for r in rs:
            c[r["opp"]][0 if r["res"] == "W" else 1] += 1
        print("== %s %s  " % (m, s) + "  ".join("%s %d-%d" % (k, v[0], v[1]) for k, v in sorted(c.items(), key=lambda x: -sum(x[1]))))
        for r in sorted(rs, key=lambda r: (r["opp"], r["res"], -r["ver"])):
            if r["res"] == "W" and not V:
                continue
            fi = [f for f in r["fired"] if f[3] != s]
            print(" %s v%d %-8s %s %-14s R%-4s ti200 %s end %s intr %d first %s mines %d fired_enemy %d %s eb %s core1 %s bk %d hl %s" % (
                r["res"], r["ver"], r["opp"], r["gid"], (r["cond"] or "")[:14], r["R"], r.get("ti200"), r["tiEnd"], r["n_intr"],
                r["intr"][:3], r["n_mines"], len(fi), fi[:2],
                {k: (v[0], v[1][0][0]) for k, v in r["ebuild"].items()}, r["core_dmg1"], r["our_bld_killed300"], r["our_harv_lost"]))
