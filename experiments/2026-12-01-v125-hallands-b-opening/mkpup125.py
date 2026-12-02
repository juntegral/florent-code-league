"""v125 puppets for hallands seat B (docs/build-v125-hallands-b-opening-2026-12-01.md): the enemy's side (seat A) of our
newest server losses on hallands seat B, scripted with the gauntlet's mkpup.script plus the v122 launcher self-destructs
("lsd", experiments/2026-12-01-v122-sognefjord-tf/mkpup122.py) and the v108 "mineaware" flag for the teams that sense
our hidden mines (TF, Fable Maximus: docs/fable-o1-losses-2026-12-01.md 2절 "mine<-builder_attack").
Replay paths come from games125.json (inv125.py). Writes puppets/<slug>.json.gz here.
  python3 -I mkpup125.py"""
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
GA = os.path.join(ROOT, "experiments", "2026-11-30-gauntlet")
sys.path.insert(0, ROOT + "/tools/replay")
src = open(os.path.join(GA, "mkpup.py")).read()
src = src[:src.rindex("\nmain()")]
G = {"__file__": os.path.join(GA, "mkpup.py"), "__name__": "mkpup"}
exec(compile(src, "mkpup.py", "exec"), G)
script = G["script"]
decode = G["decode"]

# slug -> (game id prefix, game number, our seat, server version, mine-aware)
CELLS = {
    "fab87_hallands_B": ("84f3bfa3", 1, "B", 87, True),   # L r1000 Ti
    "tf88_hallands_B": ("c6254c58", 6, "B", 88, True),    # L r455 core
    "clk85_hallands_B": ("880a78d8", 5, "B", 85, False),  # L r1000 Ti
}


def lsd(path, us):
    """= mkpup122.lsd: the puppet team's launchers that vanished with no damage that round or the one before."""
    TM = "B" if us == "A" else "A"
    d = decode.decode(path, with_entities=True)
    life = d["lifetimes"]
    life = life.values() if isinstance(life, dict) else life
    dmg = {(e[0], e[2]) for e in d["events"] if e[1] == "damage"}
    return [[L["born"], L["died"], L["x"], L["y"]] for L in life
            if L["team"] == TM and L["kind"] == "launcher" and L["died"] is not None
            and (L["died"], L["id"]) not in dmg and (L["died"] - 1, L["id"]) not in dmg]


def main():
    rows = {r["gid"][:8] + "_" + r["gid"][-1]: r for r in json.load(open(os.path.join(HERE, "games125.json")))}
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    for slug, (g, n, seat, ver, aware) in sorted(CELLS.items()):
        r = rows.get("%s_%d" % (g, n))
        if not r or not r["path"]:
            print(slug, "no replay")
            continue
        p = r["path"]
        sc = script(p, seat)
        sc["lsd"] = lsd(p, seat)
        if aware:
            sc["mineaware"] = True
        sc.update({"team": slug.split("_")[0], "map": "hallands", "seat": seat, "version": ver, "src": "%s_g%d" % (g, n)})
        z = gzip.compress(json.dumps(sc, separators=(",", ":")).encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", slug + ".json.gz"), "wb").write(z)
        s = sc["server"]
        print("%s v%d %s %s %s r%d Ti us %s them %s bots=%d lsd=%d aware=%s %dKB" % (
            slug, ver, sc["src"], s["winner"], s["cond"], s["turns"], s["ti_us"], s["ti_them"], len(sc["bots"]),
            len(sc["lsd"]), aware, len(z) // 1024))


if __name__ == "__main__":
    main()
