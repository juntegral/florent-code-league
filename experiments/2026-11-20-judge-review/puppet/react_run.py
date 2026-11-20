"""Re-run the spike-cell branches (none, local_guard, home_clear) against a SPIKE-REACTIVE puppet.

The opponent is the judge's puppet (tools/replay/branch.py PUPPET, same script.json the judge wrote) with one change:
from round R + 1 on, an opponent Spike that has not fired this turn strikes whenever an enemy (our) bot or building
stands on one of its 8 neighbouring tiles and can_fire allows it (the doc's own spike recipe, docs/florent-docs.md:1128
"strike as soon as any enemy is in reach"). Everything else still replays the record. Rounds <= R are untouched, so
the prefix is the server game. This is a partial stand-in for a reacting opponent: only its spikes react
(spikes did 173 of the baseline's 183 losses, attrib.out.txt).
Local runs only: .venv/bin/fcode run ... --tle 10, at most 2 worker processes.
  python3 -I react_run.py > react_run.out.txt   (writes react_branches.jsonl, react/<gid>/...)"""
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time

ROOT = "/home/user/florent-code-league"
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import judge  # noqa: E402

WORK = "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/judge"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "react")
ALTS = ("none", "local_guard", "home_clear")
H = 25

OLD = '''        for a in _S["acts"].get(str(r), {}).get(str(me), []):
            try:
                self.act(ct, a)
            except Exception as e:  # noqa: BLE001
                print("PUPPET_FAIL r%d id%d %s %s: %s" % (r, me, a, type(e).__name__, str(e)[:80]))
'''
NEW = OLD + '''        if REACT_FROM is not None and r > REACT_FROM and ct.get_entity_type() == EntityType.SPIKE:
            fired = any(a[0] == "spike" for a in _S["acts"].get(str(r), {}).get(str(me), []))
            if not fired:
                self.react_spike(ct)

    def react_spike(self, ct):
        team = ct.get_team()
        p = ct.get_position()
        for d in (Direction.NORTH, Direction.NORTHEAST, Direction.EAST, Direction.SOUTHEAST, Direction.SOUTH,
                  Direction.SOUTHWEST, Direction.WEST, Direction.NORTHWEST):
            q = p.add(d)
            enemy = False
            try:
                b = ct.get_tile_builder_bot_id(q)
                if b is not None and ct.get_team(b) != team:
                    enemy = True
                else:
                    b = ct.get_tile_building_id(q)
                    if b is not None and ct.get_team(b) != team:
                        enemy = True
            except Exception:  # noqa: BLE001
                enemy = False
            if enemy:
                try:
                    if ct.can_fire(q):
                        ct.fire(q)
                        print("PUPPET_REACT r%d id%d" % (ct.get_current_round(), ct.get_id()))
                except Exception as e:  # noqa: BLE001
                    print("PUPPET_REACT_FAIL %s" % type(e).__name__)
                return
'''


def make_opp(gi):
    src = os.path.join(WORK, gi["gid"], "opp")
    dst = os.path.join(OUT, gi["gid"], "opp_react")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    shutil.copy(os.path.join(src, "script.json"), os.path.join(dst, "script.json"))
    assert branch.PUPPET.count(OLD) == 1
    txt = branch.PUPPET.replace(OLD, NEW).replace("REAL = None\n", "REAL = None\nREACT_FROM = %d\n" % gi["R"], 1)
    with open(os.path.join(dst, "puppet.py"), "w") as fh:
        fh.write(txt)
    with open(os.path.join(dst, "main.py"), "w") as fh:
        fh.write(branch.MAIN_PLAIN)
    return dst


def run(job):
    gi, alt, opp_dir = job
    R = gi["R"]
    d = os.path.join(OUT, gi["gid"])
    loc = os.path.join(d, alt + ".replay26")
    ours = os.path.join(ROOT, "bots", "_judge", "main_branch.py")
    opp = os.path.join(opp_dir, "main.py")
    a, b = (ours, opp) if gi["us"] == "A" else (opp, ours)
    env = dict(os.environ, JUDGE_ALT=alt, JUDGE_FROM=str(R), JUDGE_STOP=str(R + H))
    cmd = [os.path.join(ROOT, ".venv", "bin", "fcode"), "run", a, b, "maps/%s.map26" % gi["map"], "--seed",
           str(gi["seed"]), "--tle", "10", "--json", "--mark", "0", "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    o = {"gid": gi["gid"], "R": R, "alt": alt, "exit": p.returncode, "sec": round(time.time() - t, 2),
         "cmd": " ".join(cmd[1:])}
    if p.returncode != 0:
        o["stderr"] = p.stderr[-300:]
        return o
    o["m"] = judge.window(loc, gi["us"], R)
    o["fid_vs_server"] = branch.fidelity(gi["replay"], loc)["first_divergence"]
    return o


def main():
    games = json.load(open(os.path.join(HERE, "games.json")))
    jobs = []
    for gi in games:
        od = make_opp(gi)
        for alt in ALTS:
            jobs.append((gi, alt, od))
    t0 = time.time()
    with mp.Pool(2) as pool:
        res = list(pool.imap_unordered(run, jobs))
    res.sort(key=lambda o: (o["gid"], o["alt"]))
    with open(os.path.join(HERE, "react_branches.jsonl"), "w") as fh:
        for o in res:
            fh.write(json.dumps(o, sort_keys=True) + "\n")
    bad = [o for o in res if o["exit"] != 0]
    for o in bad:
        print("EXIT %d %s" % (o["exit"], o["cmd"]))
    print("branches %d, failed %d, wall %.0f s, 2 workers" % (len(res), len(bad), time.time() - t0))


if __name__ == "__main__":
    main()
