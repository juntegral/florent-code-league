"""P1 counts on the 35 server games of window v26 (docs/selection-argument-10.md 14.2; machine work, no verdict). The counted run is the pkg1log
record run (identical to the server game when run26's identity line is null): its stderr lines and its replay (= the server game's state).
  acts      `DL commit relay start` lines (pend=1: an odd-number fire started one round after its claim); fires = claims `fire`, pend fires; yields
  pauses    spells (a `pause` line with n=1) and rounds (every `pause` line)
  W         per act: W (steps + k + 8), used = rounds that the act used excluding pauses (the `end` line's used=), paused rounds
  ends      `end` lines by why
  second    a start on H while another unit's act on the same H is live: 14.2 item 1/3 says 0
  hold      R3S `reopen-held` lines and the core's r3_core_hold stat: 0 with "act"
  deliv     each `end ... why=deliv`: H in the replay truth's flow-graph reach of our core (tools/replay/graphfeat.py, state after turn index r; also r-1, r+1);
            not reached at r = 14.2 item 5 misfire
  errors    V3ERR lines, the largest `errors` per unit id in the V3 report lines
  python3 -I experiments/2026-11-26-arg10-material/count26.py > count26.md  (also count26.json)"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common26 as common  # noqa: E402
sys.path.insert(0, os.path.join(common.ROOT, "tools", "replay"))
import graphfeat as gf  # noqa: E402
WORK = common.WORK26
RX = re.compile(r"^DL commit relay (\w+) r(\d+) b(\S+)@(\d+) u(-?\d+) (\d+),(\d+) (.*)$")


def kv(rest):
    return dict(p.split("=", 1) for p in rest.split() if "=" in p)


def truth_reach(path, seat, rounds):
    need = set()
    for r in rounds:
        need.update((r - 1, r, r + 1))
    out = {}
    if not need:
        return out
    last = max(need)
    for st in gf.iter_states(path):
        if st.r in need:
            out[st.r] = gf._reach_core(gf.flow_graph(st, seat))
        if st.r >= last:
            break
    return out


def main():
    print("$ python3 -I experiments/2026-11-26-arg10-material/count26.py > count26.md\n")
    rows = []
    tot = collections.Counter()
    ends_tot = collections.Counter()
    opp_acts = collections.Counter()
    games_acts = set()
    deliv_rows, wrows = [], []
    out_json = {}
    for f in sorted(glob.glob(os.path.join(HERE, "runs", "*_game_*.json"))):
        g = json.load(open(f))
        if g.get("refused") or g.get("error"):
            rows.append((g, None)); continue
        base = os.path.join(WORK, g["gid"], "rec_pkg1log")
        err = open(base + ".err").read().splitlines()
        ev = []
        for l in err:
            m = RX.match(l)
            if m:
                ev.append({"what": m.group(1), "r": int(m.group(2)), "num": m.group(3), "uid": int(m.group(5)),
                           "h": (int(m.group(6)), int(m.group(7))), **kv(m.group(8))})
        starts = [e for e in ev if e["what"] == "start"]
        ends = [e for e in ev if e["what"] == "end"]
        pauses = [e for e in ev if e["what"] == "pause"]
        acts = []
        for s in starts:
            e = next((x for x in ends if x["uid"] == s["uid"] and x["h"] == s["h"] and x["r"] >= s["r"]
                      and not any(a["end"] is x for a in acts)), None)
            acts.append({"s": s, "end": e})
        rounds = g["identity_pkg1"][-1]["rounds"][1] or 1000
        second = 0
        for a in acts:
            for b in acts:
                if a is b or a["s"]["uid"] == b["s"]["uid"] or a["s"]["h"] != b["s"]["h"]:
                    continue
                e1 = b["end"]["r"] if b["end"] else rounds
                if b["s"]["r"] <= a["s"]["r"] <= e1 and (b["s"]["r"], b["s"]["uid"]) < (a["s"]["r"], a["s"]["uid"]):
                    second += 1
        held = sum(1 for l in err if l.startswith("R3S") and "reopen-held" in l)
        core_hold, errs = 0, {}
        for l in err:
            if l.startswith("V3 {"):
                try:
                    d = json.loads(l[3:])
                except ValueError:
                    continue
                errs[d["id"]] = max(errs.get(d["id"], 0), d.get("errors", 0))
                core_hold = max(core_hold, (d.get("stats") or {}).get("r3_core_hold", 0))
        v3err = sum(1 for l in err if l.startswith("V3ERR"))
        dl_ends = [e for e in ends if e.get("why") == "deliv"]
        reach = truth_reach(base + ".replay26", g["seat"], [e["r"] for e in dl_ends]) if dl_ends else {}
        mis = mis_any = 0
        for e in dl_ends:
            at = [e["h"] in reach.get(x, set()) for x in (e["r"] - 1, e["r"], e["r"] + 1)]
            mis += not at[1]
            mis_any += not any(at)
            deliv_rows.append((g, e, at))
        ec = collections.Counter(e.get("why") for e in ends)
        used = sum(int(e.get("used", 0)) for e in ends)
        paused = sum(int(e.get("paused", 0)) for e in ends)
        for a in acts:
            e = a["end"]
            wrows.append((g, a["s"], e))
        c = {"starts": len(starts), "pend": sum(1 for s in starts if s.get("pend") == "1"),
             "fires": sum(1 for e in ev if e["what"] == "fire"), "yields": sum(1 for e in ev if e["what"] == "yield"),
             "spells": sum(1 for p in pauses if p.get("n") == "1"), "prounds": len(pauses),
             "open": sum(1 for a in acts if a["end"] is None), "second": second, "held": held, "core_hold": core_hold,
             "interrupted": ec.get("interrupted", 0), "deliv": len(dl_ends), "deliv_mis": mis, "deliv_mis_any": mis_any,
             "v3err": v3err, "errors": sum(errs.values()), "used": used, "paused": paused, "ends": dict(ec)}
        out_json[g["gid"]] = dict(c, team=g["team"], map=g["map"], seat=g["seat"])
        if c["starts"]:
            games_acts.add(g["gid"]); opp_acts[g["team"]] += c["starts"]
        for k, v in c.items():
            if k != "ends":
                tot[k] += v
        ends_tot.update(ec)
        rows.append((g, c))
    print("## per game\n")
    print("| game | opp | map | seat | acts (pend) | fires/yields | pauses spells/rounds | W used / paused rounds | ends | open | second | hold msgs / core hold | deliv (misfire at r / at r-1,r,r+1 none) | V3ERR/errors |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for g, c in rows:
        gid = g["gid"][:8] + g["gid"][-2:]
        if c is None:
            print("| %s | %s | %s | %s | %s |" % (gid, g["team"], g["map"], g["seat"], g.get("refused") or g.get("error")))
            continue
        print("| %s | %s | %s | %s | %d (%d) | %d/%d | %d/%d | %d / %d | %s | %d | %d | %d/%d | %d (%d/%d) | %d/%d |" % (
            gid, g["team"][:14], g["map"], g["seat"], c["starts"], c["pend"], c["fires"], c["yields"], c["spells"], c["prounds"], c["used"], c["paused"],
            " ".join("%s %d" % kv_ for kv_ in sorted(c["ends"].items())) or "-", c["open"], c["second"], c["held"], c["core_hold"],
            c["deliv"], c["deliv_mis"], c["deliv_mis_any"], c["v3err"], c["errors"]))
    print("\n## totals\n")
    print("games %d, games with an act %d, opponents with an act %d (%s)" % (
        sum(1 for g, c in rows if c), len(games_acts), len(opp_acts), ", ".join("%s %d" % x for x in sorted(opp_acts.items()))))
    for k in ("starts", "pend", "fires", "yields", "spells", "prounds", "used", "paused", "open", "second", "held", "core_hold", "interrupted",
              "deliv", "deliv_mis", "deliv_mis_any", "v3err", "errors"):
        print("%-14s %d" % (k, tot[k]))
    print("ends by why: " + ", ".join("%s %d" % x for x in sorted(ends_tot.items())))
    print("\n## per act: W, used (pauses excluded), paused, end\n")
    for g, s, e in wrows:
        print("- %s %s %s u%d H %d,%d start r%d pend=%s k=%s walk=%s W=%s -> %s" % (
            g["gid"][:8] + g["gid"][-2:], g["team"][:14], g["map"], s["uid"], s["h"][0], s["h"][1], s["r"], s.get("pend"), s.get("k"), s.get("walk"), s.get("W"),
            ("end r%d why=%s note=%s built=%s spent=%s used=%s paused=%s pauses=%s" % (e["r"], e.get("why"), e.get("note"), e.get("built"), e.get("spent"), e.get("used"), e.get("paused"), e.get("pauses"))) if e else "no end"))
    if deliv_rows:
        print("\n## deliv ends (truth: H in the flow-graph reach at turn r-1, r, r+1)\n")
        for g, e, at in deliv_rows:
            print("- %s %s %s r%d %s u%d H %d,%d note=%s used=%s paused=%s: %s" % (
                g["gid"][:8] + g["gid"][-2:], g["team"][:14], g["map"], e["r"], e["num"], e["uid"], e["h"][0], e["h"][1],
                e.get("note"), e.get("used"), e.get("paused"), " ".join("1" if x else "0" for x in at)))
    json.dump(out_json, open(os.path.join(HERE, "count26.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
