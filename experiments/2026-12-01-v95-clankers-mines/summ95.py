"""v95 test summary: per test game (res_games*.jsonl, replays in S/rg) the winner in our seat terms (us = the m95 / v75 side
under test; mirror games read from the named seat), Ti, the mines.raid marks and the builders each side lost to mines;
then the pairs m95 vs v75 (same map, seed, seat, opponent).
  python3 -I experiments/2026-12-01-v95-clankers-mines/summ95.py S RES.jsonl ..."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode as D  # noqa: E402

S = sys.argv[1]
rows = [json.loads(l) for f in sys.argv[2:] for l in open(f) if l.strip()]
MARK = re.compile(rb"DL mines\.raid hit r(\d+)")


def info(tag):
    p = os.path.join(S, "rg", tag + ".replay26")
    b = open(p, "rb").read()
    d = D.decode(p, with_entities=True)
    life = d["lifetimes"]
    life = life if isinstance(life, dict) else {L["id"]: L for L in life}
    k = {"A": 0, "B": 0}
    for e in d["events"]:
        if e[1] == "mine":
            v = life.get(e[3])
            if v:
                k[v["team"]] += 1
    return len(MARK.findall(b)), k


res = {}
print("%-34s %-4s %-6s %-20s %-13s %-6s %-9s %s" % ("game", "win", "turns", "cond", "Ti A/B", "marks", "mineKO A/B", "tb/tled/err"))
for o in rows:
    n, k = info(o["tag"])
    print("%-34s %-4s %-6s %-20s %-13s %-6d %d/%-7d %s/%s/%s" % (o["tag"], o["winner"], o["turns"], o["cond"], "%d/%d" % (o["tiA"], o["tiB"]),
          n, k["A"], k["B"], o["tracebacks"], sum(o["tled"].values()), len(o["errors"])))
    res[(o["map"], o["seed"], o["A"], o["B"])] = (o, n, k)
print("\npairs (us = the tested side; W/L in our seat; v75 -> m95):")
flips = [0, 0]
for (m, s, a, b), (o, n, k) in sorted(res.items()):
    for seat, me, opp in (("A", a, b), ("B", b, a)):
        if me != "m95" or (opp == "m95"):
            continue
        base = ("v75", opp) if seat == "A" else (opp, "v75")
        bo = res.get((m, s) + base)
        if not bo:
            continue
        w1 = "W" if bo[0]["winner"] == seat else "L"
        w2 = "W" if o["winner"] == seat else "L"
        if w1 != w2:
            flips[0 if w2 == "W" else 1] += 1
        same = (bo[0]["turns"], bo[0]["tiA"], bo[0]["tiB"]) == (o["turns"], o["tiA"], o["tiB"])
        print("  %-10s s%-2s seat %s vs %-5s  %s -> %s  %s  marks %d  our mine KO %d -> %d" % (
            m, s, seat, opp, w1, w2, "same game" if same else "differs", n, bo[2][seat], k[seat]))
print("L->W %d  W->L %d" % tuple(flips))
