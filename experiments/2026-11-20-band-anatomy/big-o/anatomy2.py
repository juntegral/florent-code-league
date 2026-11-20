#!/usr/bin/env python3
"""Cross-game table for the repeated-pattern check (K3: a pattern counts only when it repeats in >= 3 games).
Inputs: games.json, anatomy.json (anatomy.py), tags/*.json (losstag), gf/*.json (graphfeat series every 5 rounds).
Counts only. Writes counts.json; prints one line per game per metric family."""
import json
G = json.load(open("games.json"))
A = json.load(open("anatomy.json"))


def gfrow(gf, r):
    rows = {x["r"]: x for x in gf["rows"]}
    k = max((x for x in rows if x <= r), default=None)
    return rows[k] if k is not None else None


def last_rise(series):
    """last round at which our voltium_collected increased (None if never > 0)."""
    prev, lr = 0, None
    for r in sorted(series, key=int):
        v = series[r]
        if v > prev: lr = int(r)
        prev = v
    return lr


tab = {}
for g in G:
    k = f"{g['match_id'][:8]}_{g['game']}"
    a = A[k]; t = json.load(open(f"tags/{k}.json")); gf = json.load(open(f"gf/{k}.json"))
    m = t["metrics"]; us = m["sides"]["us"]; th = m["sides"]["them"]
    ta = a["them_attacks"]
    chain_atk = [x for x in ta if x[1] in ("conveyor", "harvester", "builder_bot,conveyor")]
    core_atk = [x for x in ta if x[1] == "core"]
    lost_chain_builder = sum(a["our_kills_by_src"].get(kd, {}).get("builder", 0) for kd in ("conveyor", "harvester"))
    lost_harv = sum(a["our_kills_by_src"].get("harvester", {}).values())
    vplace = [x for x in a["harv_place"] if x[1] == "us" and x[2] == "volt"]
    vlost = [x for x in a["harv_lost"] if x[1] == "us" and x[2] == "volt"]
    home = [x for x in a["our_turrets_home"] if x[4] <= 6]
    home300 = [x for x in home if x[0] <= 300]
    bdeath = a["our_builder_deaths"]
    row = dict(map=g["map"], src=g["src"], won=g["we_won"], wc=g["win_condition"], rounds=g["rounds"],
               ti200=(us["ti_collected"]["200"], th["ti_collected"]["200"]), ti_final=(us["ti_collected_final"], th["ti_collected_final"]),
               first_harv=(us["first_harvester"], th["first_harvester"]),
               them_bld_our_half=a["them_builder_in_our_half"],
               chain_atk_first=chain_atk[0][0] if chain_atk else None,
               chain_atk_n=(sum(x[0] <= 100 for x in chain_atk), sum(x[0] <= 200 for x in chain_atk), len(chain_atk)),
               our_chain_lost_to_builders=lost_chain_builder, our_harv_lost=lost_harv,
               core_atk_first=core_atk[0][0] if core_atk else None, core_atk_n=len(core_atk),
               core_dmg=a["core_dmg"], core_heals=a["our_heal_core"],
               them_bld_adj_core_rounds=a["them_builders_near_core_rounds"],
               strike={x: m["strike"][x] for x in ("mode", "go", "place", "fire")} if m["strike"] else None,
               vcol=(a["vcol_series"].get("100"), a["vcol_series"].get("200"), a["vcol_series"].get(str(g["rounds"] - 1))),
               vcol_last_rise=last_rise(a["vcol_series"]),
               volt_harv_placed=[x[0] for x in vplace], volt_harv_lost=[(x[0], x[3]) for x in vlost],
               our_home_turrets_by300=len(home300), our_home_turrets=len(home),
               them_turrets_our_half=sum(1 for x in a["them_turrets"] if x[4]),
               them_turret_first=a["them_turrets"][0][:2] if a["them_turrets"] else None,
               our_builder_deaths=(len(bdeath), sorted(set(x[1] for x in bdeath))),
               our_kills_on_their_builders=a["them_kills_by_src"].get("builder_bot", {}),
               them_harv_our_half=len(a["them_harv_our_half"]),
               conn=[(gfrow(gf, r) or {}).get("conn") for r in (100, 200, 300, 500)],
               them_conn=[(gfrow(gf, r) or {}).get("them_conn") for r in (100, 200, 300, 500)],
               share=[(gfrow(gf, r) or {}).get("share") for r in (50, 100, 200)],
               ti_stock=[(a["stock"].get(str(r), {}).get("us") or [None])[0] for r in (200, 300, 500)])
    tab[k] = row
    print(f"== {k} {g['map']} {g['src']} {'WIN' if g['we_won'] else 'loss'} {g['win_condition']} r{g['rounds']}")
    for kk, vv in row.items():
        if kk in ("map", "src", "won", "wc", "rounds"): continue
        print(f"   {kk}: {vv}")

L = [k for k in tab if not tab[k]["won"]]
W = [k for k in tab if tab[k]["won"]]
cnt = lambda ks, f: [k for k in ks if f(tab[k])]
C = {
 "losses": len(L), "wins": len(W),
 "L_ti200_us_lt_them": cnt(L, lambda r: r["ti200"][0] < r["ti200"][1]),
 "L_ti200_us_le_0.67_them": cnt(L, lambda r: r["ti200"][0] <= 0.67 * r["ti200"][1]),
 "L_first_harv_them_earlier": cnt(L, lambda r: r["first_harv"][1] < r["first_harv"][0]),
 "W_first_harv_them_earlier": cnt(W, lambda r: r["first_harv"][1] < r["first_harv"][0]),
 "L_them_builder_our_half_by_r40": cnt(L, lambda r: r["them_bld_our_half"] is not None and r["them_bld_our_half"] <= 40),
 "L_chain_attack_by_r70": cnt(L, lambda r: r["chain_atk_first"] is not None and r["chain_atk_first"] <= 70),
 "W_chain_attack_by_r70": cnt(W, lambda r: r["chain_atk_first"] is not None and r["chain_atk_first"] <= 70),
 "L_chain_lost_to_builders_ge20": cnt(L, lambda r: r["our_chain_lost_to_builders"] >= 20),
 "W_chain_lost_to_builders_ge20": cnt(W, lambda r: r["our_chain_lost_to_builders"] >= 20),
 "L_core_attacked_by_builders": cnt(L, lambda r: r["core_atk_n"] > 0),
 "L_core_destroyed": cnt(L, lambda r: r["wc"] == "core_destroyed"),
 "L_strike_never_fire": cnt(L, lambda r: r["strike"] and r["strike"]["fire"] is None),
 "L_strike_never_go": cnt(L, lambda r: r["strike"] and r["strike"]["go"] is None),
 "L_strike_go_no_place": cnt(L, lambda r: r["strike"] and r["strike"]["go"] is not None and r["strike"]["place"] is None),
 "W_strike_fire": cnt(W, lambda r: r["strike"] and r["strike"]["fire"] is not None),
 "L_vcol_r100_lt_200": cnt(L, lambda r: (r["vcol"][0] or 0) < 200),
 "W_strike_vcol_r100_ge_300": cnt([k for k in W if tab[k]["strike"]["mode"] == "war"], lambda r: (r["vcol"][0] or 0) >= 300),
 "L_no_home_turret_by300": cnt(L, lambda r: r["our_home_turrets_by300"] == 0),
 "L_them_turrets_our_half_ge5": cnt(L, lambda r: r["them_turrets_our_half"] >= 5),
 "L_ti_stock_r300_ge1000": cnt(L, lambda r: (r["ti_stock"][1] or 0) >= 1000),
}
for k, v in C.items():
    print(k, v if isinstance(v, int) else f"{len(v)}: {v}")
json.dump({"table": tab, "counts": C}, open("counts.json", "w"), indent=1)
