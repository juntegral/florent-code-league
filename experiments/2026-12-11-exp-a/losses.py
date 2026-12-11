#!/usr/bin/env python3
"""Loss kinds of a local run (tools/fastrun rows + kept replays named <key[:16]>.replay26).

  python3 -I experiments/2026-12-11-exp-a/losses.py RES.jsonl REPDIR [--rows OUT.jsonl]

Per lost game: win condition; shots at our core footprint by enemy kind; enemy sentinels placed, how many of them
shot our core, how many of those we killed; first sentinel shot at our core; our core heals; rounds from first sentinel
shot to death. Prints counts by kind (core killed by sentinel = >= 50 % of the enemy shots at our core were sentinel
shots) and per-game rows."""
import argparse
import glob
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402


def find_replay(rep, key):
    """<key[:16]>.replay26 (warm workers) or cli-<key[:16]>-<n>.replay26 (tools/fastrun play_cli)."""
    p = os.path.join(rep, key[:16] + ".replay26")
    if os.path.exists(p):
        return p
    g = sorted(glob.glob(os.path.join(rep, "cli-%s-*.replay26" % key[:16])))
    return g[-1] if g else None


def analyse(path, us):
    D = decode.decode(path, True)
    core = [c for c in D["header"]["cores"] if c["team"] == us][0]
    cx, cy = core["pos"]
    foot = {(cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    shots = Counter()
    sent_pos = {}
    shooters = set()
    first = None
    heals = 0
    for ev in D["events"]:
        k = ev[1]
        if k == "place" and ev[4] == "sentinel" and ev[3] != us:
            sent_pos[ev[2]] = (ev[0], ev[5], ev[6])
        elif k == "fire" and ev[2] != us and (ev[6], ev[7]) in foot:
            shots[ev[3]] += 1
            if ev[3] == "sentinel":
                shooters.add((ev[4], ev[5]))
                first = ev[0] if first is None else first
        elif k == "heal" and ev[3] == us and (ev[6], ev[7]) in foot:
            heals += 1
    killed = 0
    for life in D.get("lifetimes", []) or []:
        pass
    removed = {(ev[5], ev[6]) for ev in D["events"] if ev[1] == "remove" and ev[4] == "sentinel" and ev[3] != us}
    killed = len([p for p in shooters if p in removed])
    res = D["result"]
    tot = sum(shots.values())
    return {"cond": res["win_condition"], "turns": res["turns"], "shots": dict(shots),
            "sent_share": (shots["sentinel"] / tot) if tot else 0.0, "enemy_sentinels": len(sent_pos),
            "core_shooters": len(shooters), "shooters_removed": killed, "first_sent_shot": first,
            "core_heals": heals}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("res")
    ap.add_argument("rep")
    ap.add_argument("--rows")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(a.res)]
    kinds = Counter()
    out = []
    n = w = 0
    for r in rows:
        if r.get("fail"):
            kinds["fail"] += 1
            continue
        n += 1
        if r["winner"] == r["seat"]:
            w += 1
            continue
        p = find_replay(a.rep, r["key"])
        if p is None:
            kinds["no_replay"] += 1
            continue
        x = analyse(p, r["seat"])
        x.update({"map": r["map"], "seat": r["seat"]})
        if x["cond"] == "core_destroyed":
            k = "core_sentinel" if x["sent_share"] >= 0.5 else "core_other"
        else:
            k = x["cond"]
        x["kind"] = k
        kinds[k] += 1
        out.append(x)
    print("games %d wins %d losses %d" % (n, w, n - w))
    for k, c in kinds.most_common():
        print("  %-20s %d" % (k, c))
    cs = [x for x in out if x["kind"] == "core_sentinel"]
    if cs:
        sh = sum(x["core_shooters"] for x in cs)
        print("core_sentinel: core-shooting enemy sentinels %d, removed %d (%.0f%%), heals/game %.1f, median sentinels %s"
              % (sh, sum(x["shooters_removed"] for x in cs), 100.0 * sum(x["shooters_removed"] for x in cs) / max(1, sh),
                 sum(x["core_heals"] for x in cs) / len(cs), sorted(x["enemy_sentinels"] for x in cs)[len(cs) // 2]))
        ttk = sorted(x["turns"] - x["first_sent_shot"] for x in cs if x["first_sent_shot"] is not None)
        print("  first sentinel shot -> core death, median %s rounds" % ttk[len(ttk) // 2])
    if a.rows:
        with open(a.rows, "w") as fh:
            for x in out:
                fh.write(json.dumps(x) + "\n")


if __name__ == "__main__":
    main()
