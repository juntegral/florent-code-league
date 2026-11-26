"""Review check (independent reviewer of docs/verdict-arg10.md): the one P1 deliv misfire (Torsko heimaey, u656720375, H (22,2), end r119).
Truth = the server replay (readable map heimaey; holdout checked by common26.load26). Prints: own belts on the 3-tile bundle and their
birth/death rounds and removal cause; at the death round, the builder u656720375's position and whether the dead tile was within its vision
(r2 20, docs/florent-docs.md:958); truth connection of H at r118..r121.
  python3 -I experiments/2026-11-26-arg10-material/review_deliv_misfire.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402
import relay10 as R  # noqa: E402
import scene  # noqa: E402

gs, _ = common.load26()
g = [x for x in gs if x["gid"].startswith("91bcf95a") and x["gid"].endswith("_7")][0]
assert g["map"] == "heimaey" and not g["holdout"], (g["map"], g["holdout"])
T = R.Truth(g["path"], g["seat"])
U = 656720375
H = (22, 2)
tiles = {(22, 10), (22, 11), (22, 12)}


def upos(q, uid):
    for i, s in scene.at(T.G, q).items():
        if s[0] == "builder_bot" and i == uid:
            return (s[1], s[2])
    return None


for i, b in sorted(T.G.born.items(), key=lambda kv: kv[1][0]):
    p = (b[2], b[3])
    if b[4] == T.ours and b[1] in ("conveyor", "splitter") and p in tiles and 60 <= b[0] <= 130:
        d = T.G.died.get(i)
        cause = scene.removal_cause(T.G, i, d, T.ours) if d is not None else None
        pos = upos(d, U) if d is not None else None
        vis = None if pos is None else ((pos[0] - p[0]) ** 2 + (pos[1] - p[1]) ** 2 <= 20)
        print("belt", p, "born", b[0], "died", d, "cause", cause, "u375 pos at death", pos, "in u375 vision", vis)
for q in range(116, 123):
    pos = upos(q, U)
    print("r", q, "H conn", T.conn(q, H), "H alive", T.alive(q, H), "u375 pos", pos,
          "(22,12) in vision" if pos and (pos[0] - 22) ** 2 + (pos[1] - 12) ** 2 <= 20 else "")
