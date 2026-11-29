"""How cores die: for every game a top-7 side (or us) won by core_destroyed, what hit the enemy core and from where.
Usage: python3 -I experiments/2026-11-29-top7-study/killers.py > experiments/2026-11-29-top7-study/killers.jsonl
Per game: kill round, first core-damage round, shots at the core by kind (sentinel/gunner: fire events whose target tile is
in the core footprint; builder: attack events on a core tile), the attacker's turrets alive at the first core damage with
their Chebyshev distance to the enemy core footprint, the attacker's ammo / Voltium collected then, rounds from first
Voltium harvester to first core damage, and the defender's turrets (gunner/sentinel) alive near its own core (r2 <= 64)."""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import TOP7, US, blocked  # noqa: E402
import extract as X  # noqa: E402
from siege import cheb_fp  # noqa: E402


def main():
    for g in (json.loads(l) for l in open(os.path.join(HERE, "games_index.jsonl"))):
        if not g.get("replay") or g["win_condition"] != "core_destroyed" or blocked(g["match_id"], g["map"], [g["A"]["id"], g["B"]["id"]]):
            continue
        t = g["winner_side"]
        o = X.oth(t)
        if g[t]["id"] not in TOP7 and g[t]["id"] != US:
            continue
        D = X.decode.decode(g["replay"], True)
        life, rd, ev = D["lifetimes"], D["rounds"], D["events"]
        N = len(rd)
        cores = {c["team"]: tuple(c["pos"]) for c in D["header"]["cores"]}
        fp = set(X.core_tiles(cores[o]))
        shots = Counter()
        for e in ev:
            if e[1] == "fire" and e[2] == t and (e[6], e[7]) in fp:
                shots[e[3]] += 1
            elif e[1] == "attack" and e[3] == t and (e[6], e[7]) in fp:
                shots["builder"] += 1
        first = next((x["r"] for x in rd if x[o]["core_hp"] < 500), None)
        alive = lambda l, r: l["born"] <= r and (l["died"] is None or l["died"] > r)  # noqa: E731
        tur = [l for l in life if l["team"] == t and l["kind"] in ("sentinel", "gunner", "launcher") and first is not None and alive(l, first)]
        near = [(l["kind"], cheb_fp((l["x"], l["y"]), cores[o]), l["born"]) for l in tur if cheb_fp((l["x"], l["y"]), cores[o]) <= 6]
        dturr = [l for l in life if l["team"] == o and l["kind"] in ("sentinel", "gunner") and first is not None and alive(l, first)
                 and X.r2_core((l["x"], l["y"]), X.core_tiles(cores[o])) <= 64]
        env = D["header"]["rows"]
        vh = [l["born"] for l in life if l["team"] == t and l["kind"] == "harvester" and env[l["y"]][l["x"]] == "4"]
        print(json.dumps({"gid": "%s_%s" % (g["match_id"], g["game"]), "map": g["map"], "team": TOP7.get(g[t]["id"], "us"),
                          "opp": TOP7.get(g[o]["id"], "us" if g[o]["id"] == US else g[o]["name"]), "kill_r": N - 1,
                          "first_core_dmg_r": first, "shots_at_core": dict(shots),
                          "turrets_near_at_first": sorted(near, key=lambda x: x[2]),
                          "ammo_at_first": rd[first][t]["ammo"] if first is not None else None,
                          "volt_coll_at_first": rd[first][t]["voltium_collected"] if first is not None else None,
                          "first_v_harv_r": min(vh) if vh else None,
                          "def_turrets_near_core_at_first": dict(Counter(l["kind"] for l in dturr)),
                          "def_ti_stock_at_first": rd[first][o]["titanium"] if first is not None else None},
                         sort_keys=True))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
