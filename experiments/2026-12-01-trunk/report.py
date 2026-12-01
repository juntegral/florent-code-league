"""Tables from lines.jsonl (lines.py) -> report.md. python3 -I report.py
Groups: a winner team's side (O(1), we eat rocks, Merch Trader, Clankers) in games that side won, by map; our side in
our losses to each of those teams, by map. Values are medians over game sides (n = sides with the checkpoint)."""
import json, os, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__))
WIN = ("O(1)", "we eat rocks", "Merch Trader", "Clankers")
MAPS = ("sognefjord", "gotland", "hallands", "heimaey", "fano")


def med(a):
    a = [x for x in a if x is not None]
    return round(st.median(a), 2) if a else None


def load():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "lines.jsonl"))]
    return [r for r in rows if "error" not in r]


def group_rows(rows):
    g = collections.defaultdict(list)
    for r in rows:
        X = r["side"]
        team = r["names"][X]
        won = r["ws"] == X
        if r["us"] == X:
            opp = r["names"]["B" if X == "A" else "A"]
            if not won and opp in WIN:
                g[("us-L", opp, r["map"])].append(r)
                g[("us-L", "*", r["map"])].append(r)
            elif won:
                g[("us-W", "*", r["map"])].append(r)
        elif team in WIN and won:
            g[("win", team, r["map"])].append(r)
            g[("win", "*", r["map"])].append(r)
    return g


def snap_stats(rs, R):
    s = [r["snaps"].get(str(R)) or r["snaps"].get(R) for r in rs]
    s = [x for x in s if x]
    if not s:
        return None
    f = lambda k: med([x[k] for x in s])  # noqa: E731
    ratio = lambda k: med([x[k] / x["conn"] if x["conn"] else None for x in s])  # noqa: E731
    return dict(n=len(s), conn=f("conn"), harv=f("harv"), entries=f("entries"), deliv=f("deliv"), worst=f("worst"),
                worst_r=ratio("worst"), mean_cut=f("mean_cut"), spof_r=ratio("spof"), twin=f("twin"), split=f("split"),
                open8=f("open8"), line_bar=f("line_bar"), spk_line=f("spk_line"), bar_n=f("bar_n"),
                bar_line=f("bar_line"), bar_ecore=f("bar_ecore"))


def game_stats(rs, upto=400):
    kills, rest, never, w20 = [], [], 0, 0
    nk = 0
    drops, rec = [], []
    for r in rs:
        k = [x for x in r["kills"] if x[0] < upto]
        kills.append(len(k))
        for d, x, y, t in k:
            nk += 1
            if t is None:
                never += 1
            else:
                rest.append(t)
                w20 += t <= 20
        dd = [x for x in r["drops"] if x[0] < upto]
        drops.append(len(dd))
        rec += [x[3] if x[3] is not None else r["turns"] - x[0] for x in dd]
    return dict(kills=med(kills), restore_med=med(rest), within20=round(w20 / nk, 2) if nk else None,
                never=round(never / nk, 2) if nk else None, drops=med(drops), drop_rec=med(rec),
                tc200=med([r["tc"][1] for r in rs]), tc_end=med([r["tc"][4] for r in rs]))


BANDS = ((1, 1), (2, 2), (3, 4), (5, 8), (9, 99))


def kill_bands(rs, upto=400):
    """X's belts destroyed before round `upto`, by Chebyshev distance from X's core footprint (per game side, mean)."""
    c = collections.Counter()
    for r in rs:
        cx, cy = r["core"]
        for d, x, y, t in r["kills"]:
            if d >= upto:
                continue
            dd = max(max(cx - x, 0, x - (cx + 1)), max(cy - y, 0, y - (cy + 1)))
            for lo, hi in BANDS:
                if lo <= dd <= hi:
                    c[(lo, hi)] += 1
    n = len(rs) or 1
    return " | ".join("%.1f" % (c[b] / n) for b in BANDS)


def btable(g, keys, out):
    out.append("\n#### r400 전에 부서진 우리(그쪽) 벨트 칸, 자기 코어에서 체비셰프 거리별 (판당 평균)\n")
    out.append("| 묶음 | 판 | d1 | d2 | d3-4 | d5-8 | d9+ |")
    out.append("|---|---|---|---|---|---|---|")
    for k in keys:
        rs = g.get(k)
        if rs:
            out.append("| %s | %d | %s |" % (" ".join(k), len(rs), kill_bands(rs)))


COLS = ("n", "conn", "harv", "entries", "deliv", "worst", "worst_r", "mean_cut", "spof_r", "twin", "split", "open8",
        "line_bar", "spk_line", "bar_n", "bar_line", "bar_ecore")
GCOLS = ("kills", "restore_med", "within20", "never", "drops", "drop_rec", "tc200", "tc_end")


def table(g, keys, R, out):
    out.append("\n#### r%d (줄 모양, 중앙값)\n" % R)
    out.append("| 묶음 | 판 | " + " | ".join(COLS) + " |")
    out.append("|---|---|" + "---|" * len(COLS))
    for k in keys:
        rs = g.get(k)
        if not rs:
            continue
        s = snap_stats(rs, R)
        if not s:
            continue
        out.append("| %s | %d | %s |" % (" ".join(k), len(rs), " | ".join(str(s[c]) for c in COLS)))


def gtable(g, keys, out):
    out.append("\n#### r400까지 끊김·복구 (중앙값; within20·never는 끊긴 칸 전체의 몫)\n")
    out.append("| 묶음 | 판 | " + " | ".join(GCOLS) + " |")
    out.append("|---|---|" + "---|" * len(GCOLS))
    for k in keys:
        rs = g.get(k)
        if not rs:
            continue
        s = game_stats(rs)
        out.append("| %s | %d | %s |" % (" ".join(k), len(rs), " | ".join(str(s[c]) for c in GCOLS)))


def main():
    rows = load()
    g = group_rows(rows)
    out = ["# trunk lines: report.py output (lines.jsonl, %d game sides)" % len(rows)]
    keys = []
    for m in MAPS:
        keys += [k for k in sorted(g) if k[2] == m and k[0] == "win"]
        keys += [k for k in sorted(g) if k[2] == m and k[0] == "us-L"]
        keys += [k for k in sorted(g) if k[2] == m and k[0] == "us-W"]
    for R in (100, 200, 300):
        table(g, keys, R, out)
    gtable(g, keys, out)
    allk = [("win", t, "*") for t in WIN] + [("us-L", "*", "*"), ("us-W", "*", "*")]
    g2 = collections.defaultdict(list)
    for k, rs in g.items():
        if k[1] != "*" and k[0] == "win":
            g2[("win", k[1], "*")] += rs
        if k[1] == "*":
            g2[(k[0], "*", "*")] += rs
    for R in (100, 200, 300):
        table(g2, allk, R, out)
    gtable(g2, allk, out)
    btable(g, keys, out)
    btable(g2, allk, out)
    open(os.path.join(HERE, "report.md"), "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
