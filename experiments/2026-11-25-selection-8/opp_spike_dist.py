#!/usr/bin/env python3
"""Describe (not choose) the five chosen opponents' spike-early games: first-turret distance from its own core and round,
per map (feature field first_turret_dist_own_core). Same window and filters as opponents.py. Standard library only."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-25-hypotheses"))
import common  # noqa: E402

CHOSEN = {"0bf8b248-8275-47c7-a4c3-4dd62ce8e93e": 24, "bd5df261-fb0e-476e-920a-96ef88f7d441": 288,
          "de8e7efa-3bf8-4552-86be-b67f462b6e99": 28, "9810ba35-66a9-4af3-9a2f-06651aef4109": 267}
games, _ = common.our_games()
for g in sorted(games, key=lambda g: (g["opp_name"], g["map"])):
    if g["opp"] not in CHOSEN:
        continue
    d = json.load(open(os.path.join(ROOT, "ops", "features", g["key"] + ".json")))
    o = [s for s in d["teams"] if d["teams"][s]["team_id"] != common.US][0]
    if d["teams"][o].get("version") != CHOSEN[g["opp"]]:
        continue
    th = g["them"]
    print("%-10s %-9s kind %-9s r %-4s dist_own_core %-5s spikes_built %-3s our_first_harv r%s won %s" % (
        g["opp_name"][:10], g["map"], th.get("first_turret_kind"), th.get("first_turret_round"),
        th.get("first_turret_dist_own_core"), th.get("spikes_built"), g["us"].get("first_harvester_round"), g["won"]))
