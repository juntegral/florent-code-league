#!/usr/bin/env python3
"""v102 table: per (map, seat) and arm, paired against base v75, in us-W/L terms.
Gate rows (S/gate_MAP_SEAT.jsonl from g102.py) and puppet rows (S/p_<bot>/res.jsonl, S/p2_<bot>/res.jsonl from the gauntlet
run.py; Ti at r200 and our mines decoded from S/p_<bot>/rep/<cell>_<bot>_s<seed>.replay26, cached in S/ti200.json).
  python3 -I tab102.py S MAP SEAT [ARM ...] [--seeds 1,2,3]"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))


def ti200(S, sub, cell, bot, seed, seat, cache):
    k = "%s/%s/%s/%d" % (sub, cell, bot, seed)
    if k not in cache:
        p = os.path.join(S, sub, "rep", "%s_%s_s%d.replay26" % (cell, bot, seed))
        try:
            import decode
            d = decode.decode(p)
            rr = d["rounds"]
            cache[k] = [rr[min(199, len(rr) - 1)][seat]["titanium_collected"],
                        sum(1 for e in d["events"] if e[1] == "place" and e[3] == seat and e[4] == "mine")]
        except Exception:
            cache[k] = [None, None]
    return cache[k]


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    S, m, seat, arms = a[0], a[1], a[2], a[3:]
    seeds = None
    if "--seeds" in sys.argv:
        seeds = set(int(x) for x in sys.argv[sys.argv.index("--seeds") + 1].split(","))
    bots = ["base"] + arms
    rows = {}
    gp = os.path.join(S, "gate_%s_%s.jsonl" % (m, seat))
    if os.path.exists(gp):
        for l in open(gp):
            r = json.loads(l)
            if r.get("fail") or (seeds and r["seed"] not in seeds):
                continue
            rows[(r["us"], r["opp"], r["seed"])] = (r["us_w"], r.get("us_ti200"), r["us_ti"], r.get("us_mines"), r["turns"],
                                                    r["cond"], r["tb"] + r.get("tle_us", 0))
    cache_p = os.path.join(S, "ti200.json")
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    for sub0 in ("p", "p2"):
        for b in bots:
            name = "v75" if b == "base" else b
            sub = "%s_%s" % (sub0, name)
            rp = os.path.join(S, sub, "res.jsonl")
            if not os.path.exists(rp):
                continue
            for l in open(rp):
                r = json.loads(l)
                cell = r["cell"]
                if not cell.endswith("_%s_%s" % (m, seat)) or (seeds and r["seed"] not in seeds):
                    continue
                t2, mn = ti200(S, sub, cell, name, r["seed"], seat, cache)
                rows[(b, "pup:" + cell.split("_")[0], r["seed"])] = (r["winner"] == "us", t2, r["ti_us"], mn, r["turns"],
                                                                   r["cond"], (r.get("our_tb") or 0) + (r.get("our_tle") or 0))
    json.dump(cache, open(cache_p, "w"))
    opps = sorted(set(k[1] for k in rows))
    print("== %s %s: per opponent, seeds -> W/L, Ti r200 / end, our mines (base | arms) ==" % (m, seat))
    tot = {b: [0, 0, 0, 0, 0, 0, 0, 0] for b in bots}   # games, wins, ti200, tiend, mines, L->W, W->L, errors
    for o in opps:
        for sd in sorted(set(k[2] for k in rows if k[1] == o)):
            line = "%-14s s%-2d" % (o, sd)
            base = rows.get(("base", o, sd))
            for b in bots:
                v = rows.get((b, o, sd))
                if v is None:
                    line += " | %-26s" % "-"
                    continue
                w, t2, te, mn, tu, cond, err = v
                line += " | %s r%-4s %5s %5s m%-3s" % ("W" if w else "L", tu, t2, te, mn)
                if base is not None:
                    T = tot[b]
                    T[0] += 1
                    T[1] += w
                    T[2] += t2 or 0
                    T[3] += te or 0
                    T[4] += mn or 0
                    T[5] += (not base[0]) and w
                    T[6] += base[0] and not w
                    T[7] += err
            print(line)
    print("-- paired totals (games with a base game) --")
    for b in bots:
        T = tot[b]
        n = max(1, T[0])
        print("%-6s games %3d  W %3d  Ti200 %6.0f  TiEnd %6.0f  mines %5.1f  L->W %d  W->L %d  err %d" % (
            b, T[0], T[1], T[2] / n, T[3] / n, T[4] / n, T[5], T[6], T[7]))


if __name__ == "__main__":
    main()
