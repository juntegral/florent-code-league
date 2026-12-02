"""Hardcode audit step 2: decode each indexed server replay once (tools/replay/decode.py, with entities) and keep a
compact per-game record (us = our seat; entities with birth / death / tile / builder path to r400; mine triggers with
owner / victim; builder attacks; Ti collected checkpoints). Replays are read, never copied.
Usage: python3 -I experiments/2026-12-02-hardcode-audit/extract.py INDEX.json OUTDIR"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402

idx = json.load(open(sys.argv[1]))
od = sys.argv[2]
os.makedirs(od, exist_ok=True)
for g in idx:
    out = os.path.join(od, g["gid"] + ".json")
    if os.path.exists(out) or not g["replay"]:
        continue
    d = decode(g["replay"], with_entities=True)
    us = g["seat"]
    core = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    ents = []
    byid = {}
    for e in d["lifetimes"]:
        row = {"id": e["id"], "t": e["team"], "k": e["kind"], "b": e["born"], "d": e["died"], "x": e["x"], "y": e["y"],
               "hm": e["hp_min"], "hx": e["max_hp"]}
        if e["kind"] == "builder_bot":
            row["p"] = [p for p in e.get("path", []) if p[0] <= 400]
        if e["kind"] == "conveyor" and e["born"] > 200:
            continue
        ents.append(row)
        byid[e["id"]] = e
    mines = []
    attacks = []
    for ev in d["events"]:
        if ev[1] == "mine":
            m = byid.get(ev[2], {})
            v = byid.get(ev[3], {})
            mines.append([ev[0], ev[4], ev[5], m.get("team"), v.get("team"), v.get("kind"), ev[3]])
        elif ev[1] == "attack":
            attacks.append([ev[0], ev[3], ev[4], ev[5], ev[6], ev[7]])
    ti = {}
    for r in (50, 100, 150, 200, 300, 500):
        if r < len(d["rounds"]):
            ti[r] = {t: d["rounds"][r][t]["titanium_collected"] for t in ("A", "B")}
    stock = [[r["r"], r[us]["titanium"]] for r in d["rounds"][:150]]
    rec = dict(g, us=us, core=core, winner=d["result"]["winner"], cond=d["result"]["win_condition"],
               turns=d["result"]["turns"], ents=ents, mines=mines, attacks=attacks, ti=ti, stock=stock)
    json.dump(rec, open(out, "w"))
print("done", len(os.listdir(od)))
