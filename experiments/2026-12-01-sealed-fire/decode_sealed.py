"""Decode every cached server replay on a sealed map (inari/oresund/varanger) -> res_sealed.jsonl, one row per (game, side).
Replays live in $SCRATCH/florent/replays (ops/intel.py), never in git. match_info is read inside, never printed."""
import glob, json, multiprocessing as mp, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode
OUR = json.load(open(os.path.join(ROOT, "ops/config.json")))["our_team_id"]
SEAL = ("inari", "oresund", "varanger")

def meta():
    mi = {}
    for f in glob.glob(os.path.join(ROOT, "ops/cache/match_info/*.json")):
        d = json.load(open(f)); m = d["match"]
        for g in d["games"]:
            mi[(m["id"], g["gameNumber"])] = dict(map=g["mapName"], done=m["completedAt"], A=(m["teamAName"], m["teamAId"], m.get("teamAVersion")),
                                                   B=(m["teamBName"], m["teamBId"], m.get("teamBVersion")), ws=g["winnerSide"], wc=g["winCondition"], turns=g["turnsPlayed"])
    return mi

def one(a):
    mid, n, path, md = a
    try:
        d = decode.decode(path, True)
    except Exception as e:  # noqa: BLE001
        return [dict(err=str(e), mid=mid, n=n)]
    last = d["rounds"][-1]; out = []
    for s in "AB":
        t = md[s]; L = [l for l in d["lifetimes"] if l["team"] == s]
        tur = {}
        for l in L:
            if l["kind"] in ("sentinel", "gunner", "launcher", "spike"): tur.setdefault(l["kind"], []).append((l["x"], l["y"], l["born"]))
        edge = sorted({(l["x"], l["y"], l["kind"], l["born"]) for l in L if l["kind"] in ("harvester", "conveyor", "splitter", "barrier") and md["map"] == "oresund" and l["x"] in (12, 17)})[:12]
        out.append(dict(map=md["map"], mid=mid, n=n, side=s, team=t[0], tid=t[1], us=(t[1] == OUR), done=md["done"][:10], rounds=d["result"]["turns"],
                        collected=last[s]["titanium_collected"], stored=last[s]["titanium"], harv=last[s]["kinds"].get("harvester", 0),
                        vcol=last[s]["voltium_collected"], won=(md["ws"] == s), cond=md["wc"], shots=last[s]["shots"], dmg=last[s]["dmg_taken"],
                        turrets=tur, edge=edge, built_h=d["result"]["built"][s].get("harvester", 0)))
    return out

if __name__ == "__main__":
    mi = meta(); jobs = []
    seen = set()
    for dd in glob.glob("/tmp/claude-0/*/*/scratchpad/florent/replays") + glob.glob("/tmp/claude-0/*/scratchpad/florent/replays"):
        for f in os.listdir(dd):
            mid, _, n = f.replace(".replay26", "").rpartition("_game_")
            k = (mid, int(n))
            if k in mi and mi[k]["map"] in SEAL and k not in seen:
                seen.add(k); jobs.append((mid, int(n), os.path.join(dd, f), mi[k]))
    with mp.Pool(4) as p, open(os.path.join(ROOT, "experiments/2026-12-01-sealed-fire/res_sealed.jsonl"), "w") as o:
        for rows in p.imap_unordered(one, jobs, chunksize=4):
            for r in rows: o.write(json.dumps(r) + "\n")
    print(len(jobs), "games")
