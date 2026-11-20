#!/usr/bin/env python3
"""Per-game table from tags/*.json (losstag) and gf/*.json (graphfeat series). Counts only, no estimates."""
import json
G = json.load(open("games.json"))
CK = (50, 100, 150, 200, 300, 500, 995)
for g in G:
    k = f"{g['match_id'][:8]}_{g['game']}"
    t = json.load(open(f"tags/{k}.json")); gf = json.load(open(f"gf/{k}.json"))
    m = t["metrics"]; us, th = m["sides"]["us"], m["sides"]["them"]
    print(f"== {k} {g['map']} {'WIN' if g['we_won'] else 'loss'} {g['win_condition']} r{g['rounds']}  turrets us {g['turrets_us']} them {g['turrets_them']}")
    print("  tags:", [(x["tag"], x["round"]) for x in t["tags"]])
    print("  ti us", us["ti_collected"], "final", us["ti_collected_final"], "| them", th["ti_collected"], "final", th["ti_collected_final"])
    print("  volt us", us["volt_collected"], "| them", th["volt_collected"])
    print("  first_harv us", us["first_harvester"], "them", th["first_harvester"], "| builders_lost us", us["builders_lost"], "them", th["builders_lost"])
    print("  killed_by_spike us", us["killed_by_spike"], "first3", us["spike_kill_rounds"][:3], "n", len(us["spike_kill_rounds"]), "| them", th["killed_by_spike"])
    print("  core_first_hit us", us["core_first_hit"], "hpmin", us["core_hp_min"], "| enemy_core_first_hit", m["enemy_core_first_hit"], "them hpmin", th["core_hp_min"])
    print("  strike", {x: m["strike"][x] for x in ("mode", "go", "place", "fire", "max_phase")} if m["strike"] else None, "heals", m["core_heals"], "exec", m["execution"]["tle_turns"], m["execution"]["stdout_errors"], "dmg", m["combat_damage"])
    print("  gf firsts", gf["firsts"])
    rows = {r["r"]: r for r in gf["rows"]}
    for c in CK:
        r = rows.get(c) or rows.get(max(x for x in rows if x <= c))
        print(f"   r{r['r']:4d} harv {r['harv']:2d} conn {r['conn']:2d} them_conn {r['them_conn']:2d} cuts {r['cuts']:2d} cut_cov {r['cut_cov']:2d} cov_spike {r['cut_cov_spike']:2d} harv_cov {r['harv_cov']:2d} ring_cov {r['ring_cov']:2d} share {r['share']:.3f} ore_ti us/them {r['ore_ti_us']}/{r['ore_ti_them']} min_steps {r['min_steps']} min_atk {r['min_atk']}")
