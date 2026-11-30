"""Decode the throw-war games on andoya / sognefjord (server replays, held-out games refused by tools/replay/holdout.py).
  python3 -I decode_throws.py ours   our v43-v49 games (ops/scoreboard_rows.jsonl) -> server_ours.jsonl ("us" = our seat)
  python3 -I decode_throws.py top    the top-7 games of experiments/2026-11-29-map-plans/games_index.jsonl -> server_top.jsonl
                                     ("us" = the winner). Per game: Ti collected / harvesters / builders at fixed rounds,
  core damage, builds by kind and side, throws (a builder move longer than one tile: thrower, landing tile, rounds alive,
  what it built), what the other side built on ours, our losses by r200, mines that went off."""
import glob
import json
import os
import sys

REPO = "/home/user/florent-code-league/.claude/worktrees/agent-a21c348a1eff4e60c"
sys.path.insert(0, REPO + "/tools/replay")
import decode  # noqa
from holdout import Holdout  # noqa

DIRS = ["/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays",
        "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays",
        "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent/replays",
        "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/top7/replays"]
HO = Holdout(REPO)


def find(gid):
    for d in DIRS:
        p = os.path.join(d, gid + ".replay26")
        if os.path.exists(p):
            return p
    return None


def side(h, x, y):
    pit = h["pit"] or {}
    at, w = pit.get("at", 0), pit.get("width", 0)
    ax = pit.get("axis", 0)
    c = x if not ax else y
    if c < at:
        return "A" if h["cores"][0]["pos"][0 if not ax else 1] < at else "B"
    if c >= at + w:
        return "B" if h["cores"][0]["pos"][0 if not ax else 1] < at else "A"
    return "pit"


def analyze(path, us):
    d = decode.decode(path, with_entities=True)
    h = d["header"]
    them = "B" if us == "A" else "A"
    life = {l["id"]: l for l in d["lifetimes"]}
    out = {"winner": d["result"]["winner"], "wc": d["result"]["win_condition"], "turns": d["result"]["turns"]}
    R = d["rounds"]

    def at(r, tm, k):
        r = min(r, len(R) - 1)
        if k == "harv":
            return R[r][tm]["kinds"].get("harvester", 0)
        return R[r][tm][k]
    for tm, lab in ((us, "us"), (them, "op")):
        out[lab + "_tic"] = [at(r, tm, "titanium_collected") for r in (50, 100, 150, 200, 300, 999)]
        out[lab + "_harv"] = [at(r, tm, "harv") for r in (50, 100, 150, 200, 300)]
        out[lab + "_ti"] = [at(r, tm, "titanium") for r in (50, 100, 150, 200)]
        out[lab + "_builders"] = [R[min(r, len(R) - 1)][tm]["kinds"].get("builder_bot", 0) for r in (20, 50, 100, 150, 200)]
    # core hp
    core = {c["team"]: c["id"] for c in h["cores"]}
    hp = [R[r][us]["core_hp"] for r in range(len(R))]
    fd = next((r for r in range(1, len(hp)) if hp[r] < 500), None)
    out["us_core_first_dmg"] = fd
    out["us_core_hp"] = [hp[min(r, len(hp) - 1)] for r in (100, 150, 200, 250, 300)]
    hp2 = [R[r][them]["core_hp"] for r in range(len(R))]
    out["op_core_first_dmg"] = next((r for r in range(1, len(hp2)) if hp2[r] < 500), None)
    # builds by kind and side per team (rounds)
    builds = {us: [], them: []}
    for e in d["events"]:
        if e[1] == "place" and e[4] not in ("builder_bot", "core"):
            builds[e[3]].append((e[0], e[4], e[5], e[6], side(h, e[5], e[6])))
    for tm, lab in ((us, "us"), (them, "op")):
        cnt = {}
        for r, k, x, y, s in builds[tm]:
            if r <= 200:
                key = k + ("@" + ("own" if s == tm else ("enemy" if s != "pit" else "pit")))
                cnt[key] = cnt.get(key, 0) + 1
        out[lab + "_builds200"] = dict(sorted(cnt.items()))
        out[lab + "_launchers"] = [(r, x, y) for r, k, x, y, s in builds[tm] if k == "launcher"][:8]
        out[lab + "_first_turret_enemyside"] = next(((r, k, x, y) for r, k, x, y, s in builds[tm]
                                                     if k in ("gunner", "sentinel") and s not in (tm, "pit")), None)
    # throws: builder move with chebyshev > 1
    throws = []
    for l in d["lifetimes"]:
        if l["kind"] != "builder_bot":
            continue
        px, py = l["x"], l["y"]
        for r, x, y in l.get("path", []):
            if max(abs(x - px), abs(y - py)) > 1:
                throws.append((r, l["team"], l["id"], (px, py), (x, y), side(h, px, py), side(h, x, y)))
            px, py = x, y
    # thrower: launcher adjacent to from
    lau = [(lf["born"], lf["died"], lf["team"], lf["x"], lf["y"]) for lf in d["lifetimes"] if lf["kind"] == "launcher"]

    def thrower(r, fx, fy):
        for b, di, t, x, y in lau:
            if b <= r and (di is None or di >= r) and max(abs(x - fx), abs(y - fy)) <= 1:
                return t
        return "?"
    # builds attributed to landed enemy builders
    bact = {}
    for e in d["events"]:
        if e[1] == "build_action":
            bact.setdefault(e[2], []).append((e[0], e[6], e[7]))
    place_at = {}
    for e in d["events"]:
        if e[1] == "place" and e[4] != "builder_bot":
            place_at.setdefault((e[5], e[6]), []).append((e[0], e[4], e[3]))
    th = {us: [], them: []}
    for r, t, i, fr, to, sf, st in throws:
        lt = thrower(r, *fr)
        kind = "self" if lt == t else ("snatch" if lt != "?" else "?")
        what = []
        for rb, tx, ty in bact.get(i, []):
            if rb >= r:
                for rp, k, tt in place_at.get((tx, ty), []):
                    if rp == rb and tt == t:
                        what.append(k[:3])
        died = life[i]["died"]
        th[t].append((r, kind, fr, to, sf + ">" + st, "d" + str(died - r if died is not None else None), "".join(w[0] for w in what[:12])))
    out["us_throws"] = th[us][:12]
    out["us_n_throws"] = len(th[us])
    out["op_throws"] = th[them][:14]
    out["op_n_throws"] = len(th[them])
    out["op_n_cross"] = sum(1 for x in th[them] if x[4] == them + ">" + us)
    # what op builders on our side built in total, first 300 rounds
    op_on_us = {}
    for e in d["events"]:
        if e[1] == "place" and e[3] == them and e[4] not in ("builder_bot",) and side(h, e[5], e[6]) == us and e[0] <= 300:
            op_on_us[e[4]] = op_on_us.get(e[4], 0) + 1
    out["op_built_on_our_side300"] = op_on_us
    # our losses by kind by r200 (removed)
    lost = {}
    for e in d["events"]:
        if e[1] == "remove" and e[3] == us and e[0] <= 200:
            lost[e[4]] = lost.get(e[4], 0) + 1
    out["us_lost200"] = lost
    # mines triggered
    out["mines"] = [(e[0], life.get(e[3], {}).get("team"), (e[4], e[5])) for e in d["events"] if e[1] == "mine"][:10]
    out["pitfalls"] = [(e[0], life.get(e[2], {}).get("team")) for e in d["events"] if e[1] == "pit_fall"][:10]
    return out


def main():
    mode = sys.argv[1]
    res = []
    if mode == "ours":
        rows = [json.loads(l) for l in open(REPO + "/ops/scoreboard_rows.jsonl")]
        for r in rows:
            if r.get("map") in ("andoya", "sognefjord") and 43 <= (r.get("ver") or 0) <= 49:
                if HO.why(r["match_id"], r["map"], r.get("opp_id")):
                    print("HELD", r["gid"]); continue
                p = find(r["gid"])
                if not p:
                    print("NOREPLAY", r["gid"], r["opp"]); continue
                a = analyze(p, r["seat"])
                a.update({"gid": r["gid"][:8] + r["gid"][-2:], "map": r["map"], "opp": r["opp"], "seat": r["seat"], "ver": r["ver"], "res": r["result"]})
                res.append(a)
    else:
        idx = [json.loads(l) for l in open(REPO + "/experiments/2026-11-29-map-plans/games_index.jsonl")]
        for g in idx:
            if g["map"] not in ("andoya", "sognefjord") or not g.get("replay") or not os.path.exists(g["replay"]):
                continue
            ws = g["winner_side"]
            if ws not in ("A", "B"):
                continue
            wname = g[ws]["name"]
            lname = g["B" if ws == "A" else "A"]["name"]
            if HO.why(g["match_id"], g["map"], g[ws]["id"]) or HO.why(g["match_id"], g["map"], g["B" if ws == "A" else "A"]["id"]):
                print("HELD"); continue
            a = analyze(g["replay"], ws)   # "us" = winner
            a.update({"gid": g["match_id"][:8], "map": g["map"], "opp": lname, "winner": wname, "seat": ws, "res": 1})
            res.append(a)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "server_" + mode + ".jsonl"), "w") as f:
        for a in res:
            f.write(json.dumps(a) + "\n")
    print(len(res))


if __name__ == "__main__":
    main()
