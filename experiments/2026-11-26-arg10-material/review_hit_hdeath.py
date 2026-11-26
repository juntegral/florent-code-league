"""Review check (independent reviewer of docs/verdict-arg10.md): for the P1 first acts that reconnected and held (reconnected_stays), the round
H died in the arm (server game) and in the counterfactual (P1 off, react puppet, relay26.json pair.cf_react_replay), and the enemy spikes born
within Chebyshev 1 of H or a bundle/built tile in r0..r0+40 in each (relay10.reaction). Readable maps only (common26.load26 asserts).
  python3 -I experiments/2026-11-26-arg10-material/review_hit_hdeath.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402
import relay10 as R  # noqa: E402

gs, _ = common.load26()
G = {g["gid"]: g for g in gs}
for row in json.load(open(os.path.join(HERE, "relay26.json"))):
    sv = row.get("server_view") or {}
    f = sv.get("first_act_info")
    if not f or f.get("code") != "reconnected_stays":
        continue
    g = G[row["gid"]]
    assert not g["holdout"]
    a = [x for x in sv["acts"] if x["r0"] == f["r0"] and x["u"] == f["u"]][0]
    tiles = set(tuple(t) for t in a["bundle"]) | set(tuple(b["t"]) for b in a["builds"])
    h = tuple(f["h"])
    Ta = R.Truth(g["path"], g["seat"])
    cfp = os.path.join(common.WORK26, row["gid"], row["pair"]["cf_react_replay"])
    Tc = R.Truth(cfp, g["seat"])
    Tr = R.Truth(os.path.join(common.WORK26, row["gid"], row["pair"]["arm_react_replay"]), g["seat"])
    print(row["team"], row["map"], "H", h, "r0", f["r0"], "r_c", f["r_c"],
          "| H death arm", Ta.h_death(h, f["r0"]), "cf", Tc.h_death(h, f["r0"]),
          "| same-line spikes r0..r0+40 arm(server)", R.reaction(Ta, h, tiles, f["r0"], f["r0"] + 40)["spikes_same_line"],
          "cf", R.reaction(Tc, h, tiles, f["r0"], f["r0"] + 40)["spikes_same_line"],
          "| cf conn at r_c+4", Tc.conn(f["r_c"] + 4, h), "hit_cf_cut", f["hit_cf_cut"],
          "| same-puppet arm (react): H death", Tr.h_death(h, f["r0"]), "same-line spikes", R.reaction(Tr, h, tiles, f["r0"], f["r0"] + 40)["spikes_same_line"])
