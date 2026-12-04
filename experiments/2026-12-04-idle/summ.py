import json
import statistics as st
import sys

G = [json.loads(l) for l in open(sys.argv[1])]
G = [g for g in G if "err" not in g]
print("games", len(G))
runs = [i for g in G for i in g["idle"]]
print("idle runs >=5 rounds r0-150:", len(runs), "per game %.1f" % (len(runs) / len(G)),
      "builder-rounds", sum(i["r1"] - i["r0"] + 1 for i in runs))
avail = [i for i in runs if i["timax"] >= i["hcost"]]
print("  with Ti >= harvester price at some round of the run:", len(avail),
      " Ti >= price at the start:", sum(1 for i in runs if i["timin"] >= i["hcost"]))
ore = [i for i in runs if i["ore"]]
print("  beside a free Ti ore:", len(ore), " of them Ti >= price sometime:", sum(1 for i in ore if i["timax"] >= i["hcost"]))
fates = {}
for i in ore:
    k = i["fate"][0] if i["fate"] else "none"
    fates[k] = fates.get(k, 0) + 1
print("  that ore within run+15: ", fates)
thr = [i for i in ore if i["fate"] and i["fate"][0] == "theirs"]
for i in thr[:10]:
    print("    theirs", i)
lost = [i for i in runs if any(h[1] == "remove" for h in i["hl"])]
print("  runs with our harvester within 4 (Chebyshev) killed during the run or 10 after:", len(lost))
hit = [i for i in runs if i["hl"]]
print("  runs with our harvester within 4 hit:", len(hit))
gl = {}
for g in G:
    for i in g["idle"]:
        if any(h[1] == "remove" for h in i["hl"]):
            gl.setdefault(g["file"], []).append((i["r0"], i["r1"], i["x"], i["y"], i["timax"], i["hcost"],
                                                [h for h in i["hl"] if h[1] == "remove"]))
for f, v in list(gl.items())[:40]:
    print("   ", f, v)
print()
S = [s for g in G for s in g["spk"]]
E = [s for s in S if s["r"] <= 400]
for name, L in (("all", S), ("r<=400", E)):
    print("enemy spikes placed beside our harvester (%s):" % name, len(L))
    a = [s["ans"] - s["r"] for s in L if s["ans"] is not None]
    print("  our side spike while it stood:", len(a), "median delay", st.median(a) if a else None)
    h = [s for s in L if s["heals"] > 0]
    print("  any heal of that harvester while it stood:", len(h), "first heal delay",
          st.median([s["fheal"] - s["r"] for s in h]) if h else None)
    d = [s for s in L if s["hdie"]]
    print("  harvester died while the spike stood:", len(d), "median rounds to death",
          st.median([s["hdie"][0] - s["r"] for s in d]) if d else None)
    d2 = [s for s in d if s["ans"] is None or s["ans"] > s["hdie"][0]]
    print("    of them no side spike before the death:", len(d2))
    near = [s for s in d if s["bdist"] <= 1]
    near3 = [s for s in d if 2 <= s["bdist"] <= 3]
    print("    nearest builder of ours to a safe heal stand at placement: <=1 %d, 2-3 %d, 4+ %d" % (
        len(near), len(near3), len(d) - len(near) - len(near3)))
    print("    Ti >= spike price at placement: %d of %d" % (sum(1 for s in d if s["ti"] >= s["spcost"]), len(d)))
