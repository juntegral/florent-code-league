"""Conveyor-line shape, barrier placement and restore time, per game side (trunk-line study, docs/trunk-line-design-2026-12-01.md).

python3 -I lines.py [--per K] [--jobs J]   -> lines.jsonl (one row per game side), reads games.json (inventory.py).
Replays come from the scratch caches; held-out games (tools/replay/holdout.py) are skipped.

Flow graph = tools/replay/graphfeat.py flow_graph (harvester -> belts -> core; rules R-HAR-01/04, R-CNV-02/03, doc:1179).
Per side X at checkpoint rounds CHK (state after that round):
  conn        connected harvesters (reach the core through X's belts)
  entries     core-adjacent belt tiles that deliver (lanes into the core)
  deliv       belt tiles on a delivering path
  worst       harvesters lost by the worst single belt-tile removal (graphfeat cuts)
  mean_cut    harvesters lost per removed delivering tile, averaged over delivering tiles (sum of cut weights / deliv)
  spof        connected harvesters that some single belt tile disconnects (harvesters beside the core never)
  twin        share of delivering conveyors with an orthogonal neighbour that is a delivering conveyor of X facing the
              same way, perpendicular to the facing (a parallel lane)
  split       delivering splitters
  open8       mean count of open tiles (walkable env, no building) in the 8 neighbours of a delivering belt: spike spots
              (R-SPK-01 reach = 8 neighbours)
  bar_n       X's barriers alive; bar_line = of those, Chebyshev 1 of X's delivering belt or connected harvester;
  bar_ecore   of X's barriers, Chebyshev <= 3 of the enemy core footprint
  line_bar    share of delivering belts with a barrier of X in their 8 neighbours
  spk_line    share of delivering belts with a spike of X in their 8 neighbours
Over the game:
  kills       X's belts (conveyor/splitter) that died with hp <= 0 (destroyed, not removed by X)
  restore     for each kill, rounds until X places a belt on the same tile again (None = never; censored at game end)
  conn_series connected harvesters every 10 rounds
  drops       events where conn falls by >= 2 within 10 rounds; rec = rounds until conn is back to the level before
"""
import argparse, glob, json, multiprocessing as mp, os, sys
from collections import deque
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import holdout  # noqa: E402

CHK = (60, 100, 150, 200, 300, 400, 600)
WIN = {"O(1)", "we eat rocks", "Merch Trader", "Clankers"}
PERP = {"north": ((1, 0), (-1, 0)), "south": ((1, 0), (-1, 0)), "east": ((0, 1), (0, -1)), "west": ((0, 1), (0, -1))}
N8 = G.N8


def cheb_fp(p, tiles):
    return min((max(abs(p[0] - a), abs(p[1] - b)) for a, b in tiles), default=99)


def shape(st, X):
    g = G.flow_graph(st, X)
    reach = G._reach_core(g)
    harv = [p for p, k in g["nodes"].items() if k == "harvester"]
    conn = [p for p in harv if p in reach]
    cset = set(conn)
    deliv = set()
    dq = deque(conn)
    while dq:
        u = dq.popleft()
        for q in g["edges"].get(u, ()):
            if q != G.CORE and q in reach and q not in deliv and g["nodes"].get(q) in G.BELTS:
                deliv.add(q)
                dq.append(q)
    entries = [p for p in deliv if G.CORE in g["edges"].get(p, ())]
    wsum = 0
    worst = 0
    spof = set()
    for t in deliv:
        rr = G._reach_core(g, removed=t)
        lost = [p for p in cset if p not in rr]
        wsum += len(lost)
        worst = max(worst, len(lost))
        spof.update(lost)
    conv = [p for p in deliv if g["nodes"][p] == "conveyor"]
    twin = 0
    for p in conv:
        d = st.bld[p]["dir"]
        for dx, dy in PERP.get(d, ()):
            q = (p[0] + dx, p[1] + dy)
            b = st.bld.get(q)
            if q in deliv and b and b["kind"] == "conveyor" and b["dir"] == d:
                twin += 1
                break
    open8 = 0
    line_bar = spk_line = 0
    for p in deliv:
        hb = hs = False
        for dx, dy in N8:
            q = (p[0] + dx, p[1] + dy)
            if not st.walkable(*q):
                continue
            b = st.bld.get(q)
            if b is None:
                open8 += 1
            elif b["team"] == X and b["kind"] == "barrier":
                hb = True
            elif b["team"] == X and b["kind"] == "spike":
                hs = True
        line_bar += hb
        spk_line += hs
    nd = len(deliv) or 1
    bars = [(e["x"], e["y"]) for e in st.ents if e["team"] == X and e["kind"] == "barrier"]
    linef = deliv | cset
    bar_line = sum(1 for b in bars if any((b[0] + dx, b[1] + dy) in linef for dx, dy in N8))
    ecore = st.core_tiles(G.other(X))
    bar_ecore = sum(1 for b in bars if cheb_fp(b, ecore) <= 3)
    return {"conn": len(conn), "harv": len(harv), "entries": len(entries), "deliv": len(deliv), "worst": worst,
            "mean_cut": round(wsum / nd, 2) if deliv else 0, "spof": len(spof),
            "twin": round(twin / len(conv), 2) if conv else None,
            "split": sum(1 for p in deliv if g["nodes"][p] == "splitter"),
            "open8": round(open8 / nd, 2) if deliv else None,
            "bar_n": len(bars), "bar_line": bar_line, "bar_ecore": bar_ecore,
            "line_bar": round(line_bar / nd, 2) if deliv else None, "spk_line": round(spk_line / nd, 2) if deliv else None}


def conn_only(st, X):
    g = G.flow_graph(st, X)
    reach = G._reach_core(g)
    return sum(1 for p, k in g["nodes"].items() if k == "harvester" and p in reach)


def one(job):
    path, sides, meta = job
    try:
        out = []
        series = {X: [] for X in sides}
        snaps = {X: {} for X in sides}
        for st in G.iter_states(path):
            r = st.r
            for X in sides:
                if r % 10 == 0:
                    series[X].append(conn_only(st, X))
                if r in CHK:
                    snaps[X][r] = shape(st, X)
        d = G.decode(path, with_entities=True)
        T = d["result"]["turns"]
        L = d["lifetimes"]
        for X in sides:
            kills = []
            mine = [l for l in L if l["team"] == X and l["kind"] in G.BELTS]
            born_at = {}
            for l in mine:
                born_at.setdefault((l["x"], l["y"]), []).append(l["born"])
            for l in mine:
                if l["died"] is not None and l["died"] < T - 1 and l["hp_last"] <= 0:
                    nxt = [b for b in born_at[(l["x"], l["y"])] if b >= l["died"]]
                    kills.append([l["died"], l["x"], l["y"], (min(nxt) - l["died"]) if nxt else None])
            s = series[X]
            drops = []
            i = 1
            while i < len(s):
                if s[i] <= s[i - 1] - 2:
                    lvl = s[i - 1]
                    j = i
                    while j < len(s) and s[j] < lvl:
                        j += 1
                    drops.append([i * 10, lvl, s[i], (j - i) * 10 if j < len(s) else None])
                    i = j + 1
                else:
                    i += 1
            core = d["header"]["cores"]
            bars = sorted([l["born"], l["x"], l["y"], l["died"]] for l in L if l["team"] == X and l["kind"] == "barrier")
            out.append(dict(meta, side=X, turns=T, snaps=snaps[X], kills=kills, conn_series=s, drops=drops,
                            built=d["result"]["built"][X], bars=bars[:60],
                            tc=[d["rounds"][min(r, T - 1)][X]["titanium_collected"] for r in (100, 200, 300, 500, T - 1)],
                            core=[c["pos"] for c in core if c["team"] == X][0]))
        return out
    except Exception as e:  # noqa: BLE001
        return [dict(meta, error=repr(e))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    rows = json.load(open(os.path.join(HERE, "games.json")))
    ho = holdout.Holdout(ROOT)
    held_names = set()      # held-out (team name, map) pairs: any game with such a team on such a map is skipped
    for nm, s in json.load(open(os.path.join(ROOT, "ops/gauntlets.json")))["sets"].items():
        if holdout.HELD(nm):
            for e in s.get("entries", []):
                held_names.update((e["team"], m) for m in e.get("maps", []))
    extra = {}
    for dd in glob.glob("/tmp/claude-0/*/*/scratchpad/trunk_replays"):
        for f in os.listdir(dd):
            if os.path.getsize(os.path.join(dd, f)) > 0:
                extra[f] = os.path.join(dd, f)
    for r in rows:
        fn = "%s_game_%s.replay26" % (r["mid"], r["n"])
        if not r["path"] and fn in extra:
            r["path"] = extra[fn]
    jobs, cnt = [], {}
    for r in sorted(rows, key=lambda r: r["done"] or "", reverse=True):
        if not r["path"] or not os.path.exists(r["path"]):
            continue
        us = "A" if r["Aus"] else "B" if r["Bus"] else None
        name = {"A": r["A"], "B": r["B"]}
        if us:
            opp = "B" if us == "A" else "A"
            cat = ("us", name[opp], r["map"])
            sides = [us, opp]
        else:
            ws = [X for X in "AB" if name[X] in WIN]
            cat = ("other", "+".join(sorted(name[X] for X in ws)), r["map"])
            sides = ws
        if ho.why(r["mid"], r["map"], None) or r["mid"] in ho.matches:
            continue
        if any((n, r["map"]) in held_names for n in name.values()):
            continue
        if cnt.get(cat, 0) >= a.per:
            continue
        cnt[cat] = cnt.get(cat, 0) + 1
        win = (r["ws"] or "").upper()[:1] if r["ws"] else None
        meta = dict(mid=r["mid"][:8], n=r["n"], map=r["map"], done=r["done"], us=us, wc=r["wc"], ws=win,
                    names=name, ver={"A": r["Av"], "B": r["Bv"]})
        jobs.append((r["path"], sides, meta))
    fn = "48a73b2b-0239-4282-817c-55b81b19f58c_game_1.replay26"
    if fn in extra:
        jobs.append((extra[fn], ["A", "B"], dict(mid="48a73b2b", n=1, map="sognefjord", us=None, ws="A",
                                                  wc="core_destroyed", names={"A": "O(1)", "B": "Clankers"}, ver={},
                                                  done="2026-12-01")))
    print(len(jobs), "jobs", file=sys.stderr)
    with mp.Pool(a.jobs) as pool, open(os.path.join(HERE, "lines.jsonl"), "w") as f:
        for res in pool.imap_unordered(one, jobs, chunksize=1):
            for row in res:
                f.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
