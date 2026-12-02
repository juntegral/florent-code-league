"""Loss finder for a run_set.py folder: for every lost game, the first harmful moments from the decoded replay and a
render strip around the earliest one (docs/build-v16-2026-12-02.md, self-feedback loop).

  python3 -I experiments/2026-12-02-v16/losses.py OUT_DIR [--render] [--only SUBSTR]

Per loss (one line, also appended to OUT_DIR/losses.txt):
  name  end  first_core_dmg  first_harv_lost  first_turret_on_core(kind@x,y r)  core_killer_kinds  render
first_turret_on_core = first enemy sentinel/gunner placed on a line that reaches one of our core tiles (5 straight /
4 diagonal for a sentinel, 3 / 2 for a gunner: R-TUR-02); core_killer_kinds = the kinds of enemy units that fired at a
core tile in the last 30 rounds (from fire_turret events) or builder attacks.
--render writes OUT_DIR/strip_<name>.png: 4 rounds around the earliest of the three moments (tools/replay/render.py)."""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402

args = sys.argv[1:]
d = args[0]
render = "--render" in args
only = args[args.index("--only") + 1] if "--only" in args else ""


def reaches(tx, ty, core, kind):
    st, dg = (5, 4) if kind == "sentinel" else (3, 2)
    cx0, cy0 = core
    for cx in (cx0, cx0 + 1):
        for cy in (cy0, cy0 + 1):
            dx, dy = cx - tx, cy - ty
            if dx == 0 or dy == 0:
                if max(abs(dx), abs(dy)) <= st:
                    return True
            elif abs(dx) == abs(dy) and abs(dx) <= dg:
                return True
    return False


out = []
for f in sorted(glob.glob(os.path.join(d, "*.r26"))):
    n = os.path.basename(f)[:-4]
    if only and only not in n:
        continue
    seat = n.split("_")[-3]
    them = "B" if seat == "A" else "A"
    dd = decode.decode(f, with_entities=True)
    res = dd["result"]
    if res["winner"] == seat:
        continue
    rs = dd["rounds"]
    core = None
    for c in dd["header"]["cores"]:
        if c["team"] == seat:
            core = tuple(c["pos"])
    first_dmg = next((r["r"] for r in rs if r[seat]["core_hp"] < 500), None)
    lt = dd["lifetimes"]
    harv_lost = [x["died"] for x in lt if x["team"] == seat and x["kind"] == "harvester" and x["died"] is not None]
    first_h = min(harv_lost) if harv_lost else None
    tur = None
    for x in lt:
        if x["team"] == them and x["kind"] in ("sentinel", "gunner") and core is not None \
                and reaches(x["x"], x["y"], core, x["kind"]):
            if tur is None or x["born"] < tur[0]:
                tur = (x["born"], x["kind"], x["x"], x["y"])
    # who hit the core in the last 30 rounds
    end = len(rs)
    killers = {}
    pos_kind = {}
    for x in lt:
        pos_kind[(x["x"], x["y"], x["team"])] = x["kind"]
    ctiles = set((core[0] + a, core[1] + b) for a in (0, 1) for b in (0, 1)) if core else set()
    for ev in dd["events"]:
        if ev[0] < end - 30:
            continue
        if ev[1] == "fire" and ev[2] == them and (ev[6], ev[7]) in ctiles:
            k = ev[3] or "?"
            killers[k] = killers.get(k, 0) + 1
        elif ev[1] == "attack" and ev[3] == them and (ev[6], ev[7]) in ctiles:
            killers["builder"] = killers.get("builder", 0) + 1
    moments = [m for m in (first_dmg, first_h, tur[0] if tur else None) if m is not None]
    png = ""
    if render and moments:
        m0 = max(2, min(moments))
        rr = sorted(set(max(0, min(end - 1, m0 + k)) for k in (-6, 0, 6, 14)))
        png = os.path.join(d, "strip_%s.png" % n)
        subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools", "replay", "render.py"), f, "--rounds",
                        ",".join(str(x) for x in rr), "--out", png], capture_output=True)
    line = "%-30s end=%4d %-17s core_dmg=%s harv_lost=%s turret_on_core=%s killers=%s %s" % (
        n, end, res["win_condition"], first_dmg, first_h,
        ("%s@%d,%d r%d" % (tur[1], tur[2], tur[3], tur[0])) if tur else None,
        ",".join("%s:%d" % kv for kv in sorted(killers.items())) or "-", os.path.basename(png))
    print(line, flush=True)
    out.append(line)
with open(os.path.join(d, "losses.txt"), "a") as fo:
    fo.write("\n".join(out) + "\n")
