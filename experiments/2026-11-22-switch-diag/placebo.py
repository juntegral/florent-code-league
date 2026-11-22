#!/usr/bin/env python3
"""Placebo control for the switch diagnosis (docs in placebo.md). For each game of results/*.json it rebuilds the game as
run_diag.py did (puppet in react mode, same seed, same scripts) and runs, from the same start:
  on      = the ship entry (c_log_ship3 / c_log_ship2)
  off     = the entry with the switch off (only to count puppet adaptation flags; the outcome comes from results/)
  placebo = the ship entry + debug.placebo_from = R (entries c_log_ship3_placebo / c_log_ship2_placebo; R is passed in the
            environment variable PLACEBO_FROM of the fcode process): from round R each unit re-seeds its tie-break rng once
R = the first fire round of the switch (duel2 group, duel3 group) or 100 (no-fire group).

  python3 -I experiments/2026-11-22-switch-diag/placebo.py run [--jobs 2] [--nofire 20]
  python3 -I experiments/2026-11-22-switch-diag/placebo.py check      (placebo_from = None equals the ship entry, 2 games)
  python3 -I experiments/2026-11-22-switch-diag/placebo.py report     (writes placebo_tables.md from placebo_results/)
  python3 -I .../placebo.py flags      (recounts puppet flags from the replays; run before report)
Writes placebo_results/<gid>.json. Replays and puppets stay in the scratch folder. Only failed commands print EXIT."""
import json
import multiprocessing as mp
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_diag as rd  # noqa: E402

branch, decode, holdout = rd.branch, rd.decode, rd.holdout
ROOT, REPLAYS, FCODE = rd.ROOT, rd.REPLAYS, rd.FCODE
WORK = os.path.join(os.path.dirname(rd.SCR), "switchdiag_placebo")
OUT = os.path.join(HERE, "placebo_results")
SW = ("line.duel2", "line.duel3")
FLAGS = ("PUPPET_REPATH", "PUPPET_RETRY", "PUPPET_REACT", "PUPPET_MAP")


def run_game(gi, entry, tag, work, pf=None):
    d = os.path.join(work, tag)
    os.makedirs(d, exist_ok=True)
    loc = os.path.join(d, "local.replay26")
    ours = os.path.join(ROOT, "bots", "v13", entry + ".py")
    opp = os.path.join(work, "opp", "main.py")
    a, b = (ours, opp) if gi["our_side"] == "A" else (opp, ours)
    env = dict(os.environ, PUPPET_REACT_FROM="0")
    env.pop("PLACEBO_FROM", None)
    if pf is not None:
        env["PLACEBO_FROM"] = str(pf)
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % gi["map"], "--seed", str(gi["seed"]), "--tle", "10", "--json", "--mark", "0",
           "--replay", loc]
    t = time.time()
    p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    sec = time.time() - t
    if p.returncode != 0:
        print("EXIT %d %s (PLACEBO_FROM=%s)" % (p.returncode, " ".join(cmd[1:]), pf), flush=True)
        return None, loc, "", sec
    return json.loads(p.stdout), loc, p.stderr, sec


def flag_counts(*texts):
    out = {k: 0 for k in FLAGS}
    for t in texts:
        for ln in t.splitlines():
            for k in FLAGS:
                if ln.startswith(k):
                    out[k] += 1
    out["total"] = sum(out[k] for k in FLAGS)
    return out


def cls(winner, us):
    if winner == us:
        return "win"
    if winner in ("A", "B"):
        return "loss"
    return "other"


def lite(m, us):
    return {"winner": m["winner"], "res": cls(m["winner"], us), "win_condition": m["win_condition"], "turns": m["turns"],
            "ti25": m["cp"]["+25"]["ti"], "hp25": m["cp"]["+25"]["core_hp"], "ti50": m["cp"]["+50"]["ti"],
            "hp50": m["cp"]["+50"]["core_hp"], "r25": m["cp"]["+25"]["r"], "r50": m["cp"]["+50"]["r"]}


def groups_of(old):
    fn = old["fire_n"]
    g = []
    for s in SW:
        if fn.get(s, 0) > 0 and s in old["fires"]:
            g.append((s, old["fires"][s][0][0]))
    return g


def one(task):
    gid, tasks = task["gid"], task["tasks"]       # tasks: [(group, switch or None, R)]
    old = json.load(open(os.path.join(HERE, "results", gid + ".json")))
    s = old["sel"]
    res = {"gid": gid, "sel": s, "tasks": {}}
    for tid in (s["opp_team_id"], rd.OUR_ID):
        why = holdout.Holdout().why(s["match_id"], s["map"], tid)
        if why:
            res["refused"] = why
            return res
    rp = os.path.join(REPLAYS, gid + ".replay26")
    work = os.path.join(WORK, gid)
    sc = branch.build_script(rp, s["map"], s["opp_team_id"])
    them = "B" if s["our_side"] == "A" else "A"
    branch.write_puppet(sc, them, os.path.join(work, "opp"), mode="react")
    ship, offs = rd.ENTRIES[s["server_version"]]
    pl_entry = ship + "_placebo"
    us = s["our_side"]
    r0, loc, err0, _ = run_game(s, ship, "on", work)
    if r0 is None:
        res["error"] = "ship run failed"
        return res
    fl_on = flag_counts(err0)
    for grp, sw, R in tasks:
        t = {"group": grp, "switch": sw, "R": R, "flags_on": fl_on}
        m_on = rd.metrics(loc, us, R)
        t["on"] = lite(m_on, us)
        if sw:
            r1, loc1, err1, _ = run_game(s, offs[sw], "off_" + sw.replace(".", "_"), work)
            if r1 is None:
                t["off_error"] = True
            else:
                t["flags_off"] = flag_counts(err1)
                t["off_rerun"] = lite(rd.metrics(loc1, us, R), us)
            ob = old["branches"][sw]
            t["off_results"] = lite(ob["off"], us)          # from results/ (run_diag.py)
            t["on_results"] = lite(ob["on"], us)
        rp1, locp, errp, _ = run_game(s, pl_entry, "placebo_%s" % (sw or "nofire").replace(".", "_"), work, pf=R)
        if rp1 is None:
            t["placebo_error"] = True
        else:
            f = branch.fidelity(loc, locp)
            t["flags_placebo"] = flag_counts(errp)
            t["diverge_round"] = f["first_divergence"]
            t["placebo"] = lite(rd.metrics(locp, us, R), us)
        res["tasks"][grp] = t
    return res


def pick():
    """Game list: duel2 / duel3 games with their first-fire R; 20 no-fire games with R = 100."""
    import glob
    n_nofire = int(sys.argv[sys.argv.index("--nofire") + 1]) if "--nofire" in sys.argv else 20
    tasks, nofire = [], []
    for f in sorted(glob.glob(os.path.join(HERE, "results", "*.json"))):
        d = json.load(open(f))
        if "refused" in d or "error" in d:
            continue
        tl = [(s, s, R) for s, R in groups_of(d) if s in SW]
        if tl:
            tasks.append({"gid": d["gid"], "tasks": tl})
        elif not any(v > 0 for v in d["fire_n"].values()) and d["on"]["cp"]["end"]["r"] >= 150:
            nofire.append(d["gid"])
    # no-fire: spread over the sorted list (every k-th), deterministic
    k = max(1, len(nofire) // n_nofire)
    for gid in nofire[::k][:n_nofire]:
        tasks.append({"gid": gid, "tasks": [("nofire", None, 100)]})
    return tasks


def cmd_run():
    jobs = min(2, int(sys.argv[sys.argv.index("--jobs") + 1])) if "--jobs" in sys.argv else 2
    os.makedirs(OUT, exist_ok=True)
    tasks = [t for t in pick() if not os.path.exists(os.path.join(OUT, t["gid"] + ".json"))]
    print("$ python3 -I experiments/2026-11-22-switch-diag/placebo.py run   (%d games to do)" % len(tasks), flush=True)
    with mp.Pool(jobs) as pool:
        for r in pool.imap_unordered(one, tasks):
            json.dump(r, open(os.path.join(OUT, r["gid"] + ".json"), "w"), indent=1)
            print(r["gid"][:8], r["sel"]["n"], r.get("refused") or r.get("error") or "ok",
                  {g: (t.get("diverge_round"), t.get("placebo", {}).get("res"), t["on"]["res"]) for g, t in r["tasks"].items()},
                  flush=True)


def cmd_check():
    """placebo_from = None: the placebo entry must end like the ship entry (same replay states), on two real games."""
    import glob
    seen = {}
    for f in sorted(glob.glob(os.path.join(HERE, "results", "*.json"))):
        d = json.load(open(f))
        if "sel" not in d or "error" in d or "refused" in d or d["fidelity"]["first_divergence"] is not None:
            continue
        v = d["sel"]["server_version"]
        if v not in seen and groups_of(d):
            seen[v] = d
    print("$ python3 -I experiments/2026-11-22-switch-diag/placebo.py check", flush=True)
    for v, d in sorted(seen.items(), reverse=True):
        s = d["sel"]
        gid = d["gid"]
        rp = os.path.join(REPLAYS, gid + ".replay26")
        work = os.path.join(WORK, "check_" + gid)
        sc = branch.build_script(rp, s["map"], s["opp_team_id"])
        branch.write_puppet(sc, "B" if s["our_side"] == "A" else "A", os.path.join(work, "opp"), mode="react")
        ship = rd.ENTRIES[v][0]
        r0, l0, _, _ = run_game(s, ship, "ship", work)
        r1, l1, _, _ = run_game(s, ship + "_placebo", "placebo_none", work, pf=None)
        f = branch.fidelity(l0, l1)
        print("check v%d %s %s: ship vs placebo(None): first_divergence=%s result ship=%s placebo=%s rounds=%s/%s" % (
            v, gid[:8], s["map"], f["first_divergence"], f["result_server"], f["result_local"], f["rounds_server"], f["rounds_local"]))
        # R set: identical up to R-1
        R = groups_of(d)[0][1]
        r2, l2, _, _ = run_game(s, ship + "_placebo", "placebo_R", work, pf=R)
        f2 = branch.fidelity(l0, l2)
        print("check v%d %s: placebo_from=%d vs ship: first_divergence=%s (must be None or >= %d)" % (v, gid[:8], R, f2["first_divergence"], R))


def replay_flags(path):
    """Puppet adaptation lines of a whole game: the puppet's print() output is not on the fcode process streams, it is in the
    replay's bot_output stdout rows (same place tools/replay/judge.py puppet_counts reads)."""
    rp = decode.read_replay(path)
    out = {k: 0 for k in FLAGS}
    for turn in rp.get("turns", []):
        for u in turn.get("updates", []):
            v = u.get("bot_output")
            if not v:
                continue
            for ln in (v.get("stdout") or "").splitlines():
                for k in FLAGS:
                    if ln.strip().startswith(k):
                        out[k] += 1
    out["total"] = sum(out[k] for k in FLAGS)
    return out


def cmd_flags():
    """Recount the puppet flags from the replays on disk (the first run counted fcode's stderr, where they are not)."""
    print("$ python3 -I experiments/2026-11-22-switch-diag/placebo.py flags", flush=True)
    import glob
    for f in sorted(glob.glob(os.path.join(OUT, "*.json"))):
        d = json.load(open(f))
        work = os.path.join(WORK, d["gid"])
        for g, t in d.get("tasks", {}).items():
            sw = t["switch"]
            t["flags_on"] = replay_flags(os.path.join(work, "on", "local.replay26"))
            if sw:
                t["flags_off"] = replay_flags(os.path.join(work, "off_" + sw.replace(".", "_"), "local.replay26"))
            t["flags_placebo"] = replay_flags(os.path.join(work, "placebo_%s" % (sw or "nofire").replace(".", "_"), "local.replay26"))
        json.dump(d, open(f, "w"), indent=1)
    print("done")


def med(x):
    x = sorted(x)
    if not x:
        return None
    n = len(x)
    return x[n // 2] if n % 2 else (x[n // 2 - 1] + x[n // 2]) / 2


RANK = {"loss": 0, "other": 1, "win": 2}


def flip(a, b):
    """direction of b against a: 'win' (toward win), 'loss', or None"""
    if RANK[a] == RANK[b]:
        return None
    return "win" if RANK[b] > RANK[a] else "loss"


def cmd_report():
    import glob
    rows = {"line.duel2": [], "line.duel3": [], "nofire": []}
    for f in sorted(glob.glob(os.path.join(OUT, "*.json"))):
        d = json.load(open(f))
        for g, t in d.get("tasks", {}).items():
            if "placebo" in t:
                rows[g].append((d, t))
    L = []
    P = L.append
    for g, rs in rows.items():
        P("### 게임별 표: %s (%d판)\n" % (g, len(rs)))
        P("| 판 | 맵 | 상대 | v | R | 갈라짐 라운드 | ship 승자(조건) | 위약 승자(조건) | 위약 뒤집힘 | off 승자 | off 뒤집힘 | Ti/HP +25 (ship, 위약, off) | Ti/HP +50 (ship, 위약, off) | 꼭두각시 적응 표시 (ship, off, 위약) |")
        P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for d, t in rs:
            s = d["sel"]
            on, pl = t["on"], t["placebo"]
            off = t.get("off_results")
            fp = flip(on["res"], pl["res"])
            fo = flip(on["res"], off["res"]) if off else None
            o25 = "%s/%s" % (off["ti25"], off["hp25"]) if off else "-"
            o50 = "%s/%s" % (off["ti50"], off["hp50"]) if off else "-"
            P("| %s_%d | %s | %s | v%d | %d | %s | %s(%s) | %s(%s) | %s | %s | %s | %s/%s, %s/%s, %s | %s/%s, %s/%s, %s | %s, %s, %s |" % (
                d["gid"][:6], s["n"], s["map"], s["opp"][:10], s["server_version"], t["R"],
                t["diverge_round"] if t["diverge_round"] is not None else "-",
                on["winner"], on["win_condition"], pl["winner"], pl["win_condition"], fp or "-",
                off["winner"] if off else "-", (fo or "-") if off else "-",
                on["ti25"], on["hp25"], pl["ti25"], pl["hp25"], o25,
                on["ti50"], on["hp50"], pl["ti50"], pl["hp50"], o50,
                t["flags_on"]["total"], t.get("flags_off", {}).get("total", "-"), t["flags_placebo"]["total"]))
        P("")
    P("### 요약\n")
    P("| 묶음 | 판수 | 위약: 이김쪽 뒤집힘 | 위약: 짐쪽 뒤집힘 | 위약: 갈라짐 없음 | off(results/): 이김쪽 | off: 짐쪽 | 꼭두각시 적응 표시 중앙값 ship / off(재실행) / 위약 |")
    P("|---|---|---|---|---|---|---|---|")
    for g, rs in rows.items():
        pw = sum(1 for d, t in rs if flip(t["on"]["res"], t["placebo"]["res"]) == "win")
        pl = sum(1 for d, t in rs if flip(t["on"]["res"], t["placebo"]["res"]) == "loss")
        nd = sum(1 for d, t in rs if t["diverge_round"] is None)
        ow = sum(1 for d, t in rs if "off_results" in t and flip(t["on"]["res"], t["off_results"]["res"]) == "win")
        ol = sum(1 for d, t in rs if "off_results" in t and flip(t["on"]["res"], t["off_results"]["res"]) == "loss")
        has_off = any("off_results" in t for d, t in rs)
        m_on = med([t["flags_on"]["total"] for d, t in rs])
        m_off = med([t["flags_off"]["total"] for d, t in rs if "flags_off" in t])
        m_pl = med([t["flags_placebo"]["total"] for d, t in rs])
        P("| %s | %d | %d | %d | %d | %s | %s | %s / %s / %s |" % (g, len(rs), pw, pl, nd, ow if has_off else "-", ol if has_off else "-", m_on, m_off, m_pl))
    open(os.path.join(HERE, "placebo_tables.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"run": cmd_run, "check": cmd_check, "report": cmd_report, "flags": cmd_flags}[sys.argv[1]]()
