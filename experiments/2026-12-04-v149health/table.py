"""Print loss.jsonl as a per-loss table.  python3 -I table.py loss.jsonl"""
import json
import sys

for line in open(sys.argv[1]):
    g = json.loads(line)
    if g["win"]:
        continue
    e = g["eco"]
    print("== %s  %s turns %d  core_hp_end %s first_core_dmg %s core_hits %s" % (
        g["game"], g["end"], g["turns"], g["core_hp_end"], g["first_core_dmg"], g["core_hits"]))
    print("   eco " + " | ".join("r%s us %d/%dhv/%slink them %d/%dhv/%slink" % (
        r, v["us_tc"], v["us_hv"], v.get("us_link"), v["them_tc"], v["them_hv"], v.get("them_link")) for r, v in e.items())
          + " | final %d vs %d" % tuple(g["final_tc"]))
    print("   hv killed %d %s first %s | line killed %d first %s | line removed w/o enemy %d" % (
        g["hv_killed_n"], g["hv_killed_by"], g["first_hv_killed"], g["line_killed_n"], g["first_line_killed"],
        g["line_removed_no_enemy"]))
    print("   espikes our half %d (first %s, killed %d), our attacks on them %d | our spikes %s mines %s barriers %d heals %d" % (
        len(g["enemy_spikes_our_half"]), g["first_espike"], g["espikes_killed"], g["our_attacks_on_espikes"],
        g["our_spikes"], g["our_mines"], g["our_barriers"], g["our_heals"]))
    for s in g["enemy_spikes_our_half"]:
        if s["kills"] == 0 and s["d_core"] > 4:
            continue
        print("     spk %s born %d died %s dcore %d inlet %s kills %d %s first %s hits %s" % (
            tuple(s["tile"]), s["born"], s["died"], s["d_core"], s["beside_inlet"], s["kills"], s["kills_kind"],
            s["first_kill"], s["hits_taken"]))
        if "stand" in s:
            print("        builder %s stand %s stood %s born %s ourhalf_since %s warn %s within6 %s" % (
                s["builder"], tuple(s["stand"]), s.get("stood_rounds"), s.get("builder_born"), s.get("on_our_half_since"),
                s.get("warning_rounds"), s.get("within6_since")))
            print("        path", s.get("path_tail"))
            for nb in s["our_builders_near"]:
                print("        our b%s dmin %d @%d pos_b %s acts(%d) %s" % (nb["id"], nb["dmin"], nb["at"], tuple(nb["pos_b"]),
                                                                       nb["n_acts"], nb["acts"]))
            if s["our_history_site_stand"]:
                print("        our history on site/stand", s["our_history_site_stand"])
    if g["own_noncv_on_inlet"]:
        print("   own non-conveyor on our inlets", g["own_noncv_on_inlet"])
    if g["idle_builders_60"]:
        print("   builders idle>=60 (id from len tiles) of %d: %s" % (g["builders_total"], g["idle_builders_60"]))
