"""Counts of the debug.log `DL task_drop` lines of the 35 server-game reruns (runs/<gid>.json from runss.py), material only (no
judgment): per path (why), per state slot, how many had a harvester of ours standing on the ore that my map did not see connected
(h=1 conn=0), and for those the harvester's later fate in the local tasklog replay (kept only when it is the server game, i.e.
tasklog_first_divergence is None) by tools/replay/graphfeat.py's flow graph (state after turn index r, decode.py's convention):
  conn_at_drop   the replay's flow graph has it connected at the drop round (my map was behind)
  later          it becomes connected later (rounds after the drop)
  died           it is removed without becoming connected
  end            it stands unconnected to the game's end
  r150           (drops before r150) its state at turn 150: connected / unconnected / gone
The tile is matched to our harvester entity standing there at turn r (or r-1, r+1: the bot's round and the turn index are not
assumed equal). Held-out games and forbidden maps never reach here (runss.py refuses them before decoding).
  python3 -I experiments/2026-11-26-build-stateslot/tdcount.py > experiments/2026-11-26-build-stateslot/tdcount.md"""
import collections, glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as gf  # noqa: E402
WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/ss/srv"
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}


def fates(path, seat, cands):
    """cands: list of (x, y, r). -> list of dicts."""
    out = [{"x": x, "y": y, "r": r, "id": None} for x, y, r in cands]
    last_r = None
    for st in gf.iter_states(path):
        R = st.r
        last_r = R
        pend = [c for c in out if c["id"] is None and c["r"] - 1 <= R <= c["r"] + 1]
        live = [c for c in out if c["id"] is not None and "fate" not in c]
        for c in out:     # no_match detail: the turns a harvester of ours stood on the tile, before and after the drop
            if c["id"] is None:
                b = st.bld.get((c["x"], c["y"]))
                if b is not None and b["kind"] == "harvester" and b["team"] == seat:
                    if R < c["r"] - 1:
                        c["seen_before"] = R
                    elif R > c["r"] + 1 and c.get("seen_after") is None:
                        c["seen_after"] = R
        need = pend or live or any(c["id"] is not None and c.get("r150") is None and c["r"] < 150 for c in out)
        if not need:
            continue
        g = gf.flow_graph(st, seat)
        reach = gf._reach_core(g)
        for c in pend:
            b = st.bld.get((c["x"], c["y"]))
            if b is not None and b["kind"] == "harvester" and b["team"] == seat:
                c["id"] = b["id"]
                c["conn_at_drop"] = (c["x"], c["y"]) in reach
                c["match_turn"] = R
                if c["conn_at_drop"]:
                    c["fate"] = "conn_at_drop"
        for c in out:
            if c["id"] is None:
                continue
            b = st.bld.get((c["x"], c["y"]))
            alive = b is not None and b["id"] == c["id"]
            if R == 150 and c["r"] < 150 and c.get("r150") is None:
                c["r150"] = "gone" if not alive else ("connected" if (c["x"], c["y"]) in reach else "unconnected")
            if "fate" in c or R <= c["match_turn"]:
                continue
            if not alive:
                c["fate"] = "died"
                c["fate_turn"] = R
            elif (c["x"], c["y"]) in reach:
                c["fate"] = "later"
                c["fate_turn"] = R
    for c in out:
        if c["id"] is None:
            c["fate"] = "no_match"
        elif "fate" not in c:
            c["fate"] = "end"
            c["fate_turn"] = last_r
    return out


def main():
    runs = [json.load(open(p)) for p in sorted(glob.glob(os.path.join(HERE, "runs", "*.json")))]
    rows = []
    games = 0
    for g in runs:
        if "task_drop" not in g:
            continue
        assert g["map"] not in FORBID
        games += 1
        for d in g["task_drop"]:
            rows.append(dict(d, gid=g["gid"], team=g["team"], map=g["map"], seat=g["seat"], same=g["tasklog_first_divergence"] is None))
    print("# task_drop counts (35 server-game reruns, tasklog folder; material only)\n")
    print("games with lines read: %d, lines: %d, games whose tasklog rerun is not the server game: %d\n" % (
        games, len(rows), sum(1 for g in runs if "task_drop" in g and g["tasklog_first_divergence"] is not None)))
    unc = lambda d: d["h"] == "1" and d["conn"] == "0"  # noqa: E731
    for key, title in (("why", "path (why)"), ("st", "state slot (last finished turn)")):
        c = collections.Counter(d[key] for d in rows)
        cu = collections.Counter(d[key] for d in rows if unc(d))
        ch = collections.Counter(d[key] for d in rows if d["h"] == "1")
        cco = collections.Counter(d[key] for d in rows if unc(d) and d["co"] == "1")
        ng = collections.defaultdict(set)
        for d in rows:
            if unc(d):
                ng[d[key]].add(d["team"])
        print("## by %s\n\n| %s | lines | harvester stands (h=1) | h=1, not connected on my map | of those claim only (co=1) | opponents (unconnected) |" % (title, key))
        print("|---|---|---|---|---|---|")
        for k, n in c.most_common():
            print("| %s | %d | %d | %d | %d | %d |" % (k, n, ch[k], cu[k], cco[k], len(ng[k])))
        print("| total | %d | %d | %d | %d | %d |\n" % (len(rows), sum(ch.values()), sum(cu.values()), sum(cco.values()),
                                                         len(set(d["team"] for d in rows if unc(d)))))
    # path x state for the unconnected ones
    print("## h=1 conn=0: path x state\n\n| path | state | n |\n|---|---|---|")
    for (w, s), n in sorted(collections.Counter((d["why"], d["st"]) for d in rows if unc(d)).items(), key=lambda kv: -kv[1]):
        print("| %s | %s | %d |" % (w, s, n))
    print("\n## h=1 conn=0: did this task place the harvester (placed), replans before the drop (rp)\n\n| path | placed=1 | placed=0 | rp values |\n|---|---|---|---|")
    for w in sorted(set(d["why"] for d in rows if unc(d))):
        ds = [d for d in rows if unc(d) and d["why"] == w]
        rpc = collections.Counter(d["rp"] for d in ds)
        print("| %s | %d | %d | %s |" % (w, sum(d["placed"] == "1" for d in ds), sum(d["placed"] == "0" for d in ds),
                                        ", ".join("%s: %d" % kv for kv in sorted(rpc.items()))))
    # jobs left for the unconnected ones
    print("\n## h=1 conn=0: chain jobs left (conveyor and harvester jobs not done on my map; - = no job list)\n")
    print("| path | left values |\n|---|---|")
    by = collections.defaultdict(collections.Counter)
    for d in rows:
        if unc(d):
            by[d["why"]][d["left"]] += 1
    for w in sorted(by):
        print("| %s | %s |" % (w, ", ".join("%s: %d" % kv for kv in sorted(by[w].items()))))
    # fates
    per = collections.defaultdict(list)
    for d in rows:
        if unc(d) and d["same"]:
            per[(d["gid"], d["seat"])].append(d)
    fa = []
    for (gid, seat), ds in sorted(per.items()):
        path = os.path.join(WORK, gid, "tasklog.replay26")
        res = fates(path, seat, [(int(d["x"]), int(d["y"]), int(d["r"])) for d in ds])
        for d, f in zip(ds, res):
            fa.append(dict(d, **{k: f.get(k) for k in ("fate", "fate_turn", "r150", "match_turn", "seen_before", "seen_after")}))
    print("\n## h=1 conn=0: the harvester's fate in the replay (games where the tasklog rerun is the server game)\n")
    print("| path | n | conn_at_drop | later | died | end | no_match | r150 unconnected / connected / gone (drops < r150) |")
    print("|---|---|---|---|---|---|---|---|")
    fw = collections.defaultdict(collections.Counter)
    f150 = collections.defaultdict(collections.Counter)
    for d in fa:
        fw[d["why"]][d["fate"]] += 1
        if int(d["r"]) < 150 and d["fate"] != "no_match":
            f150[d["why"]][d["r150"]] += 1
    tot, t150 = collections.Counter(), collections.Counter()
    for w in sorted(fw):
        tot.update(fw[w]); t150.update(f150[w])
        print("| %s | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (w, sum(fw[w].values()), fw[w]["conn_at_drop"], fw[w]["later"], fw[w]["died"],
              fw[w]["end"], fw[w]["no_match"], f150[w]["unconnected"], f150[w]["connected"], f150[w]["gone"]))
    print("| total | %d | %d | %d | %d | %d | %d | %d / %d / %d |" % (sum(tot.values()), tot["conn_at_drop"], tot["later"], tot["died"], tot["end"],
          tot["no_match"], t150["unconnected"], t150["connected"], t150["gone"]))
    nm = [d for d in fa if d["fate"] == "no_match"]
    print("\nno_match (no harvester of ours on the tile at turns r-1..r+1 though my map had one): %d; last turn one stood there "
          "before the drop: %s; first turn after: %s" % (len(nm), [d.get("seen_before") for d in nm], [d.get("seen_after") for d in nm]))
    lat = sorted(int(d["fate_turn"]) - int(d["r"]) for d in fa if d["fate"] == "later")
    if lat:
        print("\nlater: rounds from the drop to the first connected turn, median %d (min %d, max %d)" % (lat[len(lat) // 2], lat[0], lat[-1]))
    print("\n## h=1 conn=0 lines (all)\n\n| game | opp | map | seat | r | ore | path | state@since | placed | jobs | left | co | rp | sq | board | fate | fate turn | r150 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    fx = {(d["gid"], d["r"], d["x"], d["y"], d["uid"]): d for d in fa}
    for d in rows:
        if not unc(d):
            continue
        f = fx.get((d["gid"], d["r"], d["x"], d["y"], d["uid"]), {})
        print("| %s | %s | %s | %s | %s | %s,%s | %s | %s@%s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            d["gid"][:8] + d["gid"][-2:], d["team"][:10], d["map"], d["seat"], d["r"], d["x"], d["y"], d["why"], d["st"], d["since"],
            d["placed"], d["jobs"], d["left"], d["co"], d["rp"], d["sq"], d["bd"], f.get("fate", "(not traced)"), f.get("fate_turn"), f.get("r150")))
    json.dump(fa, open(os.path.join(HERE, "tdcount_fates.json"), "w"), indent=0)


if __name__ == "__main__":
    main()
