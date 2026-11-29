"""v33x safety facts (not gates). For the games of run_seq.sh in scratch S (A=v33x B=v32b upload copies; A=v33xlog
B=v32blog log copies):
  - each upload game: winner, rounds, stderr Traceback / REPORT lines;
  - each log game, per side (the unit id of a `DL pkg3 ...` line -> team via decode lifetimes): raiders named (C1 and
    raid.again re-names), raid spikes by kind (ring / cut), raid.pass spikes, raid ends by why;
  - writes S/rows_v33x.jsonl for experiments/2026-11-29-v32/conn_count.py (both seats of the upload games).
  python3 -I experiments/2026-11-29-v33x/facts.py S"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "replay"))
import decode  # noqa: E402
S = sys.argv[1]
MAPS = ("senja", "fano", "dovre", "hallands", "tjorn", "heimaey")
print("$ python3 -I experiments/2026-11-29-v33x/facts.py %s" % S)
rows, tot = [], {}
for m in MAPS:
    for seat in "AB":
        opp = "B" if seat == "A" else "A"
        n = "v33x_%s_%s_s1" % (m, seat)
        js = json.load(open(os.path.join(S, "err", n + ".json")))
        err = open(os.path.join(S, "err", n + ".err")).read().splitlines()
        tb = sum(1 for l in err if "Traceback" in l)
        rep = sum(1 for l in err if l.startswith("REPORT"))
        res = "win" if js["winner"] == seat else "loss"
        rp = os.path.join(S, "rep", n + ".replay")
        rows.append({"replay": rp, "seat": seat, "tag": "v33x", "map": m, "seed": 1})
        rows.append({"replay": rp, "seat": opp, "tag": "v32b_opp", "map": m, "seed": 1})
        nl = "v33xlog_%s_%s_s1" % (m, seat)
        jl = json.load(open(os.path.join(S, "err", nl + ".json")))
        el = open(os.path.join(S, "err", nl + ".err")).read().splitlines()
        tb += sum(1 for l in el if "Traceback" in l)
        team = {lf["id"]: lf["team"] for lf in decode.decode(os.path.join(S, "rep", nl + ".replay"), True)["lifetimes"]}
        f = {s: {"name": 0, "again": 0, "ring": 0, "cut": 0, "pass": 0, "end": []} for s in "AB"}
        for l in el:
            mm = re.match(r"DL pkg3 (raid|pass) (\w+) r(\d+) (?:c|b\S*) u(\d+) ", l)
            if not mm:
                continue
            kind, what, r, u = mm.group(1), mm.group(2), int(mm.group(3)), int(mm.group(4))
            t = f[team[u]]
            if kind == "raid" and what == "name":
                t["name"] += 1
                t["again"] += 1 if not re.search(r"again=0\b", l) else 0
            elif kind == "raid" and what == "spike":
                t[re.search(r"kind=(\w+)", l).group(1)] += 1
            elif kind == "pass" and what == "spike":
                t["pass"] += 1
            elif kind == "raid" and what in ("end", "closed") and " c " in l[:40]:
                t["end"].append("r%d:%s" % (r, re.search(r"why=(\w+)", l).group(1)))
        us, th = f[seat], f[opp]
        for s, t in (("us", us), ("opp", th)):
            for k in ("name", "again", "ring", "cut", "pass"):
                tot[(s, k)] = tot.get((s, k), 0) + t[k]
        print("%-9s seat %s  %s r%-4d %-15s tb %d rep %d | log game %s r%d | v33x named %d (again %d) spikes ring %d cut %d pass %d ends %s | v32b named %d spikes ring %d cut %d" % (
            m, seat, res, js["turns"], js["win_condition"], tb, rep, "win" if jl["winner"] == seat else "loss", jl["turns"],
            us["name"], us["again"], us["ring"], us["cut"], us["pass"], ",".join(us["end"]) or "-", th["name"], th["ring"], th["cut"]))
print("total", " ".join("%s.%s=%d" % (s, k, v) for (s, k), v in sorted(tot.items())))
with open(os.path.join(S, "rows_v33x.jsonl"), "w") as fh:
    for r in rows:
        fh.write(json.dumps(r) + "\n")
