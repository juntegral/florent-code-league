"""v93: beat TF's stored Ti by more end-game conveyor/splitter removals (TF removes its useless conveyors r983-992 on
inari: lower cost scale, cheaper last harvesters). For one map and seat A: every own conveyor/splitter that a live race
builder stands next to in rounds LO..999 (tiles from the local replay of the v93 order) is a candidate ("d" op added in
the first such round, before that builder's ops of the round). Each candidate alone vs an idle bot; then the union of
the candidates that keep (collected, harvesters) and raise stored, then greedy drops if the union loses.
Output: one JSON line per evaluation.
  python3 -I srch93.py BASE SCR MAP OUT.jsonl [LO]"""
import copy, hashlib, json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "bots", "v15"))
import decode  # noqa: E402
from race_sched_v93 import SCHEDS_V93  # noqa: E402
FCODE = "/home/user/florent-code-league/.venv/bin/fcode"
MAPS = "/home/user/florent-code-league/maps"
CORE = {"inari": (2, 11), "varanger": (2, 2)}
IDLE = "class Player:\n    def __init__(self):\n        pass\n\n    def run(self, ct):\n        pass\n"
base, scr, m, out = sys.argv[1:5]
LO = int(sys.argv[5]) if len(sys.argv) > 5 else 960
os.makedirs(os.path.join(scr, "idle"), exist_ok=True)
open(os.path.join(scr, "idle", "main.py"), "w").write(IDLE)
SEAT = SCHEDS_V93[m][CORE[m]]


def play(seat, keep=None):
    sc = copy.deepcopy(SCHEDS_V93)
    sc[m][CORE[m]] = seat
    key = hashlib.sha256(repr(seat).encode()).hexdigest()[:16]
    d = os.path.join(scr, "c", key)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(base, d)
    open(os.path.join(d, "race_sched_v93.py"), "w").write("SCHEDS_V93 = %r\n" % (sc,))
    rep = keep or os.path.join(scr, "r_%s.replay26" % key)
    p = subprocess.run([FCODE, "run", d, os.path.join(scr, "idle"), os.path.join(MAPS, m + ".map26"), "--seed", "1",
                        "--tle", "10", "--json", "--replay", rep], capture_output=True, text=True, timeout=1200)
    tb = sum(1 for x in (p.stderr + p.stdout).splitlines() if "Traceback" in x)
    dd = decode.decode(rep, with_entities=True)
    x = dd["rounds"][-1]["A"]
    res = (x["titanium_collected"], x["kinds"].get("harvester", 0), x["titanium"])
    if not keep:
        os.remove(rep)
    shutil.rmtree(d, ignore_errors=True)
    return res, tb, dd


def pos_at(seat, k, r):
    p = seat["spawns"][k][1:]
    for a in seat["ops"].get(k, []):
        if a[0] == "m" and a[1] < r:
            p = (a[2], a[3])
    return p


def with_d(seat, cands):
    s = copy.deepcopy(seat)
    for k, r, x, y in cands:
        ops = list(s["ops"][k])
        i = next((j for j, a in enumerate(ops) if a[1] >= r), len(ops))
        ops.insert(i, ("d", r, x, y))
        s["ops"][k] = ops
    return s


if __name__ == "__main__":
    fo = open(out, "a")
    base_res, tb, dd = play(SEAT, keep=os.path.join(scr, "base_%s.replay26" % m))
    print("base", base_res, tb)
    alive = {}
    removed_at = {}
    for e in dd["events"]:
        if e[3] != "A" or e[4] not in ("conveyor", "splitter"):
            continue
        if e[1] == "place":
            alive[(e[5], e[6])] = e[0]
        elif e[1] == "remove":
            removed_at[(e[5], e[6])] = e[0]
    cands, seen = [], set()
    for k, (sr, _, _) in enumerate(SEAT["spawns"]):
        dth = SEAT["deaths"][k]
        for r in range(LO, 1000):
            if sr > r or (dth is not None and dth < r):
                continue
            px, py = pos_at(SEAT, k, r)
            for t in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                if t in alive and alive[t] < r and removed_at.get(t, 10 ** 6) > r and t not in seen:
                    seen.add(t)
                    cands.append((k, r, t[0], t[1]))
    print("candidates", len(cands), cands)
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda c: play(with_d(SEAT, [c]))[:2], cands))
    good = []
    for c, (r, tb) in zip(cands, res):
        fo.write(json.dumps({"map": m, "cand": c, "us": r, "tb": tb}) + "\n")
        if r[0] == base_res[0] and r[1] == base_res[1] and r[2] > base_res[2]:
            good.append((r[2] - base_res[2], c))
    good.sort(reverse=True)
    print("good", good)
    chosen = [c for _, c in good]
    while chosen:
        r, tb = play(with_d(SEAT, chosen))[:2]
        fo.write(json.dumps({"map": m, "union": chosen, "us": r, "tb": tb}) + "\n")
        print("union", len(chosen), r, tb)
        if r[0] == base_res[0] and r[1] == base_res[1]:
            break
        chosen = chosen[:-1]
    fo.close()
