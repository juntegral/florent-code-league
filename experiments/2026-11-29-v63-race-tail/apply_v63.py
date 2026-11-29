#!/usr/bin/env python3
"""v63: apply the tiebreak-3 edits to bots/v15/race_sched_data.py (docs/build-v62-race-opt-2026-11-29.md, v63 section).
  inari (both seats): builder 4 does not self-destruct at r99; it walks to builder 6's spawn tile and plays builder 6's
    order (builder 6 is not spawned: one spawn saved, stock 72,933 -> 73,048, collected and harvesters unchanged).
  varanger (both seats): builder 4 self-destructs right after its last pulse (r983) instead of r988 (four cheaper pulses
    of builder 3: stock 422 -> 438, collected unchanged).
Idempotent (checks the observed shape first).  python3 -I apply_v63.py"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from probe import inari_reuse  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
P = os.path.join(ROOT, "bots", "v15", "race_sched_data.py")
src = open(P).read()
head, _ = src.split("\nSCHEDS = ", 1)
g = {}
exec(src, g)
S = g["SCHEDS"]
note = ("\nv63 edits (experiments/2026-11-29-v63-race-tail/apply_v63.py): inari builder 4 plays builder 6's order (6 not"
        "\nspawned); varanger builder 4 self-destructs at r983.")
for core, seat in S["inari"].items():
    if len(seat["spawns"]) == 7:
        S["inari"][core] = inari_reuse()(seat)
for core, seat in S["varanger"].items():
    if seat["deaths"][4] == 988:
        seat["deaths"][4] = 983
if note not in head:
    h = head.rstrip()
    head = h[:-3] + note + "\"\"\"\n" if h.endswith("\"\"\"") else head
with open(P, "w") as fo:
    fo.write(head + "\nSCHEDS = %r\n" % (S,))
print("inari spawns", {c: len(s["spawns"]) for c, s in S["inari"].items()},
      "varanger deaths", {c: s["deaths"] for c, s in S["varanger"].items()})
