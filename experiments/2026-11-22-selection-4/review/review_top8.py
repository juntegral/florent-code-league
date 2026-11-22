#!/usr/bin/env python3
"""Independent review of docs/selection-argument-4.md, part 2: does the strike.nstar scene (stock >= 140 before our
salvo) occur in our games against the ladder top 8, the teams a sprint winner has to beat (P2)?

  python3 -I experiments/2026-11-22-selection-4/review/review_top8.py > experiments/2026-11-22-selection-4/review/review_top8.txt

Reads only rows that experiments/scout/2026-11-22-layer01 already computed (scene_games.jsonl: games it opened after
tools/replay/holdout.py and graphfeat.refuse_holdout), plus the feature file of those same games (team names, versions;
a feature file is opened only when its game id is in scene_games.jsonl, and Holdout.why is applied again to both team
ids before its row is used). No replay is decoded, no server call, ops/cache/match_info is not read.
Ladder: loop/ladder/20261121T233325Z-ladder.json (the layer-0 table's ladder). Groups: top8 = ranks 1-8;
band = 5m, Leviathan, Big O, Lorem Ipsum, The Flotte Experience (Pantheon is rank 3 and stays in top8)."""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import holdout  # noqa: E402

US = "meowsaurus"
BAND = ("5m", "Leviathan", "Big O", "Lorem Ipsum", "The Flotte Experience")
H = holdout.Holdout(ROOT)
lad = {x["team_id"]: x["rank"] for x in json.load(open(os.path.join(ROOT, "loop", "ladder", "20261121T233325Z-ladder.json")))["teams"]}
rows = [json.loads(l) for l in open(os.path.join(ROOT, "experiments", "scout", "2026-11-22-layer01", "scene_games.jsonl"))]
out = collections.defaultdict(list)
skipped = 0
for g in rows:
    fp = os.path.join(ROOT, "ops", "features", g["gid"] + ".json")
    if not os.path.isfile(fp):
        skipped += 1
        continue
    d = json.load(open(fp))
    if d["map"] in H.sealed or any(H.why(d["match_id"], d["map"], d["teams"][s]["team_id"]) for s in "AB"):
        skipped += 1
        continue
    for s in "AB":
        me, op = d["teams"][s], d["teams"]["B" if s == "A" else "A"]
        if me["team_name"] != US:
            continue
        rk = lad.get(op["team_id"], 99)
        grp = "top8" if rk <= 8 else ("band" if op["team_name"] in BAND else "other")
        st = g["seats"][s]
        out[grp].append({"v": me["version"], "won": g["winner"] == s, "wc": g["win_condition"],
                         "s140": st["milestones"].get("stock140"), "s60": st["milestones"].get("stock60"),
                         "hit": st.get("first_core_hit"), "opp": op["team_name"], "rounds": g["rounds"]})
print("scene rows %d, skipped (no feature file or held out) %d" % (len(rows), skipped))
for grp in ("top8", "band", "other"):
    X = out[grp]
    for lab, f in (("all versions", lambda x: True), ("v4d (5) + v11 (10)", lambda x: x["v"] in (5, 10))):
        Y = [x for x in X if f(x)]
        if not Y:
            print("%-5s %-20s games 0" % (grp, lab))
            continue
        s140 = [x for x in Y if x["s140"] is not None]
        print("%-5s %-20s games %4d won %4d | stock140 ever %4d (%.2f), in won %d, in lost %d | our core hit on them %4d | lost with stock140 %d" % (
            grp, lab, len(Y), sum(x["won"] for x in Y), len(s140), len(s140) / len(Y), sum(x["won"] for x in s140),
            sum(not x["won"] for x in s140), sum(1 for x in Y if x["hit"] is not None), sum(1 for x in s140 if not x["won"])))
    print("      versions: %s" % dict(sorted(collections.Counter(x["v"] for x in X).items())))
    for lab, f in (("all versions", lambda x: True), ("v4d (5) + v11 (10)", lambda x: x["v"] in (5, 10))):
        Y = [x for x in X if f(x) and x["won"]]
        print("      win conditions of wins, %s: %s" % (lab, dict(sorted(collections.Counter(x["wc"] for x in Y).items()))))
    if grp == "top8":
        print("      by opponent (games, stock140 ever, won): " + ", ".join(
            "%s %d/%d/%d" % (o, sum(1 for x in X if x["opp"] == o), sum(1 for x in X if x["opp"] == o and x["s140"] is not None),
                             sum(1 for x in X if x["opp"] == o and x["won"])) for o in sorted(set(x["opp"] for x in X))))
print("\nEXIT lines: none")
