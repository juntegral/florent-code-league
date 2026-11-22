#!/usr/bin/env python3
"""Review O1: compare the engine's core vision (visprobe/ run on maps/dev/dev_big20.map26, seed 1, stderr in
visprobe_err.txt) with three geometric models: footprint min (S5/scan5.py in_vis, v12 _core_vision), anchor only,
and footprint centre (x+0.5, y+0.5). Offsets are relative to get_position() (the top-left tile, R-CORE-01).
  python3 -I experiments/2026-11-22-selection-5/review/vis_compare.py"""
import ast
import os
HERE = os.path.dirname(os.path.abspath(__file__))
blocks = []
for l in open(os.path.join(HERE, "visprobe_err.txt")):
    l = l.rstrip("\n")
    if l.startswith("VIS anchor"):
        blocks.append({"a": l})
    elif l.startswith("VIS isinv"):
        blocks[-1]["v"] = set(ast.literal_eval(l[len("VIS isinv "):]))
R = [(dx, dy) for dx in range(-8, 10) for dy in range(-8, 10)]
fp = lambda dx, dy: min((dx - a) ** 2 + (dy - b) ** 2 for a in (0, 1) for b in (0, 1)) <= 36
an = lambda dx, dy: dx * dx + dy * dy <= 36
ce = lambda dx, dy: (dx - 0.5) ** 2 + (dy - 0.5) ** 2 <= 36
print("$ python3 -I experiments/2026-11-22-selection-5/review/vis_compare.py")
for b in blocks:
    v = b["v"]
    print(b["a"], "is_in_vision tiles", len(v))
    for name, f in (("footprint-min", fp), ("anchor", an), ("centre", ce)):
        m = set(t for t in R if f(*t))
        print("  model %-14s tiles %3d | engine-not-model %3d | model-not-engine %3d" % (name, len(m), len(v - m), len(m - v)))
        if 0 < len(v ^ m) <= 12:
            print("     diff", sorted(v ^ m))
