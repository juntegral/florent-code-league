"""v33 safety facts (not gates). For the games of run_seq.sh in scratch S:
  - each game: winner, rounds, stderr Traceback / REPORT lines (A=v33 upload copy and A=v33log);
  - the raider (A=v33log games, `DL pkg3 raid ...` lines; v32b logs nothing): spawn round, first spike round, spikes by kind,
    end / self-destruct round and why;
  - writes S/rows.jsonl for experiments/2026-11-29-v32/conn_count.py (both seats of the A=v33 games: our and the opponent's
    r150 connected Ti, timed-out turns, max unit-turn).
  python3 -I experiments/2026-11-29-v33/facts.py S [TAG]   (TAG v33 (default) or v33b: games TAG and TAGlog)"""
import json, os, re, sys
S = sys.argv[1]
MAPS = ("senja", "fano", "dovre", "hallands", "tjorn", "heimaey")
T = sys.argv[2] if len(sys.argv) > 2 else "v33"
print("$ python3 -I experiments/2026-11-29-v33/facts.py %s" % " ".join(sys.argv[1:]))
rows = []
for tag in (T, T + "log"):
    for m in MAPS:
        for seat in "AB":
            n = "%s_%s_%s_s1" % (tag, m, seat)
            js = json.load(open(os.path.join(S, "err", n + ".json")))
            err = open(os.path.join(S, "err", n + ".err")).read().splitlines()
            tb = sum(1 for l in err if "Traceback" in l)
            rep = sum(1 for l in err if l.startswith("REPORT"))
            res = "win" if js["winner"] == seat else "loss"
            line = "%-7s %-9s us seat %s  %s r%-4d %-19s traceback %d report %d" % (tag, m, seat, res, js["turns"], js["win_condition"], tb, rep)
            if tag.endswith("log"):
                f = {}
                kinds = {"ring": 0, "cut": 0}
                for l in err:
                    mm = re.match(r"DL pkg3 raid (\w+) r(\d+) ", l)
                    if not mm:
                        continue
                    what, r = mm.group(1), int(mm.group(2))
                    if what == "spawn" and "spawn" not in f:
                        f["spawn"] = r
                    elif what == "spike":
                        f.setdefault("spike1", r)
                        k = re.search(r"kind=(\w+)", l).group(1)
                        kinds[k] += 1
                    elif what == "end" and " c " in l[:40] and "cend" not in f:
                        f["cend"] = "r%d %s" % (r, re.search(r"why=(\w+)", l).group(1))
                    elif what in ("end", "stop") and " c " not in l[:40] and "sd" not in f:
                        w = re.search(r"why=(\w+)", l).group(1)
                        sw = re.search(r"sdwhy=(\w+)", l)
                        f["sd"] = "r%d %s" % (r, sw.group(1) if sw else w)
                    elif what == "wait" and "wait" not in f:
                        f["wait"] = re.search(r"why=([\w,]+)", l).group(1)
                line += "  raider spawn %s first spike %s spikes ring %d cut %d sd %s (core: %s)" % (
                    f.get("spawn", "-"), f.get("spike1", "-"), kinds["ring"], kinds["cut"], f.get("sd", "-"), f.get("cend", "-"))
                if "spawn" not in f:
                    line += " (wait %s)" % f.get("wait", "-")
            else:
                rp = os.path.join(S, "rep", n + ".replay")
                rows.append({"replay": rp, "seat": seat, "tag": T, "map": m, "seed": 1})
                rows.append({"replay": rp, "seat": "B" if seat == "A" else "A", "tag": "v32b_opp", "map": m, "seed": 1})
            print(line)
with open(os.path.join(S, "rows_%s.jsonl" % T), "w") as fh:
    for r in rows:
        fh.write(json.dumps(r) + "\n")
