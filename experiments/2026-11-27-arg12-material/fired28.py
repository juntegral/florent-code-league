"""Item 2 (fired correctly; docs/selection-argument-12.md 7.1, 12.6, 12.8, 13.3, 14) over the 70 server games of window v28 = PKG3: DL lines of the
record run rec_pkg3log (record puppet, server seat and seed; identical to the server game unless `identity_pkg3log.first_divergence_vs_server`
is set: then only DL lines before that round count and the game is listed) and the replay truth of that run (tools/replay, the arg11 count's Game).
Band counts use the non-oresund games (one game count for all three bands); pinned five and the other five separately and together.
Wrong fires (counts, no verdict): w1-w6, flicker, v1-v5, z1-z3 as the text defines them (the readings that the rule text did not fix are in README 방법과 해석).
  FLORENT_SCRATCH=... python3 -I experiments/2026-11-27-arg12-material/fired28.py > experiments/2026-11-27-arg12-material/fired28_log.txt  (writes fired28.json, fired28.md)"""
import collections, json, os, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lib28 as L  # noqa: E402
sys.path.insert(0, os.path.join(L.common.ROOT, "experiments", "2026-11-26-arg11-count"))
import graphfeat as G  # noqa: E402
import spike_count as SC  # noqa: E402

SC.RMAX = 1000
CHAIN = ("harvester", "conveyor", "splitter")
SEL_BR = ("raid", "pass", "explore", "sweep", "guard")
OTHER_ST = ("task", "defend", "ld")
cheb = SC.cheb


def mdist(p, blk):
    return min(abs(p[0] - q[0]) + abs(p[1] - q[1]) for q in blk)


def one(args):
    gid, team, mp, seat, cut = args
    G.refuse_holdout(L.games()[gid]["path"], mp, L.games()[gid]["team_id"])
    G.refuse_holdout(L.games()[gid]["path"], mp, L.common.OUR_ID)
    assert mp not in L.common.SEEN_FORBID
    w = L.wdir(gid)
    err = os.path.join(w, "rec_pkg3log.err")
    rep = os.path.join(w, "rec_pkg3log.replay26")
    ls = L.dl(err, cut)
    g = SC.Game(rep)
    S = seat
    E = SC.other(S)           # E = the opponent
    lifeE = [l for l in g.life if l["team"] == E]
    lau = [l for l in lifeE if l["kind"] == "launcher"]
    spk = [l for l in lifeE if l["kind"] == "spike"]
    first = {}
    for k, r, who, u, xy, kv, rest in ls:
        first.setdefault(k, r)
    out = {"gid": gid, "team": team, "map": mp, "cut": cut, "first": first}
    names = [(r, u, kv, rest) for k, r, who, u, xy, kv, rest in ls if k == "raid name"]
    out["names"] = [(r, u, kv.get("n"), kv.get("roam"), kv.get("claimed"), kv.get("en")) for r, u, kv, rest in names]
    out["roams"] = [r for k, r, who, u, xy, kv, rest in ls if k == "raid roam"]
    out["ends"] = [(k, r, kv.get("why")) for k, r, who, u, xy, kv, rest in ls if k in ("raid end", "raid closed", "raid stop")]
    out["waits"] = [(r, kv.get("why"), kv.get("workers")) for k, r, who, u, xy, kv, rest in ls if k == "raid wait"]
    ws = [kv for k, r, who, u, xy, kv, rest in ls if k == "raid waitsum"]
    out["waitsum_last"] = ws[-1] if ws else None
    out["pass_none"] = [(r, kv.get("reach")) for k, r, who, u, xy, kv, rest in ls if k == "pass none"]
    out["pass_skip"] = [(r, kv.get("st")) for k, r, who, u, xy, kv, rest in ls if k == "pass skip"]
    out["pass_enter"] = [r for k, r, who, u, xy, kv, rest in ls if k == "pass enter"]
    rs = [(r, u, xy, kv) for k, r, who, u, xy, kv, rest in ls if k == "raid spike"]
    ps = [(r, u, xy, kv) for k, r, who, u, xy, kv, rest in ls if k == "pass spike"]
    out["raid_spikes"] = [(r, u, list(xy), kv.get("kind"), kv.get("ti0"), kv.get("ti"), kv.get("hv")) for r, u, xy, kv in rs]
    out["pass_spikes"] = [(r, u, list(xy), kv.get("st"), kv.get("kind"), kv.get("ti0"), kv.get("ti"), kv.get("hv"), kv.get("salvo"), kv.get("sq")) for r, u, xy, kv in ps]
    lcount = collections.Counter(k for k, *_ in ls if k.startswith("lau "))
    out["lau"] = dict(lcount)
    out["lau_forced_br"] = collections.Counter(kv.get("br") for k, r, who, u, xy, kv, rest in ls if k == "lau forced")
    out["lau_forced_br"] = dict(out["lau_forced_br"])
    # ---- wrong fires
    wf = collections.defaultdict(list)
    if mp == "oresund" and names:
        wf["w1"].append("name on oresund")
    gv, dr = L.gives(err), L.drops(err)
    for r0, u, kv, rest in names:
        n = int(kv["n"])
        gg = [a for (a, ore, w_) in gv if w_ == n and a <= r0]
        if gg:
            a = max(gg)
            if not any(rd >= a and rd < r0 and bn == n for (rd, bn, why) in dr):
                wf["w2"].append((r0, n))
    if len(names) >= 2:
        wf["flicker"].append(len(names))
        endd = [r for (k, r, why) in out["ends"] if k == "raid end" and why == "dead"]
        if endd and any(r > min(endd) for r, *_ in names[1:]):
            wf["w6"].append("second name after dead")

    def truth(b, t, u, kind, kv):
        res = {}
        K = [l for l in lifeE if l["kind"] in CHAIN and g.alive(l, b - 1) and cheb((l["x"], l["y"]), t) == 1]
        if not K:
            res["w3"] = (b, list(t))
        ti, hv = int(kv["ti"]), int(kv["hv"])
        if ti < hv:
            res["w4"] = (b, ti, hv)
        pos = g.bpos.get(u, {})
        sees = []
        for sp in spk:
            if sp["born"] <= b and (sp["died"] is None or sp["died"] > b) and sp["born"] < b and cheb((sp["x"], sp["y"]), t) <= 1 and (sp["x"], sp["y"]) != t:
                seen = False
                for q in range(sp["born"], b + 1):
                    p = pos.get(q)
                    if p is not None and g.alive(sp, q) and (sp["x"] - p[0]) ** 2 + (sp["y"] - p[1]) ** 2 <= 20:
                        seen = True
                        break
                if seen:
                    sees.append((sp["x"], sp["y"]))
        if sees:
            res["w5"] = (b, sees)
        return res
    # the raiders' active intervals [raid start, the unit's own raid end / stop line] (a former raider is a normal builder again afterwards)
    iv = {}
    for k, r, who, u, xy, kv, rest in ls:
        if k == "raid start":
            iv.setdefault(u, [r, None])
        elif k in ("raid end", "raid stop") and who != "c" and u in iv and iv[u][1] is None and r >= iv[u][0]:
            iv[u][1] = r
    for r, u, xy, kv in rs:
        for k, v in truth(r, xy, u, "raid", kv).items():
            wf[k].append(v)
    for r, u, xy, kv in ps:
        for k, v in truth(r, xy, u, "pass", kv).items():
            wf["v3_" + k].append(v)
        if u in iv:
            if iv[u][0] <= r and (iv[u][1] is None or r <= iv[u][1]):
                wf["v1"].append((r, u))
            else:
                wf["info_pass_outside_raid_interval"].append((r, u, iv[u]))
        p = g.bpos.get(u, {}).get(r)
        if p is not None:
            de, do = mdist(p, g.core[E]), mdist(p, g.core[S])
            if not de < do:
                wf["v2"].append((r, u, de, do))
        if kv.get("st") not in ("squad", "explore", "guard", "sweep"):
            wf["v4"].append((r, kv.get("st")))
        salvo, ti, hv = int(kv.get("salvo", 0)), int(kv["ti"]), int(kv["hv"])
        if salvo > 0 and ti < salvo + hv:
            wf["v5"].append((r, ti, salvo, hv))
    # z: launcher lines
    for k, r, who, u, xy, kv, rest in ls:
        if not k.startswith("lau "):
            continue
        tile = xy if k == "lau known" else None
        if "l" in kv:
            a, b_ = kv["l"].strip("()").split(",")
            tile = (int(a), int(b_))
        if tile is None:
            continue
        if any((l["x"], l["y"]) == tile and g.alive(l, r) for l in lau):
            continue
        if any((l["x"], l["y"]) == tile and l["born"] <= r for l in lau):
            wf["z1_know"].append((k, r, list(tile)))      # a launcher stood there, gone by r (map has it, truth not): knowledge branch
        else:
            wf["z1"].append((k, r, list(tile)))
        if k == "lau forced" and kv.get("br") in SEL_BR:
            wf["z3_forced_sel"].append((r, kv.get("br")))
    for k, r, who, u, xy, kv, rest in ls:
        if k == "lau stepoff":
            to = kv["to"].strip("()").split(",")
            to = (int(to[0]), int(to[1]))
            life = g.byid.get(u)
            if life is not None and life["died"] is not None and life["died"] in (r, r + 1) and g.mine_v.get(u) is not None and r - 1 <= g.mine_v[u] <= r + 1 and g.bpos.get(u, {}).get(r) == to:
                wf["z2_stepoff_mine"].append((r, u, list(to)))
    out["wrong"] = {k: v for k, v in wf.items()}
    out["n_checked"] = {"raid_spikes": len(rs), "pass_spikes": len(ps), "names": len(names), "lau_lines": sum(lcount.values())}
    return out


def main():
    rs, gs = L.runs(), L.games()
    work = []
    for gid, r in sorted(rs.items()):
        if r.get("refused") or r.get("error"):
            continue
        cut = r["identity_pkg3log"]["first_divergence_vs_server"]
        work.append((gid, r["team"], r["map"], r["seat"], cut))
    print("$ FLORENT_SCRATCH=$F python3 -I experiments/2026-11-27-arg12-material/fired28.py (%d games)" % len(work))
    with Pool(3) as p:
        res = p.map(one, work)
    json.dump(res, open(os.path.join(HERE, "fired28.json"), "w"), indent=1, default=list)
    print("games with a cut (record run left the server game): %s" % [(x["gid"][:8] + x["gid"][-2:], x["cut"]) for x in res if x["cut"] is not None])
    md = []
    for grp, teams in (("pinned five", L.common.PINNED), ("other five", L.common.OTHERS), ("all ten", L.common.TEN)):
        sel = [x for x in res if x["team"] in teams]
        nn = [x for x in sel if x["map"] != "oresund"]
        md.append("\n### %s: %d games, %d non-oresund\n" % (grp, len(sel), len(nn)))
        rows = []
        for t in ([None] + list(teams)):
            s2 = [x for x in nn if t is None or x["team"] == t]
            name = [x for x in s2 if x["names"]]
            n150 = [x for x in s2 if x["names"] and min(n[0] for n in x["names"]) <= 150]
            sp = [x for x in s2 if any(k["r"] <= 150 for k in [dict(r=s[0]) for s in x["raid_spikes"]])]
            p300 = [x for x in s2 if any(s[0] <= 300 for s in x["pass_spikes"])]
            p150 = [x for x in s2 if any(s[0] <= 150 for s in x["pass_spikes"])]
            c3 = [x for x in s2 if any(x["lau"].get(k) for k in ("lau avoid", "lau stepoff", "lau stand_drop"))]
            known = [x for x in s2 if x["lau"].get("lau known")]
            rows.append((t or "total", len(s2), len(name), len(n150), len(sp), len(p300), len(p150), len(c3), len(known)))
        md.append(L.table(("opponent", "non-oresund games", "C1 `raid name` (any round)", "C1 name <= r150", "C1 raid spike <= r150", "C2 `pass spike` <= r300", "C2 pass spike <= r150", "C3 avoid/stepoff/stand_drop", "C3 `lau known` games"), rows))
    open(os.path.join(HERE, "fired28.md"), "w").write("\n".join(md))
    print("\n".join(md))
    # reason lines of the games below the bands (non-oresund)
    print("\n### games with no C1 name (non-oresund): last `raid waitsum`, first `raid wait` reasons")
    for x in res:
        if x["map"] != "oresund" and not x["names"]:
            print("[%s]" % ("pinned" if x["team"] in L.common.PINNED else "other"), x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], "waitsum=%s" % x["waitsum_last"], "waits=%s" % x["waits"][:3])
    print("\n### games with no C2 `pass spike` <= r300 (non-oresund): `pass skip` (first), `pass none reach`, `pass enter` (first), C1 name round")
    for x in res:
        if x["map"] != "oresund" and not any(s_[0] <= 300 for s_ in x["pass_spikes"]):
            print("[%s]" % ("pinned" if x["team"] in L.common.PINNED else "other"), x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], "skip=%s" % x["pass_skip"][:1], "none=%s" % x["pass_none"], "enter=%s" % x["pass_enter"][:1], "first pass spike (any round)=%s" % (x["pass_spikes"][0][0] if x["pass_spikes"] else None))
    print("\n### games with no C3 avoid/stepoff/stand_drop (non-oresund): `lau known` games and other lau lines")
    for x in res:
        if x["map"] != "oresund" and not any(x["lau"].get(k) for k in ("lau avoid", "lau stepoff", "lau stand_drop")):
            print("[%s]" % ("pinned" if x["team"] in L.common.PINNED else "other"), x["team"], x["map"], x["gid"][:8] + x["gid"][-2:], x["lau"])
    # wrong fires
    tot = collections.Counter()
    for x in res:
        for k, v in x["wrong"].items():
            tot[k] += len(v)
    print("\nlines checked: %s" % dict(sum((collections.Counter(x["n_checked"]) for x in res), collections.Counter())))
    print("wrong-fire counts over all games:", dict(tot))
    for x in res:
        if x["wrong"]:
            print(x["team"][:10], x["map"], {k: v for k, v in x["wrong"].items()})


if __name__ == "__main__":
    main()
