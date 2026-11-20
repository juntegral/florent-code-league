#!/usr/bin/env python3
"""Paired reading of branch_why.jsonl + branch_why2.jsonl: each alternative against the baseline of the same moment.
Rows whose puppet failure share exceeds 0.10 (judge3's "인형 한계" flag) are counted apart.
Usage: python3 -I experiments/2026-11-21-homecut-why/branch_tables.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LIM = 0.10


def load():
    rows = []
    for n in ("branch_why.jsonl", "branch_why2.jsonl"):
        p = os.path.join(HERE, n)
        if os.path.isfile(p):
            rows += [json.loads(l) for l in open(p)]
    return rows


def main():
    rows = load()
    base = {}
    for o in rows:
        if o["alt"] == "none":
            base[o["label"]] = o
    pairs = [(base[o["label"]], o) for o in rows if o["alt"] != "none" and o["label"] in base]
    print("baselines %d, all reproduced through R+25: %s" % (len(base), all(b["reproduced"] for b in base.values())))
    for typ, alts in (("HIT1", ("local_guard", "audit_noidle")), ("HIT2", ("local_guard", "audit_noidle")),
                      ("SPIKE", ("home_clear", "local_guard")), ("BARRIER", ("audit_noidle", "home_clear", "local_guard")),
                      ("SENTINEL", ("local_guard",))):
        for alt in alts:
            P = [(b, a) for b, a in pairs if b["type"] == typ and a["alt"] == alt]
            if not P:
                continue
            ok = [(b, a) for b, a in P if (a["puppet_fail_share"] or 0) <= LIM]
            print("=" * 100)
            print("%s x %s: %d moments (%d within the puppet limit %.2f)" % (typ, alt, len(P), len(ok), LIM))
            for b, a in P:
                flag = "" if (a["puppet_fail_share"] or 0) <= LIM else "  [puppet %.2f > limit]" % a["puppet_fail_share"]
                if typ.startswith("HIT"):
                    core = "target alive %s -> %s, heals on it %d -> %d, enemy hits on it %d -> %d" % (
                        b["target_alive"], a["target_alive"], b["heals_target"], a["heals_target"], b["enemy_hits_target"], a["enemy_hits_target"])
                elif typ in ("SPIKE", "SENTINEL"):
                    core = "turret alive %s -> %s, our losses beside %d -> %d, heals beside %d -> %d, our spikes %d -> %d" % (
                        b["turret_alive"], a["turret_alive"], b["our_losses_beside"], a["our_losses_beside"], b["heals_target"],
                        a["heals_target"], b["our_spikes"], a["our_spikes"])
                else:
                    core = "entrance tiles held by the enemy at end %d -> %d, our hits on the ring %d -> %d, ring barriers removed %d -> %d" % (
                        b["entrance_enemy_end"], a["entrance_enemy_end"], b["our_hits_ring"], a["our_hits_ring"],
                        b["ring_barriers_removed"], a["ring_barriers_removed"])
                print("  %-22s %s | conn end %d -> %d (min %d -> %d) | Ti end %d -> %d | builders lost %d -> %d | enemy spikes near %d -> %d | wealth_end %s -> %s%s" % (
                    a["label"], core, b["conn_end"], a["conn_end"], b["conn_min"], a["conn_min"], b["ti_end"], a["ti_end"],
                    b["our_builders_lost"], a["our_builders_lost"], b["enemy_spikes_near"], a["enemy_spikes_near"],
                    b["judge"].get("wealth_end"), a["judge"].get("wealth_end"), flag))
            if typ.startswith("HIT"):
                print("  within the limit: target saved (dead in baseline, alive in branch) %d of %d; conn_end higher %d, lower %d" % (
                    sum(1 for b, a in ok if not b["target_alive"] and a["target_alive"]), sum(1 for b, a in ok if not b["target_alive"]),
                    sum(1 for b, a in ok if a["conn_end"] > b["conn_end"]), sum(1 for b, a in ok if a["conn_end"] < b["conn_end"])))
            elif typ in ("SPIKE", "SENTINEL"):
                print("  within the limit: turret killed (alive in baseline, dead in branch) %d of %d; fewer losses beside %d, more %d; conn_end higher %d, lower %d" % (
                    sum(1 for b, a in ok if b["turret_alive"] and not a["turret_alive"]), sum(1 for b, a in ok if b["turret_alive"]),
                    sum(1 for b, a in ok if a["our_losses_beside"] < b["our_losses_beside"]),
                    sum(1 for b, a in ok if a["our_losses_beside"] > b["our_losses_beside"]),
                    sum(1 for b, a in ok if a["conn_end"] > b["conn_end"]), sum(1 for b, a in ok if a["conn_end"] < b["conn_end"])))
            else:
                print("  within the limit: fewer entrance tiles held at end %d, more %d, same %d; conn_end higher %d, lower %d" % (
                    sum(1 for b, a in ok if a["entrance_enemy_end"] < b["entrance_enemy_end"]),
                    sum(1 for b, a in ok if a["entrance_enemy_end"] > b["entrance_enemy_end"]),
                    sum(1 for b, a in ok if a["entrance_enemy_end"] == b["entrance_enemy_end"]),
                    sum(1 for b, a in ok if a["conn_end"] > b["conn_end"]), sum(1 for b, a in ok if a["conn_end"] < b["conn_end"])))


if __name__ == "__main__":
    main()
