"""How late the copied race orders (bots/v15 race_sched, race.sched / race.alt in entries.MAPCFG) ran on the server:
for every game of a tempo_lag.py jsonl whose map and our core seat have an order, each scheduled build of the order
(('b', round, kind, x, y, dir), up to the seat's sched_cap) is matched to our first entity of that kind placed on that
tile at or after round 0; slip = placed round - scheduled round (None = never placed). Run with the venv python (the
order data imports fcode):

  .venv/bin/python -I experiments/2026-12-02-tempo-lag/sched_slip.py IN.jsonl [OUT.json]

The orders are read from the current bots/v15 (= server v110); the games are server v100-v108, whose orders are the same
files (race_sched_*.py unchanged since v104 by git log) except where noted in the report."""
import glob
import json
import os
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import entries  # noqa: E402
import race_sched as rs  # noqa: E402


def seat_of(mp, cx, cy):
    c = dict(entries.V75)
    c.update(entries.MAPCFG.get(mp, {}))
    c.update(entries.MAPCFG.get("%s@%d,%d" % (mp, cx, cy), {}))
    name = c.get("race.sched")
    if not name and not c.get("race.alt"):
        return None, c
    cfg = {"race": {"alt": c.get("race.alt"), "sched_cap": c.get("race.sched_cap", 0),
                    "sched_hold": c.get("race.sched_hold", 0)}, "end": {"dump": True}}
    seat = rs.seat_for_cfg(cfg, name or mp, cx, cy)
    if seat is None:
        return None, c
    cap = (seat.get("race") or {}).get("sched_cap", c.get("race.sched_cap", 0))
    hold = (seat.get("race") or {}).get("sched_hold", c.get("race.sched_hold", 0))
    return {"seat": seat, "cap": cap, "hold": hold, "alt": c.get("race.alt")}, c


def main():
    G = [json.loads(ln) for ln in open(sys.argv[1])]
    files = {os.path.basename(p)[:-9]: p for p in glob.glob("/tmp/claude-0/**/*_game_*.replay26", recursive=True)}
    rows = []
    for g in G:
        us = g["us"]
        cx, cy = g["cores"][us]
        info, _ = seat_of(g["map"], cx, cy)
        if info is None:
            rows.append({"gid": g["gid"], "map": g["map"], "opp": g["opp"], "race": False})
            continue
        d = decode.decode(files[g["gid"]], with_entities=True)
        placed = defaultdict(list)
        for x in d["lifetimes"]:
            if x["team"] == us:
                placed[(x["kind"], x["x"], x["y"])].append(x["born"])
        cap = info["cap"] or 10 ** 6
        sl = []
        for k, ops in info["seat"]["ops"].items():
            for a in ops:
                if a[0] != "b" or a[1] > cap:
                    continue
                kind = a[2]
                got = min(placed.get((kind, a[3], a[4]), []), default=None)
                sl.append({"b": k, "r": a[1], "kind": kind, "x": a[3], "y": a[4],
                           "slip": (got - a[1]) if got is not None else None})
        rows.append({"gid": g["gid"], "map": g["map"], "opp": g["opp"], "race": True, "cap": info["cap"],
                     "hold": info["hold"], "builds": sl})
    if len(sys.argv) > 2:
        json.dump(rows, open(sys.argv[2], "w"))
    R = [r for r in rows if r["race"]]
    print("games %d, with a race order for our seat %d" % (len(rows), len(R)))
    for kind in ("harvester", "conveyor", "spike", None):
        v = [b["slip"] for r in R for b in r["builds"] if kind is None or b["kind"] == kind]
        got = sorted(x for x in v if x is not None)
        if not v:
            continue
        print("%-10s scheduled %4d  placed %4d (%d%%)  slip median %s  IQR %s-%s  >=2: %d%%  <=-1(early, another tile owner?): %d" % (
            kind or "all", len(v), len(got), round(100 * len(got) / len(v)),
            statistics.median(got) if got else "-", got[len(got) // 4] if got else "-",
            got[3 * len(got) // 4] if got else "-", round(100 * sum(1 for x in got if x >= 2) / max(1, len(got))),
            sum(1 for x in got if x < 0)))
    by = defaultdict(list)
    for r in R:
        by[r["map"]].extend(b["slip"] for b in r["builds"] if b["kind"] == "harvester")
    for m, v in sorted(by.items()):
        got = sorted(x for x in v if x is not None)
        print("  %-11s harvesters scheduled %3d placed %3d slip median %s" % (
            m, len(v), len(got), statistics.median(got) if got else "-"))


if __name__ == "__main__":
    main()
