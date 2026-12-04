"""Per-game features of the server top-5 bursts (docs/analysis-2026-12-04-variance.md).

  python3 -I experiments/2026-12-04-variance/feat.py OUT.jsonl DIR:VER [DIR:VER ...]

DIR holds <Opp>_<map>_<seat>.r26 (seat = our side per the burst script). One JSON line per game: seat check
(our S_ECORE store word, bots/v16/const.py:34, decodes to the other core), result, and per checkpoint round R:
titanium collected, harvesters, linked harvesters (graphfeat.flow_features), builders, core hp, enemy turrets,
enemy spikes on our half / next to our line, raid kills (enemy conveyor/harvester/splitter removals), our line
losses, core hits by source. Standard library only; 2 processes."""
import json
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402
from graphfeat import flow_features, iter_states  # noqa: E402

CPS = (50, 100, 150, 200, 300, 400, 600)
LINE = ("conveyor", "harvester", "splitter")


def seat_check(d, seat):
    """Does the S_ECORE word (valid | x<<1 | y<<7) of `seat` name the other team's core (any of its 2x2 tiles)?"""
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    oth = "B" if seat == "A" else "A"
    w = d["result"]["communication_last"].get(seat) or []
    w = w[2] if len(w) > 2 else 0
    if not w & 1:
        return None
    x, y = (w >> 1) & 63, (w >> 7) & 63
    return cores[oth][0] <= x <= cores[oth][0] + 1 and cores[oth][1] <= y <= cores[oth][1] + 1


def one(job):
    path, ver = job
    base = os.path.basename(path)[:-4]
    opp, mp, seat = base.split("_")
    d = decode(path, with_entities=True)
    th = "B" if seat == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    res = d["result"]
    g = {"ver": ver, "opp": opp, "map": mp, "seat": seat, "seat_ok": seat_check(d, seat),
         "seat_ok_other": seat_check(d, th), "win": int(res["winner"] == seat), "wc": res["win_condition"],
         "turns": res["turns"], "tc_us": res[seat.lower() + "_titanium_collected"],
         "tc_them": res[th.lower() + "_titanium_collected"]}
    rounds = d["rounds"]
    life = d["lifetimes"]
    ev = d["events"]

    def near_us(x, y):
        cu, ct = cores[seat], cores[th]
        return (x - cu[0]) ** 2 + (y - cu[1]) ** 2 < (x - ct[0]) ** 2 + (y - ct[1]) ** 2

    def hits(team_shooting, core_team):
        tiles = {(cores[core_team][0] + a, cores[core_team][1] + b) for a in (0, 1) for b in (0, 1)}
        src, first = {}, None
        for e in ev:
            if e[1] == "fire" and e[2] == team_shooting and (e[6], e[7]) in tiles:
                k = e[3]
            elif e[1] == "attack" and e[3] == team_shooting and (e[6], e[7]) in tiles:
                k = "builder"
            else:
                continue
            src[k] = src.get(k, 0) + 1
            if first is None:
                first = e[0]
        return src, first

    g["core_hits"], g["first_core_hit"] = hits(th, seat)
    g["ecore_hits"], g["first_ecore_hit"] = hits(seat, th)
    states_at = {}
    want = {r for r in CPS if r < len(rounds)}
    if want:
        for st in iter_states(path):
            if st.r in want:
                states_at[st.r] = (flow_features(st, seat)[0]["connected"], flow_features(st, th)[0]["connected"])
                if st.r == max(want):
                    break
    cp = {}
    for R in CPS:
        if R >= len(rounds):
            continue
        u, t = rounds[R][seat], rounds[R][th]
        alive = [lf for lf in life if lf["born"] <= R and (lf["died"] is None or lf["died"] > R)]
        ours_line = {(lf["x"], lf["y"]) for lf in alive if lf["team"] == seat and lf["kind"] in LINE}
        espk = [lf for lf in alive if lf["team"] == th and lf["kind"] == "spike"]
        espk_half = sum(1 for lf in espk if near_us(lf["x"], lf["y"]))
        espk_line = sum(1 for lf in espk
                        if any((lf["x"] + a, lf["y"] + b) in ours_line for a in (-1, 0, 1) for b in (-1, 0, 1)))

        def died(team, kinds):
            return sum(1 for lf in life if lf["team"] == team and lf["kind"] in kinds and lf["died"] is not None
                       and lf["died"] <= R)
        cp[R] = {"tc_us": u["titanium_collected"], "tc_them": t["titanium_collected"], "ti_us": u["titanium"],
                 "harv_us": u["kinds"].get("harvester", 0), "harv_them": t["kinds"].get("harvester", 0),
                 "conn_us": states_at.get(R, (None, None))[0], "conn_them": states_at.get(R, (None, None))[1],
                 "bld_us": u["kinds"].get("builder_bot", 0), "bld_them": t["kinds"].get("builder_bot", 0),
                 "bdead_us": died(seat, ("builder_bot",)), "bdead_them": died(th, ("builder_bot",)),
                 "hp_us": u["core_hp"], "hp_them": t["core_hp"],
                 "sent_them": t["kinds"].get("sentinel", 0), "sent_us": u["kinds"].get("sentinel", 0),
                 "spk_them": t["kinds"].get("spike", 0), "spk_us": u["kinds"].get("spike", 0),
                 "espk_half": espk_half, "espk_line": espk_line,
                 "raid_kills": died(th, LINE), "line_lost": died(seat, LINE)}
    g["cp"] = cp
    return g


def main():
    out = sys.argv[1]
    jobs = []
    for a in sys.argv[2:]:
        dr, ver = a.rsplit(":", 1)
        for f in sorted(os.listdir(dr)):
            if f.endswith(".r26"):
                jobs.append((os.path.join(dr, f), ver))
    with Pool(2) as p, open(out, "w") as fh:
        for g in p.imap_unordered(one, jobs):
            fh.write(json.dumps(g, sort_keys=True) + "\n")
            fh.flush()
    print("games", len(jobs))


if __name__ == "__main__":
    main()
