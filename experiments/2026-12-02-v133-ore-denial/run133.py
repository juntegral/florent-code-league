#!/usr/bin/env python3
"""Paired local games for v133 (docs/build-v133-ore-denial-2026-12-02.md): run122.py's game and counts (TF puppets with
the "lsd" launcher self-destruct fix, v122 puppets/ folder), plus the ore-denial numbers:
  deny      our DL throw.deny marks: {"build": n, "build_r": first round, "taken": n, "late": n}
  op_v      the opponent's voltium collected (end); op_ammo_shots = the opponent's gunner + sentinel shots
  op_vh     the opponent's voltium harvesters built (count, first round); our_bar_v = our barriers standing on V ore at r100
  core_min  our core's lowest HP; raider path tiles r10-r60 (first raider only) when --path
Usage: python3 -I run133.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep] [--path]
JOBS.txt as run122.py: `US OPP MAP SEAT SEED`, US a folder under SCRATCH/up."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf"))
import run122 as P  # noqa: E402

D = P.D
P.KEEP = True
P.R.PUPS.append("experiments/2026-12-01-v82-sognefjord/puppets")     # fable / o1 _sognefjord_B
KEEP = "--keep" in sys.argv
PATH = "--path" in sys.argv


def extra(rep, seat):
    d = D.decode(rep, with_entities=True)
    o = "B" if seat == "A" else "A"
    rows = d["header"]["rows"]
    out = {}
    last = d["rounds"][-1]
    out["op_v"] = last[o]["voltium_collected"]
    out["us_v"] = last[seat]["voltium_collected"]
    out["core_min"] = min(r[seat]["core_hp"] for r in d["rounds"])
    out["op_ammo_shots"] = sum(1 for e in d["events"] if e[1] == "fire" and e[2] == o and e[3] in ("gunner", "sentinel"))
    vh = sorted(l["born"] for l in d["lifetimes"] if l["team"] == o and l["kind"] == "harvester" and rows[l["y"]][l["x"]] == "4")
    out["op_vh"] = [len(vh), vh[0] if vh else None]
    out["our_bar_v"] = sum(1 for l in d["lifetimes"] if l["team"] == seat and l["kind"] == "barrier" and rows[l["y"]][l["x"]] == "4"
                           and l["born"] <= 100 and (l["died"] is None or l["died"] > 100))
    dn = {}
    for e in d["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat and "DL throw.deny" in e[5]:
            for k in ("build", "taken", "late", "skip"):
                c = e[5].count("DL throw.deny " + k)
                if c:
                    dn[k] = dn.get(k, 0) + c
                    dn.setdefault(k + "_r", e[0])
            for ln in e[5].split("\n"):
                if "DL throw.deny gate" in ln:
                    k = "gate_open" if " open at=" in ln else "gate_off"
                    dn[k] = dn.get(k, 0) + 1
    out["deny"] = dn
    if PATH:
        bl = [l for l in d["lifetimes"] if l["team"] == seat and l["kind"] == "builder_bot" and 8 <= l["born"] <= 20]
        if bl:
            l = bl[0]
            out["path"] = [p for p in l.get("path", []) if p[0] <= 60]
    return out


def play(job):
    S, (us, opp, m, seat, seed) = job
    d = P.play(job)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    try:
        d.update(extra(rep, seat))
    except Exception as ex:  # noqa: BLE001
        d["decode2"] = str(ex)[:80]
    if not KEEP:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


def main():
    S, jobs_f, out = sys.argv[1], sys.argv[2], sys.argv[3]
    par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else 1
    done = set()
    if os.path.exists(out):
        for line in open(out):
            o = json.loads(line)
            done.add((o["us"], o["opp"], o["map"], o["seat"], int(o["seed"])))
    jobs = []
    for line in open(jobs_f):
        f = line.split()
        if len(f) == 5:
            k = (f[0], f[1], f[2], f[3], int(f[4]))
            if k not in done:
                jobs.append((S, k))
    for j in jobs:
        if j[1][1].startswith("pup:"):
            P.R.pup_dir(S, j[1][1][4:])
    print("games", len(jobs), flush=True)
    with ThreadPoolExecutor(par) as ex, open(out, "a") as f:
        for d in ex.map(play, jobs):
            f.write(json.dumps(d) + "\n")
            f.flush()
            print(json.dumps({k: d.get(k) for k in ("us", "opp", "seat", "seed", "us_w", "cond", "turns", "us_ti", "op_ti",
                                                    "op_v", "op_ammo_shots", "op_vh", "our_bar_v", "core_min", "deny",
                                                    "tb", "tle", "pup_err", "fail", "path")}), flush=True)


if __name__ == "__main__":
    main()
