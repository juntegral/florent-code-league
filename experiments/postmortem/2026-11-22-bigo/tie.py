"""Builder turns and ore sides, per game (decoded games from verify_maps.py; A = us, B = Big O).
Per 50-round window up to r300 (then r300-999): mean per round of
  A_bld / B_bld        builders alive (kinds builder_bot)
  A_heal               our builders that healed this round (distinct ids of 'heal' events)
  B_att                Big O builders that attacked one of our buildings this round
  A_att                our builders that attacked a Big O building this round
  A_free               A_bld - A_heal (our builders not spent healing: an upper bound of builders free to build)
  A_ti                 our titanium stock at the window's end
and over the whole game: harvesters placed by each team on titanium / voltium ore of each half. A tile's half is
the nearer core by Chebyshev distance to the core's 2x2 block (R-CORE-01 footprint); equal = middle. Ore type from
the map rows (tile 2 = titanium ore, 4 = voltium ore; tools/replay/schema.md).
Usage: python3 -I tie.py DECODED_DIR"""
import json
import os
import sys


def cheb(p, c):
    return max(max(c[0] - p[0], 0, p[0] - (c[0] + 1)), max(c[1] - p[1], 0, p[1] - (c[1] + 1)))


d = sys.argv[1]
for n in (1, 2, 4, 5, 6, 7):
    g = json.load(open(os.path.join(d, "game_%d.json" % n)))
    R = g["rounds"]
    N = len(R)
    heal = [set() for _ in range(N)]
    batt = [set() for _ in range(N)]
    aatt = [set() for _ in range(N)]
    owner = {}
    for e in g["events"]:
        if e[1] == "place" and e[4] not in ("builder_bot",):
            owner[e[2]] = e[3]
    # tile owner by round is not needed: an attack hits buildings only (R-ATK-02); the attacker's team is e[3]
    for e in g["events"]:
        if e[1] == "heal" and e[3] == "A":
            heal[e[0]].add(e[2])
        elif e[1] == "attack":
            (batt if e[3] == "B" else aatt)[e[0]].add(e[2])
    hdr = g["header"]
    rows = hdr["rows"]
    cores = {c["team"]: tuple(c["pos"]) for c in hdr["cores"]}
    print("game %d" % n)
    print("  window      A_bld B_bld A_heal B_att A_att A_free  A_ti_end B_ti_end")
    wins = [(r, r + 49) for r in range(0, 300, 50)] + [(300, N - 1)]
    for r0, r1 in wins:
        k = r1 - r0 + 1
        ab = sum(R[r]["A"]["kinds"].get("builder_bot", 0) for r in range(r0, r1 + 1)) / k
        bb = sum(R[r]["B"]["kinds"].get("builder_bot", 0) for r in range(r0, r1 + 1)) / k
        ah = sum(len(heal[r]) for r in range(r0, r1 + 1)) / k
        ba = sum(len(batt[r]) for r in range(r0, r1 + 1)) / k
        aa = sum(len(aatt[r]) for r in range(r0, r1 + 1)) / k
        print("  r%3d-%-4d  %5.2f %5.2f %6.2f %5.2f %5.2f %6.2f  %8d %8d" % (r0, r1, ab, bb, ah, ba, aa, ab - ah,
                                                                          R[r1]["A"]["titanium"], R[r1]["B"]["titanium"]))
    tab = {}
    first = {}
    firsts = {}
    for e in g["events"]:
        if e[1] == "place" and e[4] == "harvester":
            x, y = e[5], e[6]
            t = rows[y][x] if y < len(rows) and x < len(rows[y]) else "?"
            ore = {"2": "Ti", "4": "V"}.get(str(t), "?" + str(t))
            da, db = cheb((x, y), cores["A"]), cheb((x, y), cores["B"])
            half = "A-half" if da < db else ("B-half" if db < da else "mid")
            key = (e[3], ore, half)
            tab.setdefault(key, set()).add((x, y))
            if key[0] == "B" and half == "A-half":
                firsts.setdefault((x, y), e[0])
            first.setdefault(key, e[0])
    print("  harvester tiles used (team, ore, half): distinct tiles, first round")
    for k in sorted(tab):
        print("    %s %-3s %-6s %3d tiles, first r%d" % (k[0], k[1], k[2], len(tab[k]), first[k]))
    print("  Big O harvesters on ore of our half (tile: first round):", sorted(firsts.items(), key=lambda kv: kv[1]))
