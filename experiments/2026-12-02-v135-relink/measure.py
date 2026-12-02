"""Cut-and-relink census of one side of a replay (v135 relink study, docs/build-v135-relink-2026-12-02.md).

python3 -I measure.py REPLAY SIDE [--json]          one game side -> one JSON row on stdout
python3 -I measure.py --list LIST.jsonl OUT.jsonl [--jobs J]   rows {"path", "side", ...meta} -> OUT (meta copied)

Flow graph = tools/replay/graphfeat.py flow_graph (harvester -> belts -> core; R-HAR-01/04, R-CNV-02/03, doc:1179).
State after round r is rebuilt as graphfeat.iter_states does. Per round: the side's harvesters that reach the core.

Per harvester (entity id): ore (Ti / V from the map tile), born, died, first connected round, rounds connected,
rounds alive-but-disconnected after a first connection ("abandoned rounds"), rounds alive and never yet connected.

Cut event = a harvester connected after round r-1 and alive but not connected after round r. The cut tiles are the belt
tiles of its delivering path at r-1 (forward BFS from the harvester through belts that reached the core) that hold no
belt of the side with the same entity id at r. Harvesters cut in the same round by the same tiles form one event.
  cause     destroyed (a cut tile's entity died with hp_last <= 0) / removed (died with hp > 0: the side's own removal)
            / other (no tile vanished: a turned belt, a harvester rebuilt, ...)
  dist      Chebyshev distance of the nearest cut tile to the side's core footprint
  spike     an enemy spike stood within Chebyshev 1 (reach r^2 <= 2, R-SPK-01) of a cut tile at round r
  ebot      an enemy builder stood within Chebyshev 1 of a cut tile at round r
  spike_stay rounds from r until no enemy spike within Chebyshev 1 of any cut tile (None: to game end)
  relink    per harvester: rounds until it is connected again (None: never while alive), died (round), same_tile (a
            belt of the side stands on one of the cut tiles at the relink round: re-laid; else rerouted)
  covered   per harvester: share of its disconnected rounds with an enemy spike within Chebyshev 1 of a cut tile
Ti lost = 2.5 x disconnected rounds of Ti harvesters (one stack of 10 every 4 rounds, R-HAR-02, STACK_SIZE 10).
Also titanium_collected of the side at r200, r500 and the end (decode rounds)."""
import argparse, json, multiprocessing as mp, os, sys
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
from decode import DIRS, ENTITY_KINDS, decode, read_replay  # noqa: E402

BELTS = ("conveyor", "splitter")


def cheb_fp(p, fp):
    return min(max(abs(p[0] - a), abs(p[1] - b)) for a, b in fp)


def states(path):
    d = decode(path, with_entities=True)
    h = d["header"]
    life = {lf["id"]: lf for lf in d["lifetimes"]}
    rp = read_replay(path)
    live = {}
    for c in rp.get("map", {}).get("cores", []):
        p = c.get("position", {})
        live[c.get("id", 0)] = [None, p.get("x", 0), p.get("y", 0)]
    out = []

    def gen():
        for r, turn in enumerate(rp.get("turns", [])):
            for u in turn.get("updates", []):
                if "place_entity" in u:
                    e = u["place_entity"].get("entity", {})
                    kind = next((nm for f, nm in ENTITY_KINDS.items() if nm in e), None)
                    if kind is None:
                        continue
                    sub = e.get(kind, {})
                    dr = DIRS[sub.get("direction", 0)] if "direction" in sub else None
                    p = e.get("position", {})
                    live[e.get("id", 0)] = [dr, p.get("x", 0), p.get("y", 0)]
                elif "move_builder_bot" in u:
                    m = u["move_builder_bot"]
                    s = live.get(m.get("id", 0))
                    if s:
                        s[1], s[2] = m.get("to", {}).get("x", 0), m.get("to", {}).get("y", 0)
                elif "remove_entity" in u:
                    live.pop(u["remove_entity"].get("id", 0), None)
            ents = []
            for i, (dr, x, y) in live.items():
                lf = life.get(i)
                if lf is None:
                    continue
                ents.append({"id": i, "team": lf["team"], "kind": lf["kind"], "x": x, "y": y, "dir": dr})
            yield G.State(h["width"], h["height"], h["rows"], ents, r)
    return d, life, gen()


def fwd(g, reach, h):
    seen, dq = set(), deque([h])
    while dq:
        u = dq.popleft()
        for q in g["edges"].get(u, ()):
            if q != G.CORE and q in reach and q not in seen and g["nodes"].get(q) in BELTS:
                seen.add(q)
                dq.append(q)
    return seen


def one(path, X):
    d, life, it = states(path)
    Y = G.other(X)
    T = d["result"]["turns"]
    harv = {}      # id -> row
    events = []
    open_ev = []   # (event, set of hids still waiting)
    prev = None    # (g, reach, st, hid_by_tile)
    fp = None
    ores = {}         # ore tile -> {"down": [[start, end|None, why, (taken<r>)]]}
    disc_since = {}   # hid -> (event index, cut tiles)
    for st in it:
        r = st.r
        if not st.core_tiles(X):
            break             # core destroyed: no cut events after it
        if fp is None:
            fp = st.core_tiles(X) or {(0, 0)}
        g = G.flow_graph(st, X)
        reach = G._reach_core(g)
        hid_by_tile = {}
        espk = [(e["x"], e["y"]) for e in st.ents if e["team"] == Y and e["kind"] == "spike"]
        ebot = [(e["x"], e["y"]) for e in st.bots[Y]]
        for p, k in g["nodes"].items():
            if k != "harvester":
                continue
            b = st.bld[p]
            hid = b["id"]
            hid_by_tile[p] = hid
            row = harv.get(hid)
            if row is None:
                env = st.env(*p)
                row = harv[hid] = {"id": hid, "x": p[0], "y": p[1], "ore": "V" if env == G.ORE_V else "Ti",
                                   "born": r, "died": None, "first_conn": None, "conn": 0, "aband": 0, "never": 0,
                                   "dist": cheb_fp(p, fp)}
            if p in reach:
                row["conn"] += 1
                if row["first_conn"] is None:
                    row["first_conn"] = r
                if hid in disc_since:
                    ei, tiles = disc_since.pop(hid)
                    ev = events[ei]
                    same = any(st.bld.get(t, {}).get("kind") in BELTS and st.bld[t]["team"] == X for t in tiles)
                    ev["rel"][str(hid)] = {"after": r - ev["r"], "same_tile": same}
            elif row["first_conn"] is None:
                row["never"] += 1
            else:
                row["aband"] += 1
                if hid in disc_since:
                    ei, tiles = disc_since[hid]
                    ev = events[ei]
                    cov = any(max(abs(s[0] - t[0]), abs(s[1] - t[1])) <= 1 for s in espk for t in tiles)
                    ev["cov"][str(hid)] = ev["cov"].get(str(hid), 0) + (1 if cov else 0)
                    ev["dis"][str(hid)] = ev["dis"].get(str(hid), 0) + 1
        alive = set(hid_by_tile.values())
        # ore level: an ore tile that delivered once is "down" while no harvester of X on it reaches the core
        for p, hid in hid_by_tile.items():
            if p in reach:
                o = ores.setdefault(p, {"x": p[0], "y": p[1], "ore": "V" if st.env(*p) == G.ORE_V else "Ti",
                                        "dist": cheb_fp(p, fp), "first": r, "down": []})
                if o["down"] and o["down"][-1][1] is None:
                    o["down"][-1][1] = r
        dl = {p for p, hid in hid_by_tile.items() if p in reach}
        for p, o in ores.items():
            if p not in dl and (not o["down"] or o["down"][-1][1] is not None):
                b = st.bld.get(p)
                why = "harv_cut" if (b and b["kind"] == "harvester" and b["team"] == X) else \
                    "enemy_harv" if (b and b["team"] == Y) else "empty"
                o["down"].append([r, None, why])
            elif p not in dl and o["down"] and o["down"][-1][1] is None and len(o["down"][-1]) == 3:
                b = st.bld.get(p)
                if b and b["team"] == Y and b["kind"] == "harvester":
                    o["down"][-1].append("taken%d" % r)     # an enemy harvester stood on it during the down period
        for hid, row in harv.items():
            if row["died"] is None and hid not in alive:
                row["died"] = r
                if hid in disc_since:
                    ei, _ = disc_since.pop(hid)
                    events[ei]["rel"][str(hid)] = {"died": r - events[ei]["r"]}
        # spike stay of open events
        for ev in events:
            if ev["spike"] and ev["spike_stay"] is None and not ev.get("_stay_done"):
                tiles = [tuple(t) for t in ev["tiles"]]
                cov = any(max(abs(s[0] - t[0]), abs(s[1] - t[1])) <= 1 for s in espk for t in tiles)
                if not cov:
                    ev["spike_stay"] = r - ev["r"]
                    ev["_stay_done"] = True
        if prev is not None:
            pg, preach, pst, phid = prev
            newly = []
            for p, hid in phid.items():
                if p in preach and hid in alive:
                    # connected at r-1; now?
                    q = next((t for t, h2 in hid_by_tile.items() if h2 == hid), None)
                    if q is not None and q not in reach:
                        newly.append((hid, p))
            groups = {}
            for hid, p in newly:
                path_t = fwd(pg, preach, p)
                cut = sorted(t for t in path_t if not (st.bld.get(t) and st.bld[t]["id"] == pst.bld[t]["id"]))
                groups.setdefault(tuple(cut), []).append(hid)
            for cut, hids in groups.items():
                causes = []
                for t in cut:
                    lf = life.get(pst.bld[t]["id"])
                    if lf and lf["died"] is not None and lf["hp_last"] is not None and lf["hp_last"] <= 0:
                        causes.append("destroyed")
                    elif lf and lf["died"] is not None:
                        causes.append("removed")
                    else:
                        causes.append("turned")
                cause = "destroyed" if "destroyed" in causes else "removed" if "removed" in causes else ("other" if not cut else "turned")
                spike = any(max(abs(s[0] - t[0]), abs(s[1] - t[1])) <= 1 for s in espk for t in cut)
                eb = any(max(abs(s[0] - t[0]), abs(s[1] - t[1])) <= 1 for s in ebot for t in cut)
                ev = {"r": r, "hids": hids, "ti": sum(1 for h in hids if harv[h]["ore"] == "Ti"), "tiles": [list(t) for t in cut],
                      "cause": cause, "dist": min((cheb_fp(t, fp) for t in cut), default=None), "spike": spike,
                      "ebot": eb, "spike_stay": None, "rel": {}, "cov": {}, "dis": {}}
                events.append(ev)
                for h in hids:
                    disc_since[h] = (len(events) - 1, list(cut))
                    harv[h]["aband"] += 0
        prev = (g, reach, st, hid_by_tile)
    for ev in events:
        ev.pop("_stay_done", None)
    rounds = d["rounds"]

    def tc(rr):
        rr = min(rr, len(rounds) - 1)
        return rounds[rr][X]["titanium_collected"] if rr >= 0 else 0
    hs = list(harv.values())
    out = {"side": X, "turns": T, "winner": d["result"]["winner"], "win_condition": d["result"]["win_condition"],
           "tc200": tc(200), "tc500": tc(500), "tc_end": tc(T - 1),
           "opp_tc200": rounds[min(200, len(rounds) - 1)][Y]["titanium_collected"], "opp_tc_end": rounds[-1][Y]["titanium_collected"],
           "harv": hs, "events": events, "ores": list(ores.values()),
           "aband_ti": sum(h["aband"] for h in hs if h["ore"] == "Ti"),
           "aband_v": sum(h["aband"] for h in hs if h["ore"] == "V"),
           "never_ti": sum(h["never"] for h in hs if h["ore"] == "Ti"),
           "conn_ti": sum(h["conn"] for h in hs if h["ore"] == "Ti")}
    return out


def work(row):
    try:
        o = one(row["path"], row["side"])
    except Exception as e:  # noqa: BLE001
        o = {"error": repr(e)}
    o.update({k: v for k, v in row.items() if k != "path"})
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("replay", nargs="?")
    ap.add_argument("side", nargs="?")
    ap.add_argument("--list")
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=1)
    a = ap.parse_args()
    if a.list:
        rows = [json.loads(l) for l in open(a.list)]
        done = set()
        if os.path.exists(a.out):
            for l in open(a.out):
                try:
                    done.add(json.loads(l)["key"])
                except (ValueError, KeyError):
                    pass
        rows = [r for r in rows if r["key"] not in done]
        with open(a.out, "a") as f:
            if a.jobs > 1:
                with mp.Pool(a.jobs) as pool:
                    for o in pool.imap_unordered(work, rows):
                        f.write(json.dumps(o) + "\n")
                        f.flush()
            else:
                for r in rows:
                    f.write(json.dumps(work(r)) + "\n")
                    f.flush()
        return
    print(json.dumps(one(a.replay, a.side)))


if __name__ == "__main__":
    main()
