#!/usr/bin/env python3
"""Paired local games for v136 (docs/build-v136-core-apron-2026-12-02.md): one fcode game and ONE decode of its replay
(the lean play of experiments/2026-12-02-v129-tjorn-choke/run129.py), with the v136 numbers per game.
  python3 -I run136.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run122)
US: a folder under SCRATCH/up. OPP: rusht|cutt|spiker|sentry (SCRATCH/arch), mirror (SCRATCH/up/mirror, else
SCRATCH/up/v75), or pup:<slug>. Puppets are looked up in this folder's puppets/ first (v128's dovre A Fable puppets,
copied from the v128 WIP branch commit 602eb10 with its pup_main128.py as pup_main128c.py: "patient"), then v129's
(pup_main129.py: lsd + mineaware + spikeaware), then the older folders (pup_main126 / 126g, as run129). All are built on
SCRATCH/up/v75 (the base bot as real_main; keep it the base for every arm).
Fields: us_w cond turns us_ti op_ti tb tle pup_err, and "v136":
  esen  [enemy sentinels born within Chebyshev 4 of my core block, first such round]
  ebar  [enemy barriers born within Chebyshev 2 of my core block, first such round]
  hit   first round my core HP < max; hp340 my core HP at r340 (or the last round)
  apron [my barriers / spikes / sentinels born within Chebyshev 3 of my core block]
  mk    DL core.apron / spike.duel / spike.trap / core.unbar marks: count and first round per method."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-02-v129-tjorn-choke"))
import run129  # noqa: E402

run122 = run129.run122
_R = run129._R
KEEP = "--keep" in sys.argv
MKS = ("core.apron", "spike.duel", "spike.trap", "core.unbar")
for _d in ("experiments/2026-12-01-v116-ti-hoard/puppets", "experiments/2026-12-01-v117-zone-guard-rollout/puppets",
           "experiments/2026-12-01-v121-samso-a-tf-stop/puppets", "experiments/2026-12-01-v125-hallands-b-opening/puppets"):
    _R.PUPS.append(_d)
_R.PUPS.insert(0, "experiments/2026-12-02-v136-core-apron/puppets")


def _pd(S, slug):
    import gzip
    import shutil
    dst = os.path.join(S, "pup136", slug)
    if os.path.exists(os.path.join(dst, "pup_cfg.json")):
        return dst
    for d in _R.PUPS:
        p = os.path.join(ROOT, d, slug + ".json.gz")
        if not os.path.exists(p):
            continue
        sc = json.loads(gzip.open(p).read())
        if "patient" in sc:
            run129._build(sc, os.path.join(S, "up", "v75"), dst, False)
            shutil.copy(os.path.join(HERE, "pup_main128c.py"), os.path.join(dst, "main.py"))
            cfg = json.load(open(os.path.join(dst, "pup_cfg.json")))
            cfg["script"]["patient"] = sc["patient"]
            json.dump(cfg, open(os.path.join(dst, "pup_cfg.json"), "w"), separators=(",", ":"))
        else:
            run129._build(sc, os.path.join(S, "up", "v75"), dst, d.endswith("2026-12-02-v129-tjorn-choke/puppets"))
        break
    return dst


_R.pup_dir = _pd


def cheb(M, x, y):
    dx = max(M[0] - x, x - M[0] - 1, 0)
    dy = max(M[1] - y, y - M[1] - 1, 0)
    return max(dx, dy)


def play(job):
    S, (us, opp, m, seat, seed) = job
    usdir = os.path.join(S, "up", us)
    if opp.startswith("pup:"):
        od = _R.pup_dir(S, opp[4:])
    elif opp == "mirror":
        od = os.path.join(S, "up", "mirror") if os.path.isdir(os.path.join(S, "up", "mirror")) else os.path.join(S, "up", "v75")
    else:
        od = os.path.join(S, "arch", opp)
    a, b = (usdir, od) if seat == "A" else (od, usdir)
    rep = os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))
    os.makedirs(os.path.dirname(rep), exist_ok=True)
    p = subprocess.run([_R.FCODE, "run", a, b, os.path.join(_R.MAPS, m + ".map26"), "--seed", str(seed), "--tle", "10",
                        "--json", "--replay", rep], capture_output=True, text=True, timeout=3600)
    d = {"us": us, "opp": opp, "map": m, "seat": seat, "seed": seed}
    try:
        res = json.loads(p.stdout)
    except ValueError:
        d.update({"fail": True, "out": (p.stdout + p.stderr)[-300:]})
        return d
    o = "B" if seat == "A" else "A"
    d.update({"us_w": res.get("winner") == seat, "cond": res.get("win_condition"), "turns": res.get("turns"),
              "us_ti": res.get(seat.lower() + "_titanium_collected"), "op_ti": res.get(o.lower() + "_titanium_collected"),
              "tb": p.stderr.count("Traceback")})
    v = {}
    mk = {}
    tle = pe = 0
    try:
        dd = run122.D.decode(rep, with_entities=True)
        for e in dd["events"]:
            if e[1] == "tle" and e[3] == seat:
                tle += 1
            elif e[1] in ("stdout", "stdout_error"):
                if e[3] != seat:
                    pe += e[5].count("pup err")
                    continue
                d["tb"] += e[5].count("Traceback") + e[5].count("V3ERR")
                for ln in e[5].splitlines():
                    f = ln.split()
                    if len(f) >= 3 and f[0] == "DL" and f[1] in MKS:
                        k = f[1] + " " + f[2]
                        mk[k] = mk.get(k, 0) + 1
                        mk.setdefault(k + "_r", e[0])
        M = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}[seat]
        sen, bar, ap = [], [], {"barrier": 0, "spike": 0, "sentinel": 0}
        for l in dd["lifetimes"]:
            c = cheb(M, l["x"], l["y"])
            if l["team"] == o and l["kind"] == "sentinel" and c <= 4:
                sen.append(l["born"])
            if l["team"] == o and l["kind"] == "barrier" and c <= 2:
                bar.append(l["born"])
            if l["team"] == seat and l["kind"] in ap and c <= 3 and l["born"] > 0:
                ap[l["kind"]] += 1
        v["esen"] = [len(sen), min(sen) if sen else None]
        v["ebar"] = [len(bar), min(bar) if bar else None]
        v["apron"] = [ap["barrier"], ap["spike"], ap["sentinel"]]
        hit = None
        for r, rr in enumerate(dd["rounds"]):
            hp = rr[seat].get("core_hp")
            if hp is not None and hp < 500:
                hit = r
                break
        v["hit"] = hit
        T = len(dd["rounds"])
        v["hp340"] = dd["rounds"][min(340, T - 1)][seat].get("core_hp")
    except Exception as ex:  # noqa: BLE001
        v["err"] = str(ex)[:80]
    v["mk"] = mk
    d["v136"] = v
    d["tle"] = tle
    d["pup_err"] = pe
    if not KEEP:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


run122.play = play

if __name__ == "__main__":
    run122.main()
