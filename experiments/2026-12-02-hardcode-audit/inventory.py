"""Hardcode audit (docs/hardcode-audit-2026-12-02.md) step 1: the effective per-map / per-seat settings of the current
tree (bots/v15, entry V75 + MARK + MAPCFG, = server v107) and each seat's race order (race_sched.seat_for_cfg).
Usage: .venv/bin/python experiments/2026-12-02-hardcode-audit/inventory.py OUT.json"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
from params import as_cfg, P  # noqa: E402
from entries import V75, MARK  # noqa: E402
from mapcfg import MAPCFG  # noqa: E402
from mapid_data import FP  # noqa: E402
import race_sched  # noqa: E402

SEATS = {}
for (w, h, x, y), c in FP.items():
    for _, n in c:
        SEATS.setdefault(n, []).append((x, y))


def lay(name, core):
    sets = [V75, MARK]
    if name in MAPCFG:
        sets.append(MAPCFG[name])
    k = "%s@%d,%d" % (name, core[0], core[1])
    if k in MAPCFG:
        sets.append(MAPCFG[k])
    return as_cfg(*sets), k in MAPCFG


def j(v):
    if isinstance(v, (tuple, list)):
        return [j(x) for x in v]
    if isinstance(v, dict):
        return {str(k): j(x) for k, x in v.items()}
    return v


out = {}
for name in sorted(SEATS):
    cores = sorted(SEATS[name])
    for core in cores:
        seat = "A" if core == min(cores, key=lambda c: (c[0] + c[1], c)) else "B"
        cfg, has_seat = lay(name, core)
        flat_changed = {}
        for s in ([MAPCFG.get(name, {})] + ([MAPCFG["%s@%d,%d" % (name, core[0], core[1])]] if has_seat else [])):
            for kk, vv in s.items():
                flat_changed[kk] = j(vv)
        rs = None
        if cfg["race"]["sched"]:
            st = race_sched.seat_for_cfg(cfg, name, core[0], core[1])
            if st:
                ops = {str(b): j(o) for b, o in st.get("ops", {}).items()}
                rs = {"src": st.get("src"), "alt": st.get("alt"), "race": j(st.get("race")), "core": j(st.get("core")),
                      "ops": ops, "cap": race_sched.rp(st, cfg, "sched_cap"), "hold": race_sched.rp(st, cfg, "sched_hold"),
                      "fallback": race_sched.rp(st, cfg, "sched_fallback")}
        out["%s@%s" % (name, seat)] = {"map": name, "seat": seat, "core": core, "keys": flat_changed, "race": rs}

json.dump(out, open(sys.argv[1], "w"), indent=1)
for k, v in out.items():
    r = v["race"]
    print(k, v["core"], sorted(v["keys"]), ("race src=%s cap=%s hold=%s nb=%d" % (r["src"], r["cap"], r["hold"], len(r["ops"]))) if r else "")
