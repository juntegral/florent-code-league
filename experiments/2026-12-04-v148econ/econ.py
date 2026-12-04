"""Why v148 loses the titanium tiebreak (server burst 2026-12-04, Coreflood / Fable / jazz). Standard library only.

  python3 -I experiments/2026-12-04-v148econ/econ.py OUT.jsonl REPLAY...   (file <Opp>_<map>_<SEAT>.r26, SEAT = ours)

Per game and team: Ti collected at checkpoints; harvesters built (first 6 rounds), alive, linked
(graphfeat.flow_features); Ti spent by kind with the engine scale rule (docs/florent-docs.md 1395: floor(scale*base),
scale +1% conveyor/splitter/barrier/mine, +5% harvester, +10% launcher/spike, +20% builder/gunner/sentinel, removed on
destruction), builder attack 2 Ti, heal 1 Ti; ledger check 500 + passive 10/4 rounds + collected - spent - stored;
rounds with stock >= harvester price; our line pieces removed and by what (enemy fire kind / spike / builder attack /
no damage that round = own destroy); builder-rounds by the kind of the builder's next action (econ / def / hop /
attack / heal / none); enemy spikes on our half at r200."""
import json
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
from decode import decode  # noqa: E402
from graphfeat import flow_features, iter_states  # noqa: E402

CPS = (50, 100, 200, 400, 999)
BASE = {"conveyor": 3, "splitter": 6, "harvester": 20, "barrier": 3, "gunner": 20, "sentinel": 30, "launcher": 20,
        "spike": 20, "builder_bot": 30, "mine": 6}
INC = {"conveyor": 1, "splitter": 1, "barrier": 1, "mine": 1, "harvester": 5, "launcher": 10, "spike": 10,
       "builder_bot": 20, "gunner": 20, "sentinel": 20}
LINE = ("conveyor", "harvester", "splitter")
CAT = {"harvester": "econ", "conveyor": "econ", "splitter": "econ", "spike": "def", "sentinel": "def", "gunner": "def",
       "barrier": "def", "mine": "def", "launcher": "hop"}


def one(path):
    base = os.path.basename(path)[:-4]
    opp, mp, us = base.split("_")
    th = "B" if us == "A" else "A"
    d = decode(path, with_entities=True)
    ev, R, life = d["events"], d["rounds"], d["lifetimes"]
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    res = d["result"]
    g = {"game": base, "win": res["winner"] == us, "wc": res["win_condition"], "turns": res["turns"]}
    byr = {}
    for e in ev:
        byr.setdefault(e[0], []).append(e)
    for tag, tm in (("us", us), ("them", th)):
        other = th if tm == us else us
        inc, alive, spent, cnt = 0, {}, {}, {}
        hv_rounds, cash_rounds, scale_at = [], 0, {}
        kill_src, lost_kind = {}, {}
        dmg_round = {}
        for e in ev:
            if e[1] == "damage" and e[3] == tm:
                dmg_round.setdefault(e[2], set()).add(e[0])
        for r in range(len(R)):
            for e in byr.get(r, ()):
                if e[1] == "place" and e[3] == tm and e[4] in BASE:
                    k = e[4]
                    if not (k == "builder_bot" and r == 0 and False):
                        c = int((100 + inc) * BASE[k] // 100)
                        spent[k] = spent.get(k, 0) + c
                    cnt[k] = cnt.get(k, 0) + 1
                    inc += INC[k]
                    alive[e[2]] = k
                    if k == "harvester":
                        hv_rounds.append(r)
                elif e[1] == "remove" and e[3] == tm and e[2] in alive:
                    k = alive.pop(e[2])
                    inc -= INC[k]
                    if k in LINE:
                        lost_kind[k] = lost_kind.get(k, 0) + 1
                        if r not in dmg_round.get(e[2], ()):
                            src = "own_destroy"
                        else:
                            x, y = e[5], e[6]
                            src = "?"
                            for f in byr.get(r, ()):
                                if f[1] == "fire" and f[2] == other and f[6] == x and f[7] == y:
                                    src = "fire_" + str(f[3])
                                elif f[1] == "fire" and f[2] == other and f[3] == "spike" and \
                                        max(abs(f[4] - x), abs(f[5] - y)) <= 1 and src == "?":
                                    src = "spike"
                                elif f[1] == "attack" and f[3] == other and f[6] == x and f[7] == y:
                                    src = "builder_attack"
                        kill_src[src] = kill_src.get(src, 0) + 1
                elif e[1] == "attack" and e[3] == tm:
                    spent["attack"] = spent.get("attack", 0) + 2
                elif e[1] == "heal" and e[3] == tm:
                    spent["heal"] = spent.get("heal", 0) + 1
            scale_at[r] = inc
            if R[r][tm]["titanium"] >= (100 + inc) * 20 // 100:
                cash_rounds += 1
            if r in (200, 999) or r == len(R) - 1:
                g.setdefault(tag + "_spent_at", {})[r] = sum(spent.values())
        last = len(R) - 1
        passive = 10 * (last // 4)
        tc = R[last][tm]["titanium_collected"]
        g[tag] = {"tc": {r: R[r][tm]["titanium_collected"] for r in CPS if r < len(R)},
                  "hv_built": len(hv_rounds), "hv_first6": hv_rounds[:6],
                  "hv_by": {r: sum(1 for x in hv_rounds if x <= r) for r in CPS if r < len(R)},
                  "hv_alive": {r: R[r][tm]["kinds"].get("harvester", 0) for r in CPS if r < len(R)},
                  "spent": spent, "count": cnt, "spent_total": sum(spent.values()),
                  "ledger_resid": 500 + passive + tc - sum(spent.values()) - R[last][tm]["titanium"],
                  "cash_rounds": cash_rounds, "scale_pct_200": 100 + scale_at.get(200, inc),
                  "line_lost": lost_kind, "line_lost_by": kill_src,
                  "builders_max": max(R[r][tm]["kinds"].get("builder_bot", 0) for r in range(len(R)))}
        # builder-rounds by next action
        acts = {}
        tiles_kind = {}
        for e in ev:
            if e[1] == "place" and e[3] == tm:
                tiles_kind[(e[0], e[5], e[6])] = e[4]
        for e in ev:
            if e[3] != tm if e[1] in ("attack", "heal", "build_action") else True:
                continue
            if e[1] == "build_action":
                k = tiles_kind.get((e[0], e[6], e[7]))
                cat = CAT.get(k, "build_" + str(k))
            else:
                cat = e[1]
            acts.setdefault(e[2], []).append((e[0], cat))
        br = {}
        for lf in life:
            if lf["team"] != tm or lf["kind"] != "builder_bot":
                continue
            a = sorted(acts.get(lf["id"], []))
            end = lf["died"] if lf["died"] is not None else len(R)
            i = 0
            for r in range(lf["born"], end):
                while i < len(a) and a[i][0] < r:
                    i += 1
                cat = a[i][1] if i < len(a) else "none"
                br[cat] = br.get(cat, 0) + 1
        g[tag]["builder_rounds"] = br
    # enemy spikes on our half at r200
    def near_us(x, y):
        cu, ct = cores[us], cores[th]
        return (x - cu[0]) ** 2 + (y - cu[1]) ** 2 < (x - ct[0]) ** 2 + (y - ct[1]) ** 2
    al = [lf for lf in life if lf["born"] <= 200 and (lf["died"] is None or lf["died"] > 200)]
    g["espk_half_200"] = sum(1 for lf in al if lf["team"] == th and lf["kind"] == "spike" and near_us(lf["x"], lf["y"]))
    g["ospk_half_200"] = sum(1 for lf in al if lf["team"] == us and lf["kind"] == "spike" and not near_us(lf["x"], lf["y"]))
    link = {}
    want = {r for r in CPS if r < len(R)}
    for st in iter_states(path):
        if st.r in want:
            link[st.r] = (flow_features(st, us)[0]["connected"], flow_features(st, th)[0]["connected"])
    g["linked"] = link
    return g


def main():
    with Pool(2) as p, open(sys.argv[1], "w") as fh:
        for g in p.imap_unordered(one, sys.argv[2:]):
            fh.write(json.dumps(g, sort_keys=True) + "\n")
            fh.flush()


if __name__ == "__main__":
    main()
