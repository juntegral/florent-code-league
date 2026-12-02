#!/usr/bin/env python3
"""Tables for docs/launcher-study-2026-12-02.md from the rows of throws.py.

Usage: python3 -I report.py THROWS_JSONL > report.txt
Section A: throws of a builder by an ENEMY launcher. Section B: own throws (opening r<=40 and all raids),
landing-choice ranks among all legal tiles. Games of one match are often identical replays of the same
position (same map, same seats, deterministic bots), so counts are given raw and as distinct scenes
(map, thrower team, round, take-off tile, landing tile).
"""
import json
import statistics
import sys
from collections import Counter, defaultdict

TOP = ["Merch Trader", "Pantheon", "Fable Maximus", "Clankers", "TF"]
SHORT = {"Merch Trader": "Merch", "Pantheon": "Panth", "Fable Maximus": "Fable", "Clankers": "Clank", "TF": "TF"}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    games = {(r["match"], r["game"]): r for r in rows if r["kind"] == "game"}
    throws = [r for r in rows if r["kind"] == "throw"]
    launchers = [r for r in rows if r["kind"] == "launcher"]
    mines = [r for r in rows if r["kind"] == "mine"]
    tname = lambda r, t: games[(r["match"], r["game"])]["teams"][t]  # noqa: E731

    print("# data")
    maps = Counter(g["map"] for g in games.values())
    print("games %d, matches %d, maps %s" % (len(games), len({g["match"] for g in games.values()}), dict(maps)))
    msym = {}
    for g in games.values():
        msym[g["map"]] = (g["W"], g["H"], ",".join(g["sym"]), g["cores"], bool(g["pit"]))
    for m, v in sorted(msym.items()):
        print("  map %-12s %dx%d sym=%s cores=%s pit=%s" % (m, v[0], v[1], v[2], v[3], v[4]))
    pergame_team = Counter()
    for g in games.values():
        for t in "AB":
            pergame_team[g["teams"][t]] += 1
    print("games per team:", dict(pergame_team))
    print("throws total %d; thrower unknown %d; ambiguous %d" % (
        len(throws), sum(1 for t in throws if t["thrower_team"] is None),
        sum(1 for t in throws if t["thrower_team"] == "ambiguous")))

    # ------------------------------------------------------------------ A
    print("\n# A. enemy throws (a launcher throws a builder of the other team)")
    en = [t for t in throws if t["enemy"]]
    scenes = defaultdict(list)
    for t in en:
        thr = tname(t, t["thrower_team"])
        scenes[(t["map"], thr, t["r"], tuple(t["from"]), tuple(t["to"]))].append(t)
    by_team = defaultdict(list)
    for k, v in scenes.items():
        by_team[k[1]].append((k, v))
    print("| thrower | raw throws | distinct scenes | mine kill | pit | in enemy spike reach | died<=5r | victim nearer its own core after | launcher built after victim within 3 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for team in TOP:
        L = by_team.get(team, [])
        raw = sum(len(v) for _, v in L)
        f = lambda pred: sum(1 for _, v in L if pred(v[0]))  # noqa: E731
        print("| %s | %d | %d | %d | %d | %d | %d | %d | %d |" % (
            team, raw, len(L), f(lambda t: t["mine_kill"]), f(lambda t: t["pit_fall"]),
            f(lambda t: bool(t["enemy_spikes_reach"])), f(lambda t: t["died_within5"]),
            f(lambda t: (t["to_owncore_walk"] or 999) < (t["from_owncore_walk"] or 999)),
            f(lambda t: t.get("within3_since") is not None and t["launcher_born"] >= t["within3_since"])))
    print("\nopportunities: launcher-rounds with an enemy builder adjacent at the end of the previous round")
    print("| team | launchers | with enemy adjacent | enemy bots adjacent (sum) | enemy throws (sum) |")
    print("|---|---|---|---|---|")
    for team in TOP:
        L = [l for l in launchers if l["team_name"] == team]
        print("| %s | %d | %d | %d | %d |" % (team, len(L), sum(1 for l in L if l["enemy_adjacent_rounds"]),
                                            sum(l["enemy_adjacent_bots"] for l in L),
                                            sum(l["n_enemy_throws"] for l in L)))
    print("\nrule test: an enemy builder adjacent to our launcher (end of round r-1) -> thrown in round r?")
    print("split by whether one of our mines (alive) lies within throw range r^2<=26 of that launcher")
    print("| team | adjacent, mine in range | thrown | adjacent, no mine in range | thrown |")
    print("|---|---|---|---|---|")
    for team in TOP:
        L = [l for l in launchers if l["team_name"] == team]
        a = [sum(l["opp"]["mine"][i] for l in L) for i in (0, 1)]
        b = [sum(l["opp"]["nomine"][i] for l in L) for i in (0, 1)]
        print("| %s | %d | %d | %d | %d |" % (team, a[0], a[1], b[0], b[1]))
    print("\ntiming of enemy throws (distinct scenes)")
    print("| thrower | trap launchers (born <=2 r before throw) | of which removed by owner (hp>0) | median rounds throw->removal | median mine age at throw | mine laid <=3 r before launcher | median launcher->own core (Chebyshev) | landing far from thrower core (best of legal) | landing nearest victim home (best of legal) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for team in TOP:
        L = [v[0] for _, v in by_team.get(team, [])]
        if not L:
            print("| %s | 0 |" % team)
            continue
        trap = [t for t in L if t["r"] - t["launcher_born"] <= 2]
        rem = [t for t in trap if t["launcher_died"] is not None and (t["launcher_removed_hp"] or 0) > 0]
        mk = [t for t in L if t["mine_kill"] and t.get("mine")]
        print("| %s | %d/%d | %d | %s | %s | %d/%d | %s | %d/%d | %d/%d |" % (
            team, len(trap), len(L), len(rem),
            statistics.median([t["launcher_died"] - t["r"] for t in rem]) if rem else "-",
            statistics.median([t["r"] - t["mine"]["born"] for t in mk]) if mk else "-",
            sum(1 for t in mk if t["launcher_born"] - t["mine"]["born"] <= 3), len(mk),
            statistics.median([t["launcher_core_dist"] for t in L]),
            sum(1 for t in L if "ranks" in t and t["ranks"]["neg_enemycore_walk"][0] == 0), len(L),
            sum(1 for t in L if "ranks" in t and t["ranks"]["owncore_walk"][0] == 0), len(L)))
    print("\nmine-kill scenes: same builder laid the mine and built the launcher; victim attacked/built in the 10 rounds before")
    for team in TOP:
        L = [v[0] for _, v in by_team.get(team, []) if v[0]["mine_kill"] and v[0].get("mine")]
        if not L:
            continue
        same = sum(1 for t in L if t["mine"].get("builder") == t.get("launcher_builder"))
        print("- %s: %d mine kills, same builder %d, victim attacked %d, victim built %d, victim adjacent >=3 rounds before throw %d" % (
            team, len(L), same, sum(1 for t in L if t["attacks_before10"]), sum(1 for t in L if t["builds_before10"]),
            sum(1 for t in L if t.get("adjacent_since") is not None and t["r"] - t["adjacent_since"] >= 3)))
    print("\nnon-mine enemy throws (distinct scenes): throw length and direction")
    for team in TOP:
        L = [v[0] for _, v in by_team.get(team, []) if not v[0]["mine_kill"]]
        if not L:
            continue
        far = sum(1 for t in L if t["throw_d2"] >= 20)
        home = sum(1 for t in L if t["to_owncore_walk"] is not None and t["from_owncore_walk"] is not None
                   and t["to_owncore_walk"] < t["from_owncore_walk"])
        away_thr = sum(1 for t in L if t["ranks"]["neg_enemycore_walk"][0] == 0)
        print("- %s: %d scenes, throw d2>=20: %d, victim nearer its own core after: %d, landing = farthest legal tile from thrower core (walk): %d, died<=5r: %d" % (
            team, len(L), far, home, away_thr, sum(1 for t in L if t["died_within5"])))
    print("\nscene list (one line per distinct scene; games = how many games repeat it)")
    for team in TOP:
        for k, v in sorted(by_team.get(team, []), key=lambda kv: (kv[0][0], kv[0][2])):
            t = v[0]
            out = []
            if t["mine_kill"]:
                m = t.get("mine") or {}
                out.append("MINE(born r%s by %s at %s)" % (m.get("born"), str(m.get("builder"))[-5:], m.get("builder_pos")))
            if t["pit_fall"]:
                out.append("PIT")
            if t["enemy_spikes_reach"]:
                out.append("SPIKE%s" % t["enemy_spikes_reach"])
            if t["died_within5"] and not t["mine_kill"]:
                out.append("died r%s" % t["bot_died"])
            out.append("victim walk to own core %s->%s" % (t["from_owncore_walk"], t["to_owncore_walk"]))
            print("- %s thr=%s victim=%s %s g%s r%d: L%s born r%d (by #%s born r%s from %s; core dist %s) "
                  "victim adj since r%s, within3 since r%s, at L birth %s; %s->%s d2=%s; %s; L died r%s hp%s own%s/enemy%s; games=%d [%s]" % (
                      t["map"], SHORT[k[1]], SHORT[t["bot_team_name"]], t["match"][:8], t["game"], t["r"],
                      t["launcher_pos"], t["launcher_born"], t.get("launcher_builder_order"),
                      t.get("launcher_builder_born"), t.get("launcher_builder_pos"), t["launcher_core_dist"],
                      t.get("adjacent_since"), t.get("within3_since"), t.get("bot_pos_at_launcher_birth"),
                      t["from"], t["to"], t["throw_d2"], "; ".join(out), t["launcher_died"],
                      t["launcher_removed_hp"], t.get("launcher_n_own_throws"), t.get("launcher_n_enemy_throws"),
                      len(v), ",".join("%s/g%d" % (x["match"][:8], x["game"]) for x in v)))

    # mine habit: mines per team, distance from own core, triggered
    print("\nmines per team (all games): count, triggered, median core distance, built r<=40")
    for team in TOP:
        M = [m for m in mines if m["team_name"] == team]
        if not M:
            print("- %s: 0" % team)
            continue
        print("- %s: %d mines in %d games, triggered %d, median core dist %s, built r<=40: %d" % (
            team, len(M), len({(m["match"], m["game"]) for m in M}), sum(m["triggered"] for m in M),
            statistics.median(m["core_dist"] for m in M), sum(1 for m in M if m["born"] <= 40)))

    # ------------------------------------------------------------------ B
    print("\n# B. own throws")
    own = [t for t in throws if t["thrower_team"] in ("A", "B") and not t["enemy"]]
    # chains: same bot, gap <= 4 rounds
    chains = defaultdict(list)
    for t in sorted(own, key=lambda t: (t["match"], t["game"], t["bot"], t["r"])):
        key = (t["match"], t["game"], t["bot"])
        if chains[key] and t["r"] - chains[key][-1][-1]["r"] <= 4:
            chains[key][-1].append(t)
        else:
            chains[key].append([t])
    allchains = [c for cs in chains.values() for c in cs]
    print("| team | games | own throws | games with a throw r<=40 | chains | hops/chain (median, max) | first throw round (median) | launchers built | launchers removed by owner (hp>0) | median rounds launcher lived after its last throw |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for team in TOP:
        T = [t for t in own if t["bot_team_name"] == team]
        C = [c for c in allchains if c[0]["bot_team_name"] == team]
        G40 = {(t["match"], t["game"]) for t in T if t["r"] <= 40}
        L = [l for l in launchers if l["team_name"] == team]
        lastthrow = {}
        for t in T:
            lastthrow[t["launcher"]] = max(lastthrow.get(t["launcher"], -1), t["r"])
        life_after = [((l["died"] if l["died"] is not None else games[(l["match"], l["game"])]["turns"]) - lastthrow[l["id"]])
                      for l in L if l["id"] in lastthrow]
        firsts = []
        for g in {(t["match"], t["game"]) for t in T}:
            firsts.append(min(t["r"] for t in T if (t["match"], t["game"]) == g))
        print("| %s | %d | %d | %d | %d | %s, %s | %s | %d | %d | %s |" % (
            team, pergame_team[team], len(T), len(G40), len(C),
            statistics.median([len(c) for c in C]) if C else "-", max([len(c) for c in C]) if C else "-",
            statistics.median(firsts) if firsts else "-", len(L),
            sum(1 for l in L if l["died"] is not None and (l["removed_hp"] or 0) > 0),
            statistics.median(life_after) if life_after else "-"))

    feats = ["enemycore_walk", "enemycore_manh", "rot180core_manh", "enemycore_d2", "rot180core_d2", "centre_d2", "neg_owncore_walk", "neg_launcher_d2", "ore_cheb", "volt_cheb"]
    print("\nlanding choice among all legal tiles (r^2<=26 of the launcher, passable, empty at the end of the previous round).")
    print("best = no legal tile strictly better; pct = mean share of legal tiles strictly better (0 = best).")
    print("Opening = r<=40; distinct scenes only.")
    for label, cond in (("opening r<=40", lambda t: t["r"] <= 40), ("all own throws", lambda t: True)):
        print("\n%s" % label)
        print("| team | scenes | " + " | ".join(feats) + " |")
        print("|---|---|" + "---|" * len(feats))
        for team in TOP:
            seen = {}
            for t in own:
                if t["bot_team_name"] != team or not cond(t) or "ranks" not in t:
                    continue
                seen[(t["map"], t["r"], tuple(t["from"]), tuple(t["to"]))] = t
            T = list(seen.values())
            if not T:
                print("| %s | 0 |" % team)
                continue
            cells = []
            for f in feats:
                best = sum(1 for t in T if t["ranks"][f][0] == 0)
                pct = statistics.mean(t["ranks"][f][0] / t["ranks"][f][2] for t in T)
                cells.append("%d/%d best, %.0f%%" % (best, len(T), 100 * pct))
            print("| %s | %d | %s |" % (team, len(T), " | ".join(cells)))

    print("\nopening r<=40 split by map symmetry: on mirror-only maps (andoya, senja, tjorn) the point-mirror guess of the")
    print("enemy core is wrong; which target do the landings follow there? (best counts)")
    print("| team | point-symmetric maps: scenes / best rot180-guess manh / best true-core manh / best true-core walk | mirror-only maps: scenes / rot180-guess / true-core manh / true-core walk |")
    print("|---|---|---|")
    for team in TOP:
        cells = []
        for mirror in (False, True):
            seen = {}
            for t in own:
                if t["bot_team_name"] != team or t["r"] > 40 or "ranks" not in t:
                    continue
                g = games[(t["match"], t["game"])]
                if ("rot180" not in g["sym"]) != mirror:
                    continue
                seen[(t["map"], t["r"], tuple(t["from"]), tuple(t["to"]))] = t
            T = list(seen.values())
            cells.append("%d / %d / %d / %d" % (len(T), sum(1 for t in T if t["ranks"]["rot180core_manh"][0] == 0),
                                                sum(1 for t in T if t["ranks"]["enemycore_manh"][0] == 0),
                                                sum(1 for t in T if t["ranks"]["enemycore_walk"][0] == 0)))
        print("| %s | %s |" % (team, " | ".join(cells)))
    print("\nopening r<=40: who is thrown and where the launcher goes (distinct scenes)")
    print("| team | scenes | thrown bot built the launcher itself | thrown bot spawn order (counts) | launcher tile = builder's free orth. neighbour nearest guessed enemy core (manh) | ... nearest by true walk | free options (median) |")
    print("|---|---|---|---|---|---|---|")
    for team in TOP:
        seen = {}
        for t in own:
            if t["bot_team_name"] != team or t["r"] > 40:
                continue
            seen[(t["map"], t["r"], tuple(t["from"]), tuple(t["to"]))] = t
        T = [t for t in seen.values() if "lpos_rank_rot180_manh" in t]
        if not T:
            print("| %s | 0 |" % team)
            continue
        print("| %s | %d | %d | %s | %d | %d | %s |" % (
            team, len(T), sum(1 for t in T if t["self_launch"]), dict(Counter(t["bot_order"] for t in T).most_common(4)),
            sum(1 for t in T if t["lpos_rank_rot180_manh"][0] == 0), sum(1 for t in T if t["lpos_rank_enemy_walk"][0] == 0),
            statistics.median(t["lpos_opts"] for t in T)))
    print("\nopening hops r<=40, distinct scenes (map, team): bot #order born r -> launcher (built by #order) -> landing")
    for team in TOP:
        seen = {}
        for t in own:
            if t["bot_team_name"] != team or t["r"] > 40:
                continue
            seen[(t["map"], t["r"], tuple(t["from"]), tuple(t["to"]))] = t
        print("\n## %s (%d scenes)" % (team, len(seen)))
        for k, t in sorted(seen.items()):
            g = games[(t["match"], t["game"])]
            core = g["cores"][t["bot_team"]]
            ecore = g["cores"]["B" if t["bot_team"] == "A" else "A"]
            rk = t.get("ranks", {})
            print("- %s %s/g%d seat %s core %s enemy %s sym %s: r%d bot#%d(born r%d) %s -> %s via L%s(born r%s by #%s); "
                  "d2 %s; core dist %s->%s, enemy core walk %s->%s, centre cheb %.1f->%.1f; near Ti %s(%s) Vo %s(%s); "
                  "rank walk-to-enemy %s, centre %s, far-from-own %s" % (
                      t["map"], t["match"][:8], t["game"], t["bot_team"], core, ecore, ",".join(g["sym"]), t["r"],
                      t["bot_order"], t["bot_born"], t["from"], t["to"], t.get("launcher_pos"), t.get("launcher_born"),
                      t.get("launcher_builder_order"), t.get("throw_d2"), t["from_owncore_dist"], t["to_owncore_dist"],
                      t["from_enemycore_walk"], t["to_enemycore_walk"], t["centre_cheb_from"], t["centre_cheb_to"],
                      t["near_ti"], t["near_ti_cheb"], t["near_vo"], t["near_vo_cheb"],
                      rk.get("enemycore_walk"), rk.get("centre_d2"), rk.get("neg_owncore_walk")))


if __name__ == "__main__":
    main()
