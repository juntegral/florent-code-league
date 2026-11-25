"""Task 6: frames. Fire frames: server arm replay and paired base1 replay at r_fire, +5, +15, +30 (strip PNG, one per replay);
at most 40 fires, one per arm x opponent first, then arm-lost/base1-won cells, then the rest by map order. Lost-cell frames: for
every cell where the arm lost and base1 won (our first divergence r_div known), both replays at r_div and r_div+15.
Holdout was checked by common.load; tools/replay/render.py refuses held-out games itself. Replays are read from scratch.
  python3 -I experiments/2026-11-25-arg8-material/frames.py [--cap 40]"""
import argparse, glob, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

OUT = os.path.join(common.HERE, "frames")

def render(replay, rounds, out):
    cmd = [sys.executable, "-I", os.path.join(common.ROOT, "tools", "replay", "render.py"), replay, "--rounds",
           ",".join(str(r) for r in rounds), "--out", out, "--cell", "10", "--cols", "%d" % len(rounds)]
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    import re
    m = re.search(r"rounds 0\.\.(\d+)", p.stderr or "")
    if p.returncode != 0 and m:
        last = int(m.group(1))
        rounds = sorted({min(r, last) for r in rounds})
        cmd = [sys.executable, "-I", os.path.join(common.ROOT, "tools", "replay", "render.py"), replay, "--rounds",
               ",".join(str(r) for r in rounds), "--out", out, "--cell", "10", "--cols", "%d" % len(rounds)]
        p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
        print("clamped rounds for %s to %s (game ends at round %d)" % (os.path.basename(out), rounds, last), flush=True)
    if p.returncode != 0:
        print("EXIT %d render %s: %s" % (p.returncode, os.path.basename(replay), p.stderr[-200:]), flush=True)
        return None
    return os.path.relpath(out, common.HERE)

def slug(s):
    return "".join(c if c.isalnum() else "" for c in s)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cap", type=int, default=40)
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    gs, _ = common.load()
    by = {(g["arm"], g["team"], g["map"]): g for g in gs}
    pairs = {(r["arm"], r["ref"], r["team"], r["map"]): r for r in map(json.loads, open(os.path.join(common.HERE, "pairs.jsonl"))) if "gid_a" in r}
    fires = []
    for p in sorted(glob.glob(os.path.join(common.HERE, "fires", "*.json"))):
        d = json.load(open(p))
        if d.get("fires") and d.get("status") in ("reproduced", "diverged_after_dl"):
            fires.append(d)
    def lost(d):
        pr = pairs.get((d["arm"], "base1", d["team"], d["map"]))
        return bool(pr and pr["win_a"] == 0 and pr["win_b"] == 1)
    chosen, seen = [], set()
    for d in sorted(fires, key=lambda d: (not lost(d), common.MAPS.index(d["map"]))):
        k = (d["arm"], d["team"])
        if k not in seen:
            seen.add(k); chosen.append(d)
    rest = sorted([d for d in fires if d not in chosen], key=lambda d: (not lost(d), common.MAPS.index(d["map"]), d["arm"]))
    chosen += rest
    chosen = chosen[:a.cap]
    index = []
    print("$ python3 -I experiments/2026-11-25-arg8-material/frames.py --cap %d  (%d fire games, %d chosen)" % (a.cap, len(fires), len(chosen)), flush=True)
    for d in chosen:
        g, b = by[(d["arm"], d["team"], d["map"])], by[("base1", d["team"], d["map"])]
        if g["holdout"] or b["holdout"]:
            continue
        rf = d["fires"][0][0]
        rr = [rf, rf + 5, rf + 15, rf + 30]
        base = "fire_%s_%s_%s_r%d" % (d["arm"], slug(d["team"]), d["map"], rf)
        f1 = render(g["path"], rr, os.path.join(OUT, base + "_arm.png"))
        f2 = render(b["path"], rr, os.path.join(OUT, base + "_base1.png"))
        index.append({"kind": "fire", "arm": d["arm"], "team": d["team"], "map": d["map"], "r_fire": rf, "rounds": rr, "arm_png": f1, "base1_png": f2, "arm_lost_base1_won": lost(d)})
    for (arm, ref, t, m), pr in sorted(pairs.items()):
        if arm == "base5" or ref != "base1" or not (pr["win_a"] == 0 and pr["win_b"] == 1) or pr.get("r_div") is None:
            continue
        g, b = by[(arm, t, m)], by[("base1", t, m)]
        rr = [pr["r_div"], pr["r_div"] + 15]
        base = "lost_%s_%s_%s_rdiv%d" % (arm, slug(t), m, pr["r_div"])
        f1 = render(g["path"], rr, os.path.join(OUT, base + "_arm.png"))
        f2 = render(b["path"], rr, os.path.join(OUT, base + "_base1.png"))
        index.append({"kind": "lost", "arm": arm, "team": t, "map": m, "r_div": pr["r_div"], "rounds": rr, "arm_png": f1, "base1_png": f2})
    json.dump(index, open(os.path.join(common.HERE, "frames_index.json"), "w"), indent=1)
    print("frames written:", sum((1 if i["arm_png"] else 0) + (1 if i["base1_png"] else 0) for i in index), "PNG for", len(index), "entries")

if __name__ == "__main__":
    main()
