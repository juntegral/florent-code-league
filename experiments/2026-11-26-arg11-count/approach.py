#!/usr/bin/env python3
"""arg11 count, part d (what the top teams do near their harvesters), second pass over the same games as spike_count.py
(same selection and the same refuse_holdout guard before each decode; Game class of spike_count.py).

Per defending side S against E (rounds 0..RMAX = 300, state after round r):
  mines of S: placement round, Chebyshev to the nearest S harvester alive then and to S's core; triggered mines (decode
    'mine' event: mine id, victim id): the victim's team, kind, the round, the victim's Chebyshev to the nearest S harvester
    and S belt alive then, and how many E spikes that victim had placed before (spikes it built, builder_build events);
  approach funnel: for each pair (E builder, S harvester alive), the first round the builder is at Chebyshev <= 2 of the
    harvester; what happens in the next 20 rounds (first event wins): that builder places a spike at Chebyshev 1 of that
    harvester ('spiked'), the builder dies (cause by the losstag rule: mine / spike / turret / ...), the harvester dies
    otherwise, or none ('left'). Mines are hidden from the enemy (docs/florent-docs.md:1272-1276; R-MIN-01 says a
    builder can tell a mine tile by can_build_barrier False, so whether a bot avoids them is the bot's choice).
  placing stand: for the killer-like spikes (E spikes at Chebyshev 1 of an S harvester), the placing builder's stand
    Chebyshev to that harvester, and whether the stand was in that harvester's ring.
Usage: python3 -I experiments/2026-11-26-arg11-count/approach.py   -> approach_rows.jsonl.gz"""
import gzip
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spike_count as SC  # noqa: E402

G = SC.G
cheb = SC.cheb
other = SC.other
WIN = 20


def side(g, S):
    E = other(S)
    R = g.R
    core = g.core[S]

    def core_d(p):
        return min(cheb(p, q) for q in core) if core else None
    harvS = [l for l in g.life if l["team"] == S and l["kind"] == "harvester" and l["born"] <= R]
    beltsS = [l for l in g.life if l["team"] == S and l["kind"] in SC.BELTS and l["born"] <= R]

    def near(lst, p, r):
        d = [cheb(p, (l["x"], l["y"])) for l in lst if g.alive(l, r)]
        return min(d) if d else None
    mines = [l for l in g.life if l["team"] == S and l["kind"] == "mine" and l["born"] <= R]
    spikes_by_builder = {}
    for (r, x, y), lst in g.build_at.items():
        for (bid, t, bx, by) in lst:
            b = g.bld((x, y), r)
            if t == E and b is not None and b["kind"] == "spike" and b["born"] == r:
                spikes_by_builder.setdefault(bid, []).append(r)
    mrows = []
    trig = {}
    for e in g.ev:
        if e[1] == "mine" and e[0] <= R:
            trig[e[2]] = (e[0], e[3])
    for m in mines:
        p = (m["x"], m["y"])
        row = {"born": m["born"], "h_d": near(harvS, p, m["born"]), "core_d": core_d(p)}
        if m["id"] in trig:
            r, vid = trig[m["id"]]
            v = g.byid.get(vid)
            row["trig"] = r
            if v is not None:
                vp = g.bpos.get(vid, {}).get(r - 1) or (v["x"], v["y"])
                row["victim_team"] = v["team"]
                row["victim_kind"] = v["kind"]
                row["victim_h_d"] = near(harvS, p, r)
                row["victim_belt_d"] = near(beltsS, p, r)
                row["victim_spikes_before"] = sum(1 for rr in spikes_by_builder.get(vid, ()) if rr < r)
                row["victim_born"] = v["born"]
        mrows.append(row)
    # approach funnel
    arows = []
    for eb in g.bots[E]:
        pos = g.bpos.get(eb["id"], {})
        for h in harvS:
            hp = (h["x"], h["y"])
            r0 = None
            for r in range(max(eb["born"], h["born"]), R + 1):
                if not g.alive(h, r):
                    if h["died"] is not None and r >= h["died"]:
                        break
                    continue
                q = pos.get(r)
                if q is not None and cheb(q, hp) <= 2:
                    r0 = r
                    break
            if r0 is None:
                continue
            out = "left"
            at = None
            for r in range(r0, min(R, r0 + WIN) + 1):
                sp = [rr for rr in spikes_by_builder.get(eb["id"], ()) if rr == r]
                if sp and any(cheb((x, y), hp) == 1 for (rr, x, y), lst in g.build_at.items() if rr == r
                              for (bid, t, _, _) in lst if bid == eb["id"]):
                    out, at = "spiked", r
                    break
                if eb["died"] is not None and eb["died"] == r:
                    q = pos.get(r - 1) or (eb["x"], eb["y"])
                    out, at = "died:" + g.cause(r, eb["id"], E, q[0], q[1]), r
                    break
                if h["died"] is not None and h["died"] == r:
                    out, at = "h_died", r
                    break
            arows.append({"r0": r0, "h_core_d": core_d(hp), "out": out, "dt": (at - r0) if at is not None else None,
                          "mines_near_h": sum(1 for m in mines if g.alive(m, r0) and cheb((m["x"], m["y"]), hp) <= 2),
                          "eb_spikes_before": sum(1 for rr in spikes_by_builder.get(eb["id"], ()) if rr < r0)})
    # placing stands of spikes at Chebyshev 1 of a harvester
    stands = []
    for (r, x, y), lst in g.build_at.items():
        if r > R:
            continue
        b = g.bld((x, y), r)
        if b is None or b["kind"] != "spike" or b["team"] != E or b["born"] != r:
            continue
        hs = [h for h in harvS if g.alive(h, r) and cheb((h["x"], h["y"]), (x, y)) == 1]
        if not hs:
            continue
        for (bid, t, bx, by) in lst:
            if t != E:
                continue
            d = min(cheb((bx, by), (h["x"], h["y"])) for h in hs)
            stands.append({"r": r, "stand_h_d": d, "stand_free": g.bld((bx, by), r - 1) is None})
            break
    return {"mines": mrows, "approach": arows, "stands": stands}


def process(sel):
    path = sel["path"]
    assert sel["map"] not in SC.FORBID
    for s in ("A", "B"):
        G.refuse_holdout(path, sel["map"], sel["ids"][s])
    g = SC.Game(path)
    out = []
    for S in sel["defenders"]:
        out.append(dict({k: sel[k] for k in ("group", "window", "match_id", "game", "map")}, side=S,
                        is_us=sel["ids"][S] == SC.OUR, team_id=sel["ids"][S], opp_name=sel["names"][other(S)],
                        version=sel["versions"][S], rounds=g.N, **side(g, S)))
    return out


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse: %s" % e, "sel": sel["match_id"]}
    except Exception as e:  # noqa: BLE001
        import traceback
        return {"error": "%s: %s %s" % (type(e).__name__, e, traceback.format_exc()[-400:]), "sel": sel["match_id"]}


def main():
    sels = SC.selections()
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if lim:
        sels = sels[:lim]
    n_err = n_rows = 0
    with Pool(2) as pool, gzip.open(os.path.join(HERE, "approach_rows.jsonl.gz"), "wt") as fh:
        for res in pool.imap_unordered(safe, sels, chunksize=4):
            if isinstance(res, dict):
                n_err += 1
                print("error:", res)
                continue
            for row in res:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
                n_rows += 1
    print("games:", len(sels), "rows:", n_rows, "errors:", n_err)
    print("EXIT 1" if n_err else "EXIT 0")


if __name__ == "__main__":
    main()
