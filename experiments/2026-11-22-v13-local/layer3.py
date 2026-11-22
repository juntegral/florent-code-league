#!/usr/bin/env python3
"""Layer 3 (local re-play from a branch round) for v13: docs/selection-argument-5.md 7 (REACH, CLOCK) and
docs/selection-argument-6.md 7 (RAID, PROTECT). Tool: tools/replay/branch.py. Our side replays its record up to the
list's branch round `until`, then every unit runs a bots/v13 entry (cold start); the opponent replays its record and, from
until + 1, is the reactive puppet (--mode react: its spikes strike what stands beside them, blocked steps go round,
failed turret builds retry nearby; it never does anything that is not in its record).

Filters BEFORE any replay is opened (13.2 / argument 6 11): sealed maps and the verdict maps (lofoten, samso, inari) by
name; held-out games by scan5.refuse (tools/replay/holdout.py Holdout.why and graphfeat.refuse_holdout for both team ids);
branch.build_script runs graphfeat.refuse_holdout again. ops/cache/match_info is not read. Seeds: the server game's seed
(ops/results.jsonl games[].seed). Local runs only, --tle 10, at most 2 worker processes. Replays and puppet folders stay in
the scratch folder.
Nothing read here counts for the result lines or the verdict (argument 5 7, argument 6 7): behaviour scenes, the rule
clocks and "the bot does not die" only.
  python3 -I layer3.py run LIST ENTRY OUT.jsonl     LIST in {REACH, CLOCK, RAID, PROTECT}; ENTRY e.g. c_log_raid.py
  python3 -I layer3.py report OUT.jsonl..."""
import json
import multiprocessing as mp
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-22-selection-5"))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, HERE)
import scan5  # noqa: E402
import branch  # noqa: E402
import decode  # noqa: E402

FORBIDDEN = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
LISTS = {"REACH": "experiments/2026-11-22-selection-5/layer3_lists.json",
         "CLOCK": "experiments/2026-11-22-selection-5/layer3_lists.json",
         "RAID": "experiments/2026-11-22-selection-6/layer3_lists.json",
         "PROTECT": "experiments/2026-11-22-selection-6/layer3_lists.json"}
WORK = os.environ.get("L3_WORK", "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/v13/l3")


def seeds():
    out = {}
    for l in open(os.path.join(ROOT, "ops", "results.jsonl")):
        try:
            r = json.loads(l)
        except ValueError:
            continue
        for g in r.get("games", []):
            out["%s_%s" % (r.get("match_id"), g.get("n"))] = g.get("seed")
    return out


def prepare(lst, entry):
    H, games = scan5.game_list()
    by = {g["gid"]: g for g in games}
    sd = seeds()
    jobs, refused = [], {}
    for e in json.load(open(os.path.join(ROOT, LISTS[lst])))[lst]:
        g = by.get(e["gid"])
        why = None
        if e["map"] in FORBIDDEN or (g is not None and g["map"] in FORBIDDEN):
            why = "forbidden map"
        elif g is None:
            why = "not in the selection-5 game list"
        else:
            why = scan5.refuse(H, g)
        if why is None and sd.get(e["gid"]) is None:
            why = "no seed"
        if why:
            refused[why[:40]] = refused.get(why[:40], 0) + 1
            continue
        jobs.append({"list": lst, "entry": entry, "gid": e["gid"], "map": g["map"], "us": g["us"], "opp": e["opp"],
                     "opp_id": g.get("opp_id"), "until": int(e["until"]), "seed": sd[e["gid"]],
                     "server": scan5.rr.replay_path(g), "meta": e})
    return jobs, refused


def run(job):
    d = os.path.join(WORK, job["list"], job["gid"])
    os.makedirs(d, exist_ok=True)
    us = job["us"]
    them = "B" if us == "A" else "A"
    sc = branch.build_script(job["server"], job["map"], job.get("opp_id"))
    ours = branch.write_puppet(sc, us, os.path.join(d, "ours"), until=job["until"], real=os.path.join(ROOT, "bots", "v13"),
                               real_entry=job["entry"])
    opp = branch.write_puppet(sc, them, os.path.join(d, "opp"), mode="react")
    a, b = (ours, opp) if us == "A" else (opp, ours)
    rp = os.path.join(d, job["entry"].replace(".py", "") + ".replay26")
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", os.path.join(a, "main.py"), os.path.join(b, "main.py"),
           "maps/%s.map26" % job["map"], "--seed", str(job["seed"]), "--tle", "10", "--json", "--mark", "0", "--replay", rp]
    env = dict(os.environ, PUPPET_REACT_FROM=str(job["until"]))
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    with open(rp + ".err", "w") as fh:
        fh.write(p.stderr)
    o = {k: job[k] for k in ("list", "entry", "gid", "map", "us", "opp", "until", "seed")}
    o["exit"] = p.returncode
    o["cmd"] = " ".join(cmd[1:]).replace(ROOT + "/", "").replace(WORK, "<work>")
    try:
        o["res"] = json.loads(p.stdout.strip().splitlines()[-1])
        o["res"].pop("replay", None)
    except Exception:
        o["res"] = None
    if p.returncode != 0 or not os.path.exists(rp):
        o["stderr_tail"] = p.stderr[-300:]
        return o
    o["replay_path"] = rp
    o["fidelity_first_divergence"] = branch.fidelity(job["server"], rp)["first_divergence"]
    fails = acts = 0
    raw = decode.read_replay(rp)
    for r, turn in enumerate(raw.get("turns", [])):
        for u in turn.get("updates", []):
            so = u.get("bot_output", {}).get("stdout", "") if "bot_output" in u else ""
            if so and r > job["until"]:
                fails += so.count("PUPPET_FAIL")
    for r, units in sc["teams"][them].items():
        if int(r) > job["until"]:
            acts += sum(len(v) for v in units.values())
    o["puppet_fail"] = fails
    o["puppet_acts_after"] = acts
    o["v3err"] = p.stderr.count("V3ERR")
    o["tb"] = p.stderr.count("Traceback")
    return o


def main():
    if sys.argv[1] == "run":
        lst, entry, out = sys.argv[2:5]
        jobs, refused = prepare(lst, entry)
        print("$ python3 -I experiments/2026-11-22-v13-local/layer3.py run %s %s %s" % (lst, entry, os.path.basename(out)))
        print("%s: %d games to play, not opened %d %s" % (lst, len(jobs), sum(refused.values()), json.dumps(refused,
                                                                                                    sort_keys=True)))
        with mp.Pool(2) as pool, open(out, "w") as fh:
            for o in pool.imap_unordered(run, jobs):
                fh.write(json.dumps(o) + "\n")
                fh.flush()
                print("%s %s %s exit=%s winner=%s turns=%s fid=%s fail=%s/%s err=%s" % (
                    o["gid"], o["map"], o["opp"], o["exit"], (o["res"] or {}).get("winner"), (o["res"] or {}).get("turns"),
                    o.get("fidelity_first_divergence"), o.get("puppet_fail"), o.get("puppet_acts_after"), o.get("v3err")))
                sys.stdout.flush()
        print("EXIT lines: none")


if __name__ == "__main__":
    main()
