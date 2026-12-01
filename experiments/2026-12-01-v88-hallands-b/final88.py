"""v88 final check (res/rg_final.jsonl from jobs: v75 = the new code, b75 = the base): pairs each new-code game with the
base game of the same map / seed / opponent / seat; prints winner, turns, Ti both sides, identical or not, and errors.
  python3 -I final88.py res/rg_final.jsonl"""
import json
import sys

G = {}
err = 0
for ln in open(sys.argv[1]):
    j = json.loads(ln)
    G[(j["map"], j["seed"], j["A"], j["B"])] = j
    err += j["tracebacks"] + sum(j["tled"].values()) + len(j["errors"])
rows = []
for (m, s, a, b), j in sorted(G.items()):
    if "v75" not in (a, b):
        continue
    seat = "A" if a == "v75" else "B"
    opp = b if seat == "A" else a
    if opp == "b75":
        base = G.get((m, s, "b75", "b75"))
    else:
        base = G.get((m, s, "b75", b)) if seat == "A" else G.get((m, s, a, "b75"))
    f = lambda g: "%s r%d %d/%d" % ("W" if g["winner"] == seat else "L", g["turns"], g["ti" + seat],
                                     g["ti" + ("B" if seat == "A" else "A")]) if g else "-"
    same = base is not None and (base["winner"], base["turns"], base["tiA"], base["tiB"]) == (j["winner"], j["turns"], j["tiA"], j["tiB"])
    print("%-9s s%s seat %s vs %-5s new %-22s base %-22s %s" % (m, s, seat, opp, f(j), f(base), "same" if same else "DIFF"))
print("games %d, errors+tracebacks+tled %d" % (len(G), err))
