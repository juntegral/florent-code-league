"""Decode our aland/senja server games (server version >= 60): cause, intrusions through the choke, our choke mines.
  python3 -I loss.py [all]      -> SCR/v97/loss[_all].jsonl (decoded replays cached in SCR/v97/dec; never in git)
Region "our side": aland = the pocket reachable from our core without the corridor tiles (mapcfg v61 choke.mines);
senja = our half of the y12-13 wall band (crossings x 0, 22, 23, 25; docs/mapclass-2026-12-01.md)."""
import sys, os, json, collections
from multiprocessing import Pool
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ALL = "all" in sys.argv
sys.path.insert(0, ROOT + "/tools/replay"); sys.path.insert(0, ROOT + "/bots/arch")
import decode, arch_data  # noqa: E402
REP = "/tmp/claude-0/-home-user-florent-code-league/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/florent/replays"
SCR = os.environ.get("V97_SCR", "/tmp/claude-0/-home-user/f0480472-2312-52e4-8cbb-31390a055a6d/scratchpad/v97")
CACHE = SCR + "/dec"
os.makedirs(CACHE, exist_ok=True)
CORR = {"aland": {"A": [(9, 4), (10, 4), (4, 9), (4, 10)], "B": [(22, 27), (21, 27), (27, 22), (27, 21)]},
        "senja": {s: [(x, y) for x in (0, 22, 23, 25) for y in (12, 13)] for s in "AB"}}


def walk(m):
    d = arch_data.MAPS[m]
    return {(x, y) for y, row in enumerate(d["rows"]) for x, c in enumerate(row) if str(c) != "1"}


def region(m, seat):
    d = arch_data.MAPS[m]
    core = d["cores"][0 if seat == "A" else 1]
    if m == "senja":
        return {(x, y) for (x, y) in walk(m) if (y < 12 if seat == "A" else y > 13)}
    W = walk(m)
    block = set(CORR[m][seat])
    seen = {core}
    st = [core]
    while st:
        x, y = st.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in W and n not in block and n not in seen:
                seen.add(n)
                st.append(n)
    return seen


def load(r):
    p = os.path.join(REP, "%s_game_%d.replay26" % (r["match_id"], r["game"]))
    cp = os.path.join(CACHE, os.path.basename(p) + ".json")
    if os.path.exists(cp):
        return json.load(open(cp))
    d = decode.decode(p, with_entities=True)
    keys = ("titanium_collected", "core_hp", "harvesters", "builder_bots")
    d = {"result": {k: v for k, v in d["result"].items() if k not in ("built", "lost")}, "events": d["events"],
         "lifetimes": d["lifetimes"],
         "rounds": [{"r": x["r"], "A": {k: x["A"].get(k) for k in keys}, "B": {k: x["B"].get(k) for k in keys}}
                    for x in d["rounds"] if x["r"] % 50 == 0 or x["r"] in (25, 75)]}
    json.dump(d, open(cp, "w"))
    return d


def one(r):
    d = load(r)
    m, s = r["map"], r["seat"]
    e = "B" if s == "A" else "A"
    reg = region(m, s)
    corr = set(CORR[m][s])
    out = {"gid": r["match_id"][:8] + "_" + str(r["game"]), "map": m, "seat": s, "opp": r["opp"][:8], "ver": r["ver"],
           "res": "W" if r["result"] == 1.0 else "L", "cond": d["result"].get("win_condition"), "R": d["result"].get("turns")}
    rr = {x["r"]: x for x in d["rounds"]}
    for R in (100, 200, 500):
        if R in rr:
            out["ti%d" % R] = (rr[R][s]["titanium_collected"], rr[R][e]["titanium_collected"])
    out["tiEnd"] = (d["result"].get(s.lower() + "_titanium_collected"), d["result"].get(e.lower() + "_titanium_collected"))
    ent = []
    for lf in d["lifetimes"]:
        if lf["team"] != e or lf["kind"] != "builder_bot":
            continue
        prev = (lf["x"], lf["y"])
        if prev in reg:
            ent.append((lf["born"], prev[0], prev[1], "born", None))
            continue
        for (R, x, y) in lf.get("path", []):
            jump = max(abs(x - prev[0]), abs(y - prev[1])) >= 2
            if (x, y) in reg or (x, y) in corr:
                ent.append((R, x, y, "T" if jump else "w", list(prev)))
                break
            prev = (x, y)
    ent.sort()
    out["n_intr"] = len(ent)
    out["intr"] = ent[:8]
    life = {lf["id"]: lf for lf in d["lifetimes"]}
    mines = [ev for ev in d["events"] if ev[1] == "place" and ev[3] == s and "mine" in str(ev[4])]
    out["n_mines"] = len(mines)
    out["mines"] = [(ev[0], ev[5], ev[6]) for ev in mines[:12]]
    mineids = {ev[2] for ev in mines}
    out["fired"] = [(ev[0], ev[4], ev[5], life.get(ev[3], {}).get("team"), life.get(ev[3], {}).get("kind"))
                    for ev in d["events"] if ev[1] == "mine" and ev[2] in mineids][:10]
    out["mine_hit"] = sum(1 for ev in d["events"] if ev[1] == "damage" and ev[3] == s and "mine" in str(ev[4]))
    eb = collections.defaultdict(list)
    for ev in d["events"]:
        if ev[1] == "place" and ev[3] == e and ev[4] != "builder_bot" and ((ev[5], ev[6]) in reg or (ev[5], ev[6]) in corr):
            eb[ev[4]].append((ev[0], ev[5], ev[6]))
    out["ebuild"] = {k: (len(v), v[:3]) for k, v in eb.items()}
    out["elaunch"] = [(ev[0], ev[5], ev[6]) for ev in d["events"] if ev[1] == "place" and ev[3] == e and ev[4] == "launcher"][:4]
    cd = [ev[0] for ev in d["events"] if ev[1] == "damage" and ev[3] == s and ev[4] == "core"]
    out["core_dmg1"] = cd[0] if cd else None
    T = d["result"].get("turns") or 9999
    out["our_bld_killed300"] = sum(1 for lf in d["lifetimes"] if lf["team"] == s and lf["kind"] == "builder_bot"
                                   and lf["died"] and lf["died"] <= 300 and lf["died"] < T)
    ourk = [lf for lf in d["lifetimes"] if lf["team"] == s and lf["kind"] == "harvester" and lf["died"] and lf["died"] < T]
    out["our_harv_lost"] = (len(ourk), sorted(lf["died"] for lf in ourk)[:4])
    out["harv"] = [(R, rr[R][s]["harvesters"], rr[R][e]["harvesters"]) for R in (100, 200, 500) if R in rr]
    return out


if __name__ == "__main__":
    rows = [json.loads(l) for l in open(ROOT + "/ops/scoreboard_rows.jsonl")]
    seen = set()
    todo = []
    for r in rows:
        if r.get("map") in ("aland", "senja") and (r.get("ver") or 0) >= 60 and (ALL or r["result"] == 0.0) and r["gid"] not in seen:
            seen.add(r["gid"])
            todo.append(r)
    with Pool(8) as P:
        res = P.map(one, todo)
    with open(SCR + "/loss%s.jsonl" % ("_all" if ALL else ""), "w") as f:
        for o in res:
            f.write(json.dumps(o) + "\n")
    print(len(res))
