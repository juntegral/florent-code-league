"""Builds the TFP puppets (tfp_main.py + script_<map>.json from mkscript.py) as upload-shaped folders OUT/tfp_<map>A over a
base bot folder (its main.py becomes real_main.py). Scratch only, never uploaded.
  python3 -I mktfp.py OUT BASEFOLDER [MAP ...]
DUP (variant tfp2_<map>A, a stress test of TF re-sending a builder): each listed builder's script is played a second time
by an extra builder spawned DELAY rounds later on the same tile (if the first one dies on a mine, the copy walks the same
way; if not, the copy's builds find the tiles taken and its sentinels take the nearest free tile that reaches our core)."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "mapgen"))
import mapcodec  # noqa: E402
from mapid_build import board  # noqa: E402
MAPS = "/home/user/florent-code-league/maps"
out, base = sys.argv[1], sys.argv[2]
DUP = {"fano": ((2, 10), (0, 8)), "tjorn": ((4, 12), (3, 12)), "lofoten": ((2, 8), (4, 8), (6, 6))}
for m, var in [(m, v) for m in (sys.argv[3:] or ("fano", "tjorn", "lofoten")) for v in ("tfp", "tfp2")]:
    dst = os.path.join(out, "%s_%sA" % (var, m))
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(base, dst)
    os.rename(os.path.join(dst, "main.py"), os.path.join(dst, "real_main.py"))
    shutil.copy(os.path.join(HERE, "tfp_main.py"), os.path.join(dst, "main.py"))
    w, h, rows, _ = board(mapcodec.read(os.path.join(MAPS, m + ".map26")))
    walls = [[x, y] for y in range(h) for x in range(w) if rows[y][x] in (1, 5)]
    sc = json.load(open(os.path.join(HERE, "script_%s.json" % m)))
    if var == "tfp2":
        for i, dl in DUP[m]:
            b = sc["bots"][i]
            sc["bots"].append({"born": [b["born"][0] + dl] + b["born"][1:],
                               "steps": [[s[0] + dl] + s[1:] for s in b["steps"]]})
    json.dump({"walls": walls, "script": sc}, open(os.path.join(dst, "tfp_cfg.json"), "w"))
    print(dst, "bots", len(sc["bots"]))
