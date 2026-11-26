"""Count 4 (selection-argument-10 stage 2): binding cost on builder turns of the parts, from the counted material.
 R3: per act of the RELAY20 window (relay10.json): rounds the act held its builder (R3S stop rounds), tiles built, Ti spent;
     acts that started after the base reopen of the same H was already sent (two re-links of one H at once).
 claim-only re-plan: the chain length of each re-plan opportunity (cnt2_rows.json from cnt2_freq.py).
  python3 -I experiments/2026-11-26-arg10-count/cnt4_bind.py > experiments/2026-11-26-arg10-count/cnt4_bind_log.txt"""
import collections, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
d = json.load(open(os.path.join(ROOT, "experiments", "2026-11-26-arg9b-material", "relay10.json")))
print("cmd: python3 -I experiments/2026-11-26-arg10-count/cnt4_bind.py\n")
acts = [(g, a) for g in d for a in g["acts"]]
rounds = sorted(a["rounds"] for g, a in acts)
print("R3 acts: %d in %d games; act rounds sum %d, median %s, max %d; tiles built sum %d; Ti spent sum %d" % (
    len(acts), len({g["gid"] for g, a in acts}), sum(rounds), rounds[len(rounds) // 2], rounds[-1],
    sum(a["built"] for g, a in acts), sum(a["spent"] for g, a in acts)))
print("act rounds per game (games with acts):", sorted(collections.Counter(g["gid"] for g, a in acts for _ in range(a["rounds"])).values()))
dbl = []
for g, a in acts:
    hs = [h for h in g["holds"] if h["h"] == a["h"] and h["r"] <= a["r0"]]
    sent = [h for h in hs if h["end_ev"] == "reopen-sent" and h["end_r"] is not None and h["end_r"] < a["r0"]]
    live = [h for h in hs if h["end_r"] is None or h["end_r"] >= a["r0"]]
    if sent and not live:
        dbl.append((g["team"], g["map"], a["r0"], a["code"]))
print("acts started after the base reopen of the same H was sent: %d (games %d, opponents %d): %s" % (
    len(dbl), len({(t, m) for t, m, r, c in dbl}), len({t for t, m, r, c in dbl}), dbl))
rows = json.load(open(os.path.join(HERE, "cnt2_rows.json")))
op = [l for x in rows for l in x["left"] if l.get("opp_round") is not None]
print("\nclaim-only / plan_far re-plan opportunities: %d; chain lengths %s; with lag > 0: %d (games %d, opponents %d)" % (
    len(op), sorted(l["opp_len"] for l in op), sum(1 for l in op if l["opp_round"] > l["r"]),
    len({x["gid"] for x in rows for l in x["left"] if l.get("opp_round") is not None and l["opp_round"] > l["r"]}),
    len({x["team"] for x in rows for l in x["left"] if l.get("opp_round") is not None and l["opp_round"] > l["r"]})))
