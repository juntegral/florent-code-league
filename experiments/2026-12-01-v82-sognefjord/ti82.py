"""v82 Ti table (docs/build-v82-sognefjord-2026-12-01.md): per sognefjord replay, our seat's Ti collected r100 / r200 / end,
the first Ti harvester on our core-side pair ((6,11)/(6,12) seat A, (29,11)/(29,12) seat B), the first Ti harvester
anywhere, and the result.
  python3 -I experiments/2026-12-01-v82-sognefjord/ti82.py SEAT:REPLAY ...      (SEAT = our seat, A or B)
  python3 -I experiments/2026-12-01-v82-sognefjord/ti82.py --gauntlet DIR ...  (DIR/rep/<team>_sognefjord_<seat>_<bot>_s<n>.replay26)
  python3 -I experiments/2026-12-01-v82-sognefjord/ti82.py --jobs BOT DIR      (DIR/sognefjord_s<n>_<A>_<B>.replay26; BOT's seat)
One line per game; --sum adds the per-bot mean of r100 / r200 Ti and the median first core-side harvester round."""
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "replay"))
import decode  # noqa: E402

PAIR = {"A": ((6, 11), (6, 12)), "B": ((29, 11), (29, 12))}


def one(seat, path):
    d = decode.decode(path, with_entities=True)
    rows = d["header"]["rows"]
    ti = {(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == "2"}
    th = "B" if seat == "A" else "A"
    R = d["rounds"]

    def tc(t, i):
        return R[min(i, len(R) - 1)][t]["titanium_collected"]

    hv = sorted(e["born"] for e in d["lifetimes"] if e["team"] == seat and e["kind"] == "harvester"
                and (e["x"], e["y"]) in ti)
    pair = sorted(e["born"] for e in d["lifetimes"] if e["team"] == seat and e["kind"] == "harvester"
                  and (e["x"], e["y"]) in PAIR[seat])
    res = d["result"]
    w = "W" if res["winner"] == seat else ("L" if res["winner"] == th else "D")
    return {"w": w, "cond": res["win_condition"][:4], "turns": res["turns"], "us100": tc(seat, 100), "th100": tc(th, 100),
            "us200": tc(seat, 200), "th200": tc(th, 200), "usend": tc(seat, 99999), "thend": tc(th, 99999),
            "pair1": pair[0] if pair else None, "hv1": hv[0] if hv else None}


def fmt(tag, r):
    return "%-40s %s %s r%-4d Ti r100 %5d/%5d r200 %5d/%5d end %5d/%5d pair1 %s hv1 %s" % (
        tag, r["w"], r["cond"], r["turns"], r["us100"], r["th100"], r["us200"], r["th200"], r["usend"], r["thend"],
        r["pair1"], r["hv1"])


def main():
    a = sys.argv[1:]
    games = []
    if a[0] == "--gauntlet":
        for dd in a[1:]:
            for p in sorted(glob.glob(os.path.join(dd, "rep", "*_sognefjord_*.replay26"))):
                n = os.path.basename(p)[:-9]
                team, _, seat, bot, s = n.split("_")
                games.append((bot, "%s_%s_%s" % (team, seat, s), seat, p))
    elif a[0] == "--jobs":
        bot, dd = a[1], a[2]
        for p in sorted(glob.glob(os.path.join(dd, "sognefjord_s*.replay26"))):
            n = os.path.basename(p)[:-9]
            _, s, A, B = n.split("_")
            if bot not in (A, B) or (A == B):
                continue
            seat = "A" if A == bot else "B"
            games.append((bot, "%s_%s_vs_%s" % (s, seat, B if seat == "A" else A), seat, p))
    else:
        for x in a:
            seat, p = x.split(":", 1)
            games.append(("-", os.path.basename(p)[:30], seat, p))
    acc = {}
    for bot, tag, seat, p in games:
        r = one(seat, p)
        print(fmt(bot + " " + tag, r))
        acc.setdefault(bot, []).append(r)
    for bot, rs in acc.items():
        n = len(rs)
        p1 = sorted(r["pair1"] if r["pair1"] is not None else 9999 for r in rs)
        print("SUM %s n=%d W=%d r100 %d r200 %d end %d pair1-median %d" % (
            bot, n, sum(r["w"] == "W" for r in rs), sum(r["us100"] for r in rs) / n, sum(r["us200"] for r in rs) / n,
            sum(r["usend"] for r in rs) / n, p1[n // 2]))


main()
