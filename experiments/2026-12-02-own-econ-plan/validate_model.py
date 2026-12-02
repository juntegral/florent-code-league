"""Model validation (docs/build-own-econ-plan-2026-12-02.md 2절): play known seat orders in the engine (vs an idle bot)
and replay them in tools/econ_plan/sim.py; count the rounds whose (collected, harvesters, stored) tuple is equal.
  python3 -I validate_model.py BASE SCR OUT.jsonl
BASE = an upload folder of bots/v15 (mkup.py --src bots/v15) with race_sched_own wired in."""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "econ_plan"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import board as B  # noqa: E402
import engine_eval as E  # noqa: E402
import sim as SM  # noqa: E402

CASES = [  # (module, var, map, core)
    ("race_sched_v142", "SCHEDS_V142", "varanger", (32, 32)),
    ("race_sched_v142", "SCHEDS_V142", "varanger", (2, 2)),
    ("race_sched_v100u", "SCHEDS_V100U", "varanger", (32, 32)),
    ("race_sched_v100u", "SCHEDS_V100U", "varanger", (2, 2)),
    ("race_sched_v113", "SCHEDS_V113", "inari", (2, 11)),
    ("race_sched_v113", "SCHEDS_V113", "inari", (40, 11)),
    ("race_sched_v100t", "SCHEDS_V100T", "inari", (40, 11)),
    ("race_sched_v92", "SCHEDS_V92", "oresund", (3, 9)),
    ("race_sched_v92", "SCHEDS_V92", "oresund", (25, 9)),
    ("race_sched_data", "SCHEDS", "gotland", (2, 2)),
]


def one(case, base, scr):
    mod, var, m, core = case
    seat = getattr(__import__(mod), var)[m][core]
    b = B.Board(m)
    row = E.evaluate(base, scr, m, core, seat, b.cores, "%s_%s_%d_%d" % (mod, m, core[0], core[1]), curve=True)
    sm = SM.Sim(b, core, seat)
    sm.run()
    eng = [tuple(x) for x in row.pop("curve")]
    eq = sum(1 for r in range(min(len(eng), len(sm.log))) if eng[r] == tuple(sm.log[r]))
    first = next((r for r in range(min(len(eng), len(sm.log))) if eng[r] != tuple(sm.log[r])), None)
    return {"order": "%s:%s" % (mod, var), "map": m, "core": core, "engine": row.get("res"), "model": list(sm.log[-1]),
            "rounds": len(eng), "equal_rounds": eq, "first_diff": first, "tb": row.get("tb"),
            "model_skips": len([e for e in sm.events if e[1] == "skip"])}


def main():
    base, scr, out = sys.argv[1:4]
    with ThreadPoolExecutor(int(os.environ.get("PAR", "3"))) as ex:
        res = list(ex.map(lambda c: one(c, base, scr), CASES))
    with open(out, "w") as f:
        for r in res:
            print(json.dumps(r))
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
