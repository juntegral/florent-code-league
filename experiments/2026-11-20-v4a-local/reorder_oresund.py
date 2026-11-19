#!/usr/bin/env python3
"""Reorder the oresund plan in bots/v4a/eco_script_data.py (chains unchanged) so that the first four assignments go to
the four builders in four different directions (east, north, south, south-west) and each builder's next ore is beside
its last one. The core hands out ores in plan order (bots/v4a/core_unit.py key()) and holds an ore that is within 2
tiles of one being worked for the same builder (assign()). Seat-A coordinates; seat B is mirrored by eco_script.py.
  python3 -I experiments/2026-11-20-v4a-local/reorder_oresund.py"""
import ast
import os

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(HERE, "..", "..", "bots", "v4a", "eco_script_data.py")
ORDER = [(9, 9), (1, 4), (6, 17), (1, 15), (9, 10), (6, 2), (7, 17), (7, 2)]
# builder number (spawn order) that works each ore: east 0, north 1, south 2, south-west 3. A builder takes its own next
# ore as soon as it finishes one, without waiting for the core's board (bots/v4a/builder.py pick_task).
OWNERS = [0, 1, 2, 3, 0, 1, 2, 1]
src = open(P).read()
head, body = src.split("PLANS = ", 1)
plans = ast.literal_eval(body)
for p in plans:
    if p["name"] != "oresund":
        continue
    by = {tuple(e[0]): e for e in p["plan"]}
    assert set(by) == set(ORDER), sorted(by)
    p["plan"] = [by[o] for o in ORDER]
    p["owners"] = OWNERS
    print("oresund order:", [e[0] for e in p["plan"]], "owners:", OWNERS)
open(P, "w").write(head + "PLANS = %r\n" % plans)
