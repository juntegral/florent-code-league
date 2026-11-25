#!/usr/bin/env python3
"""E3 check (experiments/2026-11-25-hyp-build): with strike.depart = fold the builders' heartbeat stamps carry the
enemy-harvester count (dec_strike.reads_eharv, as with gate.ahead), so the store differs from the SHIP3D twin from the
first heartbeat after a builder knows an enemy harvester, before the switch acts. This pairs ON and base games as
on_report.py does and gives the first round where anything but the store differs (entities, team numbers), against the
first DL line of the given decision/method.
  python3 -I div_nostore.py ON_ROWS --on id_X.py --base id_bmark.py --dl DEC/METH[,...] BASE_ROWS..."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
sys.path.insert(0, HERE)
import branch  # noqa: E402
import dl_decode  # noqa: E402
from on_report import PARAMS, arg, load  # noqa: E402


def main():
    on = load([sys.argv[1]], arg("--on"))
    rest = [a for i, a in enumerate(sys.argv[2:], 2) if not a.startswith("--") and sys.argv[i - 1] not in
            ("--on", "--base", "--dl")]
    base = load(rest, arg("--base"))
    want = [tuple(x.split("/", 1)) for x in arg("--dl").split(",")]
    n = ok = 0
    for k in sorted(on):
        seat, r = on[k]
        b = base.get(k)
        if b is None:
            continue
        x, _ = branch.state_rows(b[1]["replay_path"])
        y, _ = branch.state_rows(r["replay_path"])
        d = None
        for i in range(min(len(x), len(y))):
            if x[i]["ents"] != y[i]["ents"] or any(x[i][t] != y[i][t] for t in "AB"):
                d = i
                break
        fire = [z["round"] for z in dl_decode.read(r["replay_path"], PARAMS, seat)["lines"]
                if (z["decision"], z["method"]) in want]
        f0 = min(fire, default=None)
        good = d is None or (f0 is not None and d >= f0)
        n += 1
        ok += good
        print("seat %s %-20s %-22s first_DL %-5s first_div_without_store %-5s %s" % (
            seat, k[1], k[2], f0, d, "OK" if good else "LEAK"))
    print()
    print("pairs %d: OK (no divergence outside the store before the first DL line) %d, leaks %d" % (n, ok, n - ok))


if __name__ == "__main__":
    main()
