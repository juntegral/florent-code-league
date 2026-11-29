"""record.json of the arg13 material: the headline counts (facts only). python3 -I experiments/2026-11-27-arg13-material/record13.py"""
import json, os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
OPP = ["EMPEROR", "Pantheon", "Torsko", "Cookie", "Erebus"]
G = json.load(open(os.path.join(HERE, "game13_rows.json")))
CF = json.load(open(os.path.join(HERE, "cf13_rows.json")))
PR = json.load(open(os.path.join(HERE, "pre13_rows.json")))
NON = [r for r in G if r["map"] != "oresund"]
CN = [r for r in CF if r["map"] != "oresund"]
per = lambda f, rows: {o: f([r for r in rows if r["opp"] == o]) for o in OPP} | {"all": f(rows)}
rec = {
    "code": "4412e24", "pkg4_upload_hash": "643c39ad7441aeeb", "sample": {"v29_games": 70, "non_oresund": 60, "fresh_v20_games": 56, "fresh_scored_non_oresund": 48},
    "k1_games_mine_le_r150": per(lambda x: sum(1 for r in x if r["k1_mine150"]), NON),
    "k2_games_live_alert_le_r150": per(lambda x: sum(1 for r in x if any(a["live"] for a in r["k2_alerts150"])), NON),
    "m1_mines": per(lambda x: sum(len(r["m1"]) for r in x), NON), "mines_total": per(lambda x: sum(len(r["k1_mines"]) for r in x), NON),
    "m2": per(lambda x: sum(len(r["m2"]) for r in x), NON), "m4": per(lambda x: sum(r["m4"] for r in x), NON),
    "m5_in_vision": per(lambda x: sum(1 for r in x for m in r["m5"] if any(m[3])), NON),
    "w1": per(lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["w1"]), NON), "w2": per(lambda x: sum(1 for r in x for a in r["k2_alerts150"] if a["w2"]), NON),
    "w3": per(lambda x: sum(1 for r in x for b in r["w3_builds"] if b[3] and b[2] != b[3]), NON),
    "oresund_k_lines": sum(r.get("ore_lines", 0) for r in G if r["map"] == "oresund"),
    "k2_dead_upstream_alert_tiles": per(lambda x: sum(1 for r in x for a in r["k2_alerts150"] if not a["live"]), NON),
    "giyeok_classes": {o: dict(Counter(x["div"]["class"] for x in PR["rows"] if x["opp"] == o and x.get("div"))) for o in OPP},
    "n1_spikes": per(lambda x: sum(1 for r in x for s in r["spikes"] if s["cls"] == "n1"), NON),
    "mine_kill_games": per(lambda x: sum(1 for r in x if r["mine_kills"]), NON),
    "k2_scenes": per(lambda x: sum(1 for r in x if r["k2"].get("r_a") is not None), CN), "k2_hit_all": per(lambda x: sum(1 for r in x if r["k2"].get("hit_all")), CN),
    "k2_undist": per(lambda x: sum(1 for r in x if r["k2"].get("undist")), CN), "k2_miss": per(lambda x: sum(1 for r in x if r["k2"].get("branch")), CN),
    "k1_harm_cell": per(lambda x: sum(1 for r in x if (r.get("K1harm") or {}).get("harm_cell")), CN), "k2_harm_cell": per(lambda x: sum(1 for r in x if (r.get("K2harm") or {}).get("harm_cell")), CN),
}
json.dump(rec, open(os.path.join(HERE, "record.json"), "w"), indent=1)
print("record.json written")
