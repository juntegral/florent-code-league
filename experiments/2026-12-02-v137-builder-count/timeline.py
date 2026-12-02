"""v137: one game's builder timeline, both teams, every STEP rounds.

Usage: python3 -I timeline.py REPLAY [STEP=25]
Columns per team: builders alive (home = within d^2 <= 36 of own core), stock Ti, Ti collected, harvesters, and the
builder-rounds of the window by action (e eco build, d turret/barrier/mine build near own core, o same near the enemy
core, h heal, a attack, n no action), plus spawns / deaths in the window.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode as D  # noqa: E402

ECO = ("harvester", "conveyor", "splitter")


def main():
    path = sys.argv[1]
    step = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    d = D.decode(path, with_entities=True)
    T = len(d["rounds"])
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    placed = {}
    for e in d["events"]:
        if e[1] == "place":
            placed[(e[0], e[3], e[5], e[6])] = e[4]
    acts = {}
    for e in d["events"]:
        if e[1] == "build_action":
            r, bid, tm, tx, ty = e[0], e[2], e[3], e[6], e[7]
            kind = placed.get((r, tm, tx, ty)) or placed.get((r + 1, tm, tx, ty))
            if kind in ECO or kind is None:
                c = "e"
            else:
                oc, ec = cores[tm], cores["B" if tm == "A" else "A"]
                c = "d" if (tx - oc[0]) ** 2 + (ty - oc[1]) ** 2 <= (tx - ec[0]) ** 2 + (ty - ec[1]) ** 2 else "o"
            acts.setdefault((bid, r), c)
        elif e[1] == "heal":
            acts.setdefault((e[2], e[0]), "h")
        elif e[1] == "attack":
            acts.setdefault((e[2], e[0]), "a")
    life = [x for x in d["lifetimes"] if x["kind"] == "builder_bot"]
    pos_at = {}
    for x in life:
        p = (x["x"], x["y"])
        path = {q[0]: (q[1], q[2]) for q in x.get("path", [])}
        end = x["died"] if x["died"] is not None else T
        for r in range(x["born"], end):
            if r in path:
                p = path[r]
            pos_at[(x["id"], r)] = p
    print("map", d["header"].get("width"), d["header"].get("height"), "cores", cores, "winner", d["result"]["winner"],
          d["result"]["win_condition"], "turns", T)
    for tm in ("A", "B"):
        print("\nteam", tm)
        print("  r0-r1     alive home  ti   tic   harv  e  d  o  h  a  n  | spawns deaths")
        L = [x for x in life if x["team"] == tm]
        oc = cores[tm]
        for r0 in range(0, T, step):
            r1 = min(T, r0 + step)
            alive = [x for x in L if x["born"] <= r0 and (x["died"] is None or x["died"] > r0)]
            home = sum(1 for x in alive if (x["id"], r0) in pos_at and
                       (pos_at[(x["id"], r0)][0] - oc[0]) ** 2 + (pos_at[(x["id"], r0)][1] - oc[1]) ** 2 <= 36)
            c = {k: 0 for k in "edohan"}
            for x in L:
                end = x["died"] if x["died"] is not None else T
                for r in range(max(r0, x["born"] + 1), min(r1, end)):
                    c[acts.get((x["id"], r), "n")] += 1
            row = d["rounds"][r0][tm]
            sp = [x["born"] for x in L if r0 <= x["born"] < r1]
            de = [x["died"] for x in L if x["died"] is not None and r0 <= x["died"] < r1]
            print("  %4d-%4d %5d %4d %5d %5d %4d %3d%3d%3d%3d%3d%4d  | %s %s" % (
                r0, r1, len(alive), home, row["titanium"], row["titanium_collected"], row["kinds"].get("harvester", 0),
                c["e"], c["d"], c["o"], c["h"], c["a"], c["n"], sp or "", de or ""))


if __name__ == "__main__":
    main()
