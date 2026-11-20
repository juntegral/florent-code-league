"""Validate tools/replay/graphfeat.py against known loss causes.

Usage (from the repo root):
  python3 -I experiments/2026-11-20-graph-features/graphval.py select   -> games.json
  python3 -I experiments/2026-11-20-graph-features/graphval.py run      -> per_game/<key>.json   (4 processes)
  python3 -I experiments/2026-11-20-graph-features/graphval.py report   -> report.json, report.txt

Selection rule (fixed, no sampling): every eligible game, ordered by sha256(key).
  losses: every line of ops/loss_tags.jsonl whose text has no "skipped", our_version in {1,2,3};
  wins:   every game in ops/cache/match_info/*.json where our team (ops/config.json our_team_id) is a side,
          our version (teamAVersion/teamBVersion) in {1,2,3}, winnerSide == our side.
  Both: map not in the sealed scoring split (harness/pool_split.json "score"), match not in ops/challenges.jsonl
  set top5_holdout, not (map in lofoten/samso/inari and opponent in the top five), replay file exists, and
  graphfeat.refuse_holdout passes. Sealed-map games are dropped from match_info metadata before any replay is opened.
"""
import hashlib
import json
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as G  # noqa: E402
import losstag  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPLAYS = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays"
VERSIONS = (1, 2, 3)
HELD_MAPS = ("lofoten", "samso", "inari")

# Dissection ground truth (v3 against the top five): first-cause round = "first spike" column of
# docs/strategy-v4.md section 1-1 (lines 33-63), which copies the first_round fields of
# experiments/2026-11-19-top5-anatomy-v3/dissections.json. None = economy map (no spike; cause = slower opening).
DISSECT = {
    "f01739e7": ("WER", "first forward spike that killed our chain",
                 {"senja": 32, "oresund": None, "fano": 12, "dovre": 46, "hallands": 31, "heimaey": 13}),
    "62c8f982": ("Merch", "ring spike at cheb 2 from our core",
                 {"oresund": None, "fano": 14, "dovre": 38, "hallands": 49, "tjorn": 62, "heimaey": 19}),
    "1871ec1f": ("Cookie", "first spike touching our harvester/conveyor",
                 {"senja": 23, "oresund": None, "fano": 16, "dovre": 92, "hallands": 46, "tjorn": 14, "heimaey": 26}),
    "675ed986": ("AD", "first spike within cheb 2 of our core",
                 {"senja": 31, "fano": 11, "dovre": 46, "hallands": 49, "tjorn": 28, "heimaey": 25}),
    "7dc0ee77": ("O(1)", "first spike within cheb 4 of our core",
                 {"fano": 12, "dovre": 92, "hallands": 67, "tjorn": 27, "heimaey": 30}),
}


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def load(p):
    with open(p) as fh:
        return json.load(fh)


# ---------------------------------------------------------------- select

def select():
    our = load(os.path.join(ROOT, "ops", "config.json"))["our_team_id"]
    top5 = {e["team_id"] for e in load(os.path.join(ROOT, "ops", "gauntlets.json"))["sets"]["top5"]["entries"]}
    sealed = set(load(os.path.join(ROOT, "harness", "pool_split.json"))["split"]["score"])
    hold = set()
    with open(os.path.join(ROOT, "ops", "challenges.jsonl")) as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("set") == "top5_holdout" and r.get("match_id"):
                hold.add(r["match_id"])
    drop = {}

    def bad(why):
        drop[why] = drop.get(why, 0) + 1

    games = []
    with open(os.path.join(ROOT, "ops", "loss_tags.jsonl")) as fh:
        for line in fh:
            if "skipped" in line:
                bad("loss: skipped line")
                continue
            r = json.loads(line)
            if r["our_version"] not in VERSIONS:
                bad("loss: version")
                continue
            opp = (r.get("opponent") or {}).get("team_id")
            if r["map"] in sealed or r["match_id"] in hold or (r["map"] in HELD_MAPS and opp in top5):
                bad("loss: sealed/holdout")
                continue
            p = os.path.join(REPLAYS, os.path.basename(r["replay_path"]))
            if not os.path.isfile(p):
                bad("loss: no replay")
                continue
            try:
                G.refuse_holdout(p, r["map"], opp)
            except SystemExit:
                bad("loss: refuse_holdout")
                continue
            ss = [t for t in r["tags"] if t["tag"] == "SPIKE_STRANGLE"]
            games.append({"key": r["key"], "result": "loss", "path": p, "team": r["our_seat"], "map": r["map"],
                          "match_id": r["match_id"], "version": r["our_version"], "opp": opp,
                          "opp_name": r["opponent"].get("team_name"), "top5": opp in top5,
                          "tags": [t["tag"] for t in r["tags"]],
                          "ss_round": ss[0]["round"] if ss else None,
                          "tag_rounds": {t["tag"]: t["round"] for t in r["tags"]}})
    mi = os.path.join(ROOT, "ops", "cache", "match_info")
    for fn in sorted(os.listdir(mi)):
        d = load(os.path.join(mi, fn))
        m = d["match"]
        if our not in (m.get("teamAId"), m.get("teamBId")):
            continue
        side = "a" if m["teamAId"] == our else "b"
        ver = m.get("teamAVersion" if side == "a" else "teamBVersion")
        opp = m["teamBId"] if side == "a" else m["teamAId"]
        oname = m.get("teamBName" if side == "a" else "teamAName")
        for g in d["games"]:
            if g.get("winnerSide") != side:
                continue
            if ver not in VERSIONS:
                bad("win: version")
                continue
            mp = g["mapName"]
            if mp in sealed or m["id"] in hold or (mp in HELD_MAPS and opp in top5):
                bad("win: sealed/holdout")
                continue
            p = os.path.join(REPLAYS, g["replayS3Key"])
            if not os.path.isfile(p):
                bad("win: no replay")
                continue
            try:
                G.refuse_holdout(p, mp, opp)
            except SystemExit:
                bad("win: refuse_holdout")
                continue
            games.append({"key": "%s_%d" % (m["id"], g["gameNumber"]), "result": "win", "path": p,
                          "team": side.upper(), "map": mp, "match_id": m["id"], "version": ver, "opp": opp,
                          "opp_name": oname, "top5": opp in top5, "tags": [], "ss_round": None, "tag_rounds": {}})
    games.sort(key=lambda g: sha(g["key"]))
    out = {"rule": __doc__.split("Selection rule")[1].split("\"\"\"")[0].strip(), "dropped": drop,
           "n_loss": sum(g["result"] == "loss" for g in games), "n_win": sum(g["result"] == "win" for g in games),
           "games": games}
    with open(os.path.join(HERE, "games.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("losses %d wins %d dropped %s" % (out["n_loss"], out["n_win"], json.dumps(drop, sort_keys=True)))


# ---------------------------------------------------------------- run

def cheb_core(st, team, x, y):
    c = st.core[team]
    if c is None:
        return None
    dx = max(c["x"] - x, 0, x - (c["x"] + 1))
    dy = max(c["y"] - y, 0, y - (c["y"] + 1))
    return max(dx, dy)


def members(st, team):
    g = G.flow_graph(st, team)
    reach = G._reach_core(g)
    return {p: g["nodes"][p] for p in reach if p in g["nodes"]}


def one(game):
    team, them = game["team"], G.other(game["team"])
    firsts = {}

    def first(k, r, info=None):
        if k not in firsts:
            firsts[k] = {"round": r, "info": info}

    rows, drops = [], []
    prev = None          # (state, members, cover, conn)
    peak = 0
    for st in G.iter_states(game["path"]):
        r = st.r
        f = G.features(st, team)
        c = G.compact(f)
        cov = G.threat_cover(st, them)
        mem = members(st, team)
        conn = c["conn"]
        thr = f["threat"]
        # graph events
        if c["top3_spike"]:
            first("top3_spike", r, [[t["x"], t["y"], t["weight"]] for t in f["cuts"]["top"][:3]])
        if thr["cuts_covered_by"]["spike"]["count"]:
            first("any_cut_spike", r, thr["cuts_covered_by"]["spike"])
        if f["cuts"]["weight"] and thr["cuts_covered_by"]["spike"]["weight"] * 2 >= f["cuts"]["weight"]:
            first("half_cut_weight_spike", r)
        tur = thr["cuts_covered_by"]["sentinel"]["count"] + thr["cuts_covered_by"]["gunner"]["count"]
        if tur:
            first("cut_turret", r)
        if thr["spawn_ring_covered_spike"]:
            first("ring_spike", r, thr["spawn_ring_covered_spike"])
        if peak and conn <= peak - 2:
            first("conn_drop2", r, [peak, conn])
        if c["share"] is not None and c["share"] < 0.4:
            first("share_below_0.4", r, c["share"])
        if c["them_conn"] - conn >= 2 and r > 0:
            first("them_conn_lead2", r, [conn, c["them_conn"]])
        # position baselines (no graph): enemy spikes near our core / touching our harvester or belt
        sp = [e for e in st.ents if e["team"] == them and e["kind"] == "spike"]
        if sp:
            first("spike_any", r)
            dmin = min(cheb_core(st, team, e["x"], e["y"]) for e in sp if st.core[team]) if st.core[team] else None
            if dmin is not None and dmin <= 2:
                first("spike_cheb2", r)
            if dmin is not None and dmin <= 4:
                first("spike_cheb4", r)
            ours = [p for p, b in st.bld.items() if b["team"] == team and b["kind"] in ("harvester", "conveyor",
                                                                                      "splitter")]
            if any("spike" in cov.get(p, ()) for p in ours):
                first("spike_touch", r)
        # attribution of a drop of connected harvesters: which delivering tiles of the round before vanished,
        # and what covered them then
        if prev is not None and conn < prev[3]:
            pst, pmem, pcov, _ = prev
            gone = []
            for p, k in sorted(pmem.items()):
                b = st.bld.get(p)
                if b is None or b["team"] != team or b["kind"] != k:
                    near = any((p[0] + dx, p[1] + dy) in {(e["x"], e["y"]) for e in pst.bots[them] + st.bots[them]}
                               for dx, dy in G.N4)
                    gone.append({"x": p[0], "y": p[1], "kind": k, "cover": sorted(pcov.get(p, ())),
                                 "enemy_builder_adjacent": near})
            kinds = set()
            for t in gone:
                kinds |= set(t["cover"])
            if not gone:
                cause = "no_tile_removed"
            elif "spike" in kinds:
                cause = "spike"
            elif kinds & {"sentinel", "gunner"}:
                cause = "turret"
            elif any(t["enemy_builder_adjacent"] for t in gone):
                cause = "builder"
            else:
                cause = "uncovered"
            drops.append({"round": r, "from": prev[3], "to": conn, "cause": cause, "gone": gone[:8],
                          "n_gone": len(gone)})
        peak = max(peak, conn)
        prev = (st, mem, cov, conn)
        if r % 5 == 0:
            rows.append(c)
    num = losstag.analyze(game["path"], team)
    m = num["metrics"]
    sk = [x for x in m["sides"]["us"]["spike_kill_rounds"] if x <= 200]
    out = {"key": game["key"], "firsts": firsts, "drops": drops, "rows": rows,
           "numeric": {"spike_kill_rounds_200": sk, "spike_kill3": sk[2] if len(sk) >= 3 else None,
                       "spike_kill1": sk[0] if sk else None,
                       "ti200": [m["sides"]["us"]["ti_collected"]["200"], m["sides"]["them"]["ti_collected"]["200"]],
                       "winner": m["winner"], "end_round": m["end_round"], "win_condition": m["win_condition"],
                       "tags_recomputed": [[t["tag"], t["round"]] for t in num["tags"]]}}
    os.makedirs(os.path.join(HERE, "per_game"), exist_ok=True)
    with open(os.path.join(HERE, "per_game", game["key"] + ".json"), "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    return game["key"]


def run():
    games = load(os.path.join(HERE, "games.json"))["games"]
    todo = [g for g in games if not os.path.isfile(os.path.join(HERE, "per_game", g["key"] + ".json"))]
    with Pool(4) as pool:
        for i, k in enumerate(pool.imap_unordered(one, todo)):
            if i % 25 == 0:
                print(i, k, flush=True)
    print("done", len(todo))


if __name__ == "__main__":
    {"select": select, "run": run}[sys.argv[1]]()
