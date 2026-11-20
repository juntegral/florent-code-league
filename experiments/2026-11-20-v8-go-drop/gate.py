#!/usr/bin/env python3
"""Why did v8 reach the strike stage GO in fewer server band games than v4d (submission 5)?

Reads band_rows.jsonl (written by experiments/2026-11-20-v8-local/links.py --set band --version 5 --version 8 --out ...;
every row there already passed tools/replay/holdout.py and graphfeat.refuse_holdout, so only non-held-out band games are
decoded here). For each decoded combat game it decodes our seat with tools/replay/decode.py and records the state the
PREP->GO gate of bots/v8/strike.py:77-100 (= bots/v4d/strike.py, the PREP branch is unchanged) depends on:
  stock = ammo // 2 + voltium   (strike.py:76)   gate: stock >= depart_volt = 60 (config.py:24)
  titanium                      gate: titanium + income * travel >= need_ti (strike.py:83); need_ti with guns=6 -> 4 sentinels
                                 at the current scale (strike.py:10-20); the scale is rebuilt from entity counts (doc:1395)
  builders                      gate: >= 2 candidates (strike.py:89)
Outputs one JSON row per game (gate.jsonl) and a summary (stdout).
Usage: python3 -I experiments/2026-11-20-v8-go-drop/gate.py"""
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or \
    "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays/"
SCALE = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
         "builder_bot": 20, "gunner": 20, "sentinel": 20}   # doc:1395 (+% per entity); the first builder is counted too (approx.)


def need_ti(scale_pct):
    s = scale_pct / 100.0
    return 1.1 * sum(int(30 * (s + 0.2 * k)) for k in range(4))


def game(row):
    path = os.path.join(SCR, "%s_game_%s.replay26" % (row["match_id"], row["game"]))
    D = decode.decode(path)
    me = row["seat"]
    first_stock = None
    first_ti = None
    max_stock = 0
    volt_coll = 0
    for rr in D["rounds"]:
        p = rr[me]
        stock = p["ammo"] // 2 + p["voltium"]
        max_stock = max(max_stock, stock)
        volt_coll = p["voltium_collected"]
        if first_stock is None and stock >= 60:
            first_stock = rr["r"]
        sc = 100 + sum(SCALE.get(k, 0) * v for k, v in p["kinds"].items())
        if first_ti is None and p["titanium"] >= need_ti(sc):
            first_ti = rr["r"]
    last = D["rounds"][-1][me]
    harv = max(rr[me]["kinds"].get("harvester", 0) for rr in D["rounds"])
    return {"first_stock60": first_stock, "first_ti_need": first_ti, "max_stock": max_stock,
            "voltium_collected": volt_coll, "ti_collected": last["titanium_collected"], "max_harvesters": harv,
            "builders_end": last["kinds"].get("builder_bot", 0)}


def main():
    rows = [json.loads(x) for x in open(os.path.join(HERE, "band_rows.jsonl")) if x.strip()]
    out = []
    for r in rows:
        if "go" not in r or r.get("mode") == "eco":
            continue
        g = dict(r)
        g.update(game(r))
        out.append(g)
    with open(os.path.join(HERE, "gate.jsonl"), "w") as fh:
        for g in out:
            fh.write(json.dumps(g, sort_keys=True) + "\n")
    for v in (5, 8):
        vs = [g for g in out if g["our_version"] == v]
        go = [g for g in vs if g["go"] is not None]
        nogo = [g for g in vs if g["go"] is None]
        print("v%d combat %d GO %d no-GO %d" % (v, len(vs), len(go), len(nogo)))
        # classify no-GO games by the first gate that was never passed
        cls = {}
        for g in nogo:
            if g["first_stock60"] is None:
                c = "stock<60 all game (max %s)" % ("0" if g["max_stock"] == 0 else ">0")
            elif g["first_ti_need"] is None:
                c = "stock ok, titanium never >= need_ti"
            else:
                c = "stock and titanium ok (other: travel/candidates/timing)"
            cls[c] = cls.get(c, 0) + 1
            g["cls"] = c
        for c in sorted(cls):
            print("   no-GO  %-55s %d" % (c, cls[c]))
        print("   voltium_collected: GO games median %s, no-GO games median %s; no-GO with voltium_collected==0: %d" % (
            statistics.median([g["voltium_collected"] for g in go]) if go else "-",
            statistics.median([g["voltium_collected"] for g in nogo]) if nogo else "-",
            sum(1 for g in nogo if g["voltium_collected"] == 0)))
        print("   GO games with voltium_collected==0: %d" % sum(1 for g in go if g["voltium_collected"] == 0))
        print("   no-GO turns median %s; GO round median %s" % (
            statistics.median([g["turns"] for g in nogo]) if nogo else "-",
            statistics.median([g["go"] for g in go]) if go else "-"))
    print()
    print("per game (opponent, map): v5 passes [seat GO/noGO turns voltium_collected won] | v8 pass")
    keys = sorted(set((g["opponent"], g["map"]) for g in out))
    for k in keys:
        def fmt(g):
            return "%s:%s t%d V%d %s" % (g["seat"], ("GO%d" % g["go"]) if g["go"] is not None else "--", g["turns"],
                                         g["voltium_collected"], "W" if g["won"] else "L")
        a = [fmt(g) for g in out if (g["opponent"], g["map"]) == k and g["our_version"] == 5]
        b = [fmt(g) for g in out if (g["opponent"], g["map"]) == k and g["our_version"] == 8]
        print("%-22s %-9s | %-75s | %s" % (k[0], k[1], "  ".join(a), "  ".join(b)))


if __name__ == "__main__":
    main()
