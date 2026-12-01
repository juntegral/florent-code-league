#!/usr/bin/env python3
"""Who damaged one enemy builder: python3 -I killer.py REPLAY OUR_SEAT BORN_ROUND -> damage events on the enemy builder born
that round (first one), with the shooters / attackers of ours that could have done it that round (fire events ending on
its tile, builder attacks on its tile, our spikes within Chebyshev 1)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools", "replay"))
import decode as D  # noqa: E402

p, us, born = sys.argv[1], sys.argv[2], int(sys.argv[3])
th = "B" if us == "A" else "A"
d = D.decode(p, with_entities=True)
tgt = [l for l in d["lifetimes"] if l["team"] == th and l["kind"] == "builder_bot" and l["born"] == born][0]
print("target", tgt["id"], "born", tgt["born"], "died", tgt["died"])
spikes = [l for l in d["lifetimes"] if l["team"] == us and l["kind"] == "spike"]
for e in d["events"]:
    if e[1] == "damage" and e[2] == tgt["id"]:
        r, x, y = e[0], e[5], e[6]
        fires = [f for f in d["events"] if f[0] == r and f[1] == "fire" and f[2] == us and tuple(f[6:8]) == (x, y)]
        atk = [a for a in d["events"] if a[0] == r and a[1] == "attack" and a[3] == us and tuple(a[6:8]) == (x, y)]
        sp = ["(%d,%d)b%d" % (s["x"], s["y"], s["born"]) for s in spikes if s["born"] <= r and
              (s["died"] is None or s["died"] >= r) and max(abs(s["x"] - x), abs(s["y"] - y)) <= 1]
        print("r%d at (%d,%d) dmg %s hp %s | fires %s | attacks %s | our spikes beside %s" % (
            r, x, y, e[7], e[8], [f[3:6] for f in fires], [a[4:6] for a in atk], sp))
ms = [e for e in d["events"] if e[1] == "mine" and e[3] == tgt["id"]]
print("mine", ms)
