#!/usr/bin/env python3
"""Scene atlas, step 1: download one server game, decode it, keep a compact JSON, delete the replay.

Usage: python3 -I extract.py SEL_JSON OUT_DIR TMP_DIR [--jobs N]
SEL_JSON: list of scoreboard rows (ops/scoreboard_rows.jsonl rows; seat = OUR seat). Held-out games
(tools/replay/holdout.py) are skipped and never downloaded. Output OUT_DIR/<gid>.json (skipped if present).

Kept per game (numbers only, no raw replay):
  meta     gid, match_id, game, map, version, us, them, result_us, cond, turns, W, H, cores, winner
  ents     every entity except builder paths: [id, team, kind, born, died, x, y, dir, built_by_builder_id]
  bots     builder bots: id, team, born, died, moves [[r, x, y], ...] (every position change)
  ev       fire [r, team, kind, fx, fy, tx, ty]; attack [r, id, team, x, y, tx, ty]; heal [r, id, team, x, y, tx, ty];
           mine [r, mine_id, victim_id, x, y]; dmg [r, id, delta] (only entities that are not conveyors of the team
           that took them? no: all, but summed per (r, id))
  rnd      every 5 rounds + last: per team ti, ti_col, volt, volt_col, core_hp, units, buildings, builders, harv
  core_hp  [[r, hpA, hpB]] at each change
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
from holdout import Holdout  # noqa: E402


def fcode_bin():
    d = ROOT
    while True:
        p = os.path.join(d, ".venv", "bin", "fcode")
        if os.path.exists(p):
            return p
        if os.path.dirname(d) == d:
            return "fcode"
        d = os.path.dirname(d)


def compact(path, row):
    d = D.decode(path, with_entities=True)
    h = d["header"]
    us = row["seat"]
    them = "B" if us == "A" else "A"
    by = {}
    acts = {}
    for e in d["events"]:
        if e[1] == "build_action":
            acts.setdefault((e[6], e[7], e[3]), []).append((e[0], e[2]))
    ents, bots = [], []
    for l in d["lifetimes"]:
        if l["kind"] == "builder_bot":
            mv = l.get("path", [])
            bots.append({"id": l["id"], "t": l["team"], "b": l["born"], "d": l["died"], "x": l["x"], "y": l["y"],
                         "mv": mv})
        else:
            b = None
            for (r, bid) in acts.get((l["x"], l["y"], l["team"]), []):
                if r in (l["born"], l["born"] - 1):
                    b = bid
            ents.append([l["id"], l["team"], l["kind"], l["born"], l["died"], l["x"], l["y"], l["dir"], b])
    ev = {"fire": [], "attack": [], "heal": [], "mine": [], "dmg": []}
    dmg = {}
    for e in d["events"]:
        k = e[1]
        if k == "fire":
            ev["fire"].append([e[0], e[2], e[3], e[4], e[5], e[6], e[7]])
        elif k == "attack":
            ev["attack"].append([e[0], e[2], e[3], e[4], e[5], e[6], e[7]])
        elif k == "heal":
            ev["heal"].append([e[0], e[2], e[3], e[4], e[5], e[6], e[7]])
        elif k == "mine":
            ev["mine"].append([e[0], e[2], e[3], e[4], e[5]])
        elif k == "damage":
            dmg[(e[0], e[2])] = dmg.get((e[0], e[2]), 0) + e[7]
    ev["dmg"] = [[r, i, v] for (r, i), v in sorted(dmg.items())]
    rnd, chp, last = [], [], None
    R = d["rounds"]
    for row_ in R:
        r = row_["r"]
        hp = (row_["A"]["core_hp"], row_["B"]["core_hp"])
        if hp != last:
            chp.append([r, hp[0], hp[1]])
            last = hp
        if r % 5 == 0 or r == len(R) - 1:
            x = {"r": r}
            for t in "AB":
                q = row_[t]
                x[t] = [q["titanium"], q["titanium_collected"], q["voltium"], q["voltium_collected"], q["core_hp"],
                        q["units"], q["buildings"], q["kinds"].get("builder_bot", 0), q["kinds"].get("harvester", 0)]
            rnd.append(x)
    res = d["result"]
    meta = {"gid": row["gid"], "match_id": row["match_id"], "game": row["game"], "map": row["map"],
            "version": row.get("version"), "opp": row.get("opp"), "us": us, "them": them,
            "result_us": row.get("result"), "cond": row.get("cond"), "turns": res.get("turns"),
            "winner": res.get("winner"), "win_condition": res.get("win_condition"),
            "W": h["width"], "H": h["height"], "cores": {c["team"]: c["pos"] for c in h["cores"]}}
    return {"meta": meta, "rows": h["rows"], "ents": ents, "bots": bots, "ev": ev, "rnd": rnd, "core_hp": chp}


def one(fc, row, out_dir, tmp):
    o = os.path.join(out_dir, row["gid"] + ".json")
    if os.path.exists(o):
        return "skip"
    p = os.path.join(tmp, row["gid"] + ".replay26")
    try:
        subprocess.run([fc, "match", "replay", row["match_id"], "-g", str(row["game"]), "-o", p],
                       capture_output=True, text=True, timeout=240, check=True)
        c = compact(p, row)
        with open(o + ".tmp", "w") as f:
            json.dump(c, f, separators=(",", ":"))
        os.replace(o + ".tmp", o)
        return "ok"
    except Exception as ex:  # noqa: BLE001
        return "ERR %s %s" % (row["gid"], str(ex)[:120])
    finally:
        if os.path.exists(p):
            os.remove(p)


def main():
    sel = json.load(open(sys.argv[1]))
    out_dir, tmp = sys.argv[2], sys.argv[3]
    jobs = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 4
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(tmp, exist_ok=True)
    h = Holdout(ROOT)
    keep = []
    for r in sel:
        w = h.why(r["match_id"], r["map"], r.get("opp_id"))
        if w:
            print("HELD", r["gid"], w)
            continue
        keep.append(r)
    fc = fcode_bin()
    with ThreadPoolExecutor(jobs) as ex:
        for res in ex.map(lambda r: one(fc, r, out_dir, tmp), keep):
            if res != "ok" and res != "skip":
                print(res, flush=True)
    print("done", len(keep), "of", len(sel))


if __name__ == "__main__":
    main()
