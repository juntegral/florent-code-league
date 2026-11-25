#!/usr/bin/env python3
"""D3 check (experiments/2026-11-25-hyp-build): games of a debug.threat_check entry (with debug.report), summing over our
units the V3 report lines' stats threat_checks (builder turns compared) and threat_mismatch (turns where world_threat's
masks differ from MapMem's own counts: world_threat.check). Two games at a time; replays outside the repo.
  python3 -I threat_check.py ENTRY OUT_DIR OPP,... MAP,...   (seat A only, seed 1, --tle 10)"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger", "lofoten", "samso", "inari"}


def one(spec):
    ent, out, opp, mp = spec
    if mp.split("/")[-1] in SEALED:
        raise SystemExit("refused map " + mp)
    rp = os.path.join(out, "tc_%s_%s.replay26" % (os.path.basename(opp)[:-3], mp.replace("/", "_")))
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", ent, opp, "maps/%s.map26" % mp, "--seed", "1", "--tle",
           "10", "--json", "--mark", "0", "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    last = {}
    for ln in p.stderr.splitlines():
        if ln.startswith("V3 "):
            d = json.loads(ln[3:])
            if d["team"] == "A":
                last[d["id"]] = d
    chk = sum((d.get("stats") or {}).get("threat_checks", 0) for d in last.values())
    bad = sum((d.get("stats") or {}).get("threat_mismatch", 0) for d in last.values())
    err = sum(d["errors"] for d in last.values())
    return opp, mp, p.returncode, chk, bad, err


def main():
    ent, out = os.path.abspath(sys.argv[1]), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    specs = [(ent, out, o, m) for o in sys.argv[3].split(",") for m in sys.argv[4].split(",")]
    tot = [0, 0, 0, 0]
    with cf.ProcessPoolExecutor(2) as ex:
        for opp, mp, rc, chk, bad, err in ex.map(one, specs):
            print("%-36s %-22s exit=%d builder_turns_checked=%d mismatches=%d caught_errors=%d" % (opp, mp, rc, chk, bad,
                                                                                                 err))
            tot = [tot[0] + 1, tot[1] + chk, tot[2] + bad, tot[3] + err + (rc != 0)]
    print("games %d  builder turns checked %d  mismatches %d  failures %d" % tuple(tot))


if __name__ == "__main__":
    main()
