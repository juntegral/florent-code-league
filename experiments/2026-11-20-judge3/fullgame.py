#!/usr/bin/env python3
"""Full-game outcome test of judge phase 3 (prereg.md, "전판 결과 시험"). Local games only (.venv/bin/fcode run, --tle 10,
2 workers); never the server.

  python3 -I experiments/2026-11-20-judge3/fullgame.py select   -> selected.json (top 3 (cell, alternative) by the rule)
  python3 -I experiments/2026-11-20-judge3/fullgame.py run      -> games.jsonl (baseline and alternative games)
  python3 -I experiments/2026-11-20-judge3/fullgame.py report   -> prints the paired outcome tables
  python3 -I experiments/2026-11-20-judge3/fullgame.py run-ext | report-ext | report-all   (prereg.md "추가 등록 1")

Baseline game: bots/_judge/main_branch.py with JUDGE_ALT=none (= v4d, no resign) against each opponent, on the select and
confirm maps of harness/pool_split.json, seeds 1001 and 1002, both seats. Trigger R* of a (cell, alternative) in that
game: situations.extract of the baseline replay (key2 cell: first decision point whose key2 and act equal the cell's;
spike cell: first spike_chain_core round < 80). Alternative game: the same settings with JUDGE_ALT=alternative,
JUDGE_FROM=R*; it must equal the baseline through R* (branch.fidelity), else the pair is dropped and counted. Replays stay
in the scratch directory (never committed)."""
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import judge  # noqa: E402
import situations  # noqa: E402

WORK = os.path.join(judge.SCR, "judge3_full")
SPLIT = json.load(open(os.path.join(ROOT, "harness", "pool_split.json")))["split"]
MAPS = SPLIT["select"] + SPLIT["confirm"]
SEALED = set(SPLIT["score"])
SEEDS = (1001, 1002)
OPPS = {"v4d": "bots/v4d/main.py", "early_sentinel": "bots/_probe/early_sentinel.py",
        "spike_mine": "bots/_probe/spike_mine.py", "spike_raider": "bots/_probe/spike_raider.py",
        "entrance_blocker": "bots/_probe/entrance_blocker.py"}
OURS = "bots/_judge/main_branch.py"
EXT_SEEDS = tuple(range(1003, 1023))                      # prereg.md "추가 등록 1"
EXT_MAPS = ("senja", "heimaey", "tjorn", "hallands")       # the maps where a trigger occurred in the first run
TOP = 3


def select(verdicts):
    """prereg.md: "mistake" first, then "undetermined" with >= 5 pairs and some judged mean > 0; within each by the
    largest dz of a judged metric with a positive mean, then by pairs."""
    def key(v):
        return (-(v["best_pos"][0] if v.get("best_pos") else 0), -v["games"], v["cell"], v["alt"])
    a = sorted([v for v in verdicts if v["verdict"] == "mistake"], key=key)
    b = sorted([v for v in verdicts if v["verdict"] == "undetermined" and v["games"] >= judge.MIN_GAMES
                and v.get("best_pos")], key=key)
    return (a + b)[:TOP]


def play(job):
    """job: dict(kind, opp, map, seed, seat, alt, from) -> result row."""
    tag = "%s_%s_%d_%s_%s" % (job["opp"], job["map"], job["seed"], job["seat"], job["alt"] if job["kind"] == "alt" else
                              "none")
    if job["kind"] == "alt":
        tag += "_R%d" % job["from"]
    rep = os.path.join(WORK, tag + ".replay26")
    a, b = (OURS, OPPS[job["opp"]]) if job["seat"] == "A" else (OPPS[job["opp"]], OURS)
    env = dict(os.environ, JUDGE_ALT=job["alt"] if job["kind"] == "alt" else "none",
               JUDGE_FROM=str(job.get("from", -1)), JUDGE_STOP="100000")
    env.pop("PUPPET_REACT_FROM", None)
    if job["map"] in SEALED:
        raise SystemExit("refused: sealed map")
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % job["map"], "--seed",
           str(job["seed"]), "--tle", "10", "--json", "--mark", "0", "--replay", rep]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    out = dict(job)
    out.update({"replay": rep, "exit": p.returncode, "sec": round(time.time() - t, 1), "cmd": " ".join(cmd[1:])})
    if p.returncode != 0:
        out["stderr"] = p.stderr[-300:]
        return out
    d = json.loads(p.stdout)
    us, them = job["seat"].lower(), ("b" if job["seat"] == "A" else "a")
    out.update({"winner": d["winner"], "turns": d["turns"], "win_condition": d["win_condition"],
                "won": int(d["winner"] == job["seat"]),
                "ti_margin": d["%s_titanium_collected" % us] - d["%s_titanium_collected" % them]})
    if job["kind"] == "alt":
        f = branch.fidelity(job["base_replay"], rep)
        out["first_divergence"] = f["first_divergence"]
        out["same_prefix"] = f["first_divergence"] is None or f["first_divergence"] > job["from"]
    return out


def trigger(rep, us, mapname, cells):
    """{cell name: R* or None} for one baseline replay."""
    x = situations.extract(rep, us, map_name=mapname)
    res = {}
    for c in cells:
        if c["cell"] == judge.SPIKE_CELL:
            rr = [s["round"] for s in x["game"]["spike_chain_core"] if s["round"] < 80]
            res[c["cell"]] = min(rr) if rr else None
        else:
            k2, act = c["cell"].split(" :: ")
            res[c["cell"]] = next((p["r"] for p in x["points"] if p["key2"] == k2 and p["act"] == act), None)
    return res


def trig_job(x):
    return x[0], trigger(*x[1:])


def run(workers=2, seeds=SEEDS, maps=MAPS, out="games.jsonl"):
    os.makedirs(WORK, exist_ok=True)
    sel = json.load(open(os.path.join(HERE, "selected.json")))
    if any(m in SEALED for m in maps):
        raise SystemExit("refused: sealed map")
    base_jobs = [{"kind": "base", "opp": o, "map": m, "seed": s, "seat": seat, "alt": "none"}
                 for o in OPPS for m in maps for s in seeds for seat in "AB"]
    t0 = time.time()
    res = []
    with mp.Pool(max(1, min(2, workers))) as pool:
        base = list(pool.imap_unordered(play, base_jobs))
        res += base
        ok = [b for b in base if b["exit"] == 0]
        cells = [{"cell": s["cell"]} for s in sel]
        trig = dict(pool.map(trig_job, [(i, b["replay"], b["seat"], b["map"], cells) for i, b in enumerate(ok)]))
        alt_jobs = []
        for i, b in enumerate(ok):
            b["trigger"] = trig[i]
            for s in sel:
                R = trig[i].get(s["cell"])
                if R is None:
                    continue
                alt_jobs.append({"kind": "alt", "opp": b["opp"], "map": b["map"], "seed": b["seed"], "seat": b["seat"],
                                 "alt": s["alt"], "cell": s["cell"], "from": R, "base_replay": b["replay"]})
        res += list(pool.imap_unordered(play, alt_jobs))
    with open(os.path.join(HERE, out), "w") as fh:
        for o in sorted(res, key=lambda o: (o["kind"], o.get("cell", ""), o["alt"], o["opp"], o["map"], o["seed"],
                                            o["seat"])):
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    bad = [o for o in res if o["exit"] != 0]
    for o in bad:
        print("EXIT %d %s" % (o["exit"], o["cmd"]))
    print("baseline games %d, alternative games %d, failed %d, wall %.0f s, 2 workers" % (
        len(base), len(alt_jobs), len(bad), time.time() - t0))


def report(files=("games.jsonl",), out="fullgame_summary.json"):
    sel = json.load(open(os.path.join(HERE, "selected.json")))
    rows = [json.loads(l) for f in files for l in open(os.path.join(HERE, f))]
    base = {(o["opp"], o["map"], o["seed"], o["seat"]): o for o in rows if o["kind"] == "base" and o["exit"] == 0}
    print("baseline games %d (won %d)" % (len(base), sum(o["won"] for o in base.values())))
    tests = []
    groups = []
    for s in sel:
        alts = [o for o in rows if o["kind"] == "alt" and o.get("cell") == s["cell"] and o["alt"] == s["alt"]]
        trig = sum(1 for b in base.values() if b.get("trigger", {}).get(s["cell"]) is not None)
        pairs, drop = [], {"failed": 0, "prefix_differs": 0}
        for o in alts:
            if o["exit"] != 0:
                drop["failed"] += 1
                continue
            if not o["same_prefix"]:
                drop["prefix_differs"] += 1
                continue
            b = base[(o["opp"], o["map"], o["seed"], o["seat"])]
            pairs.append((o, b))
        g = {"cell": s["cell"], "alt": s["alt"], "triggered": trig, "not_triggered": len(base) - trig,
             "pairs": len(pairs), "drop": drop, "res": {}}
        for k in ("won", "ti_margin"):
            d = [o[k] - b[k] for o, b in pairs]
            sm = judge.summary(d) if d else {"n": 0}
            sm["p"] = situations.signflip_p(d) if len(d) >= 2 else 1.0
            sm["alt_mean"] = round(sum(o[k] for o, b in pairs) / max(1, len(pairs)), 4)
            sm["base_mean"] = round(sum(b[k] for o, b in pairs) / max(1, len(pairs)), 4)
            g["res"][k] = sm
            tests.append((g, k, sm["p"]))
        byopp = {}
        for o, b in pairs:
            x = byopp.setdefault(o["opp"], [0, 0, 0, 0])
            x[0] += 1
            x[1] += o["won"]
            x[2] += b["won"]
            x[3] += o["ti_margin"] - b["ti_margin"]
        g["by_opp"] = {k: {"pairs": v[0], "alt_won": v[1], "base_won": v[2], "mean_d_ti_margin": round(v[3] / v[0], 1)}
                       for k, v in sorted(byopp.items())}
        g["changed"] = sum(1 for o, b in pairs if o["first_divergence"] is not None)
        groups.append(g)
    adj = situations.holm([t[2] for t in tests]) if tests else []
    for (g, k, _), q in zip(tests, adj):
        g["res"][k]["p_holm"] = q
    for g in groups:
        w = g["res"]["won"]
        if w.get("n", 0) and w["mean"] > 0 and w["p_holm"] < 0.05:
            g["reading"] = "full games support: the alternative wins more"
        elif w.get("n", 0) and w["mean"] < 0 and w["p_holm"] < 0.05:
            g["reading"] = "full games contradict: the alternative wins less"
        else:
            g["reading"] = "full games cannot tell them apart"
        print(json.dumps(g, sort_keys=True))
    with open(os.path.join(HERE, out), "w") as fh:
        json.dump(groups, fh, indent=1, sort_keys=True)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "select":
        vs = [json.loads(l) for l in open(os.path.join(HERE, "verdicts.jsonl"))]
        sel = select(vs)
        with open(os.path.join(HERE, "selected.json"), "w") as fh:
            json.dump([{"cell": v["cell"], "alt": v["alt"], "verdict": v["verdict"], "games": v["games"],
                        "best_pos": v["best_pos"]} for v in sel], fh, indent=1)
        for v in sel:
            print(v["verdict"], v["games"], v["best_pos"], v["cell"], v["alt"])
    elif cmd == "run":
        run()
    elif cmd == "report":
        report()
    elif cmd == "run-ext":           # prereg.md "추가 등록 1"
        run(seeds=EXT_SEEDS, maps=EXT_MAPS, out="games_ext.jsonl")
    elif cmd == "report-ext":        # prereg.md "추가 등록 1": the primary reading (new seeds only)
        report(files=("games_ext.jsonl",), out="fullgame_summary_ext.json")
    elif cmd == "report-all":        # prereg.md "추가 등록 1": first run and extension together
        report(files=("games.jsonl", "games_ext.jsonl"), out="fullgame_summary_all.json")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
