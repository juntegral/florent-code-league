"""v125: the economy opening of every top team that sat hallands seat B (core (28,28)) in a server game with a replay.
Reads games125.json (inv125.py). Per game, seat B's connected harvesters (graphfeat.flow_graph, = trunk lines.py conn)
at r40 / r60 / r100, harvesters alive at r60 / r100, first five harvester rounds, Ti collected r100 / r200 / end, the
result. Held-out (team, map) pairs are skipped (tools/replay/holdout.py rule b; none of these teams on hallands).
  python3 -I scan125.py [--jobs J] > scan125.txt   (also writes scan125.jsonl)"""
import json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402
import graphfeat as G  # noqa: E402

TOP = {"TF", "Fable Maximus", "Clankers", "O(1)", "Merch Trader", "Pantheon", "Coreflood", "Cookie SE", "we eat rocks"}
HELD = {"potionarcher", "team lazy", "Focalground", "SoloHaHa"}


def conn(st, X):
    g = G.flow_graph(st, X)
    reach = G._reach_core(g)
    h = [p for p, k in g["nodes"].items() if k == "harvester"]
    return sum(1 for p in h if p in reach), len(h)


def one(row):
    p, X = row["path"], "B"
    out = dict(row)
    try:
        for st in G.iter_states(p):
            if st.r in (40, 60, 100):
                out["c%d" % st.r], out["h%d" % st.r] = conn(st, X)
            if st.r >= 100:
                break
        d = D.decode(p, with_entities=True)
        T = d["result"]["turns"]
        out["turns"] = T
        out["ti"] = [d["rounds"][min(r, T - 1)][X]["titanium_collected"] for r in (100, 200, T - 1)]
        out["oti"] = [d["rounds"][min(r, T - 1)]["A"]["titanium_collected"] for r in (100, 200, T - 1)]
        hv = sorted((l["born"], l["x"], l["y"]) for l in d["lifetimes"] if l["team"] == X and l["kind"] == "harvester")
        out["harv"] = hv[:8]
        out["nb100"] = sum(1 for l in d["lifetimes"] if l["team"] == X and l["kind"] == "builder" and l["born"] <= 100)
    except Exception as e:  # noqa: BLE001
        out["error"] = repr(e)[:200]
    return out


def main():
    J = int(sys.argv[sys.argv.index("--jobs") + 1]) if "--jobs" in sys.argv else 2
    us = "--us" in sys.argv   # our own seat-B games from server v78 on (the "before" of this build), scan125_us.jsonl
    if us:
        rows = [r for r in json.load(open(os.path.join(HERE, "games125.json")))
                if r["path"] and r["B"] == "meowsaurus" and (r["verB"] or 0) >= 78 and r["A"] not in HELD]
    else:
        rows = [r for r in json.load(open(os.path.join(HERE, "games125.json")))
                if r["path"] and r["B"] in TOP and r["A"] not in HELD]
    with Pool(J) as pool:
        res = pool.map(one, rows, chunksize=1)
    with open(os.path.join(HERE, "scan125_us.jsonl" if us else "scan125.jsonl"), "w") as f:
        for r in res:
            r = {k: v for k, v in r.items() if k != "path"}
            f.write(json.dumps(r) + "\n")
    res.sort(key=lambda r: (r["B"], -(r.get("c60") or 0), -(r.get("c100") or 0)))
    print("team(B) vs A verB gid | win | conn r40/60/100 | harv r60/100 | first harvesters | Ti r100/r200/end (A end)")
    for r in res:
        if "error" in r:
            print(r["B"], r["gid"][:8], "ERR", r["error"])
            continue
        print("%-14s vs %-14s v%-4s %s_g%s | %s | %s/%s/%s | %s/%s | %s | %s (A %s) nb100=%s" % (
            r["B"][:14], (r["A"] or "")[:14], r["verB"], r["gid"][:8], r["gid"][-1], "W" if r["winner"] == "B" else "L",
            r.get("c40"), r.get("c60"), r.get("c100"), r.get("h60"), r.get("h100"),
            " ".join("r%d(%d,%d)" % h for h in r["harv"][:6]), r["ti"], r["oti"][-1], r.get("nb100")))


if __name__ == "__main__":
    main()
