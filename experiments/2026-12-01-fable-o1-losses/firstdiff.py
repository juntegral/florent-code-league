#!/usr/bin/env python3
"""First round at which two replays of the same map differ (place/remove/build_action/attack/fire/mine events and
builder moves, per team).  python3 -I firstdiff.py R1 R2 [N]  -> first differing round, the N events around it."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402


def sig(d):
    by = {}
    for e in d["events"]:
        if e[1] in ("place", "remove", "build_action", "attack", "mine"):
            row = (e[1],) + tuple(x for i, x in enumerate(e[2:]) if not (e[1] in ("place", "remove", "build_action", "attack") and i == 0))
            by.setdefault(e[0], []).append(row)
    for l in d["lifetimes"]:
        if l["kind"] == "builder_bot":
            for q in l.get("path", []):
                by.setdefault(q[0], []).append(("move", l["team"], q[1], q[2]))
    return {r: sorted(map(str, v)) for r, v in by.items()}


def main():
    a = D.decode(sys.argv[1], with_entities=True)
    b = D.decode(sys.argv[2], with_entities=True)
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
    sa, sb = sig(a), sig(b)
    for r in range(max(len(a["rounds"]), len(b["rounds"]))):
        if sa.get(r, []) != sb.get(r, []):
            print("first difference r%d" % r)
            print("  only in 1:", [x for x in sa.get(r, []) if x not in sb.get(r, [])][:n])
            print("  only in 2:", [x for x in sb.get(r, []) if x not in sa.get(r, [])][:n])
            return
    print("identical event streams")


if __name__ == "__main__":
    main()
