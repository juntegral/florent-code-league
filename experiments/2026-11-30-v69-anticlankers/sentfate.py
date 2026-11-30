"""What happened to a team's sentinels at Chebyshev <= 5 of the opposing core, and how the defender answered
(spikes / attacks / heals near it, core HP).  python3 -I sentfate.py MAP OPP_PREFIX [MINVER] [ATTACKER_PREFIX]
Our server games (ops/scoreboard_rows.jsonl) when ATTACKER_PREFIX is omitted; else the top-7 games
(experiments/2026-11-29-top7-study/games_index.jsonl) where ATTACKER_PREFIX's team faces OPP_PREFIX."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ourgames import ROOT, REP, H, load, cheb, team

MAP, OPP = sys.argv[1], sys.argv[2]
MINV = int(sys.argv[3]) if len(sys.argv) > 3 else 46
ATT = sys.argv[4] if len(sys.argv) > 4 else None


def games():
    if ATT is None:
        seen = set()
        for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
            r = json.loads(l)
            if r.get("map") != MAP or not str(r.get("opp", "")).startswith(OPP) or (r.get("version") or 0) < MINV:
                continue
            if r["gid"] in seen:
                continue
            seen.add(r["gid"])
            if H.why(r["match_id"], r["map"], r["opp_id"]):
                continue
            p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
            if os.path.exists(p):
                yield p, r["seat"], "v%s %s" % (r["version"], "W" if r["result"] else "L")
    else:
        for l in open(ROOT + "/experiments/2026-11-29-top7-study/games_index.jsonl"):
            g = json.loads(l)
            if g["map"] != MAP:
                continue
            for s, o in (("A", "B"), ("B", "A")):
                if g[s]["name"].startswith(ATT) and g[o]["name"].startswith(OPP):
                    if H.why(g["match_id"], g["map"], g[s]["id"]) or H.why(g["match_id"], g["map"], g[o]["id"]):
                        continue
                    if g.get("replay") and os.path.exists(g["replay"]):
                        yield g["replay"], s, "%s %s" % (g["win_condition"], "W" if g["winner_side"] == s else "L")


for p, us, tag in games():
    d = load(p)
    th = "B" if us == "A" else "A"
    cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
    en = cores[th]
    ev = d["events"]
    sents = {}
    for e in ev:
        if e[1] == "place" and e[3] == us and e[4] == "sentinel" and cheb(e[5], e[6], en) <= 5:
            sents[e[2]] = [e[0], (e[5], e[6]), cheb(e[5], e[6], en), None, 0, 0]
        if e[1] == "remove" and e[2] in sents and sents[e[2]][3] is None:
            sents[e[2]][3] = e[0]
    pos = {v[1]: k for k, v in sents.items()}
    for e in ev:
        if e[1] == "fire" and e[2] == us and e[3] == "sentinel" and (e[4], e[5]) in pos:
            s = sents[pos[(e[4], e[5])]]
            s[4] += 1
            if cheb(e[6], e[7], en) == 0:
                s[5] += 1
    print("== %s us=%s %s rounds %d core %s" % (tag, us, os.path.basename(p)[:13], len(d["rounds"]), en))
    for k, (b, xy, dd, dead, sh, shc) in sorted(sents.items(), key=lambda x: x[1][0]):
        lo, hi = b, dead or len(d["rounds"])
        killers = {}
        for e in ev:
            if lo <= e[0] <= hi and e[1] == "damage" and e[2] == k:
                pass
            if lo <= e[0] <= hi and e[1] == "place" and e[3] == th and max(abs(e[5] - xy[0]), abs(e[6] - xy[1])) <= 1:
                killers["near_" + e[4][:5]] = killers.get("near_" + e[4][:5], 0) + 1
            if lo <= e[0] <= hi and e[1] == "attack" and e[3] == th and (e[6], e[7]) == xy:
                killers["atk"] = killers.get("atk", 0) + 1
            if lo <= e[0] <= hi and e[1] == "heal" and e[3] == th and cheb(e[6], e[7], en) == 0:
                killers["coreheal"] = killers.get("coreheal", 0) + 1
        hp = [team(d["rounds"][min(x, len(d["rounds"])) - 1], th).get("core_hp") for x in (lo, hi)]
        am = team(d["rounds"][lo - 1], us).get("ammo")
        print("  sentinel r%d %s d%d dead r%s shots %d at core %d | ammo@place %s | core hp %s -> %s | them %s" % (
            b, xy, dd, dead, sh, shc, am, hp[0], hp[1], killers))
