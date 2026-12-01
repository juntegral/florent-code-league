#!/usr/bin/env python3
"""Per arm and Fable puppet, over the kept replays SCRATCH/rep/<arm>_pup_<slug>_fano_B_fano_B_<seed>.replay26 for the
given seeds: the r150 mechanism numbers of fabcheck.py - games where the r0 (thrown) builder died by r40, that
builder's turrets on my half by r150, all enemy turrets on my half by r150, mean Ti collected us / them at r100 and r150,
mean of my harvesters alive at r150.  python3 -I fabsum.py SCRATCH SEEDS ARM[,ARM] SLUG[,SLUG]"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

S, seeds, arms, slugs = sys.argv[1], sys.argv[2], sys.argv[3].split(","), sys.argv[4].split(",")
a, b = (int(x) for x in seeds.split("-"))
us, th = "B", "A"
print("| arm | puppet | games | r0 builder dead by r40 | its turrets on my half by r150 | all their turrets my half by r150 | Ti r100 us/them | Ti r150 us/them | my harvesters alive r150 | W |")
print("|---|---|---|---|---|---|---|---|---|---|")
for slug in slugs:
    for arm in arms:
        n = dead = mt = at = hv = w = 0
        t100 = [0, 0]
        t150 = [0, 0]
        for s in range(a, b + 1):
            p = os.path.join(S, "rep", "%s_pup_%s_fano_B_fano_B_%d.replay26" % (arm, slug, s))
            if not os.path.exists(p):
                continue
            d = D.decode(p, with_entities=True)
            cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
            C, E = cores[us], cores[th]
            life = d["lifetimes"]
            byid = {l["id"]: l for l in life}
            rus = [l for l in life if l["team"] == th and l["kind"] == "builder_bot" and l["born"] == 0][0]
            n += 1
            dead += rus["died"] is not None and rus["died"] <= 40
            placed = {(e[0], e[5], e[6]): e[4] for e in d["events"] if e[1] == "place"}
            for e in d["events"]:
                if e[1] == "build_action" and e[3] == th and e[0] <= 150 and \
                        abs(e[6] - C[0]) + abs(e[7] - C[1]) < abs(e[6] - E[0]) + abs(e[7] - E[1]) and \
                        placed.get((e[0], e[6], e[7])) in ("spike", "gunner", "sentinel"):
                    at += 1
                    mt += e[2] == rus["id"]
            R = d["rounds"]
            for k, r in ((0, 100), (1, 150)):
                q = R[min(r, len(R) - 1)]
                (t100 if k == 0 else t150)[0] += q[us]["titanium_collected"]
                (t100 if k == 0 else t150)[1] += q[th]["titanium_collected"]
            hv += sum(1 for l in life if l["team"] == us and l["kind"] == "harvester" and l["born"] <= 150 and
                      (l["died"] is None or l["died"] > 150))
            w += d["result"]["winner"] == us
        if n:
            print("| %s | %s | %d | %d | %d | %d | %.0f/%.0f | %.0f/%.0f | %.1f | %d/%d |" % (
                arm, slug, n, dead, mt, at, t100[0] / n, t100[1] / n, t150[0] / n, t150[1] / n, hv / n, w, n))
