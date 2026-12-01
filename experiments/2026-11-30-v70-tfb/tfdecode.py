"""TF seat-A wins over us (seat B) on fano / tjorn / lofoten: sentinels (tile, facing, born, died, killer, what each shot hit),
TF builder paths, ammo, and what our builders did. Replays from the scout cache; holdout refused; match_info never read.
  python3 -I tfdecode.py MAP [RMAX] [them|us|both]          (first seat-B TF loss of v40+ on MAP)
  python3 -I tfdecode.py MAP RMAX local REPLAY US [them|us|both]   (a local replay; US = our seat)"""
import collections, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT + "/tools/replay")
import decode
from holdout import Holdout
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
MAP = sys.argv[1]
RMAX = int(sys.argv[2]) if len(sys.argv) > 2 else 200
WHO = sys.argv[-1] if sys.argv[-1] in ("them", "us", "both") else "both"
if len(sys.argv) > 5 and sys.argv[3] == "local":
    paths = [(sys.argv[4], sys.argv[5])]
else:
    H = Holdout(ROOT)
    paths, seen = [], set()
    for l in open(ROOT + "/ops/scoreboard_rows.jsonl"):
        r = json.loads(l)
        if r.get("map") != MAP or r["opp"] != "TF" or r["seat"] != "B" or (r.get("version") or 0) < 40:
            continue
        try:
            if H.why(r["match_id"], r["map"], r["opp_id"]):
                print("HELD")
                continue
        except Exception:
            pass
        p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
        if not os.path.exists(p):
            continue
        paths.append((r["version"], p, "B", "game v%s r%d fcd %s %s" % (r["version"], r["rounds"], r.get("first_core_damage_r"), r["match_id"][:8])))
    paths.sort()
    print(paths[-1][3])
    paths = [paths[-1][1:3]]
for p, us in paths:
    d = decode.decode(p, with_entities=True)
    th = "A" if us == "B" else "B"
    life = d["lifetimes"]
    life = list(life.values()) if isinstance(life, dict) else life
    ev = d["events"]
    hits = collections.defaultdict(list)
    for e in ev:
        if e[1] == "damage":
            hits[(e[0], e[5], e[6])].append("%s%s" % (e[3], e[4][:4]))
    shots = collections.defaultdict(list)
    fire_at = collections.defaultdict(list)
    for e in ev:
        if e[1] == "fire":
            shots[(e[4], e[5])].append((e[0], e[6], e[7], tuple(hits.get((e[0], e[6], e[7]), []))))
            fire_at[(e[0], e[6], e[7])].append("%s%s(%d,%d)" % (e[2], (e[3] or "?")[:4], e[4], e[5]))
        if e[1] == "attack":
            fire_at[(e[0], e[6], e[7])].append("%sbot(%d,%d)" % (e[3], e[4], e[5]))
        if e[1] == "mine":
            print("MINE", e)
    print("cores", d["header"]["cores"])
    for tm in ([th] if WHO == "them" else [us] if WHO == "us" else [th, us]):
        print("==== team", tm, "THEM" if tm == th else "US")
        for L in sorted(life, key=lambda z: z["born"]):
            if L["team"] != tm or L["born"] > RMAX or L["kind"] in ("conveyor", "core"):
                continue
            k = L["kind"]
            line = "%s#%d (%d,%d) %s b%d d%s" % (k[:4], L["id"] % 1000, L["x"], L["y"], L["dir"] or "", L["born"], L["died"])
            if L["died"] is not None:
                kk = [f for rr in (L["died"], L["died"] - 1) for f in fire_at.get((rr, L["last_x"], L["last_y"]), [])]
                line += " by " + ",".join(sorted(set(kk)))
            if k in ("sentinel", "gunner", "spike"):
                s = [z for z in shots.get((L["x"], L["y"]), []) if L["born"] <= z[0] <= (L["died"] or 9999)]
                c = collections.Counter(",".join(sorted(set(z[3]))) or "miss" for z in s)
                tg = collections.Counter("(%d,%d)" % (z[1], z[2]) for z in s)
                line += " shots %d first r%s %s tiles %s" % (len(s), s[0][0] if s else "-", dict(c), dict(tg.most_common(4)))
            if k == "builder_bot":
                path = [(L["born"], L["x"], L["y"])] + [tuple(q) for q in L.get("path", [])]
                line += " path " + " ".join("%d:%d,%d" % q for q in path if q[0] <= RMAX)[:700]
            print(line)
        row = d["rounds"]
        print("ammo/voltC/Ti/tiC/coreHP:", " ".join("r%d:%d/%d/%d/%d/%d" % (k, row[k][tm]["ammo"], row[k][tm]["voltium_collected"], row[k][tm]["titanium"], row[k][tm]["titanium_collected"], row[k][tm]["core_hp"]) for k in range(0, min(RMAX, len(row) - 1) + 1, 10)))
