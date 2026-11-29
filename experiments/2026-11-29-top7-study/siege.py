"""Core siege by spikes: spikes a side places near the ENEMY core, what they kill, how the defender answers.
Usage: python3 -I experiments/2026-11-29-top7-study/siege.py > experiments/2026-11-29-top7-study/siege.jsonl
Definitions: siege spike = a spike with r2 <= 64 to the nearest enemy core tile at birth (extract.py class "enemy_core").
For every (game, attacking side that is top-7 or us):
  n, first round, Chebyshev distance to the enemy core footprint (min / median), median life (rounds),
  victims of siege spikes (the enemy entity took spike damage in its death round or the round before from a siege spike
  within Chebyshev 1), by kind; enemy builders killed on the 12 spawn-ring tiles;
  how siege spikes died: killed by enemy turret / enemy builder / other damage / no damage (own destroy) / alive at end;
  enemy Ti income per round in the 50 rounds before the first siege spike and in rounds +50..+150 after it."""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402


def cheb_fp(p, c):
    """Chebyshev distance from p to the 2x2 core footprint with top-left c."""
    dx = max(c[0] - p[0], 0, p[0] - (c[0] + 1))
    dy = max(c[1] - p[1], 0, p[1] - (c[1] + 1))
    return max(dx, dy)


def main():
    idx = [json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl"))]
    for g in idx:
        if not g.get("replay") or blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
            continue
        D = X.decode.decode(g["replay"], True)
        life, rd, ev = D["lifetimes"], D["rounds"], D["events"]
        N = len(rd)
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        fires = {}
        for e in ev:
            if e[1] == "fire":
                fires.setdefault(e[0], []).append(e)
        dmg = {}
        for e in ev:
            if e[1] == "damage":
                dmg.setdefault(e[2], []).append(e)
        atk = {}
        for e in ev:
            if e[1] == "attack":
                atk.setdefault(e[0], []).append(e)
        for t in "AB":
            o = X.oth(t)
            me = g[t]
            if me["id"] not in TOP7 and me["id"] != US:
                continue
            ct = X.core_tiles(cores[o])
            sp = [l for l in life if l["team"] == t and l["kind"] == "spike" and X.r2_core((l["x"], l["y"]), ct) <= 64]
            row = {"gid": "%s_%s" % (g["match_id"], g["game"]), "map": g["map"], "team": TOP7.get(me["id"], "us"),
                   "opp": TOP7.get(g[o]["id"], "us" if g[o]["id"] == US else g[o]["name"]), "won": D["result"]["winner"] == t,
                   "cond": D["result"]["win_condition"], "rounds": N, "n": len(sp)}
            if sp:
                sp.sort(key=lambda l: l["born"])
                first = sp[0]["born"]
                row["first_r"] = first
                ds = sorted(cheb_fp((l["x"], l["y"]), cores[o]) for l in sp)
                row["dist_min"], row["dist_med"] = ds[0], ds[len(ds) // 2]
                row["dist_hist"] = dict(Counter(ds))
                lives = sorted(((l["died"] if l["died"] is not None else N) - l["born"]) for l in sp)
                row["life_med"] = lives[len(lives) // 2]
                tiles = {(l["x"], l["y"]): l for l in sp}
                vict = Counter()
                ring_bots = 0
                for v in life:
                    if v["team"] != o or v["died"] is None or v["kind"] == "core" or v["died"] >= N - 1:
                        continue
                    hit = False
                    for e in dmg.get(v["id"], []):
                        if e[0] not in (v["died"], v["died"] - 1):
                            continue
                        for f in fires.get(e[0], []):
                            if f[2] == t and f[3] == "spike" and (f[4], f[5]) in tiles and X.cheb((f[4], f[5]), (e[5], e[6])) <= 1:
                                hit = True
                    if hit:
                        vict[v["kind"]] += 1
                        if v["kind"] == "builder_bot" and cheb_fp((v["last_x"], v["last_y"]), cores[o]) == 1:
                            ring_bots += 1
                row["victims"] = dict(vict)
                row["ring_bot_kills"] = ring_bots
                death = Counter()
                for l in sp:
                    if l["died"] is None or l["died"] >= N - 1:
                        death["alive"] += 1
                        continue
                    c = "no_dmg"
                    for e in reversed(dmg.get(l["id"], [])):
                        if e[0] not in (l["died"], l["died"] - 1):
                            continue
                        c = "other"
                        if any(f[2] == o and f[3] in ("gunner", "sentinel") and (f[6], f[7]) == (l["x"], l["y"]) for f in fires.get(e[0], [])):
                            c = "turret"
                        elif any(a[3] == o and (a[6], a[7]) == (l["x"], l["y"]) for a in atk.get(e[0], [])):
                            c = "builder"
                        elif any(f[2] == o and f[3] == "spike" for f in fires.get(e[0], [])):
                            c = "spike"
                        break
                    death[c] += 1
                row["spike_death"] = dict(death)
                tc = lambda k: rd[max(0, min(k, N - 1))][o]["titanium_collected"]  # noqa: E731
                row["opp_income_before"] = round((tc(first) - tc(first - 50)) / 50.0, 2)
                row["opp_income_after"] = round((tc(first + 150) - tc(first + 50)) / 100.0, 2) if first + 150 < N else None
                row["opp_ti_end"] = tc(N - 1)
                row["own_ti_end"] = rd[N - 1][t]["titanium_collected"]
            print(json.dumps(row, sort_keys=True))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
