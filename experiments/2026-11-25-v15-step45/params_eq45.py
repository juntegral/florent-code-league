#!/usr/bin/env python3
"""Steps 4-5 check (dec_claim, dec_strike, deterministic seeding; experiments/2026-11-25-v15-step45): the step-3 check
of experiments/2026-11-22-v15-step3/params_eq3.py, plus (a) the v15 method keys new in this step (NEW below: a v14 bot
has no such key; each must hold its base value in every entry that does not name it, and is then left out of the
comparison) and (b) the switch-mix identity entry X of this step (mkbots45.py) on both sides.
Original text of the step-3 check: the step-1 check of experiments/2026-11-22-v15-step12/params_eq.py
with the v14 duel names laid on the three v15 duel keys. For every entry file of bots/v15, params.as_cfg(<its sets>)
must equal bots/v14 config.merged(plus(<its sets>)) for the v14 entry file of the same name once the v14 dict is put in
the v15 shape: line.duel / line.duel2 / line.duel3 (and ring.corners) -> line.duel.in_vision, line.duel.out_vision,
line.duel.guard by the rule below (restated here from the v14 code, not imported from params.py), key order kept.
Also the v14 settings named in EXTRA (no v14 entry file: the old "duel2 off" diagnosis and every on/off mix of the four
v14 duel switches) through v15 as_cfg with the same names. Each side is read in its own interpreter.
  .venv/bin/python -I experiments/2026-11-25-v15-step45/params_eq45.py"""
import ast
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
V14, V15 = os.path.join(ROOT, "bots", "v14"), os.path.join(ROOT, "bots", "v15")

SIDE = r'''
import ast, json, os, sys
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
V15 = kind == "v15"
HAS_STRIKE = V15 and os.path.exists(d + "/dec_strike.py")
# (module the constant is read from, its v14 name)
CONSTS = [("answer", "answer", "MAX_HP GUN_DMG SPIKE_DMG SPIKE_RELOAD MAX_SPIKES HEALERS_NO_GUN D4"),
          ("world_home" if V15 else "homestate", "homestate", "HEAL_HP HIT_DMG FLOW_WINDOW CORE_VIS_R2 STACK LINE"),
          ("dec_line" if V15 else "linedef", "linedef", "LINEK STORE_LAG"),
          ("spikes", "spikes", "CHAIN"), ("dec_strike" if HAS_STRIKE else "squad", "squad", "D8"),
          ("dec_strike" if HAS_STRIKE else "strike", "strike", "BUILDER_SCALE_TI HARV_OUT"), ("turret", "turret", "PRIO")]
import importlib
out["__CONST__"] = {v14 + "." + n: repr(getattr(importlib.import_module(m), n)) for m, v14, ns_ in CONSTS
                    for n in ns_.split()}
import itertools
ex = {}
for bits in itertools.product((False, True), repeat=4):
    k = "duel=%d duel2=%d duel3=%d corners=%d" % bits
    if kind == "v14":
        ex[k] = config.merged(entries.plus(entries.SHIP, {"line": {"duel": bits[0], "duel2": bits[1], "duel3": bits[2]},
                                                           "ring": {"corners": bits[3]}}))
    else:
        ex[k] = params.as_cfg(entries.SHIP, {"line.duel": bits[0], "line.duel2": bits[1], "line.duel3": bits[2],
                                             "ring.corners": bits[3]})
if kind == "v14":
    ex["c_log_noduel2 (v13 file)"] = config.merged(entries.plus(entries.SHIP3, {"line": {"duel2": False}}, entries.LOG))
else:
    ex["c_log_noduel2 (v13 file)"] = params.as_cfg(entries.SHIP, entries.NODUEL2, entries.LOG)
if kind == "v14":
    ex["X (mkbots45 switch mix)"] = config.merged(entries.plus(entries.SHIP, entries.AVOID, entries.CLOCK, entries.RECALL,
        entries.FIRST4, {"salvo": {"reserve": True}}, entries.RAID, entries.KEEP, entries.CLAIM, entries.REPLACE,
        entries.MARK))
else:
    ex["X (mkbots45 switch mix)"] = params.as_cfg(entries.SHIP, entries.AVOID, entries.CLOCK, entries.RECALL,
        entries.FIRST4, entries.SALVO_RESERVE, entries.RAID, entries.KEEP, entries.CLAIM, entries.REPLACE, entries.MARK)
out["__EXTRA__"] = ex
print(json.dumps(out, default=str))
'''


def entry_files(d):
    return sorted(f for f in os.listdir(d) if f.endswith(".py") and (f.startswith(("main", "c_", "ref_")))
                  and not f.startswith("c_diag"))


def v15_shape(c):
    """v14 nested cfg -> the v15 shape: the line section's duel names laid on the three duel keys (v14 code:
    linedef.py:165-166, :560-567, homestate.py:32-38, :174, :286-296, :490-498; architecture 12 F8)."""
    out = {}
    for s, kv in c.items():
        if s != "line":
            out[s] = dict(kv)
            continue
        d, d2, d3, cn = kv["duel"], kv["duel2"], kv["duel3"], c["ring"]["corners"]
        out[s] = {"heal": kv["heal"], "rebuild": kv["rebuild"],
                  "duel.in_vision": "clocked" if d2 else ("v10" if (d or d3 or cn) else "off"),
                  "duel.out_vision": "clocked" if d3 else "off", "duel.guard": bool(d2 or d3)}
    return out


NEW = {"claim.assign": "greedy", "strike.depart": "threshold", "rng.seed": "id", "rng.yield": "id"}
NEW_SEEN = {}


def drop_new(c, name):
    """Leave the v15-only method keys out of a v15 cfg; count the ones off their base value (an entry naming one)."""
    out = {}
    for s, kv in c.items():
        out[s] = {}
        for k, v in kv.items():
            full = s + "." + k
            if full in NEW:
                if v != NEW[full]:
                    NEW_SEEN.setdefault(name, []).append("%s=%r" % (full, v))
                continue
            out[s][k] = v
        if not out[s]:
            del out[s]
    return out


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
    a = side(V14, "v14", [f for f in f14 if f in f15])
    b = side(V15, "v15", f15)
    for f in list(b):
        if f == "__CONST__":
            continue
        if f == "__EXTRA__":
            b[f] = {k: drop_new(v, k) for k, v in b[f].items()}
            continue
        b[f]["cfg"] = drop_new(b[f]["cfg"], f)
        if "order" in b[f]:
            b[f]["order"] = [[s, list(v)] for s, v in b[f]["cfg"].items()]
    print("v15 method keys new in this step (left out of the comparison): %s; entries with one off its base value: %s"
          % (NEW, NEW_SEEN or "none"))
    bad = 0
    for f in f15:
        if f not in a:
            print("%-20s only in v15 (%s)" % (f, b[f]["expr"]))
            continue
        a[f]["cfg"] = v15_shape(a[f]["cfg"])
        a[f]["order"] = [[s, list(v)] for s, v in a[f]["cfg"].items()]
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
    s14, s15 = v15_shape(a["__SHIP3__"]["cfg"]), b["__SHIP3__"]["cfg"]
    nsec, nkey = len(s14), sum(len(v) for v in s14.values())
    print("defaults: v15 params.as_cfg() == v14 merged(plus(SHIP)):", s14 == s15, "| sections %d keys %d | params.P %d, "
          "params.CONST %d" % (nsec, nkey, b["__SHIP3__"]["n_keys"], b["__SHIP3__"]["n_const"]))
    if s14 != s15:
        bad += 1
    c14, c15 = a["__CONST__"], b["__CONST__"]
    cd = [k for k in c14 if c14[k] != c15.get(k)]
    print("module constants (review F15) as the modules see them: %d, different: %s" % (len(c14), cd or "none"))
    bad += len(cd)
    for k in a["__EXTRA__"]:
        x, y = v15_shape(a["__EXTRA__"][k]), b["__EXTRA__"][k]
        print("extra %-34s %s  line=%s" % (k, "SAME" if x == y else "DIFF", y["line"]))
        bad += x != y
    new15 = [f for f in missing if f in f15]
    print("entry files in v15 only (new diagnosis entries, no v14 file; c_log_noduel2 is checked above as the v13 "
          "file's setting):", new15)
    if [f for f in missing if f not in f15]:
        print("entry files in v14 only:", [f for f in missing if f not in f15])
        bad += 1
    print("params_eq: %d problem(s)" % bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
