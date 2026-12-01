"""One-game timeline (Pantheon side vs other side) for the doc: python3 -I detail.py MAP DATE(MM-DD) OURVER
Prints builds per side (non-conveyor), conveyor counts, builder positions every 10 rounds to r120, what hit the other core."""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
m, day = sys.argv[1], sys.argv[2]; ver = int(sys.argv[3]) if sys.argv[3].isdigit() else None
G = json.load(open(os.path.join(HERE, "games.json")))
if sys.argv[3].isdigit():
    g = [g for g in G if g["map"] == m and (g["done"] or "")[5:10] == day and "Pantheon" in (g["A"], g["B"]) and ((g["Aus"] and g["Av"] == ver) or (g["Bus"] and g["Bv"] == ver))][0]
else:  # TEAM name: first game on that map (any day if DATE is '-') that TEAM won against Pantheon
    g = [g for g in G if g["path"] and g["map"] == m and (day == "-" or (g["done"] or "")[5:10] == day) and {"Pantheon", sys.argv[3]} == {g["A"], g["B"]}
         and g[g["ws"].upper()] == sys.argv[3]][int(sys.argv[4]) if len(sys.argv) > 4 else 0]
d = decode.decode(g["path"], True)
P = "A" if g["A"] == "Pantheon" else "B"; U = "B" if P == "A" else "A"
print(m, day, "Pantheon side", P, "cores", d["header"]["cores"], "winner", g["ws"], g["wc"], g["turns"])
L = d["lifetimes"]
for t, name in ((P, "PANTHEON"), (U, "US")):
    b = [l for l in L if l["team"] == t and l["kind"] not in ("conveyor", "core", "splitter") and l["born"] < 260]
    print("--", name, "builds r<260 (born kind x,y died):", " ".join("%d%s(%d,%d)%s" % (l["born"], l["kind"][:3], l["x"], l["y"], "x%d" % l["died"] if l["died"] is not None else "") for l in sorted(b, key=lambda l: l["born"])))
    for r in (25, 50, 100, 150, 200):
        print("   conveyors alive r%d:" % r, sum(1 for l in L if l["team"] == t and l["kind"] == "conveyor" and l["born"] <= r and (l["died"] is None or l["died"] > r)),
              " harvesters:", sum(1 for l in L if l["team"] == t and l["kind"] == "harvester" and l["born"] <= r and (l["died"] is None or l["died"] > r)),
              " Ti col:", d["rounds"][min(r, len(d["rounds"]) - 1)][t]["titanium_collected"])
    for l in [l for l in L if l["team"] == t and l["kind"] == "builder_bot"][:6]:
        pos = {r: (x, y) for r, x, y in l.get("path", [])}
        last = (l["x"], l["y"]); s = []
        for r in range(0, 130, 10):
            for rr in range(r, -1, -1):
                if rr in pos: last = pos[rr]; break
            s.append("%d:%s" % (r, last))
        print("   builder born %d died %s:" % (l["born"], l["died"]), " ".join(s))
core = {t: [l for l in L if l["team"] == t and l["kind"] == "core"][0] for t in "AB"}
for t in (U, P):
    c = core[t]; cx, cy = c["x"], c["y"]
    near = lambda x, y: cx - 1 <= x <= cx + 2 and cy - 1 <= y <= cy + 2
    hits = [e for e in d["events"] if (e[1] == "fire" and e[2] != t and e[2] and near(e[6], e[7])) or (e[1] == "attack" and e[3] != t and near(e[6], e[7]))]
    dm = [e for e in d["events"] if e[1] == "damage" and e[3] == t and e[4] == "core"]
    print("-- core of", t, "first dmg", dm[0][0] if dm else None, "n dmg", len(dm), "hits by", collections.Counter((e[1], e[3] if e[1] == "fire" else "builder", (e[4], e[5])) for e in hits).most_common(6))
