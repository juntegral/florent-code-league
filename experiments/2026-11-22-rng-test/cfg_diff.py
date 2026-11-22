#!/usr/bin/env python3
"""Test 3a: effective settings of the upload entries, server 10 (bots/v11 SHIP), server 11 (bots/v12 SHIP2), server 12 (bots/v13 SHIP3)
and the v14 diagnosis entries; prints the keys whose values differ from the v11 entry. Run in a fresh interpreter per bot folder."""
import importlib, json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CODE = """
import sys, json
sys.path.insert(0, %r)
from config import merged
from entries import *
print(json.dumps(merged(plus(%s)), sort_keys=True))
"""
def cfg(folder, expr):
    p = subprocess.run([sys.executable, "-I", "-c", CODE % (os.path.join(ROOT, "bots", folder), expr)], capture_output=True, text=True)
    if p.returncode:
        print("EXIT %d %s %s\n%s" % (p.returncode, folder, expr, p.stderr[-500:])); sys.exit(1)
    return json.loads(p.stdout)
def flat(d, pre=""):
    o = {}
    for k, v in d.items():
        if isinstance(v, dict): o.update(flat(v, pre + k + "."))
        else: o[pre + k] = v
    return o
ents = [("v11 SHIP (server 10)", "v11", "SHIP"), ("v12 SHIP2 (server 11)", "v12", "SHIP2"), ("v13 SHIP3 (server 12)", "v13", "SHIP3")]
base = flat(cfg(ents[0][1], ents[0][2]))
print("keys in v11 SHIP:", len(base))
for name, f, e in ents[1:]:
    c = flat(cfg(f, e))
    print("==", name, "vs v11 SHIP")
    for k in sorted(set(base) | set(c)):
        if base.get(k, "<absent>") != c.get(k, "<absent>"):
            print("  %-28s %s -> %s" % (k, base.get(k, "<absent>"), c.get(k, "<absent>")))
