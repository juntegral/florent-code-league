"""Our server games on gotland / samso / senja / hallands, versions >= 46 (ops/scoreboard_rows.jsonl; held-out refused).
Per game: Ti collected and harvesters (us / them) at checkpoints, our harvesters lost, the enemy's spikes on my side,
their first-100-round build summary, first core damage. Decoded JSON cache in scratch.
  python3 -I srv.py MAP[,MAP] [MINVER] [OPP] [-v]"""
import collections, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
from holdout import Holdout
H = Holdout(ROOT)
SCR = "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad"
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
OUT = SCR + "/v71/dec"
os.makedirs(OUT, exist_ok=True)
args = [a for a in sys.argv[1:] if not a.startswith("-")]
VERB = "-v" in sys.argv
maps = args[0].split(",")
MINV = int(args[1]) if len(args) > 1 else 46
OPP = args[2] if len(args) > 2 else None


def load(p):
    cp = os.path.join(OUT, os.path.basename(p) + ".json")
    if os.path.exists(cp):
        return json.load(open(cp))
    d = decode.decode(p)
    d = {"header": d["header"], "events": d["events"], "rounds": d["rounds"], "result": d["result"]}
    json.dump(d, open(cp, "w"))
    return d


def cheb(a, b):
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def team(row, t):
    return row.get(t) or row.get("teams", {}).get(t) or {}


def games():
    seen = set()
    for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
        r = json.loads(l)
        if r.get("map") not in maps or (r.get("version") or 0) < MINV or (OPP and not r["opp"].startswith(OPP)):
            continue
        if r["gid"] in seen:
            continue
        seen.add(r["gid"])
        try:
            held = H.why(r["match_id"], r["map"], r["opp_id"])
        except Exception:
            held = None
        if held:
            print("HELD", r["gid"])
            continue
        p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        if not os.path.exists(p):
            print("NOREPLAY", r["gid"])
            continue
        yield r, p, load(p)


if __name__ == "__main__":
    for r, p, d in games():
        us = r["seat"]
        th = "B" if us == "A" else "A"
        cores = {c["team"]: tuple(c["pos"]) for c in d["header"]["cores"]}
        rd = d["rounds"]
        n = len(rd)

        def at(t, k, f):
            x = team(rd[min(k, n) - 1], t)
            return x.get(f) if f != "harv" else (x.get("kinds") or {}).get("harvester", 0)
        cps = [k for k in (100, 200, 400, 700, 1000) if k <= n] + ([n] if n not in (100, 200, 400, 700, 1000) else [])
        lost = collections.Counter()
        lostby = []
        spk_mine = []
        spk_far = []
        first = collections.defaultdict(collections.Counter)
        fcd = None
        for e in d["events"]:
            if e[1] == "place":
                _, _, i, t, k, x, y = e[:7]
                if e[0] <= 100:
                    first[t][k] += 1
                if k == "spike" and t == th and cheb((x, y), cores[us]) <= 10:
                    spk_mine.append(e[0])
                if k == "spike" and t == us and cheb((x, y), cores[th]) <= 6:
                    spk_far.append(e[0])
            elif e[1] == "remove":
                _, _, i, t, k, x, y = e[:7]
                if k == "harvester":
                    lost[(t, min(e[0] // 100, 9))] += 1
                    if t == us and len(lostby) < 14:
                        lostby.append("r%d(%d,%d)" % (e[0], x, y))
            elif e[1] == "damage" and e[4] == "core" and e[3] == us and fcd is None:
                fcd = e[0]
        print("== %s v%d %-10s us=%s %s r%d %s fcd=%s core %s/%s %s" % (
            r["map"], r["version"], r["opp"][:10], us, "W" if r["result"] else "L", n, r["cond"][:4], fcd, cores[us],
            cores[th], r["gid"][:8]))
        print("  Ti " + " ".join("r%d %s/%s" % (k, at(us, k, "titanium_collected"), at(th, k, "titanium_collected"))
                                 for k in cps))
        print("  H  " + " ".join("r%d %s/%s" % (k, at(us, k, "harv"), at(th, k, "harv")) for k in cps)
              + "  units r100 %s/%s r400 %s/%s" % (at(us, 100, "units"), at(th, 100, "units"), at(us, 400, "units"),
                                                   at(th, 400, "units")))
        print("  harv lost /100r us %s them %s" % ([lost[(us, j)] for j in range(10)], [lost[(th, j)] for j in range(10)]))
        print("  their spikes d<=10 my core: n=%d by r200 %d first %s | my spikes d<=6 their core %d" % (
            len(spk_mine), sum(1 for x in spk_mine if x <= 200), spk_mine[:1], len(spk_far)))
        print("  r<=100 THEM %s" % dict(first[th]))
        print("  r<=100 US   %s" % dict(first[us]))
        if VERB:
            print("  lost: " + " ".join(lostby))
