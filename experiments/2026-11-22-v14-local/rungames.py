#!/usr/bin/env python3
"""Run local games in parallel and summarise each one from its replay.

  python3 -I rungames.py OUT.jsonl SPEC...     SPEC = botA,botB,map,seed   (map name without .map26; dev maps as dev/<name>)
  python3 -I rungames.py OUT.jsonl --grid BOTS_A BOTS_B MAPS SEEDS [--swap]

Every game is `.venv/bin/fcode run A B maps/<map>.map26 --seed N --tle 10 --json --replay R`. One JSON line per game in OUT:
the command, the CLI's JSON result and, from the replay (tools/replay/decode.py, read only), the turns that timed out,
the max exec time per unit turn, stdout tracebacks, mines that went off (with the victim's team), buildings ever built and
the V2/V1 report lines (caught exceptions) found on stderr. Sealed scoring maps are refused.
v14 copy (of experiments/2026-11-22-v13-local/rungames.py): bots/v14 read with the v3 layout too; the verdict maps of
docs/selection-argument-7.md 8 item 4 (lofoten, samso; inari only for the identity check) are refused as before.
v13 copy (of experiments/2026-11-21-v12-local/rungames.py): bots/v13 read with the v3 layout too; the verdict maps of
docs/selection-argument-5.md 8 item 3 (lofoten, samso, inari) are refused unless RG_VERDICT_OK=inari names the one map
allowed for the identity check (13.2 O11: inari only, never for scene reading).
v12 copy (of experiments/2026-11-21-v11-local/rungames.py): bots/v12 read with the v3 layout; maps of the bank's select
group (maps/bank/index.json group "select", the ones loop/PROTOCOL.md:24 leaves for direct tests) are allowed as
bank/<name>, every other bank map is refused (the fresh ones are kept for the referee); RG_LOG=<dir> keeps the stderr of
each game as <dir>/<replay name>.err (the V3LOG event lines of the c_log entries, for the diagnoses).
v11 copy (of experiments/2026-11-21-v10-local/rungames.py): bots/v11 and the v10 comparison entry of this folder read
with the v3 layout too. v10 copy: at most 2 worker processes; bots/v10 read with the v3 layout like v4d/v9.
v9 addition: RG_KEEP=<dir> keeps each replay as <dir>/<botA>__<botB>__<map>__s<seed>.replay26 (for s3cond.py).
v6 addition: strikemeter.py per v3-layout seat (strike timeline, the "ready but titanium short" run, lock rounds).
v5 addition: per team, tools/replay/losstag.py metrics of that seat (builders lost by cause, buildings killed by spikes,
strike phases from the store, ...) and the spike-axis counters of the V3 report lines."""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa: E402
import losstag  # noqa: E402
sys.path.insert(0, HERE)
import strikemeter  # noqa: E402

SEALED = {"sognefjord", "aland", "andoya", "gotland", "varanger"}
BANK_OK = set(e["name"] for e in json.load(open(os.path.join(ROOT, "maps", "bank", "index.json")))["maps"]
              if e["group"] == "select")
LAYOUT3 = ("bots/v3", "bots/v5", "bots/v4", "bots/v9", "bots/v10", "bots/v11", "bots/v12", "bots/v13", "bots/v14",
           "experiments/2026-11-21-v11-local/v10_")
VERDICT = {"lofoten", "samso", "inari"}
VERDICT_OK = set(x for x in os.environ.get("RG_VERDICT_OK", "").split(",") if x == "inari")
FCODE = os.path.join(ROOT, ".venv", "bin", "fcode")
TMP = os.environ.get("RG_TMP") or tempfile.mkdtemp(prefix="rg_")


def one(spec):
    a, b, mp, seed = spec
    base = mp.split("/")[-1]
    if base in SEALED or ("bank/" in mp and mp not in BANK_OK) or (base in VERDICT and base not in VERDICT_OK):
        raise SystemExit("refused map " + mp)
    keep = os.environ.get("RG_KEEP")
    if keep:
        os.makedirs(keep, exist_ok=True)
        rp = os.path.join(keep, "%s__%s__%s__s%d.replay26" % (a.replace("/", "_"), b.replace("/", "_"), mp.replace("/", "_"),
                                                             seed))
    else:
        rp = os.path.join(TMP, "%s_%s_%s_%s_%d.replay26" % (a.replace("/", "_"), b.replace("/", "_"), mp.replace("/", "_"),
                                                            seed, os.getpid()))   # unique: a mirror game can run twice at once
    cmd = [FCODE, "run", a, b, "maps/%s.map26" % mp, "--seed", str(seed), "--tle", "10", "--json", "--mark", "0", "--replay", rp]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    lg = os.environ.get("RG_LOG")
    if lg:
        os.makedirs(lg, exist_ok=True)
        with open(os.path.join(lg, os.path.basename(rp) + ".err"), "w") as f:
            f.write(p.stderr)
    row = {"cmd": " ".join(cmd[1:-2]).replace(ROOT + "/", ""), "a": a, "b": b, "map": mp, "seed": seed, "exit": p.returncode}
    try:
        row["res"] = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        row["res"] = None
        row["stdout_tail"] = p.stdout[-500:]
    rep = {"A": [], "B": []}
    stats = {"A": [], "B": []}
    for ln in p.stderr.splitlines():
        if ln.startswith("V3 ") or ln.startswith("V2 ") or ln.startswith("V1 "):
            try:
                d = json.loads(ln[3:])
                rep[d["team"]].append(d)
                if d.get("stats"):
                    stats[d["team"]].append((d["id"], d["type"], d["round"], d["stats"]))
            except Exception:
                pass
        if "Traceback" in ln:
            row.setdefault("stderr_tb", []).append(ln[:200])
    errs = {}
    for t in "AB":
        last = {}
        for d in rep[t]:
            last[d["id"]] = d
        errs[t] = {"units_reporting": len(last), "caught_errors": sum(d["errors"] for d in last.values()),
                   "last_errs": sorted(set(d["last_err"] for d in last.values() if d["last_err"]))[:5],
                   "report_max_us": max([d["max_us"] for d in last.values()] or [0]),
                   "mines_found": sum(d.get("mines_found", 0) for d in last.values())}
    row["report"] = errs
    last_st = {}
    for t in "AB":
        m = {}
        for i, ty, rr, st in stats[t]:
            m[i] = (ty, st)
        tot = {}
        for ty, st in m.values():
            for k, v in st.items():
                if isinstance(v, (int, float)):
                    tot[k] = tot.get(k, 0) + v
        last_st[t] = tot
    row["c3c6"] = last_st
    if os.path.exists(rp):
        row["lt"] = {}
        for t, bot in (("A", a), ("B", b)):
            m = losstag.analyze(rp, t, "v3" if bot.startswith(LAYOUT3) else "auto")["metrics"]
            S = m["sides"]
            row["lt"][t] = {"ti_us": S["us"]["ti_collected_final"], "ti_them": S["them"]["ti_collected_final"],
                            "builders_lost": S["us"]["builders_lost"], "killed_by_our_spikes": S["them"]["killed_by_spike"],
                            "strike": m["strike"] and {k: m["strike"][k] for k in ("go", "place", "fire", "mode")},
                            "enemy_core_first_hit": m["enemy_core_first_hit"], "ti200": S["us"]["ti_collected"]["200"]}
            if bot.startswith(LAYOUT3 + ("bots/v6", "bots/v8")):
                row["lt"][t]["sm"] = strikemeter.measure(rp, t)
        out = decode.decode(rp, with_entities=True)
        res = out["result"]
        ids = {lf["id"]: lf["team"] for lf in out["lifetimes"]}
        mine_hits = {"A": 0, "B": 0}
        for ev in out["events"]:
            if ev[1] == "mine":
                vt = ids.get(ev[3])
                if vt:
                    mine_hits[vt] += 1
        tb = [ev for ev in out["events"] if ev[1] == "stdout_error"]
        hp = {t: min(rw[t]["core_hp"] for rw in out["rounds"]) for t in "AB"}
        shots = {t: sum(rw[t]["shots"] for rw in out["rounds"]) for t in "AB"}
        first_dmg = {}
        for rw in out["rounds"]:
            for t in "AB":
                if t not in first_dmg and rw[t]["core_hp"] < 500:
                    first_dmg[t] = rw["r"]
        row["replay_extra"] = {"core_hp_min": hp, "shots": shots, "first_core_damage": first_dmg,
                               "core_hp_last": {t: out["rounds"][-1][t]["core_hp"] for t in "AB"}}
        row["replay"] = {"tle_turns": res["tle_turns"], "max_exec_us": res["max_exec_us"], "slow_turns_5ms": res["slow_turns_5ms"],
                         "built": res["built"], "lost": res["lost"], "mine_victims": mine_hits,
                         "stdout_errors": len(tb), "stdout_error_sample": [e[5][:120] for e in tb[:3]],
                         "collected_at": {str(r): {t: out["rounds"][r][t]["titanium_collected"] for t in "AB"}
                                          for r in (100, 200, 300, 500, 700, 999) if r < len(out["rounds"])}}
        if keep:
            row["replay_path"] = rp
        else:
            os.remove(rp)
    return row


def main():
    out = sys.argv[1]
    args = sys.argv[2:]
    specs = []
    if args and args[0] == "--grid":
        A, B, M, S = (x.split(",") for x in args[1:5])
        swap = "--swap" in args
        for m in M:
            for s in S:
                for a in A:
                    for b in B:
                        specs.append((a, b, m, int(s)))
                        if swap:
                            specs.append((b, a, m, int(s)))
    else:
        for s in args:
            a, b, m, seed = s.split(",")
            specs.append((a, b, m, int(seed)))
    jobs = min(2, int(os.environ.get("RG_JOBS", "2")))   # at most 2 workers on this 4-core machine
    with open(out, "w") as f, cf.ProcessPoolExecutor(jobs) as ex:
        for row in ex.map(one, specs):
            f.write(json.dumps(row) + "\n")
            f.flush()
            r = row["res"] or {}
            print("%-28s %-28s %-10s s%-4s win=%s %s turns=%s A=%s B=%s tle=%s maxus=%s mineV=%s err=%s/%s" % (
                row["a"], row["b"], row["map"], row["seed"], r.get("winner"), r.get("win_condition"), r.get("turns"),
                r.get("a_titanium_collected"), r.get("b_titanium_collected"),
                row.get("replay", {}).get("tle_turns"), row.get("replay", {}).get("max_exec_us"),
                row.get("replay", {}).get("mine_victims"), row["report"]["A"]["caught_errors"], row["report"]["B"]["caught_errors"])
              + " minesFound=%s/%s" % (row["report"]["A"]["mines_found"], row["report"]["B"]["mines_found"])
              + " coreHPmin=%s" % (row.get("replay_extra", {}).get("core_hp_min")))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
