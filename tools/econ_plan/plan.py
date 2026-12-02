"""Planner driver: map -> layout -> build program -> op rounds -> model score (docs/build-own-econ-plan-2026-12-02.md).

  python3 -I plan.py MAP CX CY [--pulse X,Y] [--builders N] [--iters N] [--seed S] [--out FILE.json]
Prints the model tuple of the best order found and writes it (seat order dict) with --out."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board as B  # noqa: E402
import routes as RT  # noqa: E402
import sched as SC  # noqa: E402
import sim as SM  # noqa: E402
import timing as TM  # noqa: E402


def score(board, core, seat):
    s = SM.Sim(board, core, seat)
    s.run()
    return s.log[-1], s


def make(board, core, plan, nb, pulse_ore, r0=0, r1=None, keep=0, spawn_rounds=None, route_order=None, assign=None,
         inward_pref=None, p2=None):
    pr = None
    if pulse_ore is not None:
        d = len(plan.routes[0]) if plan.routes and plan.routes[0] else 4
        pr = (pulse_ore, r0, r1 if r1 is not None else 999 - d, keep)
    pulse2 = None
    if p2 is not None:
        # p2 = (route dict from pulse2.second_pulse, spawn round, keep)
        rt, sp, kp = p2
        pulse2 = dict(rt, spawn=sp, r0=sp, r1=999 - len(rt["route"]), keep=kp)
    seat, sc = SC.make_order(board, core, plan, nb, spawn_rounds=spawn_rounds, route_order=route_order, pulse=pr,
                             assign=assign, inward_pref=inward_pref, pulse2=pulse2)
    seat["src"] = "own econ planner (tools/econ_plan) %s@%d,%d" % (board.name, core[0], core[1])
    seat["team"] = "A" if tuple(core) == board.cores[0] else "B"
    fixed, t_free, t_fix, skips = TM.fix_rounds(board, core, seat)
    return fixed, t_fix, skips


def main():
    a = sys.argv[1:]
    m, core = a[0], (int(a[1]), int(a[2]))
    b = B.Board(m)
    opt = {a[i]: a[i + 1] for i in range(3, len(a) - 1) if a[i].startswith("--")}
    pulse = tuple(int(x) for x in opt["--pulse"].split(",")) if "--pulse" in opt else None
    nb = int(opt.get("--builders", 3))
    ro = RT.Router(b, core)
    plan = ro.search(pulse, iters=int(opt.get("--iters", 150)), seed=int(opt.get("--seed", 1)))
    print(RT.show(b, plan))
    print("layout cost", plan.cost, "splitters", len(plan.split))
    seat, t, skips = make(b, core, plan, nb, pulse)
    print("model", t, "skips", skips[:3])
    if "--out" in opt:
        json.dump({"seat": seat, "plan": {"groups": plan.groups, "inlets": plan.inlets, "routes": plan.routes,
                                          "split": sorted(plan.split), "pulse": plan.pulse}},
                  open(opt["--out"], "w"), default=list)


if __name__ == "__main__":
    main()
