#!/usr/bin/env python3
"""Pick the games to read in depth by the rule of selection.md, written and committed before any of them is read.
Reads only layer0_pool.json (version, map, opponent name and rank, result, win condition, completed_at, refusal);
no per-game measure of layer0_games.jsonl is used.
Usage: python3 -I experiments/focus-emperor/2026-11-22/select.py > experiments/focus-emperor/2026-11-22/selection.txt"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
US = "meowsaurus"
NEW = 637


def main():
    pool = [g for g in json.load(open(os.path.join(HERE, "layer0_pool.json"))) if not g["refused"]]
    print("command: python3 -I experiments/focus-emperor/2026-11-22/select.py")

    def won(g):
        return g["winner"] == g["F"]

    def latest(gs):
        return sorted(gs, key=lambda g: g["completed_at"], reverse=True)

    picked = []
    used_maps = set()

    def take(g, why):
        picked.append((g, why))
        used_maps.add(g["map"])

    for floor in (NEW, 606):
        new = [g for g in pool if g["F_version"] >= floor]
        # S1: losses, highest-ranked opponent first, distinct maps, up to 2
        s1 = sorted(latest([g for g in new if not won(g)]), key=lambda g: g["O_rank"])
        if s1 or floor == 606:
            break
    print("floor version for the strata: %d (eligible games %d)" % (floor, len(new)))
    for g in s1:
        if len([p for p in picked if p[1].startswith("S1")]) >= 2:
            break
        if g["map"] in used_maps:
            continue
        take(g, "S1 loss")
    # S2: wins against top 8 (rank 2-8), best rank first, distinct maps and opponents, 3
    s2 = sorted(latest([g for g in new if won(g) and g["O_rank"] <= 8 and g["O_name"] != US]), key=lambda g: g["O_rank"])
    opps = set()
    for g in s2:
        if len([p for p in picked if p[1].startswith("S2")]) >= 3:
            break
        if g["map"] in used_maps or g["O_name"] in opps:
            continue
        take(g, "S2 win vs top8")
        opps.add(g["O_name"])
    if len([p for p in picked if p[1].startswith("S2")]) < 3:   # relax distinct opponents
        for g in s2:
            if len([p for p in picked if p[1].startswith("S2")]) >= 3:
                break
            if g["map"] in used_maps:
                continue
            take(g, "S2 win vs top8 (opponent repeated)")
    # S3: a game against us at the newest version, on an unused map
    s3 = latest([g for g in new if g["O_name"] == US and g["map"] not in used_maps])
    if s3:
        take(s3[0], "S3 vs us")
    # S4: same map as an S2 pick, opponent rank > 8: the S2 map with the most eligible games
    s2maps = [p[0]["map"] for p in picked if p[1].startswith("S2")]
    cnt = {m: sum(1 for g in new if g["map"] == m) for m in s2maps}
    for m in sorted(s2maps, key=lambda m: -cnt[m]):
        c = latest([g for g in new if g["map"] == m and g["O_rank"] > 8 and g["O_name"] != US])
        if c:
            picked.append((c[0], "S4 same map as S2, weaker opponent"))
            break
    # S5: oresund (economy map), version >= 606
    s5 = latest([g for g in pool if g["map"] == "oresund" and g["F_version"] >= 606])
    if s5 and "oresund" not in used_maps:
        take(s5[0], "S5 economy map")
    print("picked %d" % len(picked))
    for g, why in picked:
        print("%-34s %-44s v%d %-9s vs %-24s rank %-3s %s %s %s" % (
            why, g["gid"], g["F_version"], g["map"], g["O_name"], g["O_rank"], "W" if won(g) else "L",
            g["win_condition"], g["rounds"]))
    json.dump([{"gid": g["gid"], "why": why} for g, why in picked], open(os.path.join(HERE, "selection.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
