"""Check the economy model (sim.py) against an engine replay of the same seat order.

  python3 -I validate.py MAP CORE_X CORE_Y ORDER_MODULE:VAR REPLAY [--moves N]
ORDER_MODULE:VAR names a dict {map: {(cx, cy): seat}} in bots/v15 (e.g. race_sched_v142:SCHEDS_V142) or a .py file path.
Prints the first rounds where the model's (collected, harvesters, stored) differs from the replay, and with --moves the
first rounds whose resource moves differ, then a summary line (rounds equal, end tuples)."""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import board as B  # noqa: E402
import decode as D  # noqa: E402
import sim as S  # noqa: E402


def load_order(spec, mapname, core):
    mod, var = spec.split(":")
    if mod.endswith(".py"):
        g = {}
        exec(open(mod).read(), g)
        d = g[var]
    else:
        d = getattr(importlib.import_module(mod), var)
    return d[mapname][tuple(core)]


def replay_moves(path, team, foot):
    rp = D.read_replay(path)
    tl = "a" if team == "A" else "b"
    out = []
    ents = {}
    for turn in rp.get("turns", []):
        mv = []
        for u in turn.get("updates", []):
            if "place_entity" in u:
                e = u["place_entity"]["entity"]
                ents[e.get("id", 0)] = D.team_name(e.get("team", 0))
            if "distribute_resources" in u:
                for m in u["distribute_resources"].get("moves", []):
                    f, t = D._pos(m.get("from")), D._pos(m.get("to"))
                    mv.append((tuple(f), tuple(t)))
        out.append(mv)
    del tl
    return out


def compare(mapname, core, seat, replay, show=8, moves=0):
    b = B.Board(mapname)
    team = "A" if tuple(core) == b.cores[0] else "B"
    sm = S.Sim(b, core, seat, trace=True)
    sm.run()
    dd = D.decode(replay, with_entities=True)
    eng = [(r[team]["titanium_collected"], r[team]["kinds"].get("harvester", 0), r[team]["titanium"]) for r in dd["rounds"]]
    diff = [r for r in range(min(len(eng), len(sm.log))) if tuple(eng[r]) != tuple(sm.log[r])]
    for r in diff[:show]:
        print("r%d engine %s model %s" % (r, eng[r], sm.log[r]))
    if moves:
        em = replay_moves(replay, team, b.foot(core))
        mine = set()
        for r in range(len(sm.moves)):
            for f, t in sm.moves[r]:
                mine.add(f)
        nd = 0
        for r in range(min(len(em), len(sm.moves))):
            e = sorted(m for m in em[r] if m[0] in mine or m[0] in b.foot(core) or b.half_of(core, m[0]))
            s = sorted(sm.moves[r])
            if e != s:
                print("r%d moves engine-only %s model-only %s" % (r, sorted(set(e) - set(s)), sorted(set(s) - set(e))))
                nd += 1
                if nd >= moves:
                    break
    print("rounds %d, equal %d, first diff %s, end engine %s model %s, model events %s" % (
        len(eng), len(eng) - len(diff), diff[0] if diff else None, eng[-1], sm.log[-1], sm.events[:5]))
    return diff, eng, sm


if __name__ == "__main__":
    a = sys.argv[1:]
    mv = int(a[a.index("--moves") + 1]) if "--moves" in a else 0
    seat = load_order(a[3], a[0], (int(a[1]), int(a[2])))
    compare(a[0], (int(a[1]), int(a[2])), seat, a[4], moves=mv)
