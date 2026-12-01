"""Per server tjorn game v55-v60 vs the top teams (decoded replays in DECDIR, tools/replay/decode.py --entities): our and
their titanium collected by r100 / r200, the first titanium harvester round on each side (Ti ore tiles of the map),
the first round each side harvests a top-row ore (y <= 1), and how the game ended.
  python3 -I experiments/2026-11-30-v80-tjorn/table.py DECDIR"""
import json, os, sys
DEC = sys.argv[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
rows = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "scoreboard_rows.jsonl"))]
sel = sorted((r for r in rows if r.get("map") == "tjorn" and (r.get("version") or 0) >= 55), key=lambda r: (r["seat"], r["opp"]))
print("| seat | opp | v | result | Ti r100 us/them | Ti r200 us/them | 1st Ti harv us/them | 1st top-ore harv us/them | their military near our core first r | end |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in sel:
    d = json.load(open(os.path.join(DEC, r["gid"] + ".json")))
    tiles = d["header"]["rows"]
    ti = {(x, y) for y, row in enumerate(tiles) for x, c in enumerate(row) if c == "2"}
    us = r["seat"]; th = "B" if us == "A" else "A"
    R = d["rounds"]

    def tc(t, i):
        return R[min(i, len(R) - 1)][t]["titanium_collected"]

    def first(t, cond):
        b = [e["born"] for e in d["lifetimes"] if e["team"] == t and e["kind"] == "harvester" and cond(e)]
        return min(b) if b else "-"
    core = {c["team"]: c["pos"] for c in d["header"]["cores"]}[us]
    mil = [e["born"] for e in d["lifetimes"] if e["team"] == th and e["kind"] in ("sentinel", "gunner", "spike")
           and max(abs(e["x"] - core[0] - 0.5), abs(e["y"] - core[1] - 0.5)) <= 7]
    res = d["result"]
    end = "%s r%d" % ("core" if res["win_condition"] == "core_destroyed" else "Ti", res["turns"])
    print("| %s | %s | v%d | %s | %d/%d | %d/%d | %s/%s | %s/%s | %s | %s |" % (
        us, r["opp"], r["version"], "W" if r["result"] else "L", tc(us, 100), tc(th, 100), tc(us, 200), tc(th, 200),
        first(us, lambda e: (e["x"], e["y"]) in ti), first(th, lambda e: (e["x"], e["y"]) in ti),
        first(us, lambda e: (e["x"], e["y"]) in ti and e["y"] <= 1), first(th, lambda e: (e["x"], e["y"]) in ti and e["y"] <= 1),
        min(mil) if mil else "-", end))
