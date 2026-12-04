"""Our builder lifetimes: born, died, birth tile, last tile, distance (Chebyshev) of last tile to each core.
  python3 -I builders.py REPLAY"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode as D
p = sys.argv[1]; us = os.path.basename(p)[:-4].split("_")[-1]; th = "B" if us == "A" else "A"
d = D.decode(p, with_entities=True)
co = {c["team"]: c["pos"] for c in d["header"]["cores"]}
ch = lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1]))
for L in d["lifetimes"]:
    if L["team"] == us and L["kind"] == "builder_bot":
        last = (L["last_x"], L["last_y"])
        print("born %4d died %5s  last %-8s d_own %2d d_enemy %2d" % (L["born"], L["died"], last, ch(last, co[us]), ch(last, co[th])))
