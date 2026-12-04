"""Core-kill losses: enemy turrets that hit our core (tile, born, died, Chebyshev to our core, shots at core, first
shot), the builder that built each (build_action) and when it entered our half; our builder attack events overall and
on those turrets; our turrets alive (by kind) when the first core shot landed; Ti stock both sides then.
  python3 -I sentinels.py REPLAY..."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402


def ch(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


for path in sys.argv[1:]:
    base = os.path.basename(path)[:-4]
    us = base[-1]
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, life, R = d["events"], d["lifetimes"], d["rounds"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    foot = {t: {(cores[t][0] + a, cores[t][1] + b) for a in (0, 1) for b in (0, 1)} for t in cores}
    cd = lambda p, t: min(ch(p, f) for f in foot[t])  # noqa: E731
    att_all = [e for e in ev if e[1] == "attack" and e[3] == us]
    print("==", base, d["result"]["win_condition"], "turns", d["result"]["turns"], "| our builder attacks total", len(att_all))
    shots = {}
    for e in ev:
        if e[1] == "fire" and e[2] == th and (e[6], e[7]) in foot[us]:
            shots.setdefault((e[4], e[5]), []).append(e[0])
    if not shots:
        continue
    first = min(v[0] for v in shots.values())
    alive = {}
    for lf in life:
        if lf["team"] == us and lf["kind"] in ("gunner", "sentinel", "spike", "launcher") and lf["born"] <= first and \
                (lf["died"] is None or lf["died"] > first):
            alive[lf["kind"]] = alive.get(lf["kind"], 0) + 1
    print("   first core shot", first, "our turrets alive then", alive, "Ti us/them", R[first][us]["titanium"],
          R[first][th]["titanium"], "ammo them", R[first][th]["ammo"], "core hp", R[first][us]["core_hp"])
    for p, rs in sorted(shots.items(), key=lambda kv: kv[1][0]):
        lf = next((l for l in life if l["team"] == th and (l["x"], l["y"]) == p and l["born"] <= rs[0] and
                   (l["died"] is None or l["died"] >= rs[0]) and l["kind"] != "builder_bot"), None)
        if not lf:
            continue
        ba = next((e for e in ev if e[1] == "build_action" and e[3] == th and (e[6], e[7]) == p and e[0] in (lf["born"], lf["born"] - 1)), None)
        info = ""
        if ba:
            bl = next(l for l in life if l["id"] == ba[2])
            ent = None
            for r0 in range(bl["born"], lf["born"] + 1):
                q = (bl["x"], bl["y"])
                for pp in bl.get("path", ()):
                    if pp[0] <= r0:
                        q = (pp[1], pp[2])
                if cd(q, us) < cd(q, th):
                    ent = ent if ent is not None else r0
                else:
                    ent = None
            info = "builder stand %s on our half since %s" % ((ba[4], ba[5]), ent)
        att = sum(1 for e in att_all if (e[6], e[7]) == p and lf["born"] <= e[0])
        dmg = sum(1 for e in ev if e[1] == "damage" and e[2] == lf["id"])
        print("   %s %s born %d died %s d_core %d shots %d first %d last %d | %s | our attacks on it %d, damage events %d" % (
            lf["kind"], p, lf["born"], lf["died"], cd(p, us), len(rs), rs[0], rs[-1], info, att, dmg))
