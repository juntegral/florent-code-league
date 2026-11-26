"""Review recount (independent reviewer of docs/verdict-arg10.md) from relay26.json, count26.json, p5_26.json only (no replay, no game).
P1: starts, deliv misfires, first-act classes per opponent, unexplained codes, cost cases (cost_gt_delivered), r_c - r0 of hits, the reaction
facts (same-line spikes arm vs cf) in both views. P5: trials, hits, swaps, misfires (ga/na/da), w1 and w2 end branches, e1 harvester alive at
s-1 in truth, opponent-puppet divergence inside [s, s+190], trial class by the earlier end under the strict list of §16/§17.
  python3 -I experiments/2026-11-26-arg10-material/review_recount.py"""
import collections, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda n: json.load(open(os.path.join(HERE, n)))
EXPL = {"spike_new", "h_dead_truth", "outside_missing", "gameover", "occupied_enemy", "nopath", "end", "interrupted", "race_lost_explained", "deliv_connected"}
cnt = J("count26.json")
print("P1 starts", sum(v["starts"] for v in cnt.values()), "deliv", sum(v["deliv"] for v in cnt.values()),
      "deliv_mis(r)", sum(v["deliv_mis"] for v in cnt.values()), "deliv_mis(r-1..r+1 all)", sum(v["deliv_mis_any"] for v in cnt.values()),
      "second", sum(v["second"] for v in cnt.values()), "interrupted", sum(v["interrupted"] for v in cnt.values()),
      "held", sum(v["held"] for v in cnt.values()), "core_hold", sum(v["core_hold"] for v in cnt.values()),
      "games with act", sum(1 for v in cnt.values() if v["starts"]))
per = collections.defaultdict(collections.Counter)
for row in J("relay26.json"):
    for view in ("server_view", "samepuppet_view"):
        sv = row.get(view) or {}
        f = sv.get("first_act_info")
        if not f:
            continue
        if f["code"] == "reconnected_stays":
            cls = "hit" if f["hit_cf_cut"] else ("nd_cf_conn" if f["not_distinguishable_cf_conn"] else "other_stay")
        else:
            cls = ("explained" if f["code"] in EXPL else "unexplained:" + f["code"])
        if view == "server_view":
            per[row["team"]][cls.split(":")[0]] += 1
        ra, rc = f.get("reaction_arm_40") or {}, f.get("reaction_cf_40") or {}
        c = f.get("cost")
        print(view[:6], row["team"][:8], row["map"], "code", f["code"], "class", cls, "r0", f["r0"], "r_c", f["r_c"],
              "r_c-r0", (f["r_c"] - f["r0"]) if f["r_c"] else None,
              "cost", (c["cost_ti"], c["delivered_ti"], c["cost_gt_delivered"]) if c else None,
              "same-line arm/cf", ra.get("spikes_same_line"), rc.get("spikes_same_line"),
              "elsewhere arm/cf", ra.get("spikes_elsewhere_le6"), rc.get("spikes_elsewhere_le6"))
print("P1 first-act classes per opponent (server view):", {k: dict(v) for k, v in per.items()})
P5_EXPL = {"plan_far", "other:finish_blocked:replan_nopath"}
tri = hits = swaps = 0
w1 = collections.Counter(); w2 = collections.Counter(); alive = collections.Counter(); div_in = 0; nore = 0; strict = collections.Counter()
ga = na = da = skip = 0
for row in J("p5_26.json"):
    sv = row["server_view"]; c = sv.get("counts", {})
    skip += c.get("skip", 0); ga += c.get("ga", 0); na += c.get("na", 0); da += c.get("da", 0)
    t = sv.get("trial")
    if not t:
        continue
    tri += 1; hits += t["trial_hit"]; swaps += bool(t["freed"].get("swap") or t["ore"].get("swap"))
    f, o = t["freed"], t["ore"]
    w1[f.get("end_branch", "no_other_ore")] += 1
    ends = []
    if f.get("gave_other_ore"):
        te = f.get("task_end")
        ends.append(((te or {}).get("r", 10 ** 6), "w1:" + f.get("end_branch")))
    if o.get("given_to_other"):
        nore += 1
        w2[o.get("end_branch")] += 1
        alive[(o.get("arm_conn") or {}).get("alive_at_s1")] += 1
        h = o.get("harm") or {}
        d = h.get("cf_opponent_actions_first_diff_in_[s,s+190]")
        div_in += d is not None and t["s"] <= d <= t["s"] + 190
        te = o.get("task_end")
        ends.append(((te or {}).get("r", 10 ** 6), "w2:" + o.get("end_branch")))
    if not ends:
        strict["no work for w1, e1 to nobody (unlisted)"] += 1
        continue
    ends.sort()
    first = [e for e in ends if e[0] == ends[0][0]]
    lab = "+".join(e[1] for e in first)
    ok = all(e[1].split(":", 1)[1] in P5_EXPL for e in first)
    strict[("explained " if ok else "not explained (strict) ") + lab] += 1
print("P5 trials", tri, "hits", hits, "swaps", swaps, "skip lines", skip, "misfire ga/na/da", ga, na, da)
print("P5 w1 ends", dict(w1)); print("P5 w2 ends (ore path", nore, ")", dict(w2))
print("P5 ore path: e1 harvester alive at s-1 (truth)", dict(alive), "| opponent puppet diverges inside [s, s+190]:", div_in, "of", nore)
print("P5 trial class by earlier end (strict list: plan_far, nopath, new spike, H death explained):")
for k, v in sorted(strict.items()):
    print("  ", v, k)
