#!/usr/bin/env python3
"""ops/scoreboard.py - per-version scoreboard of our finished server games (version >= MIN_VERSION), no model tokens.

Usage:  python3 -I ops/scoreboard.py        (no args; incremental: only new games are downloaded and measured)

Games: every finished match of ours in ops/cache/match_info (scout tickets AND ladder games; ops/intel.py fills that cache).
Tickets of ops/challenges.jsonl with our_version_at_send >= MIN_VERSION whose info is missing or not complete get ONE
`fcode match info` call (cached).  The version of a game is the one the server stored in the match (teamXVersion).
Only readable maps: games on sealed/verdict maps or held-out pairs (tools/replay/holdout.py, both team ids) are never
downloaded or decoded and are only counted as "excluded".  Replays go to $FLORENT_SCRATCH/replays (never in git).
match_info is read inside the program and never printed.

Per game (row in ops/scoreboard_rows.jsonl, append only): result, win condition, r150 connected Ti harvesters (us/them),
our builders killed by enemy spikes <= r300 (and <=150), enemy sentinel/gunner within 5 (Chebyshev) of our core block,
first round the core took damage, sentinel_rush_loss, raid spikes and the enemy buildings they killed by b+9.
Output: ops/scoreboard.md.
Reuses experiments/2026-11-29-server-v31v32/measure.py (and through it cutlib and graphfeat).
"""
import glob
import json
import os
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MIN_VERSION = 28
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}
SCR = os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent"
REPLAYS = os.path.join(SCR, "replays")
ROWS = os.path.join(HERE, "scoreboard_rows.jsonl")
OUT_MD = os.path.join(HERE, "scoreboard.md")
EXP = os.path.join(ROOT, "experiments", "2026-11-29-server-v31v32")
sys.path.insert(0, HERE)
sys.path.insert(0, EXP)
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "2026-11-27-cut-count"))
os.chdir(ROOT)

NEAR = 5   # enemy gunner/sentinel within this Chebyshev distance of our core block


def read_json(p):
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def list_games():
    """All finished games of ours with version >= MIN_VERSION: (games, excluded_count)."""
    import challenge
    import holdout
    ops = challenge.Ops()
    our = ops.our
    tickets = [json.loads(l) for l in open(os.path.join(ROOT, "ops", "challenges.jsonl")) if l.strip()]
    for r in tickets:   # one match info for new tickets (no replay)
        if (r.get("our_version_at_send") or 0) >= MIN_VERSION and r.get("match_id"):
            p = ops.info_path(r["match_id"])
            inf = read_json(p)
            if not inf or inf.get("match", {}).get("status") != "complete":
                try:
                    challenge.write_json(p, ops.fc.json(["match", "info", r["match_id"]]))
                except Exception as e:  # noqa
                    print("info failed", r["match_id"], str(e)[:80])
    ticket_ids = {r["match_id"] for r in tickets if r.get("match_id")}
    H = holdout.Holdout()
    out, excluded = [], 0
    for f in sorted(glob.glob(os.path.join(ROOT, "ops", "cache", "match_info", "*.json"))):
        info = read_json(f)
        m = (info or {}).get("match") or {}
        if m.get("status") != "complete":
            continue
        if m.get("teamAId") == our:
            us, them = "A", "B"
        elif m.get("teamBId") == our:
            us, them = "B", "A"
        else:
            continue
        ver = m.get("team%sVersion" % us)
        if ver is None or ver < MIN_VERSION:
            continue
        opp_id, opp = m.get("team%sId" % them), m.get("team%sName" % them)
        for g in info.get("games", []):
            mp = g.get("mapName")
            w = g.get("winnerId")
            d = 0.5 if w is None else (1.0 if w == our else 0.0)
            why = (mp in FORBID and "forbidden map") or H.why(m["id"], mp, opp_id) or H.why(m["id"], mp, our)
            if why:
                excluded += 1
                continue
            gid = "%s_game_%s" % (m["id"], g["gameNumber"])
            out.append({"gid": gid, "match_id": m["id"], "game": g["gameNumber"], "version": ver, "team": opp,
                        "team_id": opp_id, "map": mp, "seat": us, "opp_seat": them, "d": d,
                        "cond": g.get("winCondition"), "src": "ticket" if m["id"] in ticket_ids else "ladder",
                        "path": os.path.join(REPLAYS, gid + ".replay26")})
    return out, excluded, ops


def extras(ctx, g, M, CL):
    """Measures not in measure.measure(); ctx is the Ctx measure() already built for this replay."""
    S, E = g["seat"], g["opp_seat"]
    row = {}
    kc = Counter()
    for l in ctx.bots[S]:
        if l["died"] is not None and l["died"] <= 300:
            c, _ = M.bot_cause(ctx, S, l["id"], l["died"])
            kc[(c, l["died"] <= 150)] += 1
    row["our_builders_killed_spike300"] = sum(v for (c, _), v in kc.items() if c == "spike")
    row["our_builders_killed_spike150"] = sum(v for (c, e), v in kc.items() if c == "spike" and e)
    near = [l for l in ctx.turrets[E] if l["kind"] in ("gunner", "sentinel")
            and min(CL.cheb((l["x"], l["y"]), q) for q in ctx.block[S]) <= NEAR]
    row["near_core_sentinels"] = sum(1 for l in near if l["kind"] == "sentinel")
    row["near_core_gunners"] = sum(1 for l in near if l["kind"] == "gunner")
    row["near_core_first_born"] = min((l["born"] for l in near), default=None)
    cd = [e[0] for e in ctx.D["events"] if e[1] == "damage" and e[4] == "core" and e[3] == S]
    row["first_core_damage_r"] = min(cd) if cd else None
    # sentinel-rush loss: lost by core_destroyed and an enemy gunner/sentinel stood within NEAR of our core
    # no later than the first round our core was damaged
    row["sentinel_rush_loss"] = bool(
        g["d"] == 0.0 and g["cond"] == "core_destroyed" and near and row["first_core_damage_r"] is not None
        and row["near_core_first_born"] <= row["first_core_damage_r"])
    return row


def work(g):
    try:
        import measure as M
        CL = M.CL
        cache = {}
        orig = CL.Ctx

        def factory(path, _o=orig):
            if path not in cache:
                cache[path] = _o(path)
            return cache[path]
        CL.Ctx = factory
        try:
            row = M.measure(g)
            row.update(extras(cache[g["path"]], g, M, CL))
        finally:
            CL.Ctx = orig
        row.update({"ver": g["version"], "src": g["src"], "match_id": g["match_id"], "game": g["game"], "opp_id": g["team_id"]})
        return row
    except Exception:  # noqa
        import traceback
        return {"gid": g["gid"], "error": traceback.format_exc()[-300:]}


def download(ops, gs):
    os.makedirs(REPLAYS, exist_ok=True)

    def one(g):
        if os.path.isfile(g["path"]) and os.path.getsize(g["path"]) > 0:
            return g, True
        ok, _ = ops.fc.run(["match", "replay", g["match_id"], "--game", str(g["game"]), "--output", g["path"]])
        return g, bool(ok and os.path.isfile(g["path"]))
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, gs))
    return [g for g, ok in res if ok], sum(1 for _, ok in res if not ok)


# ------------------------------------------------------------------ tables
def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def f2(x):
    return "-" if x is None else "%.2f" % x


def stats(rs):
    n = len(rs)
    w = sum(1 for r in rs if r["result"] == 1.0)
    t = sum(1 for r in rs if r["result"] == 0.5)
    r150 = [r for r in rs if r.get("c150") is not None]
    return {
        "n": n, "w": w, "l": n - w - t, "t": t, "pct": 100.0 * (w + 0.5 * t) / n if n else None,
        "n150": len(r150), "c_us": mean(r["c150"] for r in r150), "c_them": mean(r["c150_opp"] for r in r150),
        "spk300": mean(r["our_builders_killed_spike300"] for r in rs),
        "srl": sum(1 for r in rs if r["sentinel_rush_loss"]),
        "near": sum(1 for r in rs if r["near_core_sentinels"] + r["near_core_gunners"] > 0),
        "raid": mean(r["raid_spikes"] for r in rs), "raidk": mean(r["raid_bldg_killed_b9"] for r in rs),
        "cond": Counter(r["cond"] for r in rs),
    }


HDR = ("| ver | games | W-L(-T) | win% | r150 conn Ti us / them | spike-killed builders/g (<=r300) | "
       "sentinel-rush losses | games w/ enemy sentinel/gunner <=5 of core | raid spikes/g | enemy bldgs killed b+9 /g |\n"
       "|---|---|---|---|---|---|---|---|---|---|\n")


def trow(label, s):
    wl = "%d-%d" % (s["w"], s["l"]) + ("-%d" % s["t"] if s["t"] else "")
    return "| %s | %d | %s | %.1f | %s / %s (n=%d) | %s | %d | %d | %s | %s |\n" % (
        label, s["n"], wl, s["pct"], f2(s["c_us"]), f2(s["c_them"]), s["n150"], f2(s["spk300"]), s["srl"], s["near"],
        f2(s["raid"]), f2(s["raidk"]))


def write_md(rows, excluded, nerr):
    byv = defaultdict(list)
    for r in rows:
        byv[r["ver"]].append(r)
    vers = sorted(byv)
    L = ["# Scoreboard of our server games (generated by `ops/scoreboard.py`; do not edit)\n\n",
         "Generated %s UTC. Games: %d decoded rows (versions >= %d, readable maps, not held out); excluded by holdout/forbidden map "
         "(never decoded): %d; rows with decode errors: %d. Version = the one the server stored in the match. Source of rows: "
         "`ops/scoreboard_rows.jsonl`.\n\n" % (time.strftime("%Y-%m-%d %H:%M", time.gmtime()), len(rows), MIN_VERSION, excluded, nerr),
         "Definitions: r150 conn Ti = Ti harvesters connected to the core at round 150 (games reaching r150 only). "
         "Spike-killed builders = our builders whose death cause is an enemy spike (measure.bot_cause), died <= r300. "
         "Sentinel-rush loss = lost by core_destroyed and an enemy gunner/sentinel stood within 5 (Chebyshev) of our core block "
         "at or before the first round our core took damage. Raid spikes = our spikes > 6 from our core block; enemy buildings "
         "they killed within b..b+9. Win% counts a tie as half.\n\n",
         "## Per version\n\n", HDR]
    for v in vers:
        L.append(trow("v%d" % v, stats(byv[v])))
    L.append("\nWin conditions: " + "; ".join("v%d %s" % (v, " ".join("%s %d" % kv for kv in sorted(stats(byv[v])["cond"].items()))) for v in vers) + "\n")
    L.append("\n## Per version by opponent (W-L games)\n\n")
    for v in vers:
        bo = defaultdict(list)
        for r in byv[v]:
            bo[r["opp"]].append(r)
        L.append("**v%d**: " % v + "; ".join(
            "%s %d-%d%s" % (o, sum(1 for r in x if r["result"] == 1.0), sum(1 for r in x if r["result"] == 0.0),
                            ("-%dT" % sum(1 for r in x if r["result"] == 0.5)) if any(r["result"] == 0.5 for r in x) else "")
            for o, x in sorted(bo.items(), key=lambda kv: -len(kv[1]))) + "\n\n")
    L.append("## Opponents shared by consecutive versions\n\nFor each pair of consecutive versions that have rows, only games against opponents "
             "(team id) that have games in both versions.\n\n")
    for a, b in zip(vers, vers[1:]):
        common = {r["opp_id"] for r in byv[a]} & {r["opp_id"] for r in byv[b]}
        if not common:
            L.append("**v%d -> v%d**: no shared opponent.\n\n" % (a, b))
            continue
        names = sorted({r["opp"] for r in byv[a] + byv[b] if r["opp_id"] in common})
        L.append("**v%d -> v%d**, %d shared opponents: %s\n\n" % (a, b, len(common), ", ".join(names)) + HDR)
        for v in (a, b):
            L.append(trow("v%d" % v, stats([r for r in byv[v] if r["opp_id"] in common])))
        L.append("\n")
    with open(OUT_MD, "w") as f:
        f.write("".join(L))


def main():
    gs, excluded, ops = list_games()
    done = {}
    if os.path.isfile(ROWS):
        for l in open(ROWS):
            try:
                r = json.loads(l)
                done[r["gid"]] = r
            except ValueError:
                pass
    todo = [g for g in gs if g["gid"] not in done]
    print("games %d, excluded %d, new %d" % (len(gs), excluded, len(todo)), flush=True)
    if todo:
        ready, failed = download(ops, todo)
        print("downloaded/ready %d, download failed %d" % (len(ready), failed), flush=True)
        with Pool(4) as pool, open(ROWS, "a") as f:
            for i, r in enumerate(pool.imap_unordered(work, ready)):
                f.write(json.dumps(r, sort_keys=True) + "\n")
                f.flush()
                done[r["gid"]] = r
                if i % 20 == 0:
                    print(i, flush=True)
    rows = [done[g["gid"]] for g in gs if g["gid"] in done and "error" not in done[g["gid"]]]
    nerr = sum(1 for g in gs if g["gid"] in done and "error" in done[g["gid"]])
    # fix the displayed opponent name of a team id to one name (latest seen)
    nm = {}
    for g in gs:
        nm[g["team_id"]] = g["team"]
    for r in rows:
        r["opp"] = nm.get(r["opp_id"], r["opp"])
    write_md(rows, excluded, nerr)
    print("wrote", OUT_MD, "rows", len(rows), "errors", nerr)


if __name__ == "__main__":
    main()
