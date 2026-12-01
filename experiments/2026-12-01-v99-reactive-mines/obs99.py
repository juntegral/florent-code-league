"""Check the user's two observations (2026-12-01) in a replay: per team, the mines and spikes laid in the OTHER team's
half (the intruder's) by 50-round bins, what stood next to them (the defender's buildings), their fate (triggered / removed
/ alive) and, for removed ones, how many rounds they lived and whether the defender's builder attacks (hp -2 steps) did it.

Usage: python3 -I obs99.py REPLAY [REPLAY ...]"""
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

N8 = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]


def one(path):
    rp = D.read_replay(path)
    mp = rp.get("map", {})
    cen = {}
    for c in mp.get("cores", []):
        x, y = D._pos(c.get("position"))
        cen[D.team_name(c.get("team", 0))] = (x + 0.5, y + 0.5)

    def half(x, y):
        da = (x - cen["A"][0]) ** 2 + (y - cen["A"][1]) ** 2
        db = (x - cen["B"][0]) ** 2 + (y - cen["B"][1]) ** 2
        return "A" if da < db else "B"
    ents, occ, recs = {}, {}, {}
    for r, turn in enumerate(rp.get("turns", [])):
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"].get("entity", {})
                k = D._kind_of(e)
                if k is None:
                    continue
                t = D.team_name(e.get("team", 0))
                x, y = D._pos(e.get("position"))
                new = e["id"] not in ents
                ents[e["id"]] = (t, k, x, y)
                if k != "builder_bot":
                    occ[(x, y)] = e["id"]
                if new and k in ("mine", "spike", "barrier") and half(x, y) != t:
                    nb = Counter(ents[occ[(x + dx, y + dy)]][1] for dx, dy in N8
                                 if (x + dx, y + dy) in occ and ents.get(occ[(x + dx, y + dy)], ("",))[0] not in ("", t))
                    recs[e["id"]] = {"t": t, "k": k, "r": r, "xy": (x, y), "nb": nb, "fate": "alive", "life": None, "hits": 0,
                                     "dcore": round(max(abs(x + .5 - cen[half(x, y)][0]), abs(y + .5 - cen[half(x, y)][1])), 1)}
            elif "update_hp" in u:
                h = u["update_hp"]
                if h.get("id") in recs:
                    recs[h["id"]]["hits"] += h.get("delta", 0) == -2
                    recs[h["id"]].setdefault("dl", Counter())[h.get("delta", 0)] += 1
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0)
                e = ents.pop(i, None)
                if e and occ.get((e[2], e[3])) == i:
                    del occ[(e[2], e[3])]
                if i in recs and recs[i]["fate"] == "alive":
                    recs[i]["fate"], recs[i]["life"] = "removed", r - recs[i]["r"]
            elif "mine_triggered" in u:
                i = u["mine_triggered"].get("mine_id")
                if i in recs:
                    recs[i]["fate"], recs[i]["life"] = "triggered", r - recs[i]["r"]
    print("==", os.path.basename(path), "rounds", len(rp.get("turns", [])))
    for t in ("A", "B"):
        for k in ("mine", "spike", "barrier"):
            xs = [v for v in recs.values() if v["t"] == t and v["k"] == k]
            if not xs:
                continue
            bins = Counter(v["r"] // 50 * 50 for v in xs)
            rem = sorted(v["life"] for v in xs if v["fate"] == "removed")
            hit = [v for v in xs if v["fate"] == "removed" and v["hits"]]
            print(" %s %s in the other half: %d | by r-bin %s | fate %s | removed life med %s p25 %s | removed by builder hits %d"
                  " | d(defender core) med %s | next to defender's: %s" % (
                      t, k, len(xs), sorted(bins.items())[:8], dict(Counter(v["fate"] for v in xs)),
                      rem[len(rem) // 2] if rem else "-", rem[len(rem) // 4] if rem else "-", len(hit),
                      sorted(v["dcore"] for v in xs)[len(xs) // 2], dict(sum((v["nb"] for v in xs), Counter()).most_common(5))))
            dls = sum((v.get("dl", Counter()) for v in xs if v["fate"] == "removed"), Counter())
            print("   damage steps on the removed ones (delta: count; -2 builder, -12 spike, gunner/sentinel others): %s"
                  % dict(dls.most_common(6)))
            rep = [v for v in xs if v.get("dl", {}).get(4)]
            print("   repaired by the owner (+4 heal steps): %d of %d, heal steps %d; damage steps taken by those %d" % (
                len(rep), len(xs), sum(v["dl"][4] for v in rep), sum(n for v in rep for dd, n in v["dl"].items() if dd < 0)))
            first = sorted(xs, key=lambda v: v["r"])[:6]
            print("   first: " + "; ".join("r%d %s d%.0f nb=%s %s%s" % (v["r"], v["xy"], v["dcore"], dict(v["nb"]), v["fate"],
                                                                   "" if v["life"] is None else "+%d" % v["life"]) for v in first))


for p in sys.argv[1:]:
    one(p)
