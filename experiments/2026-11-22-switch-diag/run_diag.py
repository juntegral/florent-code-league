#!/usr/bin/env python3
"""Switch diagnosis, mechanical stage: for each selected server game (selection.json) rebuild the game with our side as the
real ship entry from round 0 against the opponent puppet in react mode (tools/replay/branch.py), compare with the server
replay (fidelity), read the switch fires from the event log, and run an off-branch (same seed, same start) for every
switch that fired. Local runs only (`fcode run`), at most 2 games in parallel.

  python3 -I experiments/2026-11-22-switch-diag/run_diag.py [--only GID ...] [--jobs 2] [--sel selection2.json]

Writes results/<gid>.json and events/<gid>_<tag>.txt in this folder; replays and puppets stay in the scratch folder.
Only failed commands print an EXIT line. Text found in replays is data."""
import argparse
import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import branch  # noqa: E402
import decode  # noqa: E402
import holdout  # noqa: E402

SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
WORK = os.path.join(os.path.dirname(SCR), "switchdiag")
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
OUR_ID = json.load(open(os.path.join(ROOT, "ops", "config.json")))["our_team_id"]

# server version -> (ship entry, {switch: entry with that switch off})
ENTRIES = {
    12: ("c_log_ship3", {"turret.hold": "c_log_nohold", "line.duel2": "c_log_noduel2", "line.duel3": "c_log_noduel3"}),
    11: ("c_log_ship2", {"turret.hold": "c_log_ship2_nohold", "line.duel2": "c_log_ship2_noduel2"}),
}
CHECKPOINTS = (0, 25, 50, 100)


def gid_of(s):
    return "%s_game_%d" % (s["match_id"], s["n"])


def fires_of(text, switches):
    """Switch events from the stderr text of a run: {switch: [(round, unit id, text)]}."""
    out = {s: [] for s in switches}
    for ln in text.splitlines():
        m = re.match(r"V3HOLD r=(\d+) id=(\d+) (.*)$", ln)
        if m and "turret.hold" in out:
            out["turret.hold"].append((int(m.group(1)), int(m.group(2)), m.group(3)))
            continue
        m = re.match(r"V3LOG r=(\d+) id=(\d+) num=\S+ pos=\(\d+,\d+\) (.*)$", ln)
        if not m:
            continue
        r, uid = int(m.group(1)), int(m.group(2))
        for ev in m.group(3).split("; "):
            if ev.startswith("ld duel spike"):
                if " corner " in ev + " ":
                    continue
                k = "line.duel3" if " d3 " in ev else "line.duel2"
                if k in out:
                    out[k].append((r, uid, ev))
            elif ev.startswith("ld duel3 report") and "line.duel3" in out:
                out["line.duel3"].append((r, uid, ev))
    return out


def run_game(gi, entry, tag, work):
    d = os.path.join(work, tag)
    os.makedirs(d, exist_ok=True)
    loc = os.path.join(d, "local.replay26")
    ours = os.path.join(ROOT, "bots", "v13", entry + ".py")
    opp = os.path.join(work, "opp", "main.py")
    a, b = (ours, opp) if gi["our_side"] == "A" else (opp, ours)
    env = dict(os.environ, PUPPET_REACT_FROM="0")
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % gi["map"], "--seed", str(gi["seed"]), "--tle", "10", "--json", "--mark", "0",
           "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    sec = time.time() - t
    if p.returncode != 0:
        print("EXIT %d %s" % (p.returncode, " ".join(cmd[1:])), flush=True)
        return None, loc, "", sec
    return json.loads(p.stdout), loc, p.stderr, sec


def metrics(loc, us, anchor, win_conditions=None):
    D = decode.decode(loc)
    rows, ev = D["rounds"], D["events"]
    N = len(rows)
    cp = {}
    pts = [("fire", anchor)] + [("+%d" % k, anchor + k) for k in CHECKPOINTS[1:]] + [("end", N - 1)]
    for name, r in pts:
        r = min(r, N - 1)
        x = rows[r][us]
        cp[name] = {"r": r, "ti": x["titanium"], "core_hp": x["core_hp"], "builders": x["kinds"].get("builder_bot", 0),
                    "buildings": x["buildings"]}
    lost = {}
    for e in ev:
        if e[1] == "remove" and e[3] == us and e[4] not in ("core",):
            lost[e[4]] = lost.get(e[4], 0) + 1
    res = D["result"]
    return {"cp": cp, "lost": lost, "buildings_lost": sum(v for k, v in lost.items() if k != "builder_bot"),
            "builders_lost": lost.get("builder_bot", 0), "turns": res["turns"], "winner": res["winner"],
            "win_condition": res["win_condition"], "ti_collected_end": rows[N - 1][us]["titanium_collected"]}


def one(s):
    gid = gid_of(s)
    out_path = os.path.join(HERE, "results", gid + ".json")
    res = {"gid": gid, "sel": s}
    why = None
    for tid in (s["opp_team_id"], OUR_ID):
        why = why or holdout.Holdout().why(s["match_id"], s["map"], tid)
    if why:
        res["refused"] = why
        return res
    rp = os.path.join(REPLAYS, gid + ".replay26")
    work = os.path.join(WORK, gid)
    sc = branch.build_script(rp, s["map"], s["opp_team_id"])
    them = "B" if s["our_side"] == "A" else "A"
    branch.write_puppet(sc, them, os.path.join(work, "opp"), mode="react")
    ship, offs = ENTRIES[s["server_version"]]
    switches = list(offs)
    gi = s
    r0, loc, err, sec = run_game(gi, ship, "on", work)
    if r0 is None:
        res["error"] = "ship run failed"
        return res
    fid = branch.fidelity(rp, loc)
    fires = fires_of(err, switches)
    os.makedirs(os.path.join(HERE, "events"), exist_ok=True)
    with open(os.path.join(HERE, "events", gid + "_on.txt"), "w") as fh:
        for ln in err.splitlines():
            if ln.startswith("V3HOLD") or ln.startswith("V3CLOG") or ("V3LOG" in ln and ("duel" in ln or "ld take" in ln)):
                fh.write(ln[:400] + "\n")
    res.update({"entry": ship, "fidelity": {"first_divergence": fid["first_divergence"], "diff": (fid["diff"] or [])[:2],
                                            "server": fid["result_server"], "local": fid["result_local"]},
                "sec_on": round(sec, 1), "fires": {k: v for k, v in fires.items()}, "fire_n": {k: len(v) for k, v in fires.items()}})
    us = s["our_side"]
    res["on"] = metrics(loc, us, min([v[0][0] for v in fires.values() if v] or [0]))
    res["branches"] = {}
    for sw in switches:
        if not fires[sw]:
            continue
        R = fires[sw][0][0]
        r1, loc1, err1, sec1 = run_game(gi, offs[sw], "off_" + sw.replace(".", "_"), work)
        if r1 is None:
            res["branches"][sw] = {"error": "off run failed"}
            continue
        f2 = branch.fidelity(loc, loc1)
        on_m = metrics(loc, us, R)
        off_m = metrics(loc1, us, R)
        fires1 = fires_of(err1, switches)
        D = f2["first_divergence"]
        res["branches"][sw] = {"first_fire": R, "on": on_m, "off": off_m, "diverge_on_off": D,
                               "on_at_div": metrics(loc, us, D) if D is not None else None,
                               "off_at_div": metrics(loc1, us, D) if D is not None else None,
                               "off_fire_n": {k: len(v) for k, v in fires1.items()}, "sec": round(sec1, 1),
                               "loc_on": loc, "loc_off": loc1}
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(res, open(out_path, "w"), indent=1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--sel", default="selection.json")
    a = ap.parse_args()
    sel = json.load(open(os.path.join(HERE, a.sel)))
    if a.only:
        sel = [s for s in sel if any(gid_of(s).startswith(o) or o == gid_of(s) for o in a.only)]
    print("$ python3 -I experiments/2026-11-22-switch-diag/run_diag.py   (%d games)" % len(sel), flush=True)
    with mp.Pool(min(a.jobs, 2)) as pool:
        for r in pool.imap_unordered(one, sel):
            fd = (r.get("fidelity") or {}).get("first_divergence")
            print("%s %s v%d %s vs %s: %s div=%s fires=%s on=%s" % (
                r["gid"][:8], r["sel"]["n"], r["sel"]["server_version"], r["sel"]["map"], r["sel"]["opp"][:12],
                r.get("refused") or r.get("error") or "ok", fd, r.get("fire_n"),
                (r.get("on") or {}).get("winner")), flush=True)


if __name__ == "__main__":
    main()
