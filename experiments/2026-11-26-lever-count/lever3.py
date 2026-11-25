#!/usr/bin/env python3
"""Lever count 3 (count-first stage, no verdict): WHY are our harvesters not turning into delivered titanium?
Decodes (via tools/replay/graphfeat.py) every locally available replay of (a) us vs a top-10 team and (b) top-10 vs top-10
that lever3_select.py kept (holdout / verdict / sealed filters ran BEFORE any decode there; refuse_holdout is called
again here before each decode). Per game and per side, at rounds 50/100/150:
  graphfeat flow: harvesters, connected, connected_ti, connected_v, unconnected, leaks, n_chains, tiles_per_chain
  graphfeat threat/frontier: cut tiles, cut tiles under enemy spike reach, territory, share
  from the decoded states: builders alive, first harvester round, first titanium-ore harvester round
  from ops/features (decode output, 50-round curve): titanium collected at r
Reasons a harvester does not deliver titanium (exclusive, per harvester on that round):
  voltium     standing on a non-titanium ore tile (graphfeat counts connected_v = connected - connected_ti the same way)
  cut         titanium harvester, unconnected now, but it (same entity id) was connected at an earlier check (every 5 rounds)
  leak        titanium harvester, unconnected, never seen connected, and its forward reach touches a leaking tile
              (graphfeat leak = receiver that is a dead end or an enemy belt)
  isolated    titanium harvester, unconnected, no outgoing edge and no leak
  other       titanium harvester, unconnected, none of the above
Usage: python3 -I experiments/2026-11-26-lever-count/lever3.py   (reads lever3_selected.json, writes lever3_rows.jsonl)"""
import json
import os
import sys
from collections import deque
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402

ROUNDS = (50, 100, 150)
OUR = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]


def harvester_reasons(st, team, ever_conn):
    g = G.flow_graph(st, team)
    flow, conn = G.flow_features(st, team)
    cset = set(conn)
    out = {"voltium": 0, "cut": 0, "leak": 0, "isolated": 0, "other": 0}
    for p, k in g["nodes"].items():
        if k != "harvester" or p in cset:
            continue
        if st.env(*p) != G.ORE_TI:
            out["voltium"] += 1
            continue
        if st.bld[p]["id"] in ever_conn:
            out["cut"] += 1
            continue
        seen, dq, lk = {p}, deque([p]), False
        while dq:
            u = dq.popleft()
            if u in g["leaks"]:
                lk = True
            for q in g["edges"].get(u, ()):
                if q != G.CORE and q not in seen:
                    seen.add(q)
                    dq.append(q)
        if lk:
            out["leak"] += 1
        elif not g["edges"].get(p):
            out["isolated"] += 1
        else:
            out["other"] += 1
    # connected harvesters on non-titanium ore count as voltium too
    out["voltium"] += sum(1 for p in conn if st.env(*p) != G.ORE_TI)
    return out, flow


def process(sel):
    path, d = sel["path"], json.load(open(sel["feat"]))
    ids = {s: d["teams"][s]["team_id"] for s in ("A", "B")}
    for s in ("A", "B"):
        G.refuse_holdout(path, d["map"], ids[s])
    assert d["map"] not in {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}
    rows = {s: {"R": {}, "first_ti_harv": None} for s in ("A", "B")}
    ever = {"A": set(), "B": set()}
    last = max(ROUNDS)
    for st in G.iter_states(path):
        r = st.r
        for s in ("A", "B"):
            if rows[s]["first_ti_harv"] is None and any(
                    b["team"] == s and b["kind"] == "harvester" and st.env(x, y) == G.ORE_TI
                    for (x, y), b in st.bld.items()):
                rows[s]["first_ti_harv"] = r
        if r % 5 == 0 or r in ROUNDS:
            for s in ("A", "B"):
                _, conn = G.flow_features(st, s)
                ever[s].update(st.bld[p]["id"] for p in conn)
        if r in ROUNDS:
            for s in ("A", "B"):
                reasons, flow = harvester_reasons(st, s, ever_before(ever[s], st, s))
                f = G.features(st, s)
                col = [x for rr, x in d["features"][s]["collected_curve"] if rr <= r]
                rows[s]["R"][str(r)] = {
                    "harvesters": flow["harvesters"], "connected": flow["connected"], "connected_ti": flow["connected_ti"],
                    "connected_v": flow["connected_v"], "unconnected": flow["harvesters"] - flow["connected"],
                    "harvesters_with_leak": flow["harvesters_with_leak"], "belts_with_leak": flow["belts_with_leak"],
                    "n_chains": flow["n_chains"], "tiles_per_chain": flow["tiles_per_chain"],
                    "reasons": reasons, "cuts": f["cuts"]["count"],
                    "cuts_under_spike": f["threat"]["cuts_covered_by"]["spike"]["count"],
                    "cuts_covered": f["threat"]["cuts_covered"],
                    "terr_us": f["frontier"]["territory"]["us"], "terr_them": f["frontier"]["territory"]["them"],
                    "share": f["frontier"]["share"], "builders": len(st.bots[s]),
                    "collected": col[-1] if col else None}
        if r >= last:
            break
    out = []
    for s, o in (("A", "B"), ("B", "A")):
        out.append({"group": sel["group"], "match_id": sel["match_id"], "game": sel["game"], "map": d["map"],
                    "side": s, "team_id": ids[s], "opp_id": ids[o], "opp_name": d["teams"][o]["team_name"],
                    "is_us": ids[s] == OUR, "won": d["winner_side"] == s, "rounds": d["rounds"],
                    "first_harvester_round": d["features"][s].get("first_harvester_round"),
                    "first_ti_harvester_round": rows[s]["first_ti_harv"], "R": rows[s]["R"]})
    return out


def ever_before(ever_ids, st, s):
    """Ids connected at an earlier check and not connected now (computed from the current connected set)."""
    _, conn = G.flow_features(st, s)
    now = {st.bld[p]["id"] for p in conn}
    return ever_ids - now | set()


def safe(sel):
    try:
        return process(sel)
    except SystemExit as e:
        return {"error": "refuse_holdout: %s" % e, "sel": sel["match_id"]}
    except Exception as e:  # noqa: BLE001
        return {"error": "%s: %s" % (type(e).__name__, e), "sel": sel["match_id"], "game": sel["game"]}


def main():
    sels = json.load(open(os.path.join(HERE, "lever3_selected.json")))
    n_err = 0
    with Pool(4) as pool, open(os.path.join(HERE, "lever3_rows.jsonl"), "w") as fh:
        for res in pool.imap_unordered(safe, sels, chunksize=8):
            if isinstance(res, dict):
                n_err += 1
                print("error:", res)
                continue
            for row in res:
                fh.write(json.dumps(row, separators=(",", ":")) + "\n")
    print("games selected:", len(sels), "errors:", n_err)


if __name__ == "__main__":
    main()
