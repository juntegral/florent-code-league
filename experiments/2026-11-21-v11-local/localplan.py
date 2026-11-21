#!/usr/bin/env python3
"""Per-round plan rows of one LOCAL game (a replay made by fcode run here; no server game, no holdout question).
Same reading as experiments/2026-11-20-replay-reading/plan.py plan_rows (store slot 0 head, slot 11 squad word, stock,
titanium, the scale model and need_ti, the blocking reason), taking the replay path directly instead of rr.open_game.
The reason for GO rounds follows bots/v11/strike.py: under salvo.first ("first" = True) "wait-arrival" does not exist.
  python3 -I localplan.py REPLAY SEAT [first]     prints the spans"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-20-replay-reading"))
import decode  # noqa: E402
import plan  # noqa: E402   (store(), need_ti(), SCALE, spans(): pure functions on a replay path)


def plan_rows(path, us, first=False, D=None):
    D = D or decode.decode(path)
    st = plan.store(path, us)
    rows = []
    go_at = None
    for r, row in enumerate(D["rounds"]):
        t = row[us]
        sl = st[r] if r < len(st) and st[r] else None
        head = sl[0] if sl else 0
        valid = (head >> 24) & 1
        phase = (head >> 18) & 7 if valid else None
        sq = sl[11] if sl and len(sl) > 11 else 0
        arrived = (sq >> 16) & 7
        nsq = bin(sq & 127).count("1")
        scale = 1.0 + sum(plan.SCALE.get(k, 0) * v for k, v in t["kinds"].items())
        need = plan.need_ti(scale)
        stock = t["ammo"] // 2 + t["voltium"]
        if phase == 1 and go_at is None:
            go_at = r
        if phase == 0:
            go_at = None
        if phase is None:
            why = "?"
        elif phase == 0:
            why = "volt<60" if stock < 60 else "ti/cands"
        elif phase == 1:
            if arrived == 0:
                why = "no-arrival"
            elif not first and arrived < nsq and r - go_at <= 60:
                why = "wait-arrival"
            elif stock < 140:
                why = "volt<140"
            elif t["titanium"] < min(420, need):
                why = "ti<gate"
            else:
                why = "gate-open?"
        else:
            why = "-"
        rows.append({"r": r, "phase": phase, "squad": nsq, "arrived": arrived, "built": (sq >> 12) & 15,
                     "fire": (sq >> 7) & 1, "stock": stock, "ti": t["titanium"], "scale": round(scale, 2),
                     "need_ti": round(need, 1), "why": why, "kinds": t["kinds"]})
    return rows


if __name__ == "__main__":
    rows = plan_rows(sys.argv[1], sys.argv[2], len(sys.argv) > 3)
    for a, b, v in plan.spans(rows, "why"):
        o = rows[b]
        print("r%d-%d %-12s phase %s stock %d Ti %d need %.0f squad %d arrived %d built %d" % (
            a, b, v, o["phase"], o["stock"], o["ti"], o["need_ti"], o["squad"], o["arrived"], o["built"]))
