#!/usr/bin/env python3
"""record.json of judge phase 3 from the saved outputs (tables.txt RECORD line, verdicts_flagged.jsonl, short_windows.py's
input, fullgame_summary*.json).
  python3 -I experiments/2026-11-20-judge3/record.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def jl(p):
    return [json.loads(l) for l in open(os.path.join(HERE, p)) if l.strip()]


def main():
    rec = None
    for l in open(os.path.join(HERE, "tables.txt")):
        if l.startswith("RECORD "):
            rec = json.loads(l[7:])
    vs = jl("verdicts_flagged.jsonl")
    out = {"experiment": "2026-11-20-judge3", "prereg": "prereg.md", "tool": "tools/replay/judge.py (phase 3)",
           "puppet": "react (tools/replay/branch.py PUPPET mode react)", "cells": 41, "game_R_pairs": 532,
           "baseline": rec["baseline"], "puppet_counts": rec["puppet"], "verdicts": rec["verdicts"],
           "transitions_from_phase2": rec["transitions"],
           "puppet_limited_groups": [[v["cell"], v["alt"], v["puppet_rate"]] for v in vs if v["puppet_limited"]],
           "groups": [{"cell": v["cell"], "alt": v["alt"], "verdict": v["verdict"], "pairs": v["games"],
                       "puppet_rate": v["puppet_rate"],
                       "judged": {k: {"mean": s["mean"], "lo90": s["lo90"], "hi90": s["hi90"], "p_holm": s["p_holm"]}
                                  for k, s in v["metrics"].items()}} for v in vs if v["verdict"] != "no difference"]}
    for name in ("fullgame_summary.json", "fullgame_summary_ext.json", "fullgame_summary_all.json"):
        p = os.path.join(HERE, name)
        if os.path.exists(p):
            out[name[:-5]] = [{"cell": g["cell"], "alt": g["alt"], "triggered": g["triggered"], "pairs": g["pairs"],
                               "reading": g["reading"],
                               "won": {k: g["res"]["won"].get(k) for k in ("mean", "lo", "hi", "p", "p_holm",
                                                                         "alt_mean", "base_mean")},
                               "ti_margin": {k: g["res"]["ti_margin"].get(k) for k in ("mean", "lo", "hi", "p",
                                                                                     "p_holm")}}
                              for g in json.load(open(p))]
    with open(os.path.join(HERE, "record.json"), "w") as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
    print("wrote record.json")


if __name__ == "__main__":
    main()
