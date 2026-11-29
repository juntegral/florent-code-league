"""v36 builder census (2026-11-29) of a local replay for team T: living builders at r50..r400 (every 50), our cost scale
(percent, the ledger rule of experiments/2026-11-29-v35b/ledger.py: 100 + the live entities' shares) at r100/150/300,
Ti stock at r100/200/300, r150 connected Ti harvesters us/them (graphfeat, the lever), builders placed in all.
  python3 -I experiments/2026-11-29-v36/census.py REPLAY T   -> one JSON line"""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-29-v35b"))
import decode as D  # noqa
import ledger as L  # noqa


def census(path, T):
    d = D.decode(path)
    alive, pct, nb, nbuilt = {}, 100, 0, 0
    marks = {r: None for r in (50, 100, 150, 200, 250, 300, 350, 400)}
    sc = {}
    evs = d["events"]
    k = 0
    for r in range(0, 401):
        while k < len(evs) and evs[k][0] < r:
            ev = evs[k]
            k += 1
            if ev[1] == "place" and ev[3] == T and ev[4] != "core":
                alive[ev[2]] = ev[4]
                pct += L.SC[ev[4]]
                if ev[4] == "builder_bot":
                    nb += 1
                    nbuilt += 1
            elif ev[1] == "remove" and ev[2] in alive:
                kd = alive.pop(ev[2])
                pct -= L.SC[kd]
                if kd == "builder_bot":
                    nb -= 1
        if r in marks:
            marks[r] = nb
        if r in (100, 150, 300):
            sc[r] = pct
    rd = d["rounds"]
    ti = [rd[r][T]["titanium"] if r < len(rd) else None for r in (100, 200, 300)]
    led = L.ledger(path, T, 151)
    return {"b": [marks[r] for r in sorted(marks)], "scale": [sc.get(r) for r in (100, 150, 300)], "ti": ti,
            "c150": led["c150"], "built": nbuilt, "winner": d["result"]["winner"], "turns": d["result"].get("turns")}


if __name__ == "__main__":
    print(json.dumps(census(sys.argv[1], sys.argv[2])))
