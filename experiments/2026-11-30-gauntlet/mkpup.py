"""Puppet scripts for the gauntlet: one per (top team, map, our seat) cell with a server loss at version >= 46.

For each cell the source is the cell's loss of our newest version (the last such row of ops/scoreboard_rows.jsonl), from
the scout replay cache; held-out games (tools/replay/holdout.py) are skipped; match_info is never read. The decoded game
becomes a per-builder script of the opponent (TFP's mkscript.py, any seat): per builder (spawn order) its birth
[round, x, y] and steps [round, op, ...] with op move x y | throw x y | selfdestruct | build kind x y dir | heal x y | attack x y |
destroy x y (a spike build gets a 7th field "R" when one of our builders stood within Chebyshev 2 of its tile: a
reactive spike, which the puppet places next to our builders instead), plus the launcher throws [round, lx, ly, fx, fy, tx, ty]; and the server outcome (winner, condition, last
round, Ti collected us / them, first core damage). Written compactly to puppets/<team>_<map>_<seat>.json.gz (seat = ours).
  python3 -I mkpup.py [--min-ver 46] [--teams T ...] [--maps M ...]"""
import argparse
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode  # noqa: E402
from holdout import Holdout  # noqa: E402

REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
TOP = ["Merch Trader", "Pantheon", "Fable Maximus", "Clankers", "TF", "O(1)", "Erebus"]
SLUG = {"Merch Trader": "merch", "Pantheon": "pantheon", "Fable Maximus": "fable", "Clankers": "clankers", "TF": "tf",
        "O(1)": "o1", "Erebus": "erebus"}
ORD = {"destroy": 0, "build": 1, "heal": 1, "attack": 1, "move": 2, "throw": 2, "selfdestruct": 3}


def pos_at(L, r):
    p = (L["x"], L["y"])
    for q in L.get("path", []):
        if q[0] > r:
            break
        p = (q[1], q[2])
    return p


def order(st):
    """Round order, destroy before build before move; but a throw and the destroy of a tile in the same round: the throw
    first (the server game threw the bot, then removed the launcher; locally the builder acts before its new launcher)."""
    st = sorted(st, key=lambda s: (s[0], ORD[s[1]]))
    thr = {s[0] for s in st if s[1] == "throw"}
    return sorted(st, key=lambda s: (s[0], 2.5 if s[1] == "destroy" and s[0] in thr else ORD[s[1]]))


def script(path, us):
    TM = "B" if us == "A" else "A"
    d = decode.decode(path, with_entities=True)
    life = d["lifetimes"]
    life = {L["id"]: L for L in (life.values() if isinstance(life, dict) else life)}
    ev = d["events"]
    bots = sorted([L for L in life.values() if L["team"] == TM and L["kind"] == "builder_bot"], key=lambda L: (L["born"], L["id"]))
    places = {}
    for e in ev:
        if e[1] == "place":
            places[(e[0], e[5], e[6], e[3])] = e
    damaged = {(e[0], e[2]) for e in ev if e[1] == "damage"}
    steps = {L["id"]: [] for L in bots}
    throws = []
    for L in bots:
        prev = (L["x"], L["y"])
        for r, x, y in L.get("path", []):
            if abs(x - prev[0]) + abs(y - prev[1]) == 1:
                steps[L["id"]].append([r, "move", x, y])
            else:
                steps[L["id"]].append([r, "throw", x, y])
                la = [M for M in life.values() if M["team"] == TM and M["kind"] == "launcher" and M["born"] <= r
                      and (M["died"] is None or M["died"] >= r) and max(abs(M["x"] - prev[0]), abs(M["y"] - prev[1])) <= 1]
                if la:
                    throws.append([r, la[0]["x"], la[0]["y"], prev[0], prev[1], x, y])
            prev = (x, y)
    ours = [L for L in life.values() if L["team"] == us and L["kind"] == "builder_bot"]

    def reactive(r, x, y):  # one of our builders stood within reach of this spike tile (Chebyshev 2) when it was built
        return any(L["born"] <= r and (L["died"] is None or L["died"] >= r) and max(abs(p[0] - x), abs(p[1] - y)) <= 2
                   for L in ours for p in (pos_at(L, r),))
    for e in ev:
        if e[1] in ("build_action", "heal", "attack") and e[2] in steps:
            r, tx, ty = e[0], e[6], e[7]
            if e[1] == "build_action":
                pe = places.get((r, tx, ty, TM))
                if not pe:
                    continue
                st = [r, "build", pe[4], tx, ty, (life[pe[2]]["dir"] or "")]
                if pe[4] == "spike" and reactive(r, tx, ty):
                    st.append("R")
                steps[e[2]].append(st)
            else:
                steps[e[2]].append([r, e[1], tx, ty])
        if e[1] == "remove" and e[3] == TM and e[4] not in ("builder_bot", "core"):
            r = e[0]
            if (r, e[2]) in damaged or (r - 1, e[2]) in damaged:
                continue
            # the destroyer stood orthogonally next to it before or after its move of that round (destroy comes first)
            alive = [L for L in bots if L["born"] <= r and (L["died"] is None or L["died"] >= r)]
            hit = [L for L in alive if any(abs(p[0] - e[5]) + abs(p[1] - e[6]) == 1 for p in (pos_at(L, r - 1), pos_at(L, r)))]
            if hit:
                steps[hit[0]["id"]].append([r, "destroy", e[5], e[6]])
    other = {e[3] for e in ev if e[1] == "mine"} | {e[2] for e in ev if e[1] == "pit_fall"}
    for L in bots:  # a builder removed with no damage (that round or the one before), mine or fall: it destroyed itself
        if L["died"] is not None and L["id"] not in other and (L["died"], L["id"]) not in damaged and \
                (L["died"] - 1, L["id"]) not in damaged:
            steps[L["id"]].append([L["died"], "selfdestruct"])
    cores = {c["team"]: c["pos"] for c in d["header"]["cores"]}
    res = d["result"]
    lo, th = us.lower(), TM.lower()
    srv = {"winner": "them" if res["winner"] == TM else "us" if res["winner"] == us else None,
           "cond": res["win_condition"], "turns": res["turns"],
           "ti_us": res["%s_titanium_collected" % lo], "ti_them": res["%s_titanium_collected" % th],
           "core_hp_end": d["rounds"][-1][us]["core_hp"]}
    hit = [e[0] for e in ev if e[1] == "damage" and e[3] == us and e[4] == "core"]
    srv["first_core_hit"] = hit[0] if hit else None
    return {"team_seat": TM, "E": cores[us], "own": cores[TM], "rounds": res["turns"], "server": srv,
            "bots": [{"born": [L["born"], L["x"], L["y"]], "steps": order(steps[L["id"]])} for L in bots],
            "throws": throws}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-ver", type=int, default=46)
    ap.add_argument("--teams", nargs="*")
    ap.add_argument("--maps", nargs="*")
    a = ap.parse_args()
    H = Holdout(ROOT)
    pick = {}
    for line in open(ROOT + "/ops/scoreboard_rows.jsonl"):
        r = json.loads(line)
        if r.get("opp") not in TOP or r.get("version", 0) < a.min_ver or r.get("result") != 0:
            continue
        if (a.teams and SLUG[r["opp"]] not in a.teams) or (a.maps and r["map"] not in a.maps):
            continue
        if H.why(r["match_id"], r["map"], r["opp_id"]):
            continue
        p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        if not os.path.exists(p):
            continue
        k = (r["opp"], r["map"], r["seat"])
        if k not in pick or r["version"] >= pick[k][0]["version"]:
            pick[k] = (r, p)
    os.makedirs(os.path.join(HERE, "puppets"), exist_ok=True)
    tot = 0
    for (team, m, seat), (r, p) in sorted(pick.items()):
        sc = script(p, seat)
        sc.update({"team": team, "map": m, "seat": seat, "version": r["version"], "src": "%s_g%d" % (r["match_id"][:8], r["game"])})
        name = "%s_%s_%s.json.gz" % (SLUG[team], m, seat)
        s = json.dumps(sc, separators=(",", ":"))
        z = gzip.compress(s.encode(), 9, mtime=0)
        open(os.path.join(HERE, "puppets", name), "wb").write(z)
        tot += len(z)
        v = sc["server"]
        print("%-28s v%d %s bots=%d steps=%d | srv %s %s r%d Ti %d/%d hit r%s  %dKB" % (
            name, r["version"], sc["src"], len(sc["bots"]), sum(len(b["steps"]) for b in sc["bots"]), v["winner"], v["cond"],
            v["turns"], v["ti_us"], v["ti_them"], v["first_core_hit"], len(z) // 1024))
    print("cells", len(pick), "total KB", tot // 1024)


main()
