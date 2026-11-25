#!/usr/bin/env python3
"""Scratch copies of bots/v14 and bots/v15 with the identity entries of review F4 (cpu.soft_us fixed at 0 and 10^9 in
both bots; a diagnosis-only setting, never uploaded), for v15 steps 4-5 (dec_claim, dec_strike) and the seeding step
(experiments/2026-11-25-v15-step45; from experiments/2026-11-22-v15-step3/mkbots3.py).
bots/v14 is not touched: its copy gets the extra entry files.
  python3 -I mkbots45.py DEST [--seed-step]   -> DEST/v14, DEST/v15; prints the sha256 of every copied .py against
                                                the repo file (--seed-step: also the D* entries).
Entries (id_<set>_<soft>.py; the A, C, nd2 sets carry MARK so that identity15.py compares the decision log too):
  base  SHIP3                        (v14: plus(SHIP), v15: SHIP)
  A     arm A + MARK                 C   arm C + MARK
  nd2   v14's diagnosis "duel2 off" (bots/v13/c_log_noduel2.py: SHIP3 with line.duel2 False) + MARK; v15 gets it by the
        old name through params.as_cfg's alias (= in_vision v10, out_vision clocked, guard on)
  off   v15 only: the clean "no duel in vision" (entries.DUEL_CLEAN_OFF), no v14 twin (not an identity entry)
  X     the switch mix of this step: SHIP3 + chain.avoid + chain.duel_pay + gate.clock + gate.recall + salvo.first4 +
        salvo.reserve + raid.dry + raid.keep + claim.first + claim.contest + home.replace + MARK: the dec_claim and
        dec_strike paths that SHIP3 and the arms leave off (an identity entry, never a candidate)
  D*    v15 only, the seeding step: Dbase = SHIP3D, DA = SHIP3D + MARK (the switch-on game), Doff = SHIP3D +
        DUEL_CLEAN_OFF + MARK (the switch-off game)"""
import hashlib
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
V14 = {"base": "SHIP", "A": "ARMA, MARK", "C": "ARMC, MARK",
       "X": 'SHIP, AVOID, CLOCK, RECALL, FIRST4, {"salvo": {"reserve": True}}, RAID, KEEP, CLAIM, REPLACE, MARK'}
V15 = {"base": "SHIP", "A": "ARMA, MARK", "C": "ARMC, MARK",
       "X": "SHIP, AVOID, CLOCK, RECALL, FIRST4, SALVO_RESERVE, RAID, KEEP, CLAIM, REPLACE, MARK"}
V15D = {"Dbase": "SHIP3D", "DA": "SHIP3D, MARK", "Doff": "SHIP3D, DUEL_CLEAN_OFF, MARK"}
SOFT = {"s0": "0", "s9": "10 ** 9"}
HEAD = "from botcore import make_player\n"


def entry(ver, sets, soft):
    if ver == "v14":
        body = ("from config import merged\nfrom entries import *  # noqa: F401,F403\n\n"
                "_Base = make_player(merged(plus(%s, {\"cpu\": {\"soft_us\": %s}})))\n" % (sets, soft))
    else:
        body = ("from params import as_cfg\nfrom entries import *  # noqa: F401,F403\n\n"
                "_Base = make_player(as_cfg(%s, {\"cpu.soft_us\": %s}))\n" % (sets, soft))
    return ('"""identity entry (experiments/2026-11-25-v15-step45, review F4): diagnosis only, never uploaded."""\n'
            + HEAD + body + "\n\nclass Player(_Base):\n    pass\n")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def main():
    dest = os.path.abspath(sys.argv[1])
    if dest.startswith(ROOT + "/"):
        raise SystemExit("DEST must be outside the repo")
    sets15 = dict(V15)
    if "--seed-step" in sys.argv:
        sets15.update(V15D)
    for ver, sets in (("v14", V14), ("v15", sets15)):
        src = os.path.join(ROOT, "bots", ver)
        d = os.path.join(dest, ver)
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(src, d, ignore=shutil.ignore_patterns("__pycache__"))
        n = 0
        for f in sorted(os.listdir(src)):
            if f.endswith(".py"):
                assert sha(os.path.join(src, f)) == sha(os.path.join(d, f)), f
                n += 1
        for k, s in sets.items():
            for sk, sv in SOFT.items():
                with open(os.path.join(d, "id_%s_%s.py" % (k, sk)), "w") as fh:
                    fh.write(entry(ver, s, sv))
        print("%s: %d .py files copied, sha256 equal to %s; identity entries id_{%s}_{s0,s9}.py added" % (
            ver, n, os.path.relpath(src, ROOT), ",".join(sets)))
        tree = hashlib.sha256()
        for f in sorted(os.listdir(src)):
            if f.endswith(".py"):
                tree.update(f.encode() + b"\0" + open(os.path.join(src, f), "rb").read())
        print("  tree sha256 of %s/*.py: %s" % (os.path.relpath(src, ROOT), tree.hexdigest()))


if __name__ == "__main__":
    main()
