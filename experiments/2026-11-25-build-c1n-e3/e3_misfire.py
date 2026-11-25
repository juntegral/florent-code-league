"""E3 (가′) local threshold, pre-registered in docs/selection-argument-9.md 9 item 2 (before this build): against the
weak opponent of the earlier fold verdict (early_sentinel, 8 maps x 2 seats = the 16 games of
experiments/2026-11-25-hyp-build/README_e3.md), count the fold starts (`DL strike fold ... fold_start` lines of my core,
read from the local replay's stdout) and classify each as a misfire when, at that round, by replay truth (full
information: tools/replay/decode.py lifetimes), my installed titanium harvesters >= the enemy's installed titanium
harvesters (a harvester on a titanium ore tile of the map header, env 2, born <= r and not dead by r). Threshold:
games with a misfire <= 1 of 16. The strong probe opponents (spike_raider, siege_drain) are reported, no threshold.
Also the CPU max per unit turn of my side (the replay's recorded exec time) for each rows file.
  python3 -I experiments/2026-11-25-build-c1n-e3/e3_misfire.py ROWS.jsonl --me ENTRY [ROWS2.jsonl --me ENTRY2 ...]"""
import collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "replay"))
import decode  # noqa
import dl_decode  # noqa

PARAMS = os.path.join(ROOT, "bots", "v15", "params.py")
FORBID = {"lofoten", "samso", "inari", "sognefjord", "aland", "andoya", "gotland", "varanger"}


def ti_count(life, rows, team, r):
    n = 0
    for L in life:
        if L["kind"] != "harvester" or L["team"] != team or L["born"] > r or (L["died"] is not None and L["died"] <= r):
            continue
        if rows[L["y"]][L["x"]] == "2":
            n += 1
    return n


def one(path, me):
    out = []
    for ln in open(path):
        row = json.loads(ln)
        assert row["map"].split("/")[-1] not in FORBID, row["map"]
        seat = "A" if row["a"].endswith(me) else "B"
        opp = os.path.basename(row["b"] if seat == "A" else row["a"])
        d = decode.decode(row["replay_path"], with_entities=True)
        rows = d["header"]["rows"]
        life = d["lifetimes"]
        dl = dl_decode.read(row["replay_path"], PARAMS, seat)
        starts = sorted(x["round"] for x in dl["lines"] if (x["decision"], x["method"]) == ("strike", "fold")
                        and x["chosen"] == "fold_start")
        ends = sorted(x["round"] for x in dl["lines"] if (x["decision"], x["method"]) == ("strike", "fold")
                      and x["chosen"] == "fold_end")
        ev = []
        for r in starts:
            mi, th = ti_count(life, rows, seat, r), ti_count(life, rows, "B" if seat == "A" else "A", r)
            ev.append({"r": r, "mine": mi, "theirs": th, "misfire": mi >= th})
        out.append({"opp": opp, "map": row["map"], "seat": seat, "winner": (row.get("res") or {}).get("winner"),
                    "starts": ev, "ends": ends, "exit": row["exit"],
                    "max_us": (row.get("replay") or {}).get("max_exec_us", {}).get(seat),
                    "tle": (row.get("replay") or {}).get("tle_turns", {}).get(seat),
                    "caught": (row.get("caught_errors") or {}).get(seat), "tb": len(row.get("stderr_tb") or [])})
    return out


def main():
    a = sys.argv[1:]
    print("$ python3 -I experiments/2026-11-25-build-c1n-e3/e3_misfire.py " + " ".join(a))
    while a:
        path = a.pop(0)
        assert a.pop(0) == "--me"
        me = a.pop(0)
        res = one(path, me)
        print("== %s (me = %s)" % (os.path.relpath(path, ROOT), me))
        by = collections.defaultdict(lambda: collections.Counter())
        for g in sorted(res, key=lambda g: (g["opp"], g["map"], g["seat"])):
            c = by[g["opp"]]
            c["games"] += 1
            c["games_fold"] += bool(g["starts"])
            c["starts"] += len(g["starts"])
            c["misfire_starts"] += sum(e["misfire"] for e in g["starts"])
            c["games_misfire"] += any(e["misfire"] for e in g["starts"])
            print("  %-18s %-20s %s win=%s starts=%s ends=%s max_us=%s tle=%s caught=%s exit=%s" % (
                g["opp"], g["map"], g["seat"], g["winner"],
                ["r%d %d:%d%s" % (e["r"], e["mine"], e["theirs"], " MISFIRE" if e["misfire"] else "") for e in g["starts"]],
                g["ends"], g["max_us"], g["tle"], g["caught"], g["exit"]))
        for opp, c in sorted(by.items()):
            print("  total %-18s games %d, games with a fold start %d, starts %d, misfire starts %d, games with a misfire %d"
                  % (opp, c["games"], c["games_fold"], c["starts"], c["misfire_starts"], c["games_misfire"]))
        mx = max((g["max_us"] or 0) for g in res)
        print("  my max exec us per unit turn: %d; tle turns %d; caught errors %d; tracebacks %d; bad exits %d" % (
            mx, sum(g["tle"] or 0 for g in res), sum(g["caught"] or 0 for g in res), sum(g["tb"] for g in res),
            sum(1 for g in res if g["exit"])))


if __name__ == "__main__":
    main()
