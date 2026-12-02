#!/usr/bin/env python3
"""v136 arms: copy BASE (an upload-shaped folder built from bots/v15, mkup.py) to OUTDIR/<ARM> and append the arm's MAPCFG
lines to its mapcfg.py (several arms joined with "+").  python3 -I mk136.py BASE OUTDIR ARM [ARM...]
The arms lay their keys on every rotation map (both seats) unless the arm names seats: the screen asks where each part
helps and harms; the chosen cells go into bots/v15/mapcfg.py."""
import hashlib
import os
import shutil
import sys

MAPS = ("aland", "andoya", "dovre", "fano", "gotland", "hallands", "heimaey", "inari", "lofoten", "oresund", "samso",
        "senja", "sognefjord", "tjorn", "varanger")


def every(keys):
    return ['for _m in %r:\n    MAPCFG[_m] = dict(MAPCFG.get(_m, {}), **%s)' % (MAPS, keys)]


ARMS = {
    # AP: core.apron from r150 (ch 2, keep 200, 3 apron builders 60 rounds apart, entrance tiles allowed) + spike.trap +
    #     unspike.finish (24 HP = two strikes, 3 tries).
    "AP": every('{"apron.core": (150, 2, 200, 3, 60, {"ent": True}), "apron.trap": True, "unspike.finish": (24, 3)}'),
    # AE: the same from r20 (the early core kills: fano, samso A, tjorn B).
    "AE": every('{"apron.core": (20, 2, 200, 3, 60, {"ent": True}), "apron.trap": True, "unspike.finish": (24, 3)}'),
    # parts alone
    "T": every('{"apron.trap": True}'),
    "F": every('{"unspike.finish": (24, 3)}'),
    "A": every('{"apron.core": (150, 2, 200, 3, 60, {"ent": True})}'),
    # S: apron.siege 2 alone (heal-first off with 2+ enemy turrets on my core)
    "S": every('{"apron.siege": 2}'),
    # round 2 (after the screen; unspike.finish now asks that no enemy builder stands orthogonally beside the target):
    # X: the three fixes without the apron; XA: X + the apron (2 apron builders, 6 fills each, entrance tiles left free:
    #    the screen's AP filled entrances and lost Ti v RUSHT on dovre A 6,660 -> 4,900)
    "X": every('{"apron.trap": True, "unspike.finish": (24, 3), "apron.siege": 2}'),
    "XA": every('{"apron.trap": True, "unspike.finish": (24, 3), "apron.siege": 2, '
                '"apron.core": (150, 2, 200, 2, 60, {"fill": 6})}'),
    # round 3: R = the apron's reactive form only (keep 99999: the proactive spawn never pays) from r20, every map
    "R": every('{"apron.core": (20, 2, 99999, 3, 60, {"fill": 4})}'),
    # FIN: the candidate - spike.trap + apron.siege 2 on five seats we lose by core kill (dovre A, tjorn B, hallands
    #      B, samso A, fano A; fano B was in the first main run and dropped: CUTT s2 W->L); nothing anywhere else
    "FIN": ['for _k in ("dovre@2,2", "tjorn@17,13", "hallands@28,28", "samso@3,5", "fano@3,3"):\n'
            '    MAPCFG[_k] = dict(MAPCFG.get(_k, {}), **{"apron.trap": True, "apron.siege": 2})'],
}
# FINA: FIN + the screen's AP apron (r150, entrances allowed, 2 front spikes) on dovre A only
ARMS["FINA"] = ARMS["FIN"] + ['MAPCFG["dovre@2,2"] = dict(MAPCFG["dovre@2,2"], **{"apron.core": (150, 2, 200, 3, 60, '
                              '{"ent": True}), "apron.trap": True})']


def h(d):
    m = hashlib.sha256()
    for n in sorted(os.listdir(d)):
        if n.endswith(".py"):
            m.update(open(os.path.join(d, n), "rb").read())
    return m.hexdigest()[:16]


base, out = sys.argv[1], sys.argv[2]
for arm in sys.argv[3:]:
    lines = []
    for part in arm.split("+"):
        lines += ARMS[part]
    dst = os.path.join(out, arm)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst, ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(dst, "mapcfg.py"), "a") as f:
        f.write("\n# v136 arm %s (experiments/2026-12-02-v136-core-apron/mk136.py)\n" % arm + "\n".join(lines) + "\n")
    print(arm, dst, h(dst))
