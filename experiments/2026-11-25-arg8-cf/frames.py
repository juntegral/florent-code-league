"""Task E: frames of the counterfactual base next to the arm server game at r_div, r_div+5, r_div+15 (clamped to the shorter game),
for every game whose measured scene differs (meas/*.json "d" differs flag), cap 40. tools/replay/render.py (cell 10, 3 frames per strip);
each PNG stacks the arm strip (top, = the server game, local reproduction) and the counterfactual base strip (bottom). Replays are
symlinked under names that carry the match id so render.py's own holdout refusal applies. Replays stay in scratch.
  python3 -I experiments/2026-11-25-arg8-cf/frames.py [--cap 40]"""
import argparse, json, os, re, subprocess, sys
H0 = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H0); sys.path.insert(0, os.path.join(H0, "..", "2026-11-25-arg8-material"))
import common
from PIL import Image, ImageDraw
OUT = os.path.join(H0, "frames"); os.makedirs(OUT, exist_ok=True)
LINK = os.path.join(common.WORK, "cfframes")


def differs(d):
    x = d["d"]
    if x is None:
        return False
    if d["arm"] == "ring":
        return bool(x["differs"])
    return any(r["differs"] for r in x if (d["arm"] != "hold" or r["first_take_of_H_scene"]))


def render(replay, rounds, out):
    cmd = [sys.executable, "-I", os.path.join(common.ROOT, "tools", "replay", "render.py"), replay, "--rounds", ",".join(str(r) for r in rounds),
           "--out", out, "--cell", "10", "--cols", str(len(rounds))]
    p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    m = re.search(r"rounds 0\.\.(\d+)", (p.stderr or "") + (p.stdout or ""))
    used = list(rounds)
    if p.returncode != 0 and m:
        last = int(m.group(1)); used = sorted({min(r, last) for r in rounds})
        cmd[cmd.index("--rounds") + 1] = ",".join(str(r) for r in used); cmd[cmd.index("--cols") + 1] = str(len(used))
        p = subprocess.run(cmd, cwd=common.ROOT, capture_output=True, text=True)
    if p.returncode != 0:
        print("EXIT %d render %s: %s" % (p.returncode, os.path.basename(replay), (p.stderr or p.stdout)[-200:]), flush=True)
        return None
    return used


if __name__ == "__main__":
    cap = 40
    if "--cap" in sys.argv:
        cap = int(sys.argv[sys.argv.index("--cap") + 1])
    ms = [json.load(open(os.path.join(H0, "meas", f))) for f in sorted(os.listdir(os.path.join(H0, "meas")))]
    ms = [d for d in ms if differs(d)]
    order = {"hold": 0, "ring": 1, "risk": 2}
    ms = sorted(ms, key=lambda d: (order[d["arm"]], d["team"], d["map"]))[:cap]
    print("$ python3 -I experiments/2026-11-25-arg8-cf/frames.py --cap %d  (%d games with a differing scene)" % (cap, len(ms)), flush=True)
    os.makedirs(os.path.join(LINK, "arm"), exist_ok=True); os.makedirs(os.path.join(LINK, "cf"), exist_ok=True)
    idx = []
    for d in ms:
        gid = d["gid"]
        W = os.path.join(common.WORK, gid)
        la, lc = os.path.join(LINK, "arm", gid + ".replay26"), os.path.join(LINK, "cf", gid + ".replay26")
        for l, s in ((la, "local.replay26"), (lc, "cf_base.replay26")):
            if os.path.lexists(l):
                os.remove(l)
            os.symlink(os.path.join(W, s), l)
        r = d["r_div"]
        rounds = [r, r + 5, r + 15]
        t1, t2 = os.path.join(LINK, "t_arm.png"), os.path.join(LINK, "t_cf.png")
        ua, uc = render(la, rounds, t1), render(lc, rounds, t2)
        if not ua or not uc:
            continue
        A, C = Image.open(t1), Image.open(t2)
        lab = 16
        im = Image.new("RGB", (max(A.width, C.width), A.height + C.height + 2 * lab), (255, 255, 255))
        dr = ImageDraw.Draw(im)
        dr.text((2, 1), "ARM (server game %s %s %s seat %s) rounds %s" % (d["arm"], d["team"], d["map"], d["seat"], ua), fill=(0, 0, 0))
        im.paste(A, (0, lab))
        dr.text((2, lab + A.height + 1), "COUNTERFACTUAL BASE (ship3d vs react puppet from r_div-1) rounds %s" % uc, fill=(0, 0, 0))
        im.paste(C, (0, 2 * lab + A.height))
        name = "%s_%s_%s_g%s.png" % (d["arm"], "".join(c for c in d["team"] if c.isalnum()), d["map"], gid.rsplit("_", 1)[1])
        im.save(os.path.join(OUT, name))
        idx.append({"png": "frames/" + name, "gid": gid, "arm": d["arm"], "team": d["team"], "map": d["map"], "seat": d["seat"], "r_div": r, "arm_rounds": ua, "cf_rounds": uc})
        print("wrote", name, "arm rounds", ua, "cf rounds", uc, flush=True)
    json.dump(idx, open(os.path.join(H0, "frames_index.json"), "w"), indent=1)
