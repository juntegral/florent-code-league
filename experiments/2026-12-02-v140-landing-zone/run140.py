#!/usr/bin/env python3
"""Paired local games for v140 (docs/build-v140-landing-zone-2026-12-02.md): run122.py's game and counts, every puppet
built with this folder's pup_main140.py (= v128 pup_main128: v122 launcher self-destruct "lsd", v126 own mines walkable,
v108 "mineaware", v128 "patient"; + v121 "spikeaware"). The script keys mineaware / spikeaware / patient are passed on
to pup_cfg.json; a slug ending in "+ms" builds that script with mineaware and spikeaware forced on (the TF-faithful
variant: TF attacks hidden mines on its next step and never stands in a spike's reach).
Puppets are built under SCRATCH/pup140 on SCRATCH/up/v75.
  python3 -I run140.py SCRATCH JOBS.txt OUT.jsonl [--par N] [--keep]   (job lines: US OPP MAP SEAT SEED, as run122)
Extra fields: lz = the landed builder of the puppet's last early throw (r <= 12): [landing tile, landing round, died
round, died on a mine of ours]; esp = enemy spikes built within Chebyshev 6 of our core block by r150 [count, first
round]; esen = enemy sentinels / gunners within Chebyshev 6 of our core block by r300 [count, first round];
ti100 = our Ti collected at r100; mk140 = DL marks (land.intercept / side.spike / land.ring / lau.snatch / land.zone)."""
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
for _d in ("experiments/2026-11-30-v80-tjorn/puppets", "experiments/2026-12-01-v107-deny/puppets",
           "experiments/2026-12-01-v116-ti-hoard/puppets", "experiments/2026-12-01-v120-dovre-b-ore/puppets", "experiments/2026-12-01-v117-zone-guard-rollout/puppets",
           "experiments/2026-12-01-v126-fano-rush/puppets", "experiments/2026-12-01-v121-samso-a-tf-stop/puppets",
           "experiments/2026-12-01-v123-tjorn-fable/puppets", "experiments/2026-12-02-v130-side-spike/puppets",
           "experiments/2026-12-02-v133-ore-denial/puppets", "experiments/2026-12-02-v128-dovre-a-fable/puppets",
           "experiments/2026-12-02-v140-landing-zone/puppets"):
    if os.path.isdir(os.path.join(ROOT, _d)):
        _R.PUPS.insert(0, _d)
KEEP = "--keep" in sys.argv
MARKS = ("land.intercept", "side.spike", "land.ring", "lau.snatch", "land.zone", "land.mines", "throw.deny")


# a slug ending in "+av": the puppet never walks onto these tiles (our landing-mine tiles of the cell; pup_main140 AVOID)
AVOID_BY = {("sognefjord", "A"): [(8, 11), (8, 12), (8, 13)], ("samso", "A"): [(9, 10), (9, 11)],
            ("tjorn", "B"): [(13, 15)], ("sognefjord", "B"): [(27, 12)]}


def _build(sc, basedir, dst, force_ms=False, avoid=False):
    if avoid:
        sc = dict(sc, avoid=AVOID_BY.get((sc["map"], sc["seat"]), []))
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(basedir, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(HERE, "pup_main140.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = _R.board(_R.mapcodec.read(os.path.join(_R.MAPS, sc["map"] + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    keep = {k: sc[k] for k in ("E", "own", "rounds", "bots", "throws", "react", "lsd", "mineaware", "spikeaware", "patient",
                               "avoid") if k in sc}
    if force_ms:
        keep["mineaware"] = True
        keep["spikeaware"] = True
    ores = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (2, 4)]
    json.dump({"w": w, "h": h, "walls": walls, "ores": ores, "script": keep}, open(os.path.join(dst, "pup_cfg.json"), "w"),
              separators=(",", ":"))


def _pd(S, slug):
    dst = os.path.join(S, "pup140", slug)
    av = slug.endswith("+av")
    base = slug[:-3] if av else slug
    ms = base.endswith("+ms")
    base = base[:-3] if ms else base
    if not os.path.exists(os.path.join(dst, "pup_cfg.json")):
        for d in _R.PUPS:
            p = os.path.join(ROOT, d, base + ".json.gz")
            if os.path.exists(p):
                _build(json.loads(gzip.open(p).read()), os.path.join(S, "up", "v75"), dst, ms, av)
                break
    return dst


_R.pup_dir = _pd
_inner = run122.play


def _rep(S, us, opp, m, seat, seed):
    return os.path.join(S, "rep", "%s_%s_%s_%s_%d.replay26" % (us, opp.replace(":", "_"), m, seat, seed))


def _cheb_core(M, x, y):
    dx = max(M[0] - x, x - M[0] - 1, 0)
    dy = max(M[1] - y, y - M[1] - 1, 0)
    return max(dx, dy)


def extra(rep, seat):
    d = {}
    dd = _R.D.decode(rep, with_entities=True)
    cores = {c["team"]: tuple(c["pos"]) for c in dd["header"]["cores"]}
    M = cores[seat]
    o = "B" if seat == "A" else "A"
    sp, sen = [], []
    for lf in dd["lifetimes"]:
        if lf["team"] != o:
            continue
        c = _cheb_core(M, lf["x"], lf["y"])
        if lf["kind"] == "spike" and c <= 6 and lf["born"] <= 150:
            sp.append(lf["born"])
        if lf["kind"] in ("sentinel", "gunner") and c <= 6 and lf["born"] <= 300:
            sen.append(lf["born"])
    d["esp"] = [len(sp), min(sp) if sp else None]
    d["esen"] = [len(sen), min(sen) if sen else None]
    # the enemy builder that landed by r12 nearest my core
    best = None
    for lf in dd["lifetimes"]:
        if lf["team"] != o or lf["kind"] != "builder_bot":
            continue
        path = [(lf["born"], lf["x"], lf["y"])] + [tuple(p) for p in lf.get("path", [])]
        for (r0, x0, y0), (r1, x1, y1) in zip(path, path[1:]):
            if r1 <= 12 and abs(x1 - x0) + abs(y1 - y0) > 1:
                c = _cheb_core(M, x1, y1)
                if best is None or c < best[0] or (c == best[0] and r1 > best[2]):
                    best = (c, (x1, y1), r1, lf.get("died"))
    mine_deaths = set()
    for e in dd["events"]:
        if e[1] == "mine":
            mine_deaths.add(e[0])
    if best:
        d["lz"] = [list(best[1]), best[2], best[3], best[3] in mine_deaths if best[3] is not None else False]
    T = len(dd["rounds"])
    try:
        d["ti100"] = dd["rounds"][min(100, T - 1)][seat].get("titanium_collected")
    except Exception:  # noqa: BLE001
        pass
    mk = {}
    for e in dd["events"]:
        if e[1] in ("stdout", "stdout_error") and e[3] == seat:
            for k in MARKS:
                n = e[5].count("DL " + k)
                if n:
                    for part in e[5].split("DL " + k)[1:]:
                        sub = part.split()[0] if part.split() else ""
                        key = k + " " + sub
                        mk[key] = mk.get(key, 0) + 1
                        mk.setdefault(key + "_r", e[0])
    d["mk140"] = mk
    return d


def play(job):
    S, (us, opp, m, seat, seed) = job
    d = _inner(job)            # run122.KEEP is True here: the replay stays for extra()
    rep = _rep(S, us, opp, m, seat, seed)
    if not d.get("fail") and os.path.exists(rep):
        try:
            d.update(extra(rep, seat))
        except Exception as ex:  # noqa: BLE001
            d["dec140"] = str(ex)[:80]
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
