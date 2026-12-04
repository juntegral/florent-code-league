"""First divergence between two replays of the same map and seats (old vs new version of our bot).
  python3 -I div.py OLD NEW [N]   prints the first round whose update list differs (per team, ids normalised by
  birth order), then the next N rounds of differing updates (default 12) for each side."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D

def stream(path):
    rp = D.read_replay(path)
    idmap = {c.get("id", 0): "core" + D.team_name(c.get("team", 0)) for c in rp["map"]["cores"]}
    team = {c.get("id", 0): D.team_name(c.get("team", 0)) for c in rp["map"]["cores"]}
    kind = {}
    out = []
    n = [0]
    def nid(i):
        return idmap.get(i, "?%d" % i)
    for r, t in enumerate(rp["turns"]):
        row = {"A": [], "B": []}
        for u in t.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"]["entity"]; i = e.get("id", 0)
                if i not in idmap:
                    n[0] += 1; k = D._kind_of(e); idmap[i] = "%s#%d" % (k, n[0]); team[i] = D.team_name(e.get("team", 0)); kind[i] = k
                    p = D._pos(e.get("position"))
                    dr = e.get(k, {}).get("direction") if isinstance(e.get(k), dict) else None
                    row[team[i]].append("place %s %s@%d,%d d%s" % (idmap[i], k, p[0], p[1], dr))
            elif "move_builder_bot" in u:
                m = u["move_builder_bot"]; i = m.get("id", 0); p = D._pos(m.get("to"))
                row[team.get(i, "A")].append("move %s->%d,%d" % (nid(i), p[0], p[1]))
            elif "remove_entity" in u:
                i = u["remove_entity"].get("id", 0); row[team.get(i, "A")].append("remove %s" % nid(i))
            elif "builder_attack" in u:
                m = u["builder_attack"]; i = m.get("id", 0); row[team.get(i, "A")].append("attack %s %s" % (nid(i), D._pos(m.get("target"))))
            elif "builder_build" in u:
                m = u["builder_build"]; i = m.get("id", 0); row[team.get(i, "A")].append("build %s %s" % (nid(i), D._pos(m.get("target"))))
            elif "fire_turret" in u:
                m = u["fire_turret"]; row["?"] = row.get("?", []) + ["fire %s->%s" % (D._pos(m.get("from")), D._pos(m.get("to")))]
        out.append(row)
    return out

a, b = stream(sys.argv[1]), stream(sys.argv[2])
N = int(sys.argv[3]) if len(sys.argv) > 3 else 12
us = os.path.basename(sys.argv[2])[:-4].split("_")[-1]
first = None
for r in range(min(len(a), len(b))):
    if a[r].get("A") != b[r].get("A") or a[r].get("B") != b[r].get("B"):
        first = r; break
print("first divergent round", first, "(our side %s)" % us)
if first is not None:
    shown = 0
    for r in range(first, min(len(a), len(b))):
        for tm in ("A", "B"):
            if a[r].get(tm) != b[r].get(tm):
                print("r%d %s%s OLD: %s" % (r, tm, "(us)" if tm == us else "", "; ".join(a[r].get(tm, []))))
                print("r%d %s%s NEW: %s" % (r, tm, "(us)" if tm == us else "", "; ".join(b[r].get(tm, []))))
        shown += 1
        if shown >= N: break
