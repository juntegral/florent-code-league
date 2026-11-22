#!/usr/bin/env python3
"""Step 1 check (docs/architecture-v15.md 5, 12 item 1): for every entry file of bots/v15, params.as_cfg(<its sets>) must
be the same nested dict (values and key order) as bots/v14 config.merged(plus(<its sets>)) for the v14 entry file of the
same name. Also: the v15 defaults equal v14 SHIP3 key by key (128 keys in 28 sections), and the named sets the entry files
use give the same dicts. Each side is read in its own interpreter (the module names clash).
  .venv/bin/python -I experiments/2026-11-22-v15-step12/params_eq.py"""
import ast
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
V14, V15 = os.path.join(ROOT, "bots", "v14"), os.path.join(ROOT, "bots", "v15")

SIDE = r'''
import ast, json, sys
d = sys.argv[1]; kind = sys.argv[2]; files = sys.argv[3:]
sys.path.insert(0, d)
import entries
ns = dict(vars(entries))
if kind == "v14":
    import config
    ns["merged"] = config.merged
else:
    import params
    ns["as_cfg"] = params.as_cfg
out = {}
for f in files:
    t = ast.parse(open(d + "/" + f).read())
    call = None
    for n in ast.walk(t):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "make_player":
            call = n.args[0]
    expr = ast.unparse(call)
    v = eval(compile(ast.Expression(call), f, "eval"), ns)
    out[f] = {"expr": expr, "cfg": v, "order": [[s, list(v[s])] for s in v]}
if kind == "v14":
    out["__SHIP3__"] = {"cfg": config.merged(entries.plus(entries.SHIP))}
else:
    out["__SHIP3__"] = {"cfg": params.as_cfg(), "n_keys": len(params.P), "n_const": len(params.CONST)}
CONSTS = {"answer": "MAX_HP GUN_DMG SPIKE_DMG SPIKE_RELOAD MAX_SPIKES HEALERS_NO_GUN D4",
          "homestate": "HEAL_HP HIT_DMG FLOW_WINDOW CORE_VIS_R2 STACK LINE", "linedef": "LINEK STORE_LAG",
          "spikes": "CHAIN", "squad": "D8", "strike": "BUILDER_SCALE_TI HARV_OUT", "turret": "PRIO"}
import importlib
out["__CONST__"] = {m + "." + n: repr(getattr(importlib.import_module(m), n)) for m, ns_ in CONSTS.items()
                    for n in ns_.split()}
print(json.dumps(out, default=str))
'''


def entry_files(d):
    return sorted(f for f in os.listdir(d) if f.endswith(".py") and (f.startswith(("main", "c_", "ref_")))
                  and not f.startswith("c_diag"))


def side(d, kind, files):
    p = subprocess.run([sys.executable, "-I", "-c", SIDE, d, kind] + files, capture_output=True, text=True)
    if p.returncode:
        print(p.stderr)
        raise SystemExit("EXIT %d" % p.returncode)
    return json.loads(p.stdout)


def main():
    f15 = entry_files(V15)
    f14 = entry_files(V14)
    print("entry files v14 (c_diag_* left out: v14-only diagnosis of experiments/2026-11-22-rng-test):", len(f14))
    print("entry files v15:", len(f15))
    missing = sorted(set(f14) ^ set(f15))
    a = side(V14, "v14", f14)
    b = side(V15, "v15", f15)
    bad = 0
    for f in f15:
        if f not in a:
            print("%-20s only in v15" % f)
            bad += 1
            continue
        same = a[f]["cfg"] == b[f]["cfg"]
        order = a[f]["order"] == b[f]["order"]
        nk = sum(len(v) for v in b[f]["cfg"].values())
        print("%-20s %-5s order=%-5s keys=%d  v14 %s  |  v15 %s" % (f, "SAME" if same else "DIFF", order, nk,
                                                                   a[f]["expr"], b[f]["expr"]))
        if not (same and order):
            bad += 1
            for s in a[f]["cfg"]:
                for k in a[f]["cfg"][s]:
                    x, y = a[f]["cfg"][s][k], b[f]["cfg"].get(s, {}).get(k, "<missing>")
                    if x != y:
                        print("   %s.%s v14=%r v15=%r" % (s, k, x, y))
    s14, s15 = a["__SHIP3__"]["cfg"], b["__SHIP3__"]["cfg"]
    nsec, nkey = len(s14), sum(len(v) for v in s14.values())
    print("defaults: v15 params.as_cfg() == v14 merged(plus(SHIP)):", s14 == s15, "| sections %d keys %d | params.P %d, "
          "params.CONST %d" % (nsec, nkey, b["__SHIP3__"]["n_keys"], b["__SHIP3__"]["n_const"]))
    if s14 != s15:
        bad += 1
    c14, c15 = a["__CONST__"], b["__CONST__"]
    cd = [k for k in c14 if c14[k] != c15.get(k)]
    print("module constants (review F15) as the modules see them: %d, different: %s" % (len(c14), cd or "none"))
    bad += len(cd)
    if missing:
        print("entry files in one bot only:", missing)
        bad += 1
    print("params_eq: %d problem(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
