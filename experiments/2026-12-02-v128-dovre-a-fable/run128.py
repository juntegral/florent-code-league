#!/usr/bin/env python3
"""Paired local games for v128 (docs/build-v128-dovre-a-fable-2026-12-02.md): run122.py's game and counts with the puppet
build fixed to pass the v108 "mineaware" and v121 "spikeaware" flags on to the puppet (run122 / run126 left them out of
pup_cfg.json). Puppet main: this folder's pup_main128.py for a script with "patient" (v128 puppets), else v126 pup_main126.py (own mines walkable, launcher self-destruct "lsd") for a script with
"lsd", else pup_main126g.py (own mines walkable + spikeaware). Built under SCRATCH/pup128.
  python3 -I run128.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run122)
Extra fields: esen = [enemy sentinels built within Chebyshev 4 of our core block, first such round], hit = our core's
first damaged round, mk128 = v128 marks (DL home.guard ... / DL land.intercept ...) with first rounds."""
import gzip
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-12-01-v122-sognefjord-tf"))
import run122  # noqa: E402

_R = run122.R
for _d in ("experiments/2026-12-01-v120-dovre-b-ore/puppets", "experiments/2026-12-01-v117-zone-guard-rollout/puppets",
           "experiments/2026-12-01-v123-tjorn-fable/puppets",
           "experiments/2026-12-01-v124-clankers-crossing/puppets", "experiments/2026-12-02-v128-dovre-a-fable/puppets"):
    _R.PUPS.insert(0, _d)
V126 = os.path.join(ROOT, "experiments", "2026-12-01-v126-fano-rush")
KEEP = "--keep" in sys.argv


def _build(sc, basedir, dst):
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    pm = os.path.join(HERE, "pup_main128.py") if "patient" in sc else \
        os.path.join(V126, "pup_main126.py" if "lsd" in sc else "pup_main126g.py")
    shutil.copy(pm, os.path.join(dst, "main.py"))
    w, h, rows, _ = _R.board(_R.mapcodec.read(os.path.join(_R.MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware", "spikeaware", "patient")
            if k in sc}
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


def _pd(S, slug):
    dst = os.path.join(S, "pup128", slug)
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        for d in _R.PUPS:
            p = os.path.join(ROOT, d, slug + ".json.gz")
            if os.path.exists(p):
                _build(json.loads(gzip.open(p).read()), os.path.join(S, "up", "v75"), dst)
                break
    return dst


_R.pup_dir = _pd
_inner = run122.play


def _rep(S, us, opp, m, seat, seed):
    return os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))


def extra(rep, seat):
    d = {}
    dd = _R.D.decode(rep, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}
    M = cores[seat]
    o = "B" if seat == "A" else "A"
    sen = []
    for l in dd["lifetimes"]:
        if l["team"] == o and l["kind"] == "sentinel":
            dx = max(M[0] - l["x"], l["x"] - M[0] - 1, 0)
            dy = max(M[1] - l["y"], l["y"] - M[1] - 1, 0)
            if max(dx, dy) <= 4:
                sen.append(l["born"])
    d["esen"] = [len(sen), min(sen) if sen else None]
    hit = None
    for r, rr in enumerate(dd["rounds"]):
        hp = rr[seat].get("core_hp")
        if hp is not None and hp < 500:
            hit = r
            break
    d["hit"] = hit
    T = len(dd["rounds"])
    d["hp340"] = dd["rounds"][min(340, T - 1)][seat].get("core_hp")
    d["ekill340"] = sum(1 for l in dd["lifetimes"] if l["team"] == o and l["kind"] == "builder_bot" and
                        l["died"] is not None and 150 <= l["died"] <= 340)
    mk = {}
    for e in dd["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for k in ("home.guard", "land.intercept"):
                for sub in ("arm", "spike", "go", "spawn", "stay", "back", "see"):
                    c = e[5].count("DL %s %s" % (k, sub))
                    if c:
                        mk[k + " " + sub] = mk.get(k + " " + sub, 0) + c
                        mk.setdefault(k + " " + sub + "_r", e[0])
    d["mk128"] = mk
    return d


def play(job):
    S, (us, opp, m, seat, seed) = job
    d = _inner(job)            # run122.KEEP is True here: the replay stays for extra()
    rep = _rep(S, us, opp, m, seat, seed)
    if not d.get("fail") and os.path.exists(rep):
        try:
            d.update(extra(rep, seat))
        except Exception as ex:  # noqa: BLE001
            d["dec128"] = str(ex)[:80]
    if not KEEP:
        try:
            os.remove(rep)
        except OSError:
            pass
    return d


if __name__ == "__main__":
    run122.KEEP = True
    run122.play = play
    run122.main()
