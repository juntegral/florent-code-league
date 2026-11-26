"""On-arm counts of the PKG1 build (check 3-4 of docs/build-pkg1b-2026-11-26.md; machine work, no judgment), from runon.py's counted run
per game (the pkg1log react run from r_div - 1, or the record run when r_div is None): its stderr lines and its replay.
  acts      `DL commit relay start` lines (pend=1: an odd-number fire started one round after its claim); fires = claims of an odd
            number (`fire ... why=pend`); yields
  pauses    spells (a `pause` line with n=1) and rounds (every `pause` line)
  ends      `end` lines by why; open = a start with no end (the builder died or the game ended)
  second    a start on H while another unit's act on the same H is live (its start <= this start <= its end, or the game end when it
            has no end): the owner rule says 0
  hold      R3S `reopen-held` lines and the core's r3_core_hold stat (V3 lines): 0 with "act"
  interrupted ends (the old end of a paused act): 0
  deliv     each `end ... why=deliv`: H in the replay truth's flow graph reach of our core (tools/replay/graphfeat.py, the state after turn
            index r; also r-1 and r+1). Not reached at r = the pre-registered misfire of 14.2 item 5
  errors    V3ERR lines and the largest `errors` per unit id in the V3 report lines (debug.report)
  rdiv      r_div of the record run against the server game and the first `DL commit relay` line of that run
  python3 -I experiments/2026-11-26-build-pkg1b/count.py > count.md"""
import collections, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import graphfeat as gf  # noqa: E402
SCR = os.path.dirname(os.environ.get("FLORENT_SCRATCH") or "/tmp/claude-0/-home-user/eda0b06a-f435-56be-b795-87df6edf3fea/scratchpad/florent")
WORK = os.path.join(SCR, "pkg1b", "srv")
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
    print("$ python3 -I experiments/2026-11-26-build-pkg1b/count.py > count.md\n")
    rows = []
    tot = collections.Counter()
    ends_tot = collections.Counter()
    opp_acts = collections.Counter()
    games_acts = set()
    deliv_rows = []
    for f in sorted(f for f in glob.glob(os.path.join(HERE, "runs", "*_game_*.json")) if not os.path.basename(f).startswith("cf_")):
        g = json.load(open(f))
        if g.get("refused") or g.get("error"):
            rows.append((g, None)); continue
        base = os.path.join(WORK, g["gid"], g["counted"])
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
        # acts: start -> the next end of the same unit and H
        acts = []
        for s in starts:
            e = next((x for x in ends if x["uid"] == s["uid"] and x["h"] == s["h"] and x["r"] >= s["r"]
                      and not any(a["end"] is x for a in acts)), None)
            acts.append({"s": s, "end": e})
        rounds = g.get("on", {}).get("rounds", [0, 0])[0] or 1000
        second = 0
        for a in acts:
            for b in acts:
                if a is b or a["s"]["uid"] == b["s"]["uid"] or a["s"]["h"] != b["s"]["h"]:
                    continue
                e1 = b["end"]["r"] if b["end"] else rounds
                if b["s"]["r"] <= a["s"]["r"] <= e1 and (b["s"]["r"], b["s"]["uid"]) != (a["s"]["r"], a["s"]["uid"]):
                    if (b["s"]["r"], b["s"]["uid"]) < (a["s"]["r"], a["s"]["uid"]):
                        second += 1
        held = sum(1 for l in err if l.startswith("R3S") and "reopen-held" in l)
        core_hold = 0
        errs = {}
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
            if not at[1]:
                mis += 1
            if not any(at):
                mis_any += 1
            deliv_rows.append((g, e, at))
        ec = collections.Counter(e.get("why") for e in ends)
        c = {"starts": len(starts), "pend": sum(1 for s in starts if s.get("pend") == "1"),
             "fires": sum(1 for e in ev if e["what"] == "fire"), "yields": sum(1 for e in ev if e["what"] == "yield"),
             "spells": sum(1 for p in pauses if p.get("n") == "1"), "prounds": len(pauses),
             "open": sum(1 for a in acts if a["end"] is None), "second": second, "held": held, "core_hold": core_hold,
             "interrupted": ec.get("interrupted", 0), "deliv": len(dl_ends), "deliv_mis": mis, "deliv_mis_any": mis_any,
             "v3err": v3err, "errors": sum(errs.values()), "ends": ec}
        if c["starts"]:
            games_acts.add(g["gid"]); opp_acts[g["team"]] += c["starts"]
        for k, v in c.items():
            if k != "ends":
                tot[k] += v
        ends_tot.update(ec)
        rows.append((g, c))
    print("## per game\n")
    print("| game | opp | map | seat | r_div | first commit line (record run) | r_div >= first | acts (pend) | fires/yields | pauses spells/rounds | ends | open | second | hold | deliv (misfire at r / at r±1) | V3ERR/errors |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    bad_rdiv = 0
    for g, c in rows:
        if c is None:
            print("| %s | %s | %s | %s | %s |" % (g["gid"][:8] + g["gid"][-2:], g["team"], g["map"], g["seat"], g.get("refused") or g.get("error")))
            continue
        fc = g.get("first_commit_rec") or {}
        f0 = min(fc.values()) if fc else None
        ok = "-" if g["r_div"] is None else ("yes" if f0 is not None and g["r_div"] >= f0 else "NO")
        bad_rdiv += ok == "NO"
        print("| %s | %s | %s | %s | %s | %s | %s | %d (%d) | %d/%d | %d/%d | %s | %d | %d | %d/%d | %d (%d/%d) | %d/%d |" % (
            g["gid"][:8] + g["gid"][-2:], g["team"][:14], g["map"], g["seat"], g["r_div"],
            " ".join("%s r%d" % kv_ for kv_ in sorted(fc.items(), key=lambda x: x[1])) or "-", ok,
            c["starts"], c["pend"], c["fires"], c["yields"], c["spells"], c["prounds"],
            " ".join("%s %d" % kv_ for kv_ in sorted(c["ends"].items())) or "-", c["open"], c["second"], c["held"], c["core_hold"],
            c["deliv"], c["deliv_mis"], c["deliv_mis_any"], c["v3err"], c["errors"]))
    print("\n## totals\n")
    print("games %d, games with an act %d, opponents with an act %d (%s)" % (
        sum(1 for g, c in rows if c), len(games_acts), len(opp_acts), ", ".join("%s %d" % x for x in sorted(opp_acts.items()))))
    print("r_div earlier than the first commit line: %d" % bad_rdiv)
    for k in ("starts", "pend", "fires", "yields", "spells", "prounds", "open", "second", "held", "core_hold", "interrupted",
              "deliv", "deliv_mis", "deliv_mis_any", "v3err", "errors"):
        print("%-14s %d" % (k, tot[k]))
    print("ends by why: " + ", ".join("%s %d" % x for x in sorted(ends_tot.items())))
    if deliv_rows:
        print("\n## deliv ends (truth: H in the flow-graph reach at turn r-1, r, r+1)\n")
        for g, e, at in deliv_rows:
            print("- %s %s %s r%d %s u%d H %d,%d note=%s used=%s paused=%s: %s" % (
                g["gid"][:8] + g["gid"][-2:], g["team"][:14], g["map"], e["r"], e["num"], e["uid"], e["h"][0], e["h"][1],
                e.get("note"), e.get("used"), e.get("paused"), " ".join("1" if x else "0" for x in at)))


if __name__ == "__main__":
    main()
