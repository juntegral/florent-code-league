"""First divergence of our (and their) events between two server replays of the same map.
  python3 -I div.py OLD NEW [N]   prints the first N differing events per side, round-aligned."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
a, b = D.decode(sys.argv[1]), D.decode(sys.argv[2])
N = int(sys.argv[3]) if len(sys.argv) > 3 else 25
us = os.path.basename(sys.argv[1])[:-4].split("_")[-1]
KEEP = ("place", "remove", "heal", "attack", "build_action")
def evs(d, side):
    return [tuple(e[:2]) + tuple(e[3:]) for e in d["events"] if e[1] in KEEP and len(e) > 3 and e[3] == side]
for side in (us, "B" if us == "A" else "A"):
    ea, eb = evs(a, side), evs(b, side)
    i = 0
    while i < min(len(ea), len(eb)) and ea[i] == eb[i]:
        i += 1
    print("== side", side, "(ours)" if side == us else "(theirs)", "common prefix", i)
    print("  old:", ea[i:i + N])
    print("  new:", eb[i:i + N])
