"""Spot checks of the extraction against independent numbers (prints; every line is evidence for the README).
(a) titanium_collected from tracker == ops/features collected_curve at 50-round marks (independent pipeline).
(b) spike-death classification: print 3 conveyor deaths with the spike strike lines of that turn.
(c) one connected-harvester case: print the belt walk at t0 and the first cut."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, scene, meas

gs, _ = common.load()
ok = bad = 0
for g in gs[::25]:
    fp = os.path.join(common.ROOT, "ops", "features", "%s_%d.json" % (g["match_id"], g["n"]))
    if not os.path.exists(fp):
        continue
    F = json.load(open(fp))["features"][g["seat"]]
    G = scene.track(g["path"], with_acts=False)
    for r, v in F["collected_curve"]:
        if r < G.n:
            if G.tic[r][g["seat"]] == v:
                ok += 1
            else:
                bad += 1
print("(a) titanium_collected equals features collected_curve: %d equal, %d different" % (ok, bad))
# (b)/(c) one game with spike deaths
shown = 0
for g in gs:
    if g["band"] != "r1-8":
        continue
    G = scene.track(g["path"], with_acts=False)
    res = meas.analyze(G, g["seat"])
    d = [b for b in res["expo_rows"] if b["cause"] == "spike" and b["kind"] == "conveyor"]
    if len(d) < 3:
        continue
    me = g["seat"]
    print("(b) game", g["gid"], g["map"], g["opp"], "seat", me)
    for b in d[:3]:
        r = b["death"]
        print("   conveyor id %d at (%d,%d) born %d died turn %d; hp events that turn: %s; spike shots at its tile: %s" % (
            b["id"], b["x"], b["y"], b["birth"], r, [h for h in G.ev[r]["hp"] if h[0] == b["id"]],
            [s for s in G.ev[r]["shots"] if (s[2], s[3]) == (b["x"], b["y"])]))
        for s in G.ev[r]["shots"]:
            if (s[2], s[3]) == (b["x"], b["y"]):
                sp = [(i, st[0], st[4]) for i, st in scene.at(G, r - 1).items() if (st[1], st[2]) == (s[0], s[1])]
                print("      shooter tile", (s[0], s[1]), "in snapshot r-1:", sp)
    # (c)
    for c in res["c3"]:
        if c["conn_t0"] and c["cut_t"] is not None and c["cut_t"] - c["t0"] <= 8:
            i = c["id"]
            h = G.born[i]
            print("(c) harvester id %d at (%d,%d) born %d; spike beside from turn t0=%d; connected at t0: %s; first not-connected change turn: %d" % (i, h[2], h[3], h[0], c["t0"], c["conn_t0"], c["cut_t"]))
            print("    chain_connected(t0) =", scene.chain_connected(G, c["t0"], (h[2], h[3]), me), " chain_connected(cut_t) =", scene.chain_connected(G, c["cut_t"], (h[2], h[3]), me))
            print("    our conveyors removed in turn cut_t:", [(j, st[0], st[1], st[2]) for (j, st) in G.ev[c["cut_t"]]["removed"] if st[4] == me])
            shown += 1
            break
    if shown:
        break
