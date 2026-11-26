"""Count 3 (selection-argument-10 stage 2): the R3 collision episodes, counted on the RELAY20 window (v25, 35 server games
against the same five opponents; R3 is off in base26 so the collision only exists where R3 acted), from the arg9b material
(experiments/2026-11-26-arg9b-material/relay10.json; its games passed common10's holdout and forbidden-map asserts).
Collision = R3 and the base re-link path (core reopen, the `ld` line answer) on the same harvester:
  hold miss       a hold (R3 kept the base reopen of H) after which the base counterfactual re-linked H within 40 rounds
                  and the arm had H alive and cut at r_b + 4 (relay10 hold_miss_alive_cut)
  interrupted     an act stopped because another branch took the turn (why "interrupted", note = the branch)
Per game and opponent; acts and holds overall for the rate.
  python3 -I experiments/2026-11-26-arg10-count/cnt3_r3.py > experiments/2026-11-26-arg10-count/cnt3_r3_log.txt"""
import collections, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
d = json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-arg9b-material", "relay10.json")))
assert len(d) == 35 and not any(g["map"] in FORBID for g in d)
print("cmd: python3 -I experiments/2026-11-26-arg10-count/cnt3_r3.py\n")
print("| opp | map | acts | acts interrupted (branch) | holds | hold miss (H alive, cut) | hold miss literal |")
print("|---|---|---|---|---|---|---|")
T = collections.Counter()
G = collections.Counter()
opp = collections.defaultdict(set)
for g in sorted(d, key=lambda g: (g["team"], g["map"])):
    acts = g["acts"]
    itr = [a for a in acts if a.get("why") == "interrupted"]
    hm = [h for h in g["holds"] if h.get("hold_miss_alive_cut")]
    hl = [h for h in g["holds"] if h.get("hold_miss_literal")]
    T.update(acts=len(acts), interrupted=len(itr), holds=len(g["holds"]), hold_miss=len(hm), hold_miss_literal=len(hl))
    for k, v in (("acts", acts), ("interrupted", itr), ("holds", g["holds"]), ("hold_miss", hm),
                 ("collision", itr + hm)):
        if v:
            G[k] += 1
            opp[k].add(g["team"])
    if acts or g["holds"]:
        print("| %s | %s | %d | %d %s | %d | %d | %d |" % (g["team"], g["map"], len(acts), len(itr),
              dict(collections.Counter(a.get("note") for a in itr)), len(g["holds"]), len(hm), len(hl)))
T["collision"] = T["interrupted"] + T["hold_miss"]
print("\n| kind | count | games with >= 1 / 35 | opponents |\n|---|---|---|---|")
for k in ("acts", "interrupted", "holds", "hold_miss", "collision"):
    print("| %s | %d | %d | %d |" % (k, T[k], G[k], len(opp[k])))
print("\nhold_miss_literal (H dead included): %d" % T["hold_miss_literal"])
print("act stop reasons:", dict(collections.Counter(a.get("why") for g in d for a in g["acts"])))
print("interrupted branches:", dict(collections.Counter(a.get("note") for g in d for a in g["acts"] if a.get("why") == "interrupted")))
print("hold end events:", dict(collections.Counter(h.get("end_ev") for g in d for h in g["holds"])))
