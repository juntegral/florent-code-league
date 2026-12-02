"""Op rounds from the model (docs/build-own-econ-plan-2026-12-02.md 3.2절): play the seat order in sim.py with no
skipping (an op waits as long as it must), then give every op the round it was done in. In the engine (same rules) each
op then starts at a round where it can be done, so the race_sched STUCK skip (25 rounds) never fires; the model run
with STUCK 25 must give the same tuple (checked by fix_rounds)."""
import copy

import sim as SM


def fix_rounds(board, core, seat, rounds=1000):
    s1 = SM.Sim(board, core, seat, rounds=rounds)
    s1.stuck_max = 10 ** 9
    s1.run()
    out = copy.deepcopy(seat)
    for k, ops in seat["ops"].items():
        new = []
        for i, a in enumerate(ops):
            r = s1.exec.get((k, i))
            if a[0] in ("q", "p"):
                new.append(tuple(a))
            elif r is None:
                new.append(tuple(a))       # never done (the order ran past the end)
            else:
                new.append((a[0], max(a[1], r)) + tuple(a[2:]))
        out["ops"][k] = new
    s2 = SM.Sim(board, core, out, rounds=rounds)
    s2.run()
    return out, s1.log[-1], s2.log[-1], [e for e in s2.events if e[1] == "skip"]
