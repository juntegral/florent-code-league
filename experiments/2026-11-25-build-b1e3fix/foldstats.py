"""Fold misfires of the FOLD20 reruns of the 35 argument-9 fold server games (runs_fold/), by the argument-9 material's own
definitions (m9.e3_analyze: truth = harvesters standing on titanium ore in the replay; start misfire = at the fold start the
truth has mine >= theirs; duration misfire = a run of more than 4 rounds with truth mine >= theirs inside one fold), and the
bot's count error from the FOLDDBG lines of the diagnosis copy (rounds with bot mine != truth mine, over the rounds the lines
exist: the PREP phase). The old numbers are read from the material's meas/ (22 starts, 16/35 games, start 0, duration 4).
  python3 -I experiments/2026-11-25-build-b1e3fix/foldstats.py [ARM]      ARM = fold (default) | foldbase"""
import json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "2026-11-25-arg9-material"))
import common9 as common
import m9

HERE = os.path.dirname(os.path.abspath(__file__))
ARM = sys.argv[1] if len(sys.argv) > 1 else "fold"
WORK = os.path.join(common.SCRATCH, "b1e3fix", ARM)
RX = re.compile(r"FOLDDBG r=(\d+) mine=(\d+) theirs=(\d+) f=(\d) folded=(\d) run=(\d+)")
gs, _ = common.load9()
G = {g["gid"]: g for g in gs if g["arm"] == "fold"}
tot = dict(games=0, folded_games=0, starts=0, ends=0, start_mis=0, dur_mis=0, rounds_obs=0, under=0, over=0, exact=0, fold_rounds=0)
rows = []
for gid, g in sorted(G.items(), key=lambda kv: (kv[1]["map"], kv[1]["team"])):
    run = json.load(open(os.path.join(HERE, "runs_" + ARM, gid + ".json")))
    seat = g["seat"]
    ga = m9.track(os.path.join(WORK, gid, "local.replay26"), seat)
    errp = os.path.join(WORK, gid, "armlog.err")
    res = m9.e3_analyze(ga, seat, run, errp)
    mine = m9.ti_counts(ga, seat)
    under = over = exact = 0
    for ln in open(errp, errors="replace"):
        m = RX.search(ln)
        if m:
            r, bm = int(m.group(1)), int(m.group(2))
            if r < ga.n:
                t = mine[r]
                under += bm < t; over += bm > t; exact += bm == t
    folds = [{k: f[k] for k in ("start", "end", "mine_truth", "theirs_truth", "bot_mine", "bot_theirs", "misfire_start", "lead_longest_run", "lead_rounds_total", "fold_rounds", "misfire_duration", "cause_flags", "duration_cause_flags")} for f in res["folds"]]
    rows.append({"gid": gid, "team": g["team"], "map": g["map"], "seat": seat, "folds": folds, "count_under": under, "count_over": over, "count_exact": exact})
    tot["games"] += 1; tot["folded_games"] += 1 if folds else 0
    tot["starts"] += res["n_starts"]; tot["ends"] += res["n_ends"]
    tot["start_mis"] += res["n_misfire_start"]; tot["dur_mis"] += res["n_misfire_duration"]
    tot["under"] += under; tot["over"] += over; tot["exact"] += exact
    tot["fold_rounds"] += sum(f["fold_rounds"] for f in folds)
    for f in folds:
        print("%-8s %-8s %s start r%-4s end %-5s truth %s/%s bot %s/%s startmis=%s lead_run=%s total=%s durmis=%s %s" % (
            g["team"][:8], g["map"], seat, f["start"], f["end"], f["mine_truth"], f["theirs_truth"], f["bot_mine"], f["bot_theirs"],
            f["misfire_start"], f["lead_longest_run"], f["lead_rounds_total"], f["misfire_duration"], f["duration_cause_flags"] or f["cause_flags"]))
print(json.dumps(tot))
json.dump({"tot": tot, "rows": rows}, open(os.path.join(HERE, "foldstats_%s.json" % ARM), "w"), indent=1, default=str)
old = {"games": 35, "folded_games": 0, "starts": 0, "start_mis": 0, "dur_mis": 0}
mp = os.path.join(HERE, "..", "2026-11-25-arg9-material", "meas")
for gid in G:
    m = json.load(open(os.path.join(mp, gid + ".json")))["e3"]
    old["folded_games"] += 1 if m["n_starts"] else 0; old["starts"] += m["n_starts"]
    old["start_mis"] += m["n_misfire_start"]; old["dur_mis"] += m["n_misfire_duration"]
print("old (v22 server games):", json.dumps(old))
